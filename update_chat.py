import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE chat_history ADD COLUMN session_id TEXT")
except:
    print("session_id already exists")

conn.commit()
conn.close()

print("Database updated")