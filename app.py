from flask import Flask, render_template, session, redirect, url_for
import sqlite3
import os
from auth import auth_bp
from video_logic import video_bp
import json
from flask import request, jsonify
app = Flask(__name__)
app.secret_key = 'dev_key_123'


# This finds the folder where app.py lives and creates an absolute path to the DB
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database.db')

# Register Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(video_bp)

def get_current_user_id():
    username = session.get('user')
    if not username:
        return None
    with sqlite3.connect(DB_PATH) as conn:
        res = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        return res[0] if res else None
    
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        # 1. Users table (Existing)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fname TEXT, lname TEXT, email TEXT,
                phone TEXT, username TEXT UNIQUE, password TEXT
            )
        ''')
        # Add this to your init_db() in app.py
        conn.execute('''
            CREATE TABLE IF NOT EXISTS quiz_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            video_id TEXT,
            question_text TEXT,
            is_correct INTEGER, -- 1 for True, 0 for False
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
''')
        # 2. Video Details (NEW: Stores summary, URL, and Transcript linked to User)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS video_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            video_id TEXT,
            video_title TEXT,
            video_url TEXT,
            summary TEXT,
            transcript TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        ''')

         # Add this specific block to force-create the missing table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS transcripts (
                video_id TEXT PRIMARY KEY,
                content TEXT
            )
        ''')

        

        # 3. Saved Questions (MODIFIED: Added user_id for privacy)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS saved_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                video_id TEXT,
                question TEXT NOT NULL,
                options TEXT NOT NULL,
                correct_answer INTEGER NOT NULL,
                explanation TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            ''')
        
       # 4. Quiz results 
        conn.execute('''
            CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            video_id TEXT,
            score INTEGER,
            total INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
''')
        
       # 5. Chat history 
        conn.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            video_id TEXT,
            session_id TEXT,
            message TEXT,
            reply TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
    print("Database initialized and tables verified.")

@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('dashboard_view'))
    return render_template('login.html')

@app.route('/dashboard')
def dashboard_view():
    if 'user' in session:
        return render_template('homepage.html', username=session['user'])
    return redirect(url_for('index'))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

# Add this to app.py

@app.route('/chat')
def chat_page():

    if 'user' not in session:
        return redirect(url_for('index'))

    video_id = request.args.get("video")

# determine source
    from_history = False   # ✅ define it FIRST

    if video_id:
        session["active_video_id"] = video_id
        from_history = True
    else:
        video_id = session.get("active_video_id")

    user_id = get_current_user_id()

    chats = []

    # ONLY load old chats if coming from history
    if from_history:

        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row

            session_id = request.args.get("session")

            rows = conn.execute("""
            SELECT message, reply
            FROM chat_history
            WHERE user_id=? AND session_id=?
            ORDER BY timestamp ASC
            """,(user_id, session_id)).fetchall()

            for r in rows:
                chats.append({
                    "message": r["message"],
                    "reply": r["reply"]
                })
    video_title = None

    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("""
            SELECT video_title
            FROM video_records
            WHERE video_id=? AND user_id=?
            ORDER BY timestamp DESC
            LIMIT 1
        """, (video_id, user_id)).fetchone()

        if row:
            video_title = row[0]
    return render_template(
    "chat.html",
    video_id=video_id,
    video_title=video_title,   # ← add this
    chats=chats
)

@app.route("/saved_questions")
def saved_questions():

    if "user" not in session:
        return redirect(url_for("index"))

    user_id = get_current_user_id()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
        SELECT 
            sq.*,
            vr.video_title
        FROM saved_questions sq
        LEFT JOIN video_records vr
        ON sq.video_id = vr.video_id
        WHERE sq.user_id=?
        ORDER BY sq.timestamp DESC
        """,(user_id,)).fetchall()

    grouped = {}

    for r in rows:

        video_id = r["video_id"]
        video_title = r["video_title"] or video_id

        if video_id not in grouped:
            grouped[video_id] = {
                "title": video_title,
                "questions": []
            }

        q = dict(r)
        q["options"] = json.loads(q["options"])

        grouped[video_id]["questions"].append(q)

    return render_template("saved_questions.html", data=grouped)


@app.route("/delete_question/<int:id>", methods=["DELETE"])
def delete_question(id):

    if "user" not in session:
        return jsonify({"success":False})

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("""
        DELETE FROM saved_questions
        WHERE id=?
        """,(id,))

        conn.commit()

    return jsonify({"success":True})

@app.route('/quiz')
def quiz_view():
    if 'user' not in session:
        return redirect(url_for('index'))

    quiz_data = session.get('last_quiz', [])

    return render_template('quiz.html', quiz_data=quiz_data)


@app.route("/quiz_dashboard")
def quiz_dashboard():

    if "user" not in session:
        return redirect(url_for("index"))

    user_id = get_current_user_id()

    with sqlite3.connect(DB_PATH) as conn:

        score = conn.execute("""
        SELECT
        COUNT(*) as total,
        SUM(is_correct) as correct
        FROM quiz_performance
        WHERE user_id=?
        """,(user_id,)).fetchone()

    return render_template("quiz_dashboard.html", score=score)

@app.route("/history")
def history():

    if "user" not in session:
        return redirect(url_for("index"))

    user_id = get_current_user_id()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        # Video history
        videos = conn.execute("""
            SELECT * FROM video_records
            WHERE user_id=?
            ORDER BY timestamp DESC
        """, (user_id,)).fetchall()

        # Chat history with video title
        chat_rows = conn.execute("""
        SELECT 
            ch.video_id,
            ch.session_id,
            MAX(ch.timestamp) as last_time,
            vr.video_title
        FROM chat_history ch
        LEFT JOIN (
            SELECT video_id, video_title
            FROM video_records
            GROUP BY video_id
        ) vr
        ON ch.video_id = vr.video_id
        WHERE ch.user_id=?
        GROUP BY ch.session_id
        ORDER BY last_time DESC
        """, (user_id,)).fetchall()

        chats = chat_rows

        # Quiz history
        quiz = conn.execute("""
        SELECT 
            qr.video_id,
            qr.score,
            qr.total,
            vr.video_title,
            MAX(qr.timestamp) as timestamp
        FROM quiz_results qr
        LEFT JOIN video_records vr
        ON qr.video_id = vr.video_id
        WHERE qr.user_id=?
        GROUP BY qr.video_id
        ORDER BY timestamp DESC
        """, (user_id,)).fetchall()
    # -------- GROUP CHAT BY VIDEO --------
    

    # -------- GROUP CHAT BY VIDEO --------
    
# If NOT from history → keep chat empty

    return render_template(
        "history.html",
        videos=videos,
        chats=chats,
        quiz=quiz
    )

@app.route("/delete_chat/<session_id>", methods=["DELETE"])
def delete_chat(session_id):

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM chat_history WHERE session_id=?", (session_id,))
        conn.commit()

    return jsonify({"success": True})
   
if __name__ == '__main__':
    init_db()
    app.run(debug=True)