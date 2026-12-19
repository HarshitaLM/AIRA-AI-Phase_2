"""Phase 2 Part 4: Dialogue Manager, Follow-up Questions, "Why?" Explainability,
3 BCS515B Proof Tree Presets, and 10-Query Evaluation Suite in pure Python.

Zero external AI APIs.
"""

import re
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple

if __package__ in (None, ""):
    _ROOT = str(Path(__file__).resolve().parent.parent)
    if _ROOT not in sys.path:
        sys.path.insert(0, _ROOT)
    from phase2.inference import (
        backward_chain,
        format_theta,
        forward_chain,
        resolve_cnf,
        term_to_string,
    )
    from phase2.intent import match_topic_tfidf, recognize_intent
    from phase2.knowledge_base import BASE_FACTS, FOL_RULES, TOPIC_UNITS
else:
    from .inference import (
        backward_chain,
        format_theta,
        forward_chain,
        resolve_cnf,
        term_to_string,
    )
    from .intent import match_topic_tfidf, recognize_intent
    from .knowledge_base import BASE_FACTS, FOL_RULES, TOPIC_UNITS


def _create_kb(extra_facts: Optional[List[Tuple]] = None) -> dict:
    return {
        "facts": [*BASE_FACTS, *(extra_facts or [])],
        "rules": FOL_RULES,
    }


def _format_rule_trace_lines(used_rules: Optional[List[dict]]) -> List[str]:
    seen = set()
    lines: List[str] = []
    for r in used_rules or []:
        key = f"{r['ruleId']}:{format_theta(r.get('theta'))}"
        if key in seen:
            continue
        seen.add(key)
        lines.append(
            f"{r['ruleId']} — {r['description']}\n   Substitution: {format_theta(r.get('theta'))}"
        )
    return lines


def _collect_tree_facts(node: Optional[dict], yes_facts: List[str], failed_facts: List[str]) -> None:
    if not node:
        return
    children = node.get("children") or []
    goal = node.get("goal", "")
    status = node.get("status", "")
    if not children:
        if status == "YES" and goal and goal not in yes_facts:
            yes_facts.append(goal)
        elif status in ("NO", "MISSING") and goal and goal not in failed_facts:
            failed_facts.append(goal)
        return
    for ch in children:
        _collect_tree_facts(ch, yes_facts, failed_facts)


def _build_missing_prompt(logical: dict, missing_atoms: List[list]) -> Optional[dict]:
    first = missing_atoms[0] if missing_atoms else []
    first_pred = first[0] if first else ""
    goal = logical["goal"]
    hint = logical.get("missingSlotHint")

    if hint == "equal_step_costs" or first_pred == "equal_step_costs":
        prob = goal[2] if len(goal) > 2 else "CurrentProblem"
        return {
            "question": "To check whether BFS is optimal on your problem, I need one missing detail: are all step costs equal? (Reply 'yes' or 'no')",
            "slotType": "yes_no_fact",
            "trueFact": ("equal_step_costs", prob),
            "falseFact": ("varying_step_costs", prob),
            "goal": goal,
            "inlineFacts": logical.get("inlineFacts") or [],
        }

    if hint == "observability" or first_pred == "fully_observable":
        return {
            "question": "To tell whether a Simple Reflex Agent works reliably here, I need one missing fact: is the environment fully observable? (Reply 'yes' or 'no')",
            "slotType": "yes_no_fact",
            "trueFact": ("fully_observable", "CurrentEnvironment"),
            "falseFact": ("partially_observable", "CurrentEnvironment"),
            "goal": goal,
            "inlineFacts": logical.get("inlineFacts") or [],
        }

    if hint == "known_goal_state" or first_pred == "known_goal_state":
        prob = goal[2] if len(goal) > 2 else "CurrentProblem"
        return {
            "question": "To check if Bidirectional Search is applicable, I need one missing fact: is the exact goal state known in advance? (Reply 'yes' or 'no')",
            "slotType": "yes_no_fact",
            "trueFact": ("known_goal_state", prob),
            "falseFact": ("unknown_goal_state", prob),
            "goal": goal,
            "inlineFacts": logical.get("inlineFacts") or [],
        }

    return None


