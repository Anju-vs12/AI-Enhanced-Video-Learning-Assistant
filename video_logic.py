import os
import subprocess
import yt_dlp
import whisper
import re
import json
import ollama
import sqlite3
import uuid
from flask import Blueprint, request, jsonify, session
from flask import render_template
video_bp = Blueprint("video", __name__)
AUDIO_DIR = os.path.abspath("temp_audio") 
DB_PATH = os.path.join(os.path.dirname(__file__), 'database.db')

# Ensure directories and models are ready
if not os.path.exists(AUDIO_DIR):
    os.makedirs(AUDIO_DIR)
def get_current_user_id():
    username = session.get('user')
    if not username:
        return None
    with sqlite3.connect(DB_PATH) as conn:
        res = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        return res[0] if res else None
print("⏳ Loading Whisper model...")
model = whisper.load_model("base") 

def get_audio_transcript(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}"
    file_prefix = os.path.join(AUDIO_DIR, video_id)
    expected_wav = f"{file_prefix}.wav"

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f'{file_prefix}.%(ext)s',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'wav',
            'preferredquality': '192',
        }],
        'quiet': False,
    }

    try:
        # Step 1: Download
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        if not os.path.exists(expected_wav):
            return None

        # Step 2: Transcribe with segments
        print(f"🎬 Transcribing {video_id} with timestamps...")
        result = model.transcribe(expected_wav, fp16=False)
        
        timestamped_text = ""
        for segment in result['segments']:
            start = int(segment['start'])
            timestamp = f"[{start // 60}:{start % 60:02d}]"
            timestamped_text += f"{timestamp} {segment['text']}\n"

        os.remove(expected_wav)
        return timestamped_text 
        
    except Exception as e:
        print(f"❌ Transcription error: {e}")
        return None
#video processing logic 
@video_bp.route('/api/process_video', methods=['POST'])
def process_video():
    data = request.json
    url = data.get('url')
    
    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11})", url)
    if not match:
        return jsonify({"success": False, "error": "Invalid URL"})
    video_id = match.group(1)
    # Get video title
    with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
        info = ydl.extract_info(url, download=False)
        video_title = info.get("title", video_id)
    print("VIDEO TITLE:", video_title)


    full_text = get_audio_transcript(video_id)
    if not full_text:
        return jsonify({"success": False, "error": "Could not extract text."})

    # Save transcript for Chat
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("INSERT OR REPLACE INTO transcripts VALUES (?, ?)", (video_id, full_text))
    
    session['active_video_id'] = video_id 
    session_id = session.get("chat_session")
    session['chat_session'] = str(uuid.uuid4())
    
    try:
        # -------- Generate Summary --------

        summary_prompt = (
            "You are an educational assistant.\n\n"
            "Write a clear half-page summary of the following lecture transcript.\n"
            "Explain the important concepts and main ideas.\n\n"
            f"Transcript:\n{full_text[:4000]}"
        )

        summary_response = ollama.chat(
            model='llama3.2',
            messages=[{'role': 'user', 'content': summary_prompt}]
        )

        summary = summary_response["message"]["content"]


        # -------- Generate Quiz --------

        quiz_prompt = (
            "Create 10 multiple choice questions based on this lecture transcript.\n\n"
            "Rules:\n"
            "- Each question must have 4 meaningful options.\n"
            "- Do NOT use only A,B,C,D.\n"
            "- Include explanation for the correct answer.\n\n"
            f"Transcript:\n{full_text[:4000]}\n\n"

            'Return JSON format:\n'
            '{"quiz":[{"question":"...",'
            '"options":["option1","option2","option3","option4"],'
            '"correctAnswer":0,'
            '"explanation":"..."}]}'
        )

        quiz_response = ollama.chat(
            model='llama3.2',
            messages=[{'role': 'user', 'content': quiz_prompt}],
            format='json'
        )

        quiz_data = json.loads(quiz_response['message']['content'])

        quiz = quiz_data.get("quiz", [])
        
        # --- SAVE TO HISTORY ---
        user_id = get_current_user_id()

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
            INSERT INTO video_records
            (user_id, video_id, video_title, video_url, summary, transcript)
            VALUES (?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                video_id,       # YouTube ID
                video_title,    # Actual title
                url,
                summary,
                full_text
            ))
            conn.commit()

        # Save to session for the /quiz page
        session['last_quiz'] = quiz
        session.modified = True

        return jsonify({
    "success": True,
    "summary": summary,
    "quiz": quiz
        })
    except Exception as e:
        print(f"AI Error: {e}")
        return jsonify({"success": False, "error": "AI processing failed."})

