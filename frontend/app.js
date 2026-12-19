const sessionId = crypto.randomUUID();

const chatLog = document.getElementById("chat-log");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const resetBtn = document.getElementById("reset-btn");
const askWhyBtn = document.getElementById("ask-why-btn");

const inspIntent = document.getElementById("insp-intent");
const inspMethod = document.getElementById("insp-method");
const inspLatency = document.getElementById("insp-latency");
const inspGoal = document.getElementById("insp-goal");
const inspRules = document.getElementById("insp-rules");

const presetListEl = document.getElementById("preset-list");
const proofGoalLabel = document.getElementById("proof-goal-label");
const proofOutcomeBadge = document.getElementById("proof-outcome-badge");
const proofCanvas = document.getElementById("proof-canvas");

const kbContainer = document.getElementById("kb-container");
const benchContainer = document.getElementById("bench-container");
const runBenchBtn = document.getElementById("run-bench-btn");

const reportResTrees = document.getElementById("report-resolution-trees");
const reportChainingTrees = document.getElementById("report-chaining-trees");
const reportBenchTable = document.getElementById("report-bench-table");

const printPdfBtn = document.getElementById("print-pdf-btn");
const printPdfBtn2 = document.getElementById("print-pdf-btn-2");

let presets = [];
let activeProof = null;
let activeProofTab = "backward";
let kbData = { facts: [], rules: [], topics: [] };
let activeKbTab = "rules";

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function appendMessage(text, role, meta = null) {
  const bubble = document.createElement("div");
  bubble.className = `bubble ${role}`;

  const body = document.createElement("div");
  body.textContent = text;
  bubble.appendChild(body);

  if (role === "bot" && meta) {
    const footer = document.createElement("div");
    footer.className = "bubble-meta";
    const span = document.createElement("span");
    span.textContent = `${meta.intent} · ${meta.latency_ms} ms`;
    footer.appendChild(span);

    if (meta.proof) {
      const link = document.createElement("button");
      link.type = "button";
      link.className = "inline-link-btn";
      link.textContent = "Inspect Proof Tree";
      link.addEventListener("click", () => {
        activeProof = {
          id: "live",
          title: `Live Chat Query: ${meta.proof.goal}`,
          ...meta.proof,
        };
        renderPresets();
        renderActiveProof();
        document.getElementById("proof-trees")?.scrollIntoView({ behavior: "smooth" });
      });
      footer.appendChild(link);
    }
    bubble.appendChild(footer);
  }

  chatLog.appendChild(bubble);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function updateInspector(data) {
  if (!data?.intentInfo) return;
  inspIntent.textContent = data.intentInfo.intent;
  inspMethod.textContent = data.intentInfo.method;
  inspLatency.textContent = `${data.latency_ms} ms`;

  if (data.proof) {
    inspGoal.textContent = `Goal: ${data.proof.goal} (${data.proof.proved ? "PROVED" : "NOT PROVED"})`;
    inspRules.innerHTML = "";
    const rules = data.proof.rulesUsed || [];
    if (rules.length === 0) {
      const li = document.createElement("li");
      li.textContent = "Evaluated directly against base facts.";
      inspRules.appendChild(li);
    } else {
      for (const r of rules) {
        const li = document.createElement("li");
        li.textContent = r;
        inspRules.appendChild(li);
      }
    }
  } else if (data.intentInfo.topic) {
    inspGoal.textContent = `Topic Match: ${data.intentInfo.topic.title} (cosine ${data.intentInfo.tfidfScore ?? ""})`;
    inspRules.innerHTML = "";
    const li = document.createElement("li");
    li.textContent = `Source: ${data.intentInfo.topic.source}`;
    inspRules.appendChild(li);
  } else {
    inspGoal.textContent = "No logical rule chain required for this turn.";
    inspRules.innerHTML = "";
  }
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
    appendMessage(data.reply || "Something went wrong.", "bot", {
      intent: data.intentInfo?.intent || "unknown",
      latency_ms: data.latency_ms ?? 0,
      proof: data.proof || null,
    });
    updateInspector(data);

    if (data.proof) {
      activeProof = {
        id: "live",
        title: `Live Chat Query: ${data.proof.goal}`,
        ...data.proof,
      };
      renderPresets();
      renderActiveProof();
    }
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
  await fetch(`/api/reset/${sessionId}`, { method: "POST" });
  chatLog.innerHTML = "";
  appendMessage(
    "Hi! I'm AIRA, your offline rule-based BCS515B tutor. Ask me about Module 1 & 2 topics, logical queries (e.g. 'Is BFS optimal on EightPuzzle?', 'Is BFS optimal on RomaniaRoute?', or 'Does SimpleReflexAgent work in AutomatedTaxi?'), or ask 'Why?' after an answer.",
    "bot"
  );
  inspIntent.textContent = "reset";
  inspMethod.textContent = "Session memory cleared";
  inspLatency.textContent = "0 ms";
  inspGoal.textContent = "Ask a logical query to view rule unification.";
  inspRules.innerHTML = "";
});