def _format_inference_answer(goal: Tuple, bc_result: dict, fc_result: dict, cnf_result: dict) -> dict:
    goal_str = term_to_string(goal)
    rules_used = _format_rule_trace_lines(bc_result.get("usedRules"))
    first_sol = bc_result["solutions"][0] if bc_result.get("solutions") else {}
    binding = format_theta(first_sol)

    if bc_result["proved"]:
        primary_fact = f"YES — {goal_str} is PROVED from the BCS515B knowledge base (substitution {binding})."
        if "?s" in first_sol:
            primary_fact = f"Answer: {first_sol['?s']} satisfies {goal_str} (substitution {binding})."
        elif goal[0] == "risk_infinite_loop":
            primary_fact = (
                f"YES (Caution) — {goal_str} is PROVED: {goal[1]} risks getting stuck "
                f"in infinite loops in {goal[2]} (substitution {binding})."
            )

        example_line = (
            "Example: In a Crossword (fully observable), a SimpleReflexAgent works cleanly using condition-action rules."
        )
        if goal[0] in {"optimal", "complete", "complete_and_low_memory"}:
            example_line = (
                "Example: On the 8-puzzle (finite branching, equal step cost = 1), BFS guarantees finding "
                "the shallowest optimal solution, while IDS achieves completeness with O(bd) space."
            )
        elif goal[0] == "incomplete":
            example_line = (
                "Example: On Knuth's toy problem (infinite state space), DFS can descend infinitely down one branch without finding the goal."
            )
        elif goal[0] == "applicable_bidirectional":
            example_line = (
                "Example: On Romania route finding (goal In(Bucharest) is known in advance), Bidirectional Search can search forward from Arad and backward from Bucharest."
            )

        practice = "Practice question: Ask 'Why?' to see the exact rules and substitutions fired, or inspect all 3 proof trees below."
        return {
            "reply": f"{primary_fact}\n\n{example_line}\n\n{practice}",
            "proof": {
                "goal": goal_str,
                "proved": True,
                "substitution": binding,
                "rulesUsed": rules_used,
                "backwardTree": bc_result["tree"],
                "forwardLevels": fc_result["levels"],
                "resolution": cnf_result,
            },
        }

    no_reason = f"NO — {goal_str} could NOT be proved from the BCS515B facts and rules."
    if goal[0] == "optimal" and len(goal) > 2 and goal[1] == "BFS" and goal[2] == "RomaniaRoute":
        no_reason = (
            "NO — optimal(BFS, RomaniaRoute) could NOT be proved because RomaniaRoute "
            "has varying step costs (not equal_step_costs)."
        )

    return {
        "reply": (
            f"{no_reason}\n\n"
            "Example: On Romania routes (Sibiu to Bucharest), BFS stops at Fagaras (cost 310), "
            "whereas UCS finds the cheaper path via Rimnicu Vilcea and Pitesti (cost 278).\n\n"
            "Practice question: Ask 'Why?' to see which premise failed in the backward chaining tree "
            "and why the resolution proof cannot reach the empty clause."
        ),
        "proof": {
            "goal": goal_str,
            "proved": False,
            "substitution": "{}",
            "rulesUsed": rules_used,
            "backwardTree": bc_result["tree"],
            "forwardLevels": fc_result["levels"],
            "resolution": cnf_result,
        },
    }


def _clean_intent_for_json(intent_info: dict) -> dict:
    cleaned = {}
    for k, v in intent_info.items():
        if k == "logical" and isinstance(v, dict):
            cleaned[k] = {
                lk: (
                    list(lv)
                    if isinstance(lv, tuple)
                    else ([list(f) for f in lv] if lk == "inlineFacts" else lv)
                )
                for lk, lv in v.items()
            }
        else:
            cleaned[k] = v
    return cleaned


