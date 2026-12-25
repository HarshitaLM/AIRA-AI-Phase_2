"""Phase 2 Inference Engine (Modules 4 & 5) in pure Python.

Implements custom unify(), forward_chain(), backward_chain(), and resolve_cnf()
with full variable substitution tracking, binary resolution proof trees,
and zero external dependencies.
"""

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

if __package__ in (None, ""):
    _ROOT = str(Path(__file__).resolve().parent.parent)
    if _ROOT not in sys.path:
        sys.path.insert(0, _ROOT)
    from phase2.knowledge_base import Rule
else:
    from .knowledge_base import Rule

BUILTIN_PREDS = {"ge", "gt", "le", "lt", "eq", "neq"}
_rename_counter = 0


def is_variable(term: Any) -> bool:
    return isinstance(term, str) and term.startswith("?")


def term_to_string(term: Any) -> str:
    if isinstance(term, (list, tuple)):
        if len(term) == 0:
            return "()"
        pred, *args = term
        return f"{pred}({', '.join(term_to_string(a) for a in args)})"
    return str(term)


def format_theta(theta: Optional[Dict[str, Any]]) -> str:
    if not theta:
        return "{}"
    seen: Set[str] = set()
    entries: List[str] = []
    for k, v in theta.items():
        if k.startswith("?__"):
            continue
        clean_key = re.sub(r"_\d+$", "", k)
        clean_val = term_to_string(v)
        if clean_key == clean_val:
            continue
        pair = f"{clean_key}/{clean_val}"
        if pair not in seen:
            seen.add(pair)
            entries.append(pair)
    return f"{{{', '.join(entries)}}}" if entries else "{}"


def substitute(expr: Any, theta: Optional[Dict[str, Any]]) -> Any:
    if not theta:
        return expr
    if is_variable(expr):
        if expr in theta:
            return substitute(theta[expr], theta)
        return expr
    if isinstance(expr, (list, tuple)):
        return tuple(substitute(item, theta) for item in expr)
    return expr


def _occurs_check(var_name: str, x: Any, theta: Dict[str, Any]) -> bool:
    if var_name == x:
        return True
    if is_variable(x) and x in theta:
        return _occurs_check(var_name, theta[x], theta)
    if isinstance(x, (list, tuple)):
        return any(_occurs_check(var_name, el, theta) for el in x)
    return False