// Proof Tree Renderers
function renderBackwardNode(node, isRoot = false) {
  if (!node) return "";
  const statusClass =
    node.status === "YES"
      ? "outcome-yes"
      : node.status === "MISSING"
        ? "outcome-missing"
        : "outcome-no";
  const ruleText = node.ruleId
    ? `Rule ${node.ruleId}${node.substitution ? ` · substitution ${node.substitution}` : ""}`
    : node.reason || "";

  const childrenHtml = (node.children || [])
    .map((ch) => renderBackwardNode(ch, false))
    .join("");

  return `
    <div class="${isRoot ? "tree-node-root" : "tree-node"}">
      <div class="tree-card">
        <span class="tree-goal-text">${escapeHtml(node.goal)}</span>
        <span class="outcome-label ${statusClass}">${escapeHtml(node.status)}</span>
        ${ruleText ? `<span class="tree-note">${escapeHtml(ruleText)}</span>` : ""}
      </div>
      ${childrenHtml}
    </div>
  `;
}

function renderForwardLevels(levels, proved) {
  if (!levels || levels.length === 0) {
    return `<p class="section-desc">No additional rules fired beyond the base facts.</p>`;
  }
  return `
    <div class="forward-levels">
      <div class="level-block">
        <div class="level-title">Step 0 · Known Base Facts</div>
        <div class="tree-note">Starts from all grounded BCS515B facts in the knowledge base (agent properties, environment traits, and search problem characteristics).</div>
      </div>
      ${levels
        .map(
          (lvl) => `
          <div class="level-connector">↓ Rules fire at Step ${lvl.step}</div>
          <div class="level-block">
            <div class="level-title">Step ${lvl.step} · ${lvl.firings.length} rule firing(s)</div>
            ${lvl.firings
              .map(
                (f) => `
                <div class="firing-row">
                  [${escapeHtml(f.ruleId)}] ${escapeHtml(f.premises.map((p) => `${p[0]}(${p.slice(1).join(", ")})`).join(" AND "))}
                  =&gt; <strong>${escapeHtml(`${f.derived[0]}(${f.derived.slice(1).join(", ")})`)}</strong>
                </div>
              `
              )
              .join("")}
          </div>
        `
        )
        .join("")}
      <div class="level-connector">↓ Final verdict</div>
      <div class="level-block" style="border-color:${proved ? "var(--success)" : "var(--danger)"};background:${proved ? "var(--success-bg)" : "var(--danger-bg)"};">
        <div class="level-title" style="margin:0;color:${proved ? "var(--success)" : "var(--danger)"};">
          ${proved ? "PROVED (YES): Goal fact was derived by Forward Chaining." : "NOT PROVED (NO): Fixpoint reached — goal fact was never derived."}
        </div>
      </div>
    </div>
  `;
}

function getResBoxClass(status) {
  if (status === "EMPTY_CLAUSE") return "empty-clause";
  if (status === "DEAD_END") return "dead-end";
  if (status === "NEGATED_QUERY") return "negated-query";
  if (status === "FACT") return "fact-box";
  return "";
}

function renderResolutionTreeNode(node) {
  if (!node) return "";
  const boxClass = getResBoxClass(node.status);
  const selfBox = `
    <div class="res-box ${boxClass}">
      <div class="res-box-id">${escapeHtml(node.id)} · ${escapeHtml(node.label)}</div>
      <div class="res-box-text">${escapeHtml(node.text)}</div>
    </div>
  `;

  if (!node.left && !node.right) {
    return `<div class="res-tree-node">${selfBox}</div>`;
  }

  return `
    <div class="res-tree-node">
      <div class="res-parents">
        ${node.left ? renderResolutionTreeNode(node.left) : ""}
        ${node.right ? renderResolutionTreeNode(node.right) : ""}
      </div>
      <div class="res-stem"></div>
      ${node.cancelled ? `<div class="res-cancel-label">cancel ${escapeHtml(node.cancelled)}</div><div class="res-stem" style="height:8px;"></div>` : ""}
      ${selfBox}
    </div>
  `;
}

