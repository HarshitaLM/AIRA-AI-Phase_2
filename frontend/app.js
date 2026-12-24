const sessionId = crypto.randomUUID();

const chatLog = document.getElementById("chat-log");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const resetBtn = document.getElementById("reset-btn");
const askWhyBtn = document.getElementById("ask-why-btn");

const WELCOME_MESSAGE =
  "Hi! I'm AIRA, your offline BCS515B tutor for Modules 1 & 2. Ask me to explain a topic, compare search strategies or agent types, or try questions like 'Is BFS optimal on the 8-puzzle?' or 'Does a simple reflex agent work in an automated taxi?'. You can click 'Ask Why?' after any answer for a step-by-step explanation.";

function appendMessage(text, role) {
  const bubble = document.createElement("div");
  bubble.className = `bubble ${role}`;
  bubble.textContent = text;
  chatLog.appendChild(bubble);
  chatLog.scrollTop = chatLog.scrollHeight;
}

async function sendMessage(text) {
  const trimmed = text.trim();
  if (!trimmed) return;

  appendMessage(trimmed, "user");
  chatInput.value = "";

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, message: trimmed }),
    });
    const data = await res.json();
    appendMessage(data.reply || "Something went wrong. Please try again.", "bot");
  } catch (_err) {
    appendMessage("Unable to reach the local AIRA server.", "bot");
  }
}

chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage(chatInput.value);
});

document.querySelectorAll(".prompt-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const q = btn.getAttribute("data-q");
    if (q) sendMessage(q);
  });
});

askWhyBtn.addEventListener("click", () => {
  sendMessage("Why?");
});

resetBtn.addEventListener("click", async () => {
  try {
    await fetch(`/api/reset/${sessionId}`, { method: "POST" });
  } catch (_err) {
    // Ignore transient network errors when clearing the view
  }
  chatLog.innerHTML = "";
  appendMessage(WELCOME_MESSAGE, "bot");
});

appendMessage(WELCOME_MESSAGE, "bot");
