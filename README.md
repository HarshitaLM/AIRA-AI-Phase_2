# AIRA — AI Course Tutor for BCS515B (Artificial Intelligence)

**Institution:** RV Institute of Technology and Management (RVITM), Bengaluru  
**Department:** Information Science and Engineering (ISE), Semester V (2022 Scheme, VTU)  
**Faculty:** Dr. Samatha R Swamy and Prof. Avinash N Rao  

This repository contains both phases of the AIRA BCS515B course tutor project:

- **`phase1/`** — Original **Phase 1** chatbot (FastAPI + external LLM API + SQLite) kept for reference and comparison.
- **`phase2/`** — **Phase 2** rule-based, offline knowledge-based agent (**zero external APIs**, zero internet required).
  - `phase2/knowledgeBase.js` — Facts, 18 FOL rules with variables, and 18 topic units derived from `knowledge/knowledge.md`.
  - `phase2/inference.js` — Custom `unify()`, `forwardChain()`, `backwardChain()`, and `resolveCNF()` binary resolution proof tree engine.
  - `phase2/intent.js` — Intent recognition using regex, keywords, and TF-IDF cosine similarity.
  - `phase2/dialogue.js` — Conversation memory, follow-up questions, `"Why?"` explainability, 3 proof-tree presets, and 10-query benchmark suite.
- **`knowledge/knowledge.md`** — Original Phase 1 BCS515B course notes (Modules 1 & 2).
- **`frontend/`** — Offline-first website UI (zero external CDNs/fonts) with Interactive Tutor, Live Reasoning Trace, Proof Tree Lab (Forward, Backward, and CNF Resolution **trees**), Knowledge Base Explorer, 10-Query Comparison Bench, and printable **PDF Submission Report**.
- **`server.js`** — Express server serving the offline Phase 2 API and `frontend/` on port `3000`.

## Running Phase 2 (100% Offline, No API Keys Needed)
```bash
npm install   # only dependency is express
npm run dev   # serves on http://localhost:3000
```
Open **`http://localhost:3000`** in any browser. You can turn off Wi-Fi/internet after installing `express` — every feature, proof tree, and benchmark runs locally.

To export the **Soft Copy PDF Report** for demonstration:
1. Click **Report (PDF)** in the website header (or scroll to section **05. Submission Report**).
2. Fill in your **Team Member Names, USNs, Section**, and your **Private GitHub Repo URL** (saved locally in browser `localStorage`).
3. Click **Print / Save as PDF** — Page 1 contains the cover sheet, faculty names, student details, and both GitHub links (`phase1/` and `phase2/`), followed by all 5 required submissions.

## Private GitHub Submission Instructions (Faculty Access Only)
Per course instructions, keep your GitHub repository **Private** (NOT public) and invite the faculty as collaborators:

```bash
git init
git add .
git commit -m "Complete AIRA Phase 1 reference and Phase 2 offline logic tutor"
git branch -M main
# Create a PRIVATE repo on GitHub named aira-ai-course-tutor, then:
git remote add origin https://github.com/<your-username>/aira-ai-course-tutor.git
git push -u origin main
```
Then on GitHub → **Settings → Collaborators → Add people** → grant access **only** to your course faculty (`Dr. Samatha R Swamy` / `Prof. Avinash N Rao`).

## Viva Demonstration Split
- **Member 1:** Explain **Forward Chaining** and **Backward Chaining** (using Query 1 `optimal(BFS, EightPuzzle)`, Query 2 `optimal(BFS, RomaniaRoute)`, Query 3 `risk_infinite_loop(SimpleReflexAgent, AutomatedTaxi)` and substitutions `{?s/BFS, ?p/EightPuzzle}`, `{?x/SimpleReflexAgent, ?e/AutomatedTaxi}`).
- **Member 2:** Explain **Proof by Contradiction (CNF Resolution Tree)** — showing how the empty clause (`□`) is reached for YES queries and why it cannot be reached for NO (`NOT equal_step_costs(RomaniaRoute)`).