def _unify_var(var_name: str, x: Any, theta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if var_name in theta:
        return unify(theta[var_name], x, theta)
    if is_variable(x) and x in theta:
        return unify(var_name, theta[x], theta)
    if _occurs_check(var_name, x, theta):
        return None
    updated = dict(theta)
    updated[var_name] = x
    return updated


def unify(x: Any, y: Any, theta: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """First-Order Logic unification: returns extended substitution dict or None."""
    if theta is None:
        theta = {}
    if isinstance(x, list):
        x = tuple(x)
    if isinstance(y, list):
        y = tuple(y)
    if x == y:
        return theta
    if is_variable(x):
        return _unify_var(x, y, theta)
    if is_variable(y):
        return _unify_var(y, x, theta)
    if isinstance(x, tuple) and isinstance(y, tuple):
        if len(x) != len(y):
            return None
        current: Optional[Dict[str, Any]] = theta
        for a, b in zip(x, y):
            current = unify(a, b, current)
            if current is None:
                return None
        return current
    return None


def _standardize_rule(rule: Rule) -> Rule:
    global _rename_counter
    _rename_counter += 1
    suffix = f"_{_rename_counter}"

    def rename_term(t: Any) -> Any:
        if is_variable(t):
            return f"{t}{suffix}"
        if isinstance(t, (list, tuple)):
            return tuple(rename_term(item) for item in t)
        return t

    return Rule(
        id=rule.id,
        module=rule.module,
        description=rule.description,
        head=rename_term(rule.head),
        body=[rename_term(atom) for atom in rule.body],
    )


def _eval_builtin(atom: Tuple[Any, ...], theta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    resolved = substitute(atom, theta)
    op, a, b = resolved[0], resolved[1], resolved[2]
    if is_variable(a) or is_variable(b):
        return None
    try:
        na, nb = float(a), float(b)
        both_numeric = True
    except (TypeError, ValueError):
        na = nb = 0.0
        both_numeric = False

    if op == "ge":
        return theta if (both_numeric and na >= nb) else None
    if op == "gt":
        return theta if (both_numeric and na > nb) else None
    if op == "le":
        return theta if (both_numeric and na <= nb) else None
    if op == "lt":
        return theta if (both_numeric and na < nb) else None
    if op == "eq":
        return theta if a == b else None
    if op == "neq":
        return theta if a != b else None
    return None


def _fact_key(fact: Any) -> str:
    return json.dumps(list(fact) if isinstance(fact, tuple) else fact)


def _match_rule_body(
    body: List[Tuple[Any, ...]],
    index: int,
    theta: Dict[str, Any],
    facts: List[Tuple[Any, ...]],
) -> List[Dict[str, Any]]:
    if index >= len(body):
        return [theta]
    literal = body[index]
    if literal[0] in BUILTIN_PREDS:
        next_theta = _eval_builtin(literal, theta)
        if next_theta is None:
            return []
        return _match_rule_body(body, index + 1, next_theta, facts)

    results: List[Dict[str, Any]] = []
    for fact in facts:
        next_theta = unify(literal, fact, theta)
        if next_theta is not None:
            results.extend(_match_rule_body(body, index + 1, next_theta, facts))
    return results


def forward_chain(kb: dict, goal: Optional[Tuple[Any, ...]] = None, max_steps: int = 8) -> dict:
    """Data-driven Forward Chaining: fires rules level-by-level from base facts."""
    known_facts = [tuple(f) for f in kb["facts"]]
    seen: Set[str] = {_fact_key(f) for f in known_facts}
    levels: List[dict] = []
    matched_goals: List[dict] = []
    goal_tuple = tuple(goal) if goal is not None else None

    if goal_tuple is not None:
        for f in known_facts:
            th = unify(goal_tuple, f, {})
            if th is not None:
                matched_goals.append({"fact": list(f), "theta": th})

    for step in range(1, max_steps + 1):
        newly_derived: List[Tuple[Any, ...]] = []
        firings: List[dict] = []

        for rule in kb["rules"]:
            substitutions = _match_rule_body(rule.body, 0, {}, known_facts)
            for th in substitutions:
                derived_fact = substitute(rule.head, th)
                if any(is_variable(arg) for arg in derived_fact):
                    continue
                key = _fact_key(derived_fact)
                if key not in seen:
                    seen.add(key)
                    newly_derived.append(derived_fact)
                    firings.append(
                        {
                            "ruleId": rule.id,
                            "description": rule.description,
                            "premises": [list(substitute(b, th)) for b in rule.body],
                            "derived": list(derived_fact),
                            "theta": th,
                        }
                    )

        if not newly_derived:
            break

        known_facts.extend(newly_derived)
        levels.append({"step": step, "firings": firings})

        if goal_tuple is not None:
            for f in newly_derived:
                th = unify(goal_tuple, f, {})
                if th is not None:
                    matched_goals.append({"fact": list(f), "theta": th})
            if matched_goals:
                return {
                    "proved": True,
                    "goal": list(goal_tuple),
                    "matches": matched_goals,
                    "levels": levels,
                    "totalFacts": len(known_facts),
                }

    return {
        "proved": len(matched_goals) > 0,
        "goal": list(goal_tuple) if goal_tuple is not None else None,
        "matches": matched_goals,
        "levels": levels,
        "totalFacts": len(known_facts),
    }


def _prove_body(
    kb: dict,
    body: List[Tuple[Any, ...]],
    index: int,
    theta: Dict[str, Any],
    visited: Set[str],
) -> dict:
    if index >= len(body):
        return {"proved": True, "solutions": [theta], "missing": [], "trees": [], "usedRules": []}

    subgoal = body[index]
    res = backward_chain(kb, subgoal, theta, visited)
    if not res["proved"]:
        return {
            "proved": False,
            "solutions": [],
            "missing": res["missing"],
            "trees": [res["tree"]],
            "usedRules": [],
        }

    last_rest = None
    for next_theta in res["solutions"]:
        rest = _prove_body(kb, body, index + 1, next_theta, visited)
        if rest["proved"]:
            return {
                "proved": True,
                "solutions": rest["solutions"],
                "missing": [],
                "trees": [res["tree"], *rest["trees"]],
                "usedRules": [*(res.get("usedRules") or []), *(rest.get("usedRules") or [])],
            }
        last_rest = rest

    return {
        "proved": False,
        "solutions": [],
        "missing": last_rest["missing"] if last_rest else res["missing"],
        "trees": [res["tree"], *(last_rest["trees"] if last_rest else [])],
        "usedRules": [],
    }


def backward_chain(
    kb: dict,
    goal: Tuple[Any, ...],
    theta: Optional[Dict[str, Any]] = None,
    visited: Optional[Set[str]] = None,
) -> dict:
    """Goal-driven Backward Chaining: recurses from goal to known base facts."""
    if theta is None:
        theta = {}
    if visited is None:
        visited = set()

    instantiated_goal = substitute(tuple(goal), theta)
    goal_str = _fact_key(instantiated_goal)

    if goal_str in visited:
        return {
            "proved": False,
            "solutions": [],
            "missing": [],
            "tree": {
                "goal": term_to_string(instantiated_goal),
                "status": "NO",
                "reason": "Cycle avoided",
                "children": [],
            },
        }

    if instantiated_goal[0] in BUILTIN_PREDS:
        res_theta = _eval_builtin(instantiated_goal, theta)
        if any(is_variable(a) for a in instantiated_goal[1:]):
            return {
                "proved": False,
                "solutions": [],
                "missing": [list(instantiated_goal)],
                "tree": {
                    "goal": term_to_string(instantiated_goal),
                    "status": "MISSING",
                    "reason": "Unbound variable in comparison",
                    "children": [],
                },
            }
        return {
            "proved": res_theta is not None,
            "solutions": [res_theta] if res_theta is not None else [],
            "missing": [],
            "tree": {
                "goal": term_to_string(instantiated_goal),
                "status": "YES" if res_theta is not None else "NO",
                "reason": "Comparison satisfied" if res_theta is not None else "Comparison failed",
                "children": [],
            },
        }

    fact_solutions: List[Dict[str, Any]] = []
    for fact in kb["facts"]:
        match = unify(instantiated_goal, tuple(fact), theta)
        if match is not None:
            fact_solutions.append(match)
    if fact_solutions:
        return {
            "proved": True,
            "solutions": fact_solutions,
            "missing": [],
            "tree": {
                "goal": term_to_string(instantiated_goal),
                "status": "YES",
                "reason": f"Known fact (theta = {format_theta(fact_solutions[0])})",
                "children": [],
            },
        }

    next_visited = set(visited)
    next_visited.add(goal_str)

    all_solutions: List[Dict[str, Any]] = []
    first_success_used_rules: Optional[List[dict]] = None
    first_success_tree: Optional[dict] = None
    best_failure_tree = None
    best_failure_progress = -1
    collected_missing: List[list] = []

    for raw_rule in kb["rules"]:
        rule = _standardize_rule(raw_rule)
        head_match = unify(rule.head, instantiated_goal, theta)
        if head_match is None:
            continue

        body_result = _prove_body(kb, rule.body, 0, head_match, next_visited)
        if body_result["proved"]:
            all_solutions.extend(body_result["solutions"])
            if first_success_tree is None:
                first_success_used_rules = [
                    {
                        "ruleId": raw_rule.id,
                        "description": raw_rule.description,
                        "theta": body_result["solutions"][0],
                    },
                    *(body_result.get("usedRules") or []),
                ]
                first_success_tree = {
                    "goal": term_to_string(instantiated_goal),
                    "status": "YES",
                    "ruleId": raw_rule.id,
                    "ruleDescription": raw_rule.description,
                    "substitution": format_theta(body_result["solutions"][0]),
                    "children": body_result["trees"],
                }
            continue

        if body_result["missing"]:
            collected_missing.extend(body_result["missing"])
        proved_count = sum(1 for t in body_result["trees"] if t.get("status") == "YES")
        if best_failure_tree is None or proved_count > best_failure_progress:
            best_failure_progress = proved_count
            best_failure_tree = {
                "goal": term_to_string(instantiated_goal),
                "status": "MISSING" if body_result["missing"] else "NO",
                "ruleId": raw_rule.id,
                "ruleDescription": raw_rule.description,
                "children": body_result["trees"],
            }

    if first_success_tree is not None:
        return {
            "proved": True,
            "solutions": all_solutions,
            "missing": [],
            "usedRules": first_success_used_rules or [],
            "tree": first_success_tree,
        }

    if best_failure_tree is not None:
        return {
            "proved": False,
            "solutions": [],
            "missing": collected_missing,
            "tree": best_failure_tree,
        }

    return {
        "proved": False,
        "solutions": [],
        "missing": [list(instantiated_goal)],
        "tree": {
            "goal": term_to_string(instantiated_goal),
            "status": "NO",
            "reason": "Not present in known facts or derivable by any rule",
            "children": [],
        },
    }


def _format_literal(lit: dict) -> str:
    return f"{'NOT ' if lit['neg'] else ''}{term_to_string(lit['atom'])}"


def _format_clause(literals: List[dict]) -> str:
    if not literals:
        return "Empty Clause (contradiction)"
    return " OR ".join(_format_literal(l) for l in literals)


def _clause_signature(literals: List[dict]) -> str:
    return "|".join(
        sorted(f"{'-' if l['neg'] else '+'}{_fact_key(l['atom'])}" for l in literals)
    )


def resolve_cnf(kb: dict, goal: Tuple[Any, ...]) -> dict:
    """Linear input CNF resolution proof by contradiction returning a binary proof tree."""
    goal_tuple = tuple(goal)
    fc = forward_chain(kb, goal_tuple, 6)
    bc = backward_chain(kb, goal_tuple)

    clauses: List[dict] = []
    clause_by_sig: Dict[str, dict] = {}

    def add_clause(label: str, literals: List[dict]) -> dict:
        sig = _clause_signature(literals)
        if sig in clause_by_sig:
            return clause_by_sig[sig]
        entry = {
            "id": f"C{len(clauses) + 1}",
            "label": label,
            "literals": literals,
            "text": _format_clause(literals),
        }
        clauses.append(entry)
        clause_by_sig[sig] = entry
        return entry

    goal_entities = {
        a for a in goal_tuple[1:] if isinstance(a, str) and not is_variable(a)
    }

    for lvl in fc["levels"]:
        for firing in lvl["firings"]:
            touches_goal = (not goal_entities) or any(
                arg in goal_entities for arg in firing["derived"][1:]
            )
            if not touches_goal:
                continue
            non_builtin = [p for p in firing["premises"] if p[0] not in BUILTIN_PREDS]
            if not non_builtin:
                continue
            add_clause(
                firing["ruleId"],
                [{"neg": True, "atom": tuple(p)} for p in non_builtin]
                + [{"neg": False, "atom": tuple(firing["derived"])}],
            )

    for rule in kb["rules"]:
        th = unify(rule.head, goal_tuple, {})
        if th is not None:
            grounded_head = substitute(rule.head, th)
            non_builtin = [
                substitute(b, th)
                for b in rule.body
                if b[0] not in BUILTIN_PREDS
            ]
            non_builtin = [b for b in non_builtin if not any(is_variable(a) for a in b)]
            if not any(is_variable(a) for a in grounded_head) and non_builtin:
                add_clause(
                    rule.id,
                    [{"neg": True, "atom": tuple(p)} for p in non_builtin]
                    + [{"neg": False, "atom": tuple(grounded_head)}],
                )

    referenced_atoms: Set[str] = set()
    for c in clauses:
        for l in c["literals"]:
            referenced_atoms.add(_fact_key(l["atom"]))

    fact_tuples = [tuple(f) for f in kb["facts"]]
    fact_set = {_fact_key(f) for f in fact_tuples}
    for f in fact_tuples:
        if _fact_key(f) in referenced_atoms or _fact_key(f) == _fact_key(goal_tuple):
            add_clause("Fact", [{"neg": False, "atom": f}])

    effective_goal = (
        substitute(goal_tuple, bc["solutions"][0])
        if (bc["proved"] and bc["solutions"])
        else goal_tuple
    )
    negated_clause = add_clause("Negated Query", [{"neg": True, "atom": effective_goal}])

    def resolve_pair(lits_a: List[dict], lits_b: List[dict]) -> Optional[dict]:
        for i, l1 in enumerate(lits_a):
            for j, l2 in enumerate(lits_b):
                if l1["neg"] != l2["neg"] and _fact_key(l1["atom"]) == _fact_key(l2["atom"]):
                    combined = [l for idx, l in enumerate(lits_a) if idx != i] + [
                        l for idx, l in enumerate(lits_b) if idx != j
                    ]
                    dedup: List[dict] = []
                    seen_lit: Set[str] = set()
                    for l in combined:
                        k = f"{'-' if l['neg'] else '+'}{_fact_key(l['atom'])}"
                        if k not in seen_lit:
                            seen_lit.add(k)
                            dedup.append(l)
                    return {"cancelled": term_to_string(l1["atom"]), "literals": dedup}
        return None

    base_clauses = [c for c in clauses if c["id"] != negated_clause["id"]]

    def find_resolution_path(
        current_clause: dict, used_rule_ids: Set[str], depth: int, max_depth: int
    ) -> Optional[dict]:
        if depth > max_depth:
            return None

        first_neg = next((l for l in current_clause["literals"] if l["neg"]), None)
        candidates = []
        for c in base_clauses:
            res = resolve_pair(current_clause["literals"], c["literals"])
            if res is None:
                continue
            priority = 3
            if len(c["literals"]) == 1 and not c["literals"][0]["neg"]:
                priority = 0 if _fact_key(c["literals"][0]["atom"]) in fact_set else 1
            elif first_neg and any(
                (not l["neg"]) and _fact_key(l["atom"]) == _fact_key(first_neg["atom"])
                for l in c["literals"]
            ):
                priority = 1
            candidates.append((priority, len(res["literals"]), c, res))

        candidates.sort(key=lambda item: (item[0], item[1]))

        best_partial: dict = {
            "proved": False,
            "chain": [],
            "remaining": current_clause,
        }

        for _prio, _rlen, clause_obj, res in candidates:
            if len(clause_obj["literals"]) > 1 and clause_obj["id"] in used_rule_ids:
                continue
            if not res["literals"]:
                return {
                    "proved": True,
                    "chain": [
                        {
                            "fromClause": current_clause,
                            "withClause": clause_obj,
                            "cancelled": res["cancelled"],
                            "resultLiterals": [],
                            "resultText": "Empty clause (□) — Contradiction",
                        }
                    ],
                    "remaining": None,
                }

            next_used = set(used_rule_ids)
            if len(clause_obj["literals"]) > 1:
                next_used.add(clause_obj["id"])
            next_clause = {
                "id": f"R{depth + 1}",
                "label": f"Step {depth + 1}",
                "literals": res["literals"],
                "text": _format_clause(res["literals"]),
            }

            sub = find_resolution_path(next_clause, next_used, depth + 1, max_depth)
            step_rec = {
                "fromClause": current_clause,
                "withClause": clause_obj,
                "cancelled": res["cancelled"],
                "resultLiterals": res["literals"],
                "resultText": next_clause["text"],
            }
            if sub and sub["proved"]:
                return {
                    "proved": True,
                    "chain": [step_rec, *sub["chain"]],
                    "remaining": None,
                }
            if sub:
                sub_len = len(sub["remaining"]["literals"])
                if (
                    sub_len < len(best_partial["remaining"]["literals"])
                    or len(best_partial["chain"]) == 0
                ):
                    best_partial = {
                        "proved": False,
                        "chain": [step_rec, *sub["chain"]],
                        "remaining": sub["remaining"],
                    }

        return best_partial

    outcome = find_resolution_path(negated_clause, set(), 0, 10)
    proved = bool(outcome and outcome["proved"])

    steps: List[dict] = []
    tree: dict = {
        "id": negated_clause["id"],
        "label": negated_clause["label"],
        "text": negated_clause["text"],
        "status": "NEGATED_QUERY",
        "left": None,
        "right": None,
        "cancelled": None,
    }

    if outcome and outcome["chain"]:
        total_steps = len(outcome["chain"])
        for idx, step in enumerate(outcome["chain"]):
            is_last = idx == total_steps - 1
            step_id = f"Step {idx + 1}"
            steps.append(
                {
                    "id": step_id,
                    "left": step["fromClause"]["id"] if idx == 0 else f"Step {idx}",
                    "right": step["withClause"]["id"],
                    "rightLabel": step["withClause"]["label"],
                    "rightText": step["withClause"]["text"],
                    "cancelled": step["cancelled"],
                    "result": step["resultText"],
                }
            )
            tree = {
                "id": step_id,
                "label": "Contradiction" if (is_last and proved) else step_id,
                "text": step["resultText"],
                "status": ("EMPTY_CLAUSE" if proved else "DEAD_END") if is_last else "RESOLVENT",
                "cancelled": step["cancelled"],
                "left": tree,
                "right": {
                    "id": step["withClause"]["id"],
                    "label": step["withClause"]["label"],
                    "text": step["withClause"]["text"],
                    "status": "FACT" if step["withClause"]["label"] == "Fact" else "RULE",
                    "left": None,
                    "right": None,
                    "cancelled": None,
                },
            }
    else:
        tree = {
            "id": "No-Match",
            "label": "Stuck (No Resolution)",
            "text": f"Cannot resolve {negated_clause['text']}",
            "status": "DEAD_END",
            "cancelled": None,
            "left": tree,
            "right": None,
        }

    used_ids = {negated_clause["id"]}
    if outcome:
        for s in outcome["chain"]:
            used_ids.add(s["withClause"]["id"])
    relevant_clauses = [
        {"id": c["id"], "label": c["label"], "text": c["text"]}
        for c in clauses
        if c["id"] in used_ids
    ]

    dead_end_reason = (
        f"Remaining unresolvable clause: {outcome['remaining']['text']}."
        if (not proved and outcome and outcome.get("remaining"))
        else ""
    )

    goal_str = term_to_string(effective_goal)
    return {
        "proved": proved,
        "goal": goal_str,
        "clauses": relevant_clauses
        if relevant_clauses
        else [{"id": c["id"], "label": c["label"], "text": c["text"]} for c in clauses],
        "steps": steps,
        "tree": tree,
        "conclusion": (
            f"Empty clause (□) reached in {len(steps)} step(s): {goal_str} is PROVED by contradiction."
            if proved
            else f"Empty clause cannot be reached: {goal_str} is NOT proved. {dead_end_reason}".strip()
        ),
    }


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from phase2.knowledge_base import BASE_FACTS, FOL_RULES

    kb = {"facts": BASE_FACTS, "rules": FOL_RULES}
    for g in [
        ("optimal", "BFS", "EightPuzzle"),
        ("optimal", "BFS", "RomaniaRoute"),
        ("risk_infinite_loop", "SimpleReflexAgent", "AutomatedTaxi"),
    ]:
        bc = backward_chain(kb, g)
        cnf = resolve_cnf(kb, g)
        print(f"\nQuery: {term_to_string(g)}")
        print("  Backward chaining proved:", bc["proved"])
        print("  Resolution:", cnf["conclusion"])