@video_bp.route('/api/save_questions', methods=['POST'])
def save_questions():

    if 'user' not in session:
        return jsonify({"success": False})

    data = request.json
    questions = data.get('questions', [])
    user_id = get_current_user_id()
    video_id = session.get("active_video_id")

    with sqlite3.connect(DB_PATH) as conn:

        for q in questions:

            conn.execute("""
            INSERT INTO saved_questions
            (user_id, video_id, question, options, correct_answer, explanation)
            VALUES (?, ?, ?, ?, ?, ?)
            """,(
                user_id,
                video_id,
                q.get("question"),
                json.dumps(q.get("options")),
                q.get("correctAnswer"),
                q.get("explanation")
            ))

        conn.commit()

    return jsonify({"success": True})

@video_bp.route('/api/chat', methods=['POST'])
def chat_with_video():
    user_msg = request.json.get('message')
    video_id = session.get('active_video_id')

    if not video_id:
        return jsonify({"success": False, "reply": "Please process a video first."})

    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT content FROM transcripts WHERE video_id = ?", (video_id,)).fetchone()
        transcript = row[0] if row else "Transcript missing."

    # UPDATE THIS IN video_logic.py inside chat_with_video()
    prompt = (
    f"You are an assistant analyzing a video transcript. Use only the context below.\n"
    f"Transcript with timestamps: {transcript}\n\n"
    f"User Question: {user_msg}\n\n"
    f"Rule: Answer specifically. If you reference a point from the video, you MUST include the timestamp in brackets, e.g., [2:15]."
)
    response = ollama.chat(model='llama3.2', messages=[{'role': 'user', 'content': prompt}])
    ai_reply = response["message"]["content"]

    # SAVE CHAT HISTORY
    # SAVE CHAT HISTORY
    user_id = get_current_user_id()
    session_id = session.get("chat_session")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO chat_history (user_id, video_id, session_id, message, reply)
            VALUES (?, ?, ?, ?, ?)
        """, (
            user_id,
            video_id,
            session_id,
            user_msg,
            ai_reply
        ))
        conn.commit()

    return jsonify({
        "success": True,
        "reply": ai_reply
    })
    return jsonify({"success": True, "reply": response["message"]["content"]})
# Ensure DB_PATH at the top of video_logic.py matches app.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database.db')

# FIND THIS FUNCTION AND UPDATE THE INSERT LINE
@video_bp.route('/api/record_performance', methods=['POST'])
def record_performance():

    if 'user' not in session:
        return jsonify({"success": False})

    data = request.json
    user_id = get_current_user_id()
    video_id = session.get('active_video_id')

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO quiz_performance (user_id, video_id, question_text, is_correct)
            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            video_id,
            data['question'],
            1 if data['is_correct'] else 0
        ))
        conn.commit()

    return jsonify({"success": True})

@video_bp.route('/api/save_quiz_result', methods=['POST'])
def save_quiz_result():

    user_id = get_current_user_id()
    video_id = session.get("active_video_id")

    data = request.json

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
        INSERT INTO quiz_results
        (user_id, video_id, score, total)
        VALUES (?, ?, ?, ?)
        """, (
            user_id,
            video_id,
            data["score"],
            data["total"]
        ))
        conn.commit()

    return jsonify({"success":True})