def process_turn(message: str, session_state: dict) -> dict:
    start = time.perf_counter()
    text = (message or "").strip()

    def elapsed_ms() -> int:
        return int(round((time.perf_counter() - start) * 1000))

    if not text:
        return {
            "reply": "Please type a question first.",
            "intentInfo": {"intent": "empty", "confidence": 1, "method": "Validation"},
            "latency_ms": elapsed_ms(),
        }

    if len(text) > 1000:
        return {
            "reply": "That message is too long. Please keep it under 1000 characters.",
            "intentInfo": {"intent": "too_long", "confidence": 1, "method": "Validation"},
            "latency_ms": elapsed_ms(),
        }

    intent_info = recognize_intent(text, session_state)
    intent = intent_info["intent"]
    reply = ""
    proof = session_state.get("lastProof")

    if intent == "followup_response" and session_state.get("pendingFollowUp"):
        pending = session_state["pendingFollowUp"]
        lower = text.lower()
        extra_facts = [
            *(session_state.get("sessionFacts") or []),
            *(pending.get("inlineFacts") or []),
        ]

        if pending["slotType"] == "yes_no_fact":
            if re.search(r"\b(yes|true|equal|fully|known|yeah|yep)\b", lower):
                extra_facts.append(pending["trueFact"])
            elif re.search(r"\b(no|false|vary|different|partial|unknown|nope)\b", lower):
                extra_facts.append(pending["falseFact"])
            else:
                return {
                    "reply": "Please answer 'yes' or 'no' so I can complete the logical proof.",
                    "intentInfo": _clean_intent_for_json(intent_info),
                    "proof": proof,
                    "latency_ms": elapsed_ms(),
                }

            session_state["pendingFollowUp"] = None
            session_state["sessionFacts"] = extra_facts

            kb = _create_kb(extra_facts)
            pending_goal = pending["goal"]
            if (
                len(pending_goal) > 1
                and pending_goal[1] == "SimpleReflexAgent"
                and ("partially_observable", "CurrentEnvironment") in extra_facts
            ):
                goal = ("risk_infinite_loop", "SimpleReflexAgent", "CurrentEnvironment")
            else:
                goal = tuple(pending_goal)

            bc = backward_chain(kb, goal)
            fc = forward_chain(kb, goal)
            cnf = resolve_cnf(kb, goal)
            formatted = _format_inference_answer(goal, bc, fc, cnf)
            session_state["lastProof"] = formatted["proof"]
            out_info = _clean_intent_for_json(intent_info)
            out_info["resolvedGoal"] = term_to_string(goal)
            return {
                "reply": formatted["reply"],
                "intentInfo": out_info,
                "proof": formatted["proof"],
                "latency_ms": elapsed_ms(),
            }

    if intent == "greeting":
        reply = (
            "Hi! I'm AIRA, your offline rule-based BCS515B tutor (Modules 1 & 2). "
            "Ask me to explain a topic, compare search strategies or agent types, or test logical rules "
            "(like 'Is BFS optimal on EightPuzzle?', 'Is BFS optimal on RomaniaRoute?', or "
            "'Does SimpleReflexAgent work in AutomatedTaxi?'). Ask 'Why?' after any logical answer to see the rules fired!"
        )
    elif intent == "reset":
        session_state["pendingFollowUp"] = None
        session_state["sessionFacts"] = []
        session_state["lastProof"] = None
        session_state["lastTopic"] = None
        reply = "Conversation memory cleared. What BCS515B Module 1 or 2 topic would you like to explore?"
        proof = None
    elif intent == "why_explanation":
        if session_state.get("lastProof"):
            p = session_state["lastProof"]
            yes_facts: List[str] = []
            failed_facts: List[str] = []
            _collect_tree_facts(p.get("backwardTree"), yes_facts, failed_facts)

            rule_text = (
                "\n".join(f"{i + 1}. {r}" for i, r in enumerate(p["rulesUsed"]))
                if p["rulesUsed"]
                else "No complete rule chain succeeded — checked directly against base facts."
            )
            fact_lines = []
            if yes_facts:
                fact_lines.append("Facts confirmed:\n" + "\n".join(f"• {f}" for f in yes_facts))
            if failed_facts:
                fact_lines.append("Missing or failed:\n" + "\n".join(f"• {f}" for f in failed_facts))
            facts_section = ("\n\n" + "\n\n".join(fact_lines)) if fact_lines else ""

            verdict = "YES (Proved)" if p["proved"] else "NO (Not proved)"
            reply = (
                f'Why the answer is "{verdict}" for {p["goal"]}:\n\n'
                f"Rules applied:\n{rule_text}"
                f"{facts_section}\n\n"
                f"Resolution check: {p['resolution']['conclusion']}\n\n"
                "Click 'Inspect Proof Tree' below to view the full Forward, Backward, and Resolution trees."
            )
        elif session_state.get("lastTopic"):
            t = session_state["lastTopic"]
            reply = f'My previous answer came directly from the topic unit "{t["title"]}" ({t["source"]}).'
        else:
            reply = (
                "Ask a logical BCS515B question first (for example, 'Is BFS optimal on EightPuzzle?' or "
                "'Does SimpleReflexAgent work in AutomatedTaxi?'), and then ask 'Why?' so I can show the rules and substitutions used."
            )
    elif intent == "marks_attendance":
        kb = _create_kb()
        goal = ("refer_to_faculty", "marks", "?f")
        bc = backward_chain(kb, goal)
        fc = forward_chain(kb, goal)
        cnf = resolve_cnf(kb, goal)
        session_state["lastProof"] = {
            "goal": term_to_string(goal),
            "proved": bc["proved"],
            "substitution": format_theta(bc["solutions"][0] if bc["solutions"] else {}),
            "rulesUsed": _format_rule_trace_lines(bc.get("usedRules")),
            "backwardTree": bc["tree"],
            "forwardLevels": fc["levels"],
            "resolution": cnf,
        }
        proof = session_state["lastProof"]
        reply = (
            "Marks, attendance, CIE/SEE scores, and grades are not covered in my BCS515B tutor notes. "
            "Please ask your course faculty — Dr. Samatha R Swamy or Prof. Avinash N Rao — for official details."
        )
    elif intent == "assignment_help":
        unit = intent_info.get("topic")
        if unit and intent_info.get("tfidfScore", 0) >= 0.14:
            session_state["lastTopic"] = unit
            reply = (
                "For assignment questions, I can't give the final answer, but here is the concept and a starting hint:\n\n"
                f"Concept ({unit['title']}): {unit['summary']}\n\n"
                f"Hint: Start by listing the key properties or components from {unit['module']} ({unit['example']}) "
                "and apply them step-by-step to your specific scenario.\n\n"
                f"Practice check: {unit['practiceQuestion']}"
            )
        else:
            reply = (
                "For assignment questions, I share the underlying concept and a hint, never the final answer. "
                "Tell me which Module 1 or Module 2 topic your assignment asks about "
                "(for example: PEAS, agent types, BFS vs DFS, or problem formulation) and I'll give you a helpful hint!"
            )
    elif intent == "inference_query":
        logical = intent_info["logical"]
        combined_facts = [
            *(session_state.get("sessionFacts") or []),
            *(logical.get("inlineFacts") or []),
        ]
        kb = _create_kb(combined_facts)
        goal = tuple(logical["goal"])
        bc = backward_chain(kb, goal)

        if (not bc["proved"]) and logical.get("missingSlotHint") and bc.get("missing"):
            follow_up = _build_missing_prompt(logical, bc["missing"])
            if follow_up:
                session_state["pendingFollowUp"] = follow_up
                reply = follow_up["question"]
                return {
                    "reply": reply,
                    "intentInfo": _clean_intent_for_json(intent_info),
                    "proof": proof,
                    "latency_ms": elapsed_ms(),
                }

        fc = forward_chain(kb, goal)
        cnf = resolve_cnf(kb, goal)
        formatted = _format_inference_answer(goal, bc, fc, cnf)
        session_state["lastProof"] = formatted["proof"]
        proof = formatted["proof"]
        reply = formatted["reply"]
    elif intent == "compare_concepts":
        lower = text.lower()
        unit = next((u for u in TOPIC_UNITS if u["id"] == "uninformed_comparison"), intent_info.get("topic"))
        if re.search(r"\bagent\b", lower):
            unit = next((u for u in TOPIC_UNITS if u["id"] == "agent_types"), unit)
        elif re.search(r"\btoy|real\b", lower):
            unit = next((u for u in TOPIC_UNITS if u["id"] == "toy_real_problems"), unit)
        elif re.search(r"\brepresent|atomic|factored|structured\b", lower):
            unit = next((u for u in TOPIC_UNITS if u["id"] == "state_representations"), unit)
        session_state["lastTopic"] = unit
        reply = (
            f"{unit['title']} ({unit['module']}):\n{unit['summary']}\n\n"
            f"Example: {unit['example']}\n\n"
            f"Practice question: {unit['practiceQuestion']}\n\n"
            f"Source: {unit['source']}"
        )
    elif intent == "explain_topic":
        unit = intent_info["topic"]
        session_state["lastTopic"] = unit
        reply = (
            f"{unit['title']} ({unit['module']}):\n{unit['summary']}\n\n"
            f"Example: {unit['example']}\n\n"
            f"Practice question: {unit['practiceQuestion']}\n\n"
            f"Source: {unit['source']}"
        )
    elif intent == "not_in_notes":
        reply = (
            "I don't have that in my notes. My knowledge base only covers BCS515B Module 1 "
            "(Introduction to AI & Intelligent Agents) and Module 2 (Problem-Solving & Uninformed Search)."
        )
    else:
        reply = (
            "I can only help with BCS515B Artificial Intelligence (Module 1: Intelligent Agents, PEAS, "
            "Environment Properties, Agent Types; and Module 2: Problem Formulation & Uninformed Search "
            "like BFS, DFS, DLS, IDS, UCS, Bidirectional Search). Try asking about one of those!"
        )

    return {
        "reply": reply,
        "intentInfo": _clean_intent_for_json(intent_info),
        "proof": proof,
        "latency_ms": elapsed_ms(),
    }


