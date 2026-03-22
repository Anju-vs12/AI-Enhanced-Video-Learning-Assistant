import sqlite3
conn = sqlite3.connect("database.db")
conn.execute("DELETE FROM video_records")
conn.execute("DELETE FROM quiz_results")
conn.commit()
conn.close()