function renderResolution(res) {
  if (!res) return "";
  const clauseRows = (res.clauses || [])
    .map(
      (c) => `
      <tr>
        <td class="mono">${escapeHtml(c.id)}</td>
        <td>${escapeHtml(c.label)}</td>
        <td class="mono">${escapeHtml(c.text)}</td>
      </tr>
    `
    )
    .join("");

  const stepRows =
    res.steps && res.steps.length > 0
      ? res.steps
          .map(
            (s, idx) => `
            <tr>
              <td class="mono">${idx + 1}</td>
              <td class="mono">${escapeHtml(s.left)} with ${escapeHtml(s.right)} (${escapeHtml(s.rightLabel || "")})</td>
              <td class="mono">${escapeHtml(s.cancelled)}</td>
              <td class="mono">${escapeHtml(s.result)}</td>
            </tr>
          `
          )
          .join("")
      : `<tr><td colspan="4">No resolution step could cancel a literal — empty clause cannot be reached.</td></tr>`;

  return `
    <div style="display:flex;flex-direction:column;gap:20px;">
      <div>
        <h4 style="margin:0 0 8px;font-size:14px;">CNF Clauses &amp; Negated Query</h4>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Clause</th><th>Source</th><th>CNF Expression</th></tr></thead>
            <tbody>${clauseRows}</tbody>
          </table>
        </div>
      </div>
      <div>
        <h4 style="margin:0 0 8px;font-size:14px;">Proof by Contradiction (Binary Resolution Tree)</h4>
        <div class="surface-panel res-tree-scroll">
          ${renderResolutionTreeNode(res.tree)}
        </div>
      </div>
      <div>
        <h4 style="margin:0 0 8px;font-size:14px;">Resolution Steps Summary</h4>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Step</th><th>Resolve</th><th>Cancelled Literal</th><th>Result</th></tr></thead>
            <tbody>${stepRows}</tbody>
          </table>
        </div>
      </div>
      <div class="tree-note" style="font-weight:600;color:${res.proved ? "var(--success)" : "var(--danger)"};">${escapeHtml(res.conclusion)}</div>
    </div>
  `;
}

function renderPresets() {
  const items = [...presets];
  if (activeProof && activeProof.id === "live") {
    items.unshift(activeProof);
  }
  presetListEl.innerHTML = "";
  for (const p of items) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `preset-btn ${activeProof && activeProof.id === p.id ? "active" : ""}`;
    btn.innerHTML = `
      <span class="preset-title">${escapeHtml(p.title)}</span>
      <span class="preset-desc">${escapeHtml(p.description || "Derived from your live tutor chat query.")}</span>
    `;
    btn.addEventListener("click", () => {
      activeProof = p;
      renderPresets();
      renderActiveProof();
    });
    presetListEl.appendChild(btn);
  }
}

function renderActiveProof() {
  if (!activeProof) return;
  proofGoalLabel.textContent = typeof activeProof.goal === "string"
    ? activeProof.goal
    : `${activeProof.goal[0]}(${activeProof.goal.slice(1).join(", ")})`;

  proofOutcomeBadge.textContent = activeProof.proved ? "PROVED (YES)" : "NOT PROVED (NO)";
  proofOutcomeBadge.className = `outcome-label ${activeProof.proved ? "outcome-yes" : "outcome-no"}`;

  if (activeProofTab === "backward") {
    proofCanvas.innerHTML = renderBackwardNode(activeProof.backwardTree, true);
  } else if (activeProofTab === "forward") {
    proofCanvas.innerHTML = renderForwardLevels(activeProof.forwardLevels, activeProof.proved);
  } else {
    proofCanvas.innerHTML = renderResolution(activeProof.resolution);
  }
}

document.querySelectorAll("[data-proof-tab]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-proof-tab]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    activeProofTab = btn.getAttribute("data-proof-tab");
    renderActiveProof();
  });
});

