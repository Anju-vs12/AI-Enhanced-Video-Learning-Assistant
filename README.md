# 🎥 AI-Enhanced Video Learning Assistant

An intelligent web application that transforms YouTube videos into an interactive learning experience using AI.

---

## 🚀 Features

- 🎬 Extracts audio from YouTube videos
- 🧠 Generates transcript using Whisper AI
- 📝 Produces concise lecture summaries
- ❓ Creates MCQ quizzes with explanations
- 💬 Chat with video using timestamps
- 📊 Tracks quiz performance
- 💾 Save important questions
- 🕘 View history of videos, chats, and quizzes

---

## 🛠️ Tech Stack

- **Backend:** Flask (Python)
- **Frontend:** HTML, CSS, JavaScript
- **Database:** SQLite
- **AI Models:**
  - Whisper (Speech-to-text)
  - Ollama (LLaMA 3.2 for summary, quiz, chat)
- **Video Processing:** yt-dlp

---

## 📂 Project Structure
main_proj/
│
├── app.py
├── auth.py
├── video_logic.py
│
├── templates/
├── static/
│
├── database.db (ignored)
├── temp_audio/ (ignored)
├── pycache/ (ignored)
│
├── .gitignore
├── requirements.txt
└── README.md

---

## ⚙️ How to Run

pip install -r requirements.txt  
python app.py  

Then open: http://127.0.0.1:5000/

## 🧠 How It Works

1. User enters a YouTube URL
2. Audio is downloaded using yt-dlp
3. Whisper converts audio → transcript
4. Ollama generates:
   - Summary
   - Quiz
   - Chat responses
5. Data is stored in SQLite database

## 👩‍💻 Author
ANJU V S