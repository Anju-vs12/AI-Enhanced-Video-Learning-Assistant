// Global variables to hold data between view switches
let currentQuizData = [];
let currentSummary = "";

// 1. Navigation Logic
function showView(viewId) {
    document.querySelectorAll('.view').forEach(view => {
        view.style.display = 'none';
    });
    const target = document.getElementById(viewId);
    if(target) target.style.display = 'block';
}

// 2. Core Processing Logic
async function processVideo() {
    const url = document.getElementById('video-url').value;
    if(!url) return alert("Please paste a URL");

    const summaryElement = document.getElementById('summary-content');
    summaryElement.innerHTML = "⏳ <b>Processing...</b> AI is analyzing the transcript. This may take a few minutes.";
    showView('summary-view'); 

    try {
        const response = await fetch('/api/process_video', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ url: url })
        });
        
        const result = await response.json();

        if (result.success) {
            currentSummary = result.summary;
            currentQuizData = result.quiz; 
            
            summaryElement.innerText = result.summary;
            // The buttons in your HTML will now trigger goToQuiz() or goToChat()
        } else {
            summaryElement.innerText = "Error: " + result.error;
        }
    } catch (error) {
        console.error("Fetch Error:", error);
        summaryElement.innerText = "Connection failed. Check terminal.";
    }
}

// 3. View Switchers (The "Redirect" feel)
function goToQuiz() {
    window.location.href = "/quiz";
}

function goToChat() {
    window.location.href = "/chat";
}
// 4. Enhanced Quiz Logic (With Explanations & Performance)
function renderQuiz(questions) {

    const container = document.getElementById("quiz-content");
    if (!container) return;

    container.innerHTML = "";

    let score = 0;
    let answered = new Set();

    questions.forEach((q, i) => {

        const div = document.createElement("div");

        div.style = `
            background:#1f2937;
            padding:20px;
            border-radius:12px;
            margin-bottom:20px;
            color:white;
        `;

        div.innerHTML = `
        <p><b>Q${i + 1}. ${q.question}</b></p>

        <div id="options-${i}"></div>

        <div id="explanation-${i}" style="
            display:none;
            margin-top:10px;
            padding:10px;
            background:#1e3a8a;
            border-radius:6px;
            color:#dbeafe;
        ">
            <strong>Explanation:</strong> ${q.explanation || "No explanation provided."}
        </div>

        <button id="save-${i}" style="
            margin-top:10px;
            padding:8px 12px;
            background:#2563eb;
            color:white;
            border:none;
            border-radius:6px;
            cursor:pointer;
        ">
        💾 Save Question
        </button>
        `;

        container.appendChild(div);

        const optionsDiv = document.getElementById(`options-${i}`);
        const saveBtn = document.getElementById(`save-${i}`);

        saveBtn.onclick = () => {
            saveSingleQuestion(q);
            saveBtn.innerText = "✅ Saved";
            saveBtn.disabled = true;
        };

        q.options.forEach((opt, idx) => {

            const btn = document.createElement("button");

            btn.textContent = opt;

            btn.style = `
                display:block;
                width:100%;
                padding:10px;
                margin:8px 0;
                background:#111827;
                color:#e5e7eb;
                border:1px solid #374151;
                border-radius:6px;
                cursor:pointer;
                text-align:left;
            `;

            btn.onclick = () => {

                if(answered.has(i)) return;

                answered.add(i);

                const correct = idx === q.correctAnswer;

                const explanationBox = document.getElementById(`explanation-${i}`);
                explanationBox.style.display = "block";

                const allBtns = optionsDiv.querySelectorAll("button");
                allBtns.forEach(b => b.disabled = true);

                if (correct) {
                    btn.style.backgroundColor = "#16a34a";
                    score++;
                } else {
                    btn.style.backgroundColor = "#dc2626";
                    allBtns[q.correctAnswer].style.backgroundColor = "#16a34a";
                }

                // Save question performance
                fetch("/api/record_performance", {
                    method: "POST",
                    headers: {"Content-Type":"application/json"},
                    body: JSON.stringify({
                        question: q.question,
                        is_correct: correct
                    })
                });

            };

            optionsDiv.appendChild(btn);
        });

    });

    // FINISH QUIZ BUTTON
    const finishBtn = document.createElement("button");

    finishBtn.innerText = "Finish Quiz";

    finishBtn.style = `
        padding:12px 20px;
        background:#16a34a;
        color:white;
        border:none;
        border-radius:8px;
        cursor:pointer;
        font-size:16px;
        margin-top:20px;
    `;

    finishBtn.onclick = () => {

        fetch("/api/save_quiz_result", {
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body: JSON.stringify({
                score: score,
                total: questions.length
            })
        });

        alert("Quiz Completed!\nScore: " + score + "/" + questions.length);
    };

    container.appendChild(finishBtn);

}

function saveSingleQuestion(question) {
    fetch('/api/save_questions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ questions: [question] })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert("✅ Saved to Library!");
        } else {
            alert("❌ Save failed: " + data.error);
        }
    })
    .catch(err => {
        console.error("Save error:", err);
        alert("Network error while saving.");
    });
}

async function sendMessage() {

    const input = document.getElementById("chat-input");
    const chatBox = document.getElementById("chat-box");

    const msg = input.value.trim();
    if (!msg) return;

    // show user message
    chatBox.innerHTML += `<p><b>You:</b> ${msg}</p>`;
    input.value = "";

    try {

        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message: msg })
        });

        const data = await response.json();

        const videoID = document.getElementById("video-data").dataset.video;

        // convert timestamps to clickable links
        const formattedReply = data.reply.replace(
    /\[(\d+):(\d+)\]/g,
    function(match, m, s) {

        const seconds = parseInt(m)*60 + parseInt(s);

        return `<span onclick="jumpTo(${seconds})"
                style="color:#60a5fa;cursor:pointer;">
                [${m}:${s}]
                </span>`;
    }
);
        chatBox.innerHTML += `<p><b>AI:</b> ${formattedReply}</p>`;

        chatBox.scrollTop = chatBox.scrollHeight;

    } catch (error) {

        console.error(error);
        chatBox.innerHTML += `<p style="color:red;">Chat error</p>`;

    }
}

document.getElementById("chat-input").addEventListener("keypress", function(e){
    if(e.key === "Enter"){
        sendMessage();
    }
});

function jumpTo(sec){

    const player = document.getElementById("video-player");

    const videoID = document.getElementById("video-data").dataset.video;

    player.src = `https://www.youtube.com/embed/${videoID}?start=${sec}&autoplay=1`;
}