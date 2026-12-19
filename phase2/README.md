# Phase 2 — AIRA Offline Python Logic Engine (Zero External APIs)

This folder contains the complete **Phase 2** rule-based, knowledge-based course tutor engine for **BCS515B: Artificial Intelligence (Modules 1 & 2)** written in **pure Python 3 (standard library only)**. It works **100% offline** with no internet connection, no `pip` installs, no LLM APIs, and no AI SDKs.

## Files in `phase2/`
- `knowledge_base.py` — Grounded First-Order Logic facts (`BASE_FACTS`), **18 First-Order Logic rules with variables** (`FOL_RULES` using the `Rule` dataclass), and 18 curated BCS515B study topic units converted from `../knowledge/knowledge.md`.
- `inference.py` — Custom Python implementations of:
  - `unify(x, y, theta)` with occurs check
  - `forward_chain(kb, goal)` (level-by-level data-driven rule firing)
  - `backward_chain(kb, goal)` (goal-driven recursion with proof tree & missing-fact detection)
  - `resolve_cnf(kb, goal)` (linear input resolution producing CNF clauses, step table, and binary resolution proof tree for both YES and NO queries)
- `intent.py` — Module 1 agent perception using keyword rules, regex safety/scope checks, First-Order Logic goal parsing, and TF-IDF with cosine similarity.
- `dialogue.py` — Session memory, follow-up slot-filling questions (equal step costs / full observability / known goal state), `"Why?"` explainability, the 3 required proof-tree presets, and the 10-query benchmark suite.

## Run Phase 2 Offline
From the repository root:
```bash
python3 server.py   # starts http://localhost:3000 (works with internet disconnected)
```

## Quick CLI Verification (Python 3)
```bash
python3 -c "from phase2.dialogue import get_proof_presets, run_benchmark_suite; print([(p['id'], p['proved'], len(p['resolution']['steps'])) for p in get_proof_presets()]); print('Benchmark count:', len(run_benchmark_suite()))"
```