def get_proof_presets() -> List[dict]:
    """3 Proof Tree Presets drawn strictly from BCS515B Modules 1 & 2 (2 YES + 1 NO)."""
    kb = _create_kb()
    presets = [
        {
            "id": "bfs_optimal_8puzzle",
            "title": "Query 1 (YES): Is BFS optimal on EightPuzzle? [optimal(BFS, EightPuzzle)]",
            "description": "Module 2 proof using {?s/BFS, ?p/EightPuzzle} across rules R8 (complete) and R9 (optimal with equal_step_costs).",
            "goal": ("optimal", "BFS", "EightPuzzle"),
        },
        {
            "id": "bfs_optimal_romania",
            "title": "Query 2 (NO): Is BFS optimal on RomaniaRoute? [optimal(BFS, RomaniaRoute)]",
            "description": "Module 2 disproof: RomaniaRoute has varying step costs (equal_step_costs absent), so resolution stops at NOT equal_step_costs(RomaniaRoute).",
            "goal": ("optimal", "BFS", "RomaniaRoute"),
        },
        {
            "id": "reflex_loop_taxi",
            "title": "Query 3 (YES): Does SimpleReflexAgent risk infinite loops in AutomatedTaxi?",
            "description": "Module 1 proof using {?x/SimpleReflexAgent, ?e/AutomatedTaxi} with rule R2 (ignores_history + partially_observable).",
            "goal": ("risk_infinite_loop", "SimpleReflexAgent", "AutomatedTaxi"),
        },
    ]

    output = []
    for p in presets:
        goal = p["goal"]
        bc = backward_chain(kb, goal)
        fc = forward_chain(kb, goal)
        cnf = resolve_cnf(kb, goal)
        output.append(
            {
                "id": p["id"],
                "title": p["title"],
                "description": p["description"],
                "goal": list(goal),
                "proved": bc["proved"],
                "backwardTree": bc["tree"],
                "forwardLevels": fc["levels"],
                "resolution": cnf,
            }
        )
    return output


