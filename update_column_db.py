import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE video_records ADD COLUMN video_title TEXT")
    print("video_title column added successfully")
except Exception as e:
    print("Column may already exist:", e)

conn.commit()
conn.close()
