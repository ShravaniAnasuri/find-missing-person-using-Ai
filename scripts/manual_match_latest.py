import sqlite3, json
import numpy as np

con = sqlite3.connect('sqlite_database.db')
cur = con.cursor()
cur.execute("SELECT id, face_mesh FROM publicsubmissions ORDER BY submitted_on DESC LIMIT 1")
prow = cur.fetchone()
if not prow:
    print('NO_PUBLIC_SUBMISSIONS')
    raise SystemExit(0)
pid, pfm = prow
pvec = np.array(json.loads(pfm)).astype(float)

cur.execute("SELECT id, face_mesh, status FROM registeredcases")
regs = cur.fetchall()
if not regs:
    print('NO_REGISTERED_CASES')
    raise SystemExit(0)

best = None
for rid, rfm, status in regs:
    try:
        rvec = np.array(json.loads(rfm)).astype(float)
    except Exception as e:
        continue
    # cosine distance
    denom = np.linalg.norm(pvec) * np.linalg.norm(rvec)
    if denom == 0:
        dist = 1.0
    else:
        dist = 1.0 - float(np.dot(pvec, rvec) / denom)
    if best is None or dist < best[0]:
        best = (dist, rid, status)

if best:
    print('LATEST_PUBLIC_ID', pid)
    print('BEST_MATCH_DIST', best[0])
    print('BEST_MATCH_ID', best[1])
    print('BEST_MATCH_STATUS', best[2])
else:
    print('NO_VALID_REGISTRATION_VECTORS')

con.close()
