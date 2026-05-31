import sqlite3
import json
import numpy as np

DB = "sqlite_database.db"
con = sqlite3.connect(DB)
cur = con.cursor()
cur.execute("SELECT COUNT(*) FROM registeredcases WHERE status='F'")
print('REGISTERED_FOUND', cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM registeredcases WHERE status='NF'")
print('REGISTERED_NF', cur.fetchone()[0])
cur.execute("SELECT id,status,submitted_on FROM publicsubmissions ORDER BY submitted_on DESC LIMIT 5")
print('LATEST_PUBLICS', cur.fetchall())
cur.execute("SELECT id,status,submitted_on FROM registeredcases ORDER BY submitted_on DESC LIMIT 5")
print('LATEST_REGISTERED', cur.fetchall())
cur.execute("SELECT id,face_mesh FROM publicsubmissions ORDER BY submitted_on DESC LIMIT 1")
row = cur.fetchone()
if row:
    pid, fm = row
    print('LATEST_PUBLIC_ID', pid)
    face_mesh = json.loads(fm)
    cur.execute("SELECT id,face_mesh,status FROM registeredcases")
    regs = cur.fetchall()
    best = None
    pvec = np.array(face_mesh).astype(float).flatten()
    if pvec.size == 0:
        print('LATEST_PUBLIC_FACE_EMPTY')
    else:
        for rid, rfm, status in regs:
            if not rfm:
                continue
            rvec = np.array(json.loads(rfm)).astype(float).flatten()
            if rvec.size == 0:
                continue
            dist = np.linalg.norm(pvec - rvec)
            if best is None or dist < best[0]:
                best = (dist, rid, status)
        print('LATEST_PUBLIC_MATCH', best)
else:
    print('NO_PUBLIC')
con.close()