// Knowledge Base Rendering
function renderKb() {
  if (activeKbTab === "rules") {
    const rows = kbData.rules
      .map((r) => {
        const head = `${r.head[0]}(${r.head.slice(1).join(", ")})`;
        const body = r.body.map((b) => `${b[0]}(${b.slice(1).join(", ")})`).join(" AND ");
        return `
          <tr>
            <td class="mono">${escapeHtml(r.id)}</td>
            <td>${escapeHtml(r.module)}</td>
            <td class="mono">${escapeHtml(body)} =&gt; ${escapeHtml(head)}</td>
            <td>${escapeHtml(r.description)}</td>
          </tr>
        `;
      })
      .join("");
    kbContainer.innerHTML = `
      <table>
        <thead><tr><th>Rule</th><th>Syllabus</th><th>First-Order Logic Form</th><th>Meaning</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  } else if (activeKbTab === "facts") {
    const rows = kbData.facts
      .map(
        (f, i) => `
        <tr>
          <td class="mono">${i + 1}</td>
          <td class="mono">${escapeHtml(f[0])}</td>
          <td class="mono">${escapeHtml(f.slice(1).join(", "))}</td>
        </tr>
      `
      )
      .join("");
    kbContainer.innerHTML = `
      <table>
        <thead><tr><th>#</th><th>Predicate</th><th>Arguments</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  } else {
    const rows = kbData.topics
      .map(
        (t) => `
        <tr>
          <td><strong>${escapeHtml(t.title)}</strong><br><span class="tree-note">${escapeHtml(t.module)}</span></td>
          <td>${escapeHtml(t.summary)}</td>
          <td>${escapeHtml(t.source)}</td>
        </tr>
      `
      )
      .join("");
    kbContainer.innerHTML = `
      <table>
        <thead><tr><th>Topic</th><th>Notes Summary</th><th>Source Citation</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }
}

document.querySelectorAll("[data-kb-tab]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-kb-tab]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    activeKbTab = btn.getAttribute("data-kb-tab");
    renderKb();
  });
});

// 10-Query Benchmark Table HTML (shared by Section 04 and Report Submission 5)
function buildBenchmarkTableHtml(results) {
  const rows = (results || [])
    .map(
      (r) => `
      <tr>
        <td class="mono">${r.id}</td>
        <td><strong>${escapeHtml(r.query)}</strong><br><span class="tree-note">${escapeHtml(r.category)}</span></td>
        <td>${escapeHtml(r.expected)}</td>
        <td><strong>${escapeHtml(r.phase1Mark || "Correct")}</strong> — ${escapeHtml(r.phase1Result)}</td>
        <td><strong>${escapeHtml(r.phase2Mark || "Correct")}</strong> — ${escapeHtml(r.phase2Answer)}<br><span class="mono" style="color:var(--text-muted);">${escapeHtml(r.intent)} · ${r.latency_ms} ms</span></td>
        <td class="mono" style="font-weight:700;">${escapeHtml(r.better || "2")}</td>
      </tr>
    `
    )
    .join("");

  return `
    <table>
      <thead>
        <tr>
          <th>No.</th>
          <th>Query</th>
          <th>Correct Answer</th>
          <th>Phase 1 (With API)</th>
          <th>Phase 2 (Without API)</th>
          <th>Better</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

async function loadBenchmark() {
  const res = await fetch("/api/benchmark");
  const data = await res.json();
  const tableHtml = buildBenchmarkTableHtml(data.results);
  benchContainer.innerHTML = tableHtml;
  reportBenchTable.innerHTML = tableHtml;
}

runBenchBtn.addEventListener("click", loadBenchmark);

// Render Printable Report Submissions 2 & 3
function renderReportProofs() {
  reportResTrees.innerHTML = presets
    .map(
      (p) => `
      <div class="report-query-block" style="margin-bottom:26px;">
        <h5 style="margin:0 0 8px;font-size:14px;">${escapeHtml(p.title)}</h5>
        ${renderResolution(p.resolution)}
      </div>
    `
    )
    .join("");

  reportChainingTrees.innerHTML = presets
    .map(
      (p) => `
      <div class="report-query-block" style="margin-bottom:26px;padding-bottom:18px;border-bottom:1px solid var(--border-hairline);">
        <h5 style="margin:0 0 8px;font-size:14px;">${escapeHtml(p.title)}</h5>
        <div style="display:grid;grid-template-columns:1fr;gap:14px;">
          <div>
            <div style="font-size:13px;font-weight:600;margin-bottom:6px;">(a) Forward Chaining Tree</div>
            ${renderForwardLevels(p.forwardLevels, p.proved)}
          </div>
          <div>
            <div style="font-size:13px;font-weight:600;margin-bottom:6px;">(b) Backward Chaining Tree (with substitutions)</div>
            <div style="padding:12px;background:var(--bg-canvas);border:1px solid var(--border-hairline);border-radius:var(--radius-sm);">
              ${renderBackwardNode(p.backwardTree, true)}
            </div>
          </div>
        </div>
      </div>
    `
    )
    .join("");
}

// Editable Cover Sheet (Persisted in localStorage — 100% offline)
const REPORT_KEY = "aira_phase2_report_meta";
const fields = {
  m1Name: document.getElementById("f-m1-name"),
  m1Usn: document.getElementById("f-m1-usn"),
  m2Name: document.getElementById("f-m2-name"),
  m2Usn: document.getElementById("f-m2-usn"),
  section: document.getElementById("f-section"),
  repoP1: document.getElementById("f-repo-p1"),
  repo: document.getElementById("f-repo"),
  aiDecl: document.getElementById("f-ai-decl"),
};

function syncReportMeta() {
  const m1Text = [fields.m1Name.value.trim(), fields.m1Usn.value.trim()].filter(Boolean).join(" · ") || "Member 1 Name / USN";
  const m2Text = [fields.m2Name.value.trim(), fields.m2Usn.value.trim()].filter(Boolean).join(" · ") || "Member 2 Name / USN";
  const p1Repo = (fields.repoP1.value.trim() || "https://github.com/<your-username>/<phase1-repo>").replace(/\/+$/, "");
  const p2Repo = (fields.repo.value.trim() || "https://github.com/<your-username>/<phase2-repo>").replace(/\/+$/, "");

  document.getElementById("r-section").textContent = fields.section.value.trim() || "ISE Semester V";
  document.getElementById("r-m1").textContent = m1Text;
  document.getElementById("r-m2").textContent = m2Text;
  document.getElementById("r-gh-p1").textContent = p1Repo;
  document.getElementById("r-gh-p2").textContent = p2Repo;
  document.getElementById("r-ai-decl").textContent = fields.aiDecl.value.trim();

  const payload = {
    m1Name: fields.m1Name.value,
    m1Usn: fields.m1Usn.value,
    m2Name: fields.m2Name.value,
    m2Usn: fields.m2Usn.value,
    section: fields.section.value,
    repoP1: fields.repoP1.value,
    repo: fields.repo.value,
    aiDecl: fields.aiDecl.value,
  };
  try {
    localStorage.setItem(REPORT_KEY, JSON.stringify(payload));
  } catch (_err) {
    // ignore storage errors
  }
}

function loadReportMeta() {
  try {
    const saved = JSON.parse(localStorage.getItem(REPORT_KEY) || "null");
    if (saved) {
      if (saved.m1Name !== undefined) fields.m1Name.value = saved.m1Name;
      if (saved.m1Usn !== undefined) fields.m1Usn.value = saved.m1Usn;
      if (saved.m2Name !== undefined) fields.m2Name.value = saved.m2Name;
      if (saved.m2Usn !== undefined) fields.m2Usn.value = saved.m2Usn;
      if (saved.section !== undefined) fields.section.value = saved.section;
      if (saved.repoP1 !== undefined) fields.repoP1.value = saved.repoP1;
      if (saved.repo !== undefined) fields.repo.value = saved.repo;
      if (saved.aiDecl !== undefined) fields.aiDecl.value = saved.aiDecl;
    }
  } catch (_err) {
    // ignore storage errors
  }
  syncReportMeta();
}

Object.values(fields).forEach((el) => {
  el.addEventListener("input", syncReportMeta);
});

function handlePrint() {
  syncReportMeta();
  window.print();
}

printPdfBtn.addEventListener("click", handlePrint);
printPdfBtn2.addEventListener("click", handlePrint);

// Initial Boot
async function init() {
  loadReportMeta();
  appendMessage(
    "Hi! I'm AIRA, your offline rule-based BCS515B tutor. Ask me about Module 1 & 2 topics, logical queries (e.g. 'Is BFS optimal on EightPuzzle?', 'Is BFS optimal on RomaniaRoute?', or 'Does SimpleReflexAgent work in AutomatedTaxi?'), or ask 'Why?' after an answer.",
    "bot"
  );

  const [proofsRes, kbRes] = await Promise.all([
    fetch("/api/proofs"),
    fetch("/api/kb"),
  ]);
  const proofsJson = await proofsRes.json();
  const kbJson = await kbRes.json();

  presets = proofsJson.presets || [];
  activeProof = presets[0] || null;
  kbData = kbJson;

  renderPresets();
  renderActiveProof();
  renderKb();
  renderReportProofs();
  loadBenchmark();
}

init();
