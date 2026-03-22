import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

# Add video_id column
try:
    cursor.execute("ALTER TABLE saved_questions ADD COLUMN video_id TEXT")
except:
    print("video_id column already exists")

# Add timestamp column WITHOUT default
try:
    cursor.execute("ALTER TABLE saved_questions ADD COLUMN timestamp TEXT")
except:
    print("timestamp column already exists")

conn.commit()
conn.close()

print("Database updated successfully")