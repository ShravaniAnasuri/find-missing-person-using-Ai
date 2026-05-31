# scripts/mark_found.py
import sqlite3
ID = "fb993543-0f91-4bf1-ba2d-9818fddd4bc2"   # replace with the actual BEST_MATCH_ID if different
con = sqlite3.connect('sqlite_database.db')
cur = con.cursor()
cur.execute("UPDATE registeredcases SET status='F' WHERE id=?", (ID,))
con.commit()
con.close()
print("UPDATED", ID)