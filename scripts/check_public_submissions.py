import sqlite3, json, sys
con=sqlite3.connect('sqlite_database.db')
cur=con.cursor()
try:
    cur.execute("PRAGMA table_info(publicsubmissions)")
    cols = cur.fetchall()
    print('SCHEMA:', cols)
except Exception as e:
    print('PRAGMA ERROR', e)

try:
    cur.execute("SELECT id,status,is_duplicate,duplicate_reason,matched_case_status,submitted_on FROM publicsubmissions ORDER BY submitted_on DESC LIMIT 20")
    rows = cur.fetchall()
    print('LAST_ROWS_COUNT:', len(rows))
    for r in rows:
        print(r)
except Exception as e:
    print('SELECT ERROR', e)

try:
    cur.execute("SELECT id,face_mesh FROM publicsubmissions ORDER BY submitted_on DESC LIMIT 1")
    row = cur.fetchone()
    if row:
        fid, fm = row
        print('LATEST_ID:', fid)
        print('FACE_MESH_LENGTH:', len(fm) if fm else 0)
        print('FACE_MESH_SNIPPET:', fm[:200])
except Exception as e:
    print('FACE_MESH ERROR', e)

con.close()
