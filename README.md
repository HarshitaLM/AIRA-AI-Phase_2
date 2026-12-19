# AIRA — Phase 2 Offline AI Course Tutor (BCS515B · Python)

**Institution:** RV Institute of Technology and Management (RVITM), Bengaluru  
**Department:** Information Science and Engineering (ISE), Semester V (2022 Scheme, VTU)  
**Faculty:** Dr. Samatha R Swamy and Prof. Avinash N Rao  

This repository contains **only Phase 2** of the AIRA BCS515B course tutor project — implemented in **pure Python 3 (standard library only)** as a 100% offline, rule-based knowledge-based agent (**zero external APIs**, **zero pip installs**, zero internet required). Phase 1 (with API) is maintained in its own separate GitHub repository.

## Repository Structure
- **`phase2/`** — Offline Phase 2 Python logic engine:
  - `phase2/knowledge_base.py` — Grounded facts (tuples), 18 First-Order Logic rules (`Rule` dataclass with variables), and 18 topic units derived from `knowledge/knowledge.md`.
  - `phase2/inference.py` — Custom `unify()`, `forward_chain()`, `backward_chain()`, and `resolve_cnf()` binary resolution proof tree engine.
  - `phase2/intent.py` — Intent recognition using regex, keywords, safety/scope rules, and TF-IDF cosine similarity.
  - `phase2/dialogue.py` — Conversation memory, follow-up yes/no questions, `"Why?"` explainability, 3 proof-tree presets, and 10-query benchmark suite.
- **`knowledge/knowledge.md`** — BCS515B course notes (Modules 1 & 2).
- **`server.py`** — Pure Python 3 `ThreadingHTTPServer` serving the offline website and JSON API endpoints on port `3000`.
- **`frontend/`** — Offline-first HTML/CSS/browser UI (zero external CDNs/fonts) with Interactive Tutor, Live Reasoning Trace, Proof Tree Lab (Forward, Backward, and CNF Resolution **trees**), Knowledge Base Explorer, 10-Query Comparison Bench, and printable **PDF Submission Report**.

## Running Phase 2 in PyCharm (Zero Setup / Zero `pip install`)
1. Open this project folder in **PyCharm** (`File → Open`).
2. Make sure a **Python 3 interpreter** is selected (bottom-right corner of PyCharm — works on Python 3.7–3.13; no external packages needed).
3. Right-click **`server.py`** → click **Run `'server'`**.
4. Click **`http://localhost:3000`** printed in PyCharm's Run console to open the website. *(You can also click Run directly on `phase2/knowledge_base.py`, `phase2/inference.py`, `phase2/intent.py`, or `phase2/dialogue.py` to test each module in the console.)*

## Running from Terminal (100% Offline, No API Keys Needed)
```bash
python3 server.py
```
Open **`http://localhost:3000`** in any browser. You can turn off Wi-Fi/internet completely — every feature, proof tree, and benchmark runs locally on Python 3 standard library.

*(Quick CLI check without starting the browser:)*
```bash
python3 phase2/dialogue.py
```

To export the **Soft Copy PDF Report** for demonstration:
1. Click **Print PDF** in the website header (or scroll to section **05. Printable PDF Report**).
2. Fill in your **Team Member Names, USNs, Section**, your **separate Phase 1 GitHub Repo URL**, and your **Phase 2 Private GitHub Repo URL** (saved locally in browser `localStorage`).
3. Click **Print / Save PDF Report** — Page 1 contains the cover sheet, faculty names, student details, and both GitHub links, followed by all 5 required submissions.

## Private GitHub Submission Instructions (Faculty Access Only)
Keep this Phase 2 repository **Private** (NOT public) and invite only the course faculty as collaborators:

```bash
git init
git branch -M main
git remote add origin https://github.com/<your-username>/<phase2-repo>.git
git add .
git commit -m "Add AIRA Phase 2 Python offline logic tutor website and report"
git push -u origin main
```
Then on GitHub → **Settings → Collaborators → Add people** → grant access **only** to your course faculty (`Dr. Samatha R Swamy` / `Prof. Avinash N Rao`).

## Viva Demonstration Split
- **Member 1:** Explain **Forward Chaining** and **Backward Chaining** (using Query 1 `optimal(BFS, EightPuzzle)`, Query 2 `optimal(BFS, RomaniaRoute)`, Query 3 `risk_infinite_loop(SimpleReflexAgent, AutomatedTaxi)` and substitutions `{?s/BFS, ?p/EightPuzzle}`, `{?x/SimpleReflexAgent, ?e/AutomatedTaxi}`).
- **Member 2:** Explain **Proof by Contradiction (CNF Resolution Tree)** — showing how the empty clause (`□`) is reached for YES queries and why it cannot be reached for NO (`NOT equal_step_costs(RomaniaRoute)`).