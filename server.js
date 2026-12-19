import path from "node:path";
import { fileURLToPath } from "node:url";
import express from "express";

import { BASE_FACTS, FOL_RULES, TOPIC_UNITS } from "./phase2/knowledgeBase.js";
import {
  getProofPresets,
  processTurn,
  proveGoal,
  runBenchmarkSuite,
} from "./phase2/dialogue.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = 3000;
const HOST = "0.0.0.0";

// In-memory session store for dialogue memory, follow-ups, and message logs
const sessionStates = new Map();
const loggedSessions = new Map();
let nextMessageId = 1;

function nowIso() {
  return new Date().toISOString().slice(0, 19);
}

function getSessionState(sessionId) {
  if (!sessionStates.has(sessionId)) {
    sessionStates.set(sessionId, {
      sessionFacts: [],
      pendingFollowUp: null,
      lastProof: null,
      lastTopic: null,
    });
  }
  return sessionStates.get(sessionId);
}

function ensureLoggedSession(sessionId) {
  if (!loggedSessions.has(sessionId)) {
    loggedSessions.set(sessionId, {
      created_at: nowIso(),
      messages: [],
    });
  }
}

function logMessage(sessionId, role, content, latencyMs = null) {
  ensureLoggedSession(sessionId);
  loggedSessions.get(sessionId).messages.push({
    id: nextMessageId++,
    role,
    content,
    timestamp: nowIso(),
    latency_ms: latencyMs,
  });
}

const app = express();
app.use(express.json());

app.get("/api/health", (_req, res) => {
  res.json({
    status: "AIRA Phase 2 offline logic backend is running",
    mode: "offline-rules-only",
  });
});

app.post("/api/chat", (req, res) => {
  const sessionId =
    typeof req.body?.session_id === "string" ? req.body.session_id : "";
  const rawMessage =
    typeof req.body?.message === "string" ? req.body.message : "";

  if (!sessionId) {
    return res.status(400).json({ reply: "Missing session_id." });
  }

  const state = getSessionState(sessionId);
  const text = rawMessage.trim();
  if (text) {
    logMessage(sessionId, "user", text);
  }

  const result = processTurn(rawMessage, state);
  if (text) {
    logMessage(sessionId, "assistant", result.reply, result.latency_ms);
  }

  return res.json({
    reply: result.reply,
    latency_ms: result.latency_ms,
    intentInfo: result.intentInfo,
    proof: result.proof || null,
  });
});

app.get("/api/history/:session_id", (req, res) => {
  const { session_id } = req.params;
  const record = loggedSessions.get(session_id);
  const messages = record
    ? record.messages.map(({ id, role, content, timestamp }) => ({
        id,
        role,
        content,
        timestamp,
      }))
    : [];
  res.json({ session_id, messages });
});

app.post("/api/reset/:session_id", (req, res) => {
  const { session_id } = req.params;
  sessionStates.delete(session_id);
  res.json({ status: "Conversation memory cleared" });
});

app.get("/api/kb", (_req, res) => {
  res.json({
    facts: BASE_FACTS,
    rules: FOL_RULES,
    topics: TOPIC_UNITS,
  });
});

app.get("/api/proofs", (_req, res) => {
  res.json({ presets: getProofPresets() });
});

app.post("/api/prove", (req, res) => {
  const goal = Array.isArray(req.body?.goal) ? req.body.goal : null;
  if (!goal || goal.length === 0) {
    return res.status(400).json({ error: "Provide a goal array like ['optimal', 'BFS', 'EightPuzzle']" });
  }
  return res.json(proveGoal(goal));
});

app.get("/api/benchmark", (_req, res) => {
  res.json({ results: runBenchmarkSuite() });
});

app.use(express.static(path.join(__dirname, "frontend")));

app.listen(PORT, HOST, () => {
  console.log(`AIRA Phase 2 server listening on http://${HOST}:${PORT}`);
});
