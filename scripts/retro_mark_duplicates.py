import sqlite3
import json
import numpy as np

DB = 'sqlite_database.db'
THRESHOLD = 0.05  # cosine distance threshold for considering a duplicate

con = sqlite3.connect(DB)
cur = con.cursor()

# Load registered cases with their face vectors and status
cur.execute("SELECT id, face_mesh, status FROM registeredcases")
regs = cur.fetchall()
reg_vectors = []
reg_ids = []
reg_statuses = []
for rid, rfm, status in regs:
    try:
        vec = np.array(json.loads(rfm)).astype(float)
        reg_vectors.append(vec)
        reg_ids.append(rid)
        reg_statuses.append(status)
    except Exception:
        continue

if not reg_vectors:
    print('No registered case vectors found.')
    con.close()
    raise SystemExit(0)

# Precompute norms
reg_vecs = np.vstack([v.flatten() for v in reg_vectors])
reg_norms = np.linalg.norm(reg_vecs, axis=1)

# Iterate public submissions that are not yet marked duplicate
cur.execute("SELECT id, face_mesh FROM publicsubmissions WHERE is_duplicate=0")
pubs = cur.fetchall()
updated = 0
for pid, pfm in pubs:
    try:
        pvec = np.array(json.loads(pfm)).astype(float).flatten()
    except Exception:
        continue
    pnorm = np.linalg.norm(pvec)
    if pnorm == 0:
        continue
    # cosine distances to all registered cases
    dots = reg_vecs.dot(pvec)
    denoms = reg_norms * pnorm
    # avoid division by zero
    with np.errstate(invalid='ignore', divide='ignore'):
        cos_sim = dots / denoms
    # clamp
    cos_sim = np.nan_to_num(cos_sim)
    cos_dist = 1.0 - cos_sim
    # find best match where registered case status == 'F'
    candidate_idxs = [i for i, s in enumerate(reg_statuses) if s == 'F']
    if not candidate_idxs:
        continue
    best_idx = min(candidate_idxs, key=lambda i: cos_dist[i])
    best_dist = float(cos_dist[best_idx])
    if best_dist <= THRESHOLD:
        # mark duplicate
        cur.execute(
            "UPDATE publicsubmissions SET is_duplicate=1, duplicate_reason=?, matched_case_status=? WHERE id=?",
            ("Person already marked as found earlier.", 'F', pid),
        )
        updated += 1

con.commit()
con.close()
print('Done. Marked', updated, 'duplicates.')
