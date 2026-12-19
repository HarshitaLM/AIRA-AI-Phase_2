# AIRA — Phase 2 Offline AI Course Tutor (BCS515B · Python)

**Institution:** RV Institute of Technology and Management (RVITM), Bengaluru  
**Department:** Information Science and Engineering (ISE), Semester V (2022 Scheme, VTU)  
**Faculty:** Dr. Samatha R Swamy and Prof. Avinash N Rao  

This repository contains **only Phase 2** of the AIRA BCS515B course tutor project — implemented in **pure Python 3 (standard library only)** as a 100% offline, rule-based knowledge-based agent (**zero external APIs**, **zero pip installs**, zero internet required). Phase 1 (with API) is maintained in its own separate GitHub repository.

## Repository Structure
- **`phase2/`** — Offline Phase 2 Python logic engine:
  - `phase2/knowledge_base.py` — Grounded facts (tuples), 18 First-Order Logic rules (`Rule` dataclass with plain-English descriptions), and 18 topic units derived from `knowledge/knowledge.md`.
  - `phase2/inference.py` — Custom `unify()`, `forward_chain()`, `backward_chain()`, and `resolve_cnf()` binary resolution proof tree engine.
  - `phase2/intent.py` — Intent recognition using regex, keywords, safety/scope rules, and TF-IDF cosine similarity.
  - `phase2/dialogue.py` — Conversation memory, plain-English tutoring, follow-up yes/no questions, `"Why?"` explanations, 3 proof-tree presets, and 10-query benchmark suite.
- **`knowledge/knowledge.md`** — BCS515B course notes (Modules 1 & 2).
- **`server.py`** — Pure Python 3 `ThreadingHTTPServer` serving the offline website and JSON API endpoints on port `3000`.
- **`frontend/`** — Offline-first HTML/CSS/browser UI (zero external CDNs/fonts) with the plain-English Interactive Tutor, Live Reasoning Trace, Proof Tree Lab (Forward, Backward, and CNF Resolution trees), and Knowledge Base Explorer.

## Running Phase 2 in PyCharm (Zero Setup / Zero `pip install`)
1. Open this project folder in **PyCharm** (`File → Open`).
2. Confirm a **Python 3 interpreter** is selected (bottom-right corner of PyCharm — works on Python 3.7–3.13; no packages needed).
3. Right-click **`server.py`** → click **Run `'server'`**.
4. Click **`http://localhost:3000`** printed in PyCharm's Run console to open the website. *(You can also click Run directly on `phase2/knowledge_base.py`, `phase2/inference.py`, `phase2/intent.py`, or `phase2/dialogue.py` to test each module in the console.)*

## Running from Terminal (100% Offline, No API Keys Needed)
```bash
python3 server.py
```
Open **`http://localhost:3000`** in any browser. You can turn off Wi-Fi/internet completely — every feature works locally on Python 3 standard library.

## Private GitHub Submission Instructions (Faculty Access Only)
Keep this Phase 2 repository **Private** (NOT public) and invite only the course faculty as collaborators:

```bash
git init
git branch -M main
git remote add origin https://github.com/<your-username>/<phase2-repo>.git
git add .
git commit -m "Add AIRA Phase 2 Python offline course tutor website"
git push -u origin main
```
Then on GitHub → **Settings → Collaborators → Add people** → grant access **only** to your course faculty (`Dr. Samatha R Swamy` / `Prof. Avinash N Rao`).