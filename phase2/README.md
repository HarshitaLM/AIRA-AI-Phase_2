# Phase 2 — AIRA Offline Logic Engine (Zero External APIs)

This folder contains the complete **Phase 2** rule-based, knowledge-based course tutor engine for **BCS515B: Artificial Intelligence (Modules 1 & 2)**. It works **100% offline** with no internet connection, no LLM APIs, and no AI SDKs.

## Files in `phase2/`
- `knowledgeBase.js` — Grounded First-Order Logic facts (`BASE_FACTS`), **18 First-Order Logic rules with variables** (`FOL_RULES`), and 18 curated BCS515B study topic units converted from `../knowledge/knowledge.md`.
- `inference.js` — Custom implementations of:
  - `unify(x, y, theta)` with occurs check
  - `forwardChain(kb, goal)` (level-by-level data-driven rule firing)
  - `backwardChain(kb, goal)` (goal-driven recursion with proof tree & missing-fact detection)
  - `resolveCNF(kb, goal)` (linear input resolution producing CNF clauses, step table, and binary resolution proof tree for both YES and NO queries)
- `intent.js` — Module 1 agent perception using keyword rules, regex safety/scope checks, First-Order Logic goal parsing, and TF-IDF with cosine similarity.
- `dialogue.js` — Session memory, follow-up slot-filling questions (equal step costs / full observability / known goal state), `"Why?"` explainability, the 3 required proof-tree presets, and the 10-query benchmark suite.

## Run Phase 2 Offline
From the repository root:
```bash
npm install   # installs express only (zero AI libraries)
npm run dev   # starts http://localhost:3000 (works with internet disconnected)
```

## Run Quick CLI Verification (Node.js)
```bash
node -e "import('./phase2/dialogue.js').then(m => console.log(m.getProofPresets().map(p => ({title: p.title, proved: p.proved, steps: p.resolution.steps.length}))))"
```
