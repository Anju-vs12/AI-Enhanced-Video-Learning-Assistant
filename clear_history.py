import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()

cur.execute("DELETE FROM video_records")
cur.execute("DELETE FROM chat_history")

conn.commit()
conn.close()

print("History cleared")