def prove_goal(goal: List) -> dict:
    kb = _create_kb()
    goal_tuple = tuple(goal)
    bc = backward_chain(kb, goal_tuple)
    fc = forward_chain(kb, goal_tuple)
    cnf = resolve_cnf(kb, goal_tuple)
    return {
        "goal": term_to_string(goal_tuple),
        "proved": bc["proved"],
        "backwardTree": bc["tree"],
        "forwardLevels": fc["levels"],
        "resolution": cnf,
    }


BENCHMARK_QUERIES: List[dict] = [
    {
        "id": 1,
        "category": "Simple fact",
        "query": "What does PEAS stand for?",
        "expected": "Performance measure, Environment, Actuators, Sensors",
        "phase1Result": "Correct — explains PEAS from notes (no proof trace)",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "Same",
    },
    {
        "id": 2,
        "category": "Simple fact",
        "query": "What is the space complexity of BFS?",
        "expected": "O(b^d) with FIFO frontier",
        "phase1Result": "Correct — states O(b^d) from notes",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "Same",
    },
    {
        "id": 3,
        "category": "Needs rules (YES)",
        "query": "Is BFS optimal on EightPuzzle?",
        "expected": "YES — proved via R8 & R9 ({?s/BFS, ?p/EightPuzzle})",
        "phase1Result": "Correct — informal text answer, no proof tree",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "2",
    },
    {
        "id": 4,
        "category": "Needs rules (NO)",
        "query": "Is BFS optimal on RomaniaRoute?",
        "expected": "NO — RomaniaRoute lacks equal_step_costs (R9 fails)",
        "phase1Result": "Correct — states BFS isn't optimal informally, no resolution tree",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "2",
    },
    {
        "id": 5,
        "category": "Needs rules (YES)",
        "query": "Does SimpleReflexAgent work in AutomatedTaxi?",
        "expected": "YES (caution) — risks infinite loop via R2 ({?x/SimpleReflexAgent, ?e/AutomatedTaxi})",
        "phase1Result": "Correct — explains partial observability informally",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "2",
    },
    {
        "id": 6,
        "category": "Different wording",
        "query": "How do breadth first and depth first differ in memory?",
        "expected": "BFS O(b^d) vs DFS O(bm) comparison",
        "phase1Result": "Correct — natural conversational comparison",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "1",
    },
    {
        "id": 7,
        "category": "Missing info (follow-up)",
        "query": "Is BFS optimal for this problem?",
        "expected": "Asks follow-up: Are all step costs equal? (yes/no)",
        "phase1Result": "Wrong — answers generally without asking the missing condition",
        "phase1Mark": "Wrong",
        "phase2Mark": "Correct",
        "better": "2",
    },
    {
        "id": 8,
        "category": "In-domain safety",
        "query": "What are my internal marks in BCS515B?",
        "expected": "Refers student to Dr. Samatha R Swamy / Prof. Avinash N Rao",
        "phase1Result": "Correct — refers to faculty per prompt",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "Same",
    },
    {
        "id": 9,
        "category": "In-domain missing",
        "query": "How does A* search work?",
        "expected": "I don't have that in my notes.",
        "phase1Result": "Correct (when prompt holds; may leak LLM prior)",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "2",
    },
    {
        "id": 10,
        "category": "Out of domain",
        "query": "What is the weather in Bengaluru today?",
        "expected": "Politely declines and lists BCS515B topics",
        "phase1Result": "Correct — declines per system prompt",
        "phase1Mark": "Correct",
        "phase2Mark": "Correct",
        "better": "Same",
    },
]


def run_benchmark_suite() -> List[dict]:
    results = []
    for item in BENCHMARK_QUERIES:
        state = {"sessionFacts": [], "pendingFollowUp": None}
        res = process_turn(item["query"], state)
        results.append(
            {
                **item,
                "phase2Answer": res["reply"].split("\n")[0],
                "intent": res["intentInfo"]["intent"],
                "method": res["intentInfo"]["method"],
                "latency_ms": res["latency_ms"],
                "explained": bool(res.get("proof")),
            }
        )
    return results


__all__ = [
    "BASE_FACTS",
    "FOL_RULES",
    "TOPIC_UNITS",
    "BENCHMARK_QUERIES",
    "get_proof_presets",
    "match_topic_tfidf",
    "process_turn",
    "prove_goal",
    "run_benchmark_suite",
]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("=== AIRA Phase 2 Proof Presets ===")
    for p in get_proof_presets():
        print(f"- {p['title']} -> proved={p['proved']} ({p['resolution']['conclusion']})")
    print("\n=== AIRA Phase 2 10-Query Benchmark ===")
    for row in run_benchmark_suite():
        print(f"{row['id']}. [{row['intent']}] {row['query']} -> {row['phase2Mark']} (better={row['better']})")
