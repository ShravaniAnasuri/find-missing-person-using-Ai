import sqlite3, json, sys
# Ensure repo root is on sys.path for local imports
sys.path.insert(0, '.')
from pages.helper import match_algo

con = sqlite3.connect('sqlite_database.db')
cur = con.cursor()
cur.execute("SELECT id, face_mesh FROM publicsubmissions ORDER BY submitted_on DESC LIMIT 1")
row = cur.fetchone()
if not row:
    print('NO_PUBLIC_SUBMISSIONS')
else:
    pid, fm = row
    print('LATEST_ID', pid)
    face_mesh = json.loads(fm)
    res = match_algo.find_best_registered_match(face_mesh, distance_threshold=3)
    print('MATCH_RESULT:', res)
con.close()
