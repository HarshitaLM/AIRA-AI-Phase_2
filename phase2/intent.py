"""Phase 2 Part 1: Intent Recognition (Module 1 - Agent Perception) in pure Python.

Pure BCS515B domain perception using keywords, regex rules, First-Order Logic
goal parsing, and TF-IDF with cosine similarity. Zero external AI APIs.
"""

import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

if __package__ in (None, ""):
    _ROOT = str(Path(__file__).resolve().parent.parent)
    if _ROOT not in sys.path:
        sys.path.insert(0, _ROOT)
    from phase2.knowledge_base import TOPIC_UNITS
else:
    from .knowledge_base import TOPIC_UNITS

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "do", "does", "did", "can", "could", "will", "would", "should", "may",
    "what", "which", "who", "whom", "whose", "where", "when", "how",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "about",
    "and", "or", "but", "not", "if", "then", "it", "its", "this", "that",
    "me", "my", "you", "your", "i", "we", "our", "please", "tell", "explain",
    "define", "describe", "give", "example",
}


def tokenize(text: str) -> List[str]:
    cleaned = re.sub(r"[-_/]", " ", text.lower())
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    return [w for w in cleaned.split() if len(w) > 1 and w not in STOP_WORDS]


# Build TF-IDF index over all BCS515B topic units
_DOCS: List[dict] = []
for _unit in TOPIC_UNITS:
    _full_text = f"{_unit['title']} {' '.join(_unit['keywords'])} {_unit['summary']}"
    _tf: Dict[str, int] = {}
    for _t in tokenize(_full_text):
        _tf[_t] = _tf.get(_t, 0) + 1
    for _kw in _unit["keywords"]:
        for _kt in tokenize(_kw):
            _tf[_kt] = _tf.get(_kt, 0) + 2
    _DOCS.append({"unit": _unit, "tf": _tf})

_DF: Dict[str, int] = {}
for _doc in _DOCS:
    for _term in _doc["tf"]:
        _DF[_term] = _DF.get(_term, 0) + 1

_NUM_DOCS = len(_DOCS)
_IDF: Dict[str, float] = {
    term: math.log((_NUM_DOCS + 1) / (df + 1)) + 1.0 for term, df in _DF.items()
}


def _build_tfidf_vector(tf_map: Dict[str, int]) -> Tuple[Dict[str, float], float]:
    vec: Dict[str, float] = {}
    norm_sq = 0.0
    for term, count in tf_map.items():
        idf = _IDF.get(term, 1.0)
        weight = (1.0 + math.log(count)) * idf
        vec[term] = weight
        norm_sq += weight * weight
    norm = math.sqrt(norm_sq) or 1.0
    return vec, norm


_DOC_VECTORS = []
for _d in _DOCS:
    _vec, _norm = _build_tfidf_vector(_d["tf"])
    _DOC_VECTORS.append({"unit": _d["unit"], "vec": _vec, "norm": _norm})


def match_topic_tfidf(query: str) -> dict:
    tokens = tokenize(query)
    if not tokens:
        return {"best": None, "score": 0.0, "ranked": []}

    q_tf: Dict[str, int] = {}
    for t in tokens:
        q_tf[t] = q_tf.get(t, 0) + 1
    q_vec, q_norm = _build_tfidf_vector(q_tf)

    ranked = []
    for doc in _DOC_VECTORS:
        dot = sum(w * doc["vec"][term] for term, w in q_vec.items() if term in doc["vec"])
        cosine = dot / (q_norm * doc["norm"])
        ranked.append({"unit": doc["unit"], "score": round(cosine, 4)})
    ranked.sort(key=lambda item: item["score"], reverse=True)

    return {
        "best": ranked[0]["unit"] if ranked else None,
        "score": ranked[0]["score"] if ranked else 0.0,
        "ranked": ranked[:3],
    }


def _parse_logical_goal(text: str) -> Optional[dict]:
    lower = text.lower()

    # Skip single-property inference when asking for a comparison or complexity fact
    if re.search(r"\b(compare|comparison|differ|difference|vs|versus)\b", lower):
        return None
    if re.search(r"\b(time|space)\s+complexity\b", lower):
        return None

    agent_map = [
        (r"\bsimple[\s-]+reflex(?:[\s-]+agent)?\b", "SimpleReflexAgent"),
        (r"\bmodel[\s-]+based(?:[\s-]+reflex)?(?:[\s-]+agent)?\b", "ModelBasedReflexAgent"),
        (r"\bgoal[\s-]+based(?:[\s-]+agent)?\b", "GoalBasedAgent"),
        (r"\butility[\s-]+based(?:[\s-]+agent)?\b", "UtilityBasedAgent"),
        (r"\blearning[\s-]+agent\b", "LearningAgent"),
    ]
    env_map = [
        (r"\bcrossword\b", "Crossword"),
        (r"\bautomated\s*taxi\b|\btaxi\b", "AutomatedTaxi"),
        (r"\bvacuum\s*(?:world|cleaner)?\b", "VacuumWorld2Sq"),
        (r"\bchess\b", "ChessWithClock"),
    ]

    matched_agent = next((name for pat, name in agent_map if re.search(pat, lower)), None)
    matched_env = next((name for pat, name in env_map if re.search(pat, lower)), None)

    if matched_agent == "SimpleReflexAgent" and re.search(r"\b(work|reliable|reliably|loop|stuck)\b", lower):
        if re.search(r"\bpartially\s*observable\b", lower):
            return {
                "goal": ("risk_infinite_loop", "SimpleReflexAgent", "CustomEnvironment"),
                "inlineFacts": [("partially_observable", "CustomEnvironment")],
                "queryKind": "agent_loop",
            }
        if re.search(r"\bfully\s*observable\b", lower):
            return {
                "goal": ("works_reliably", "SimpleReflexAgent", "CustomEnvironment"),
                "inlineFacts": [("fully_observable", "CustomEnvironment")],
                "queryKind": "agent_works",
            }
        if matched_env:
            if matched_env == "AutomatedTaxi":
                return {
                    "goal": ("risk_infinite_loop", "SimpleReflexAgent", "AutomatedTaxi"),
                    "queryKind": "agent_loop",
                }
            return {
                "goal": ("works_reliably", "SimpleReflexAgent", matched_env),
                "queryKind": "agent_works",
            }
        return {
            "goal": ("works_reliably", "SimpleReflexAgent", "CurrentEnvironment"),
            "queryKind": "agent_works",
            "missingSlotHint": "observability",
        }

    if matched_agent == "ModelBasedReflexAgent" and re.search(r"\b(partial|observ|handle)\b", lower):
        return {
            "goal": ("handles_partial_observability", "ModelBasedReflexAgent", matched_env or "AutomatedTaxi"),
            "queryKind": "agent_partial",
        }

    if matched_agent == "GoalBasedAgent" and re.search(r"\bflexible\b", lower):
        return {
            "goal": ("goal_flexible", "GoalBasedAgent"),
            "queryKind": "agent_property",
        }

    if matched_agent == "UtilityBasedAgent" and re.search(r"\b(rank|conflict|utility|prefer)\b", lower):
        return {
            "goal": ("ranks_competing_paths", "UtilityBasedAgent"),
            "queryKind": "agent_property",
        }

    if matched_agent == "LearningAgent" and re.search(r"\bautonom", lower):
        return {
            "goal": ("gains_autonomy", "LearningAgent"),
            "queryKind": "agent_property",
        }

    if matched_env and re.search(r"\badapt|online\b", lower):
        return {
            "goal": ("requires_adaptation", matched_env),
            "queryKind": "env_adaptation",
        }

    # Module 2: Uninformed search strategies
    strat_map = [
        (r"\b(bfs|breadth[\s-]first)\b", "BFS"),
        (r"\b(dfs|depth[\s-]first)\b", "DFS"),
        (r"\b(ids|iddfs|iterative[\s-]deepening)\b", "IDS"),
        (r"\b(ucs|uniform[\s-]cost)\b", "UCS"),
        (r"\b(dls|depth[\s-]limited)\b", "DLS"),
        (r"\bbidirectional\b", "Bidirectional"),
    ]
    prob_map = [
        (r"\bromania|arad|bucharest\b", "RomaniaRoute"),
        (r"\b8[\s-]?puzzle|eight[\s-]?puzzle\b", "EightPuzzle"),
        (r"\b8[\s-]?queens|eight[\s-]?queens\b", "EightQueens"),
        (r"\bknuth\b", "KnuthFour"),
    ]

    matched_strat = next((name for pat, name in strat_map if re.search(pat, lower)), None)
    matched_prob = next((name for pat, name in prob_map if re.search(pat, lower)), None)

    if re.search(r"\bwhich\b", lower) and re.search(r"\b(memory|space)\b", lower) and re.search(r"\bcomplete\b", lower):
        return {
            "goal": ("complete_and_low_memory", "?s", matched_prob or "EightPuzzle"),
            "queryKind": "search_which",
        }

    if matched_strat and re.search(r"\boptimal\b", lower):
        inline_facts = []
        prob = matched_prob
        if re.search(r"\bequal\s*step\s*cost", lower):
            prob = prob or "CurrentProblem"
            inline_facts.extend([("finite_branching", prob), ("equal_step_costs", prob)])
        elif re.search(r"\bvarying|different\b", lower) and re.search(r"\bcost", lower):
            prob = prob or "RomaniaRoute"
        elif not prob and matched_strat == "BFS":
            prob = "CurrentProblem"
            inline_facts.append(("finite_branching", prob))
            return {
                "goal": ("optimal", "BFS", prob),
                "inlineFacts": inline_facts,
                "queryKind": "search_optimal",
                "missingSlotHint": "equal_step_costs",
            }
        return {
            "goal": ("optimal", matched_strat, prob or "RomaniaRoute"),
            "inlineFacts": inline_facts,
            "queryKind": "search_optimal",
        }

    if matched_strat and re.search(r"\bincomplete\b", lower):
        return {
            "goal": ("incomplete", matched_strat, matched_prob or "KnuthFour"),
            "queryKind": "search_incomplete",
        }

    if matched_strat and re.search(r"\bcomplete\b", lower):
        return {
            "goal": ("complete", matched_strat, matched_prob or "EightPuzzle"),
            "queryKind": "search_complete",
        }

    if matched_strat == "BFS" and re.search(r"\b(high memory|memory usage|lots of memory|memory heavy)\b", lower):
        return {
            "goal": ("high_memory_usage", "BFS"),
            "queryKind": "search_memory",
        }

    if matched_strat == "DFS" and re.search(r"\b(linear memory|low memory|memory efficient)\b", lower):
        return {
            "goal": ("linear_memory", "DFS"),
            "queryKind": "search_memory",
        }

    if matched_strat == "Bidirectional" and re.search(r"\b(applicable|use|work)\b", lower):
        if not matched_prob:
            return {
                "goal": ("applicable_bidirectional", "Bidirectional", "CurrentProblem"),
                "queryKind": "search_applicable",
                "missingSlotHint": "known_goal_state",
            }
        return {
            "goal": ("applicable_bidirectional", "Bidirectional", matched_prob),
            "queryKind": "search_applicable",
        }

    return None


NOT_IN_NOTES_RE = re.compile(
    r"(?<!\w)(?:"
    r"a\*|a star|a-star|ida\*|rbfs|heuristic|informed search|greedy best[\s-]+first|best[\s-]+first search|"
    r"hill climbing|simulated annealing|local search|genetic algorithm|beam search|and[\s-]+or (?:search )?tree|"
    r"belief state\w*|online search|"
    r"adversarial search|game playing|minimax|expectiminimax|alpha[\s-]+beta|pruning|monte carlo tree search|\bmcts\b|"
    r"csp|constraint satisfaction|arc consistency|ac[\s-]*3|forward checking|backtracking search|map coloring|cryptarithmetic|"
    r"knowledge[\s-]+based agent|kb agent|knowledge engineering|wumpus world|tell and ask|entailment|soundness|completeness theorem|"
    r"propositional logic|first[\s-]+order logic|first[\s-]+order predicate|predicate logic|\bfol\b|"
    r"truth table\w*|tautolog\w*|satisfiab\w*|\bdpll\b|walksat|clause conversion|situation calculus|"
    r"quantifier\w*|universal quantifier|existential quantifier|skolem\w*|prenex|horn clause\w*|definite clause\w*|"
    r"cnf|conjunctive normal form|modus ponens|modus tollens|natural deduction|"
    r"forward chaining|backward chaining|unification|most general unifier|\bmgu\b|resolution(?: refutation| rule)?|proof by contradiction|"
    r"bayesian|bayes net\w*|naive bayes|hidden markov|\bhmm\b|kalman filter|probability|markov|mdp|"
    r"classical planning|partial order planning|graphplan|strips|pddl|ontology|semantic net\w*|frame problem|frames in ai|"
    r"decision tree\w*|random forest|support vector machine|\bsvm\b|k[\s-]*means|clustering|gradient descent|"
    r"backpropagation|neural network\w*|deep learning|transformer\w*|\bcnn\b|\brnn\b|\bllm\w*\b|chatgpt|large language model|"
    r"q[\s-]+learning|reinforcement learning|machine learning training|module 3|module 4|module 5"
    r")(?!\w)",
    re.I,
)

OUT_OF_SCOPE_RE = re.compile(
    r"\b(weather|cricket|ipl|movie|recipe|cooking|football|stock price|bitcoin|cryptocurrency|blockchain|"
    r"python django|python list\w*|react native|javascript|html|css|sql|database normalization|"
    r"osi model|tcp|udp|http|dns|operating system|deadlock|semaphore|paging|"
    r"quicksort|mergesort|merge sort|bubble sort|binary search tree|linked list|"
    r"prime minister|capital of|joke|poem|song)\b",
    re.I,
)


def recognize_intent(message: str, dialogue_state: Optional[dict] = None) -> dict:
    if dialogue_state is None:
        dialogue_state = {}
    text = message.strip()
    lower = text.lower()

    if dialogue_state.get("pendingFollowUp"):
        return {
            "intent": "followup_response",
            "confidence": 1.0,
            "method": "Dialogue state slot-filling",
        }

    if re.match(
        r"^(why\??|how did you|why did you|explain your reasoning|show proof|which rules|why is that)",
        lower,
    ):
        return {
            "intent": "why_explanation",
            "confidence": 0.98,
            "method": "Regex rule (explainability)",
        }

    if re.match(r"^(reset|clear chat|new chat|start over)$", lower):
        return {
            "intent": "reset",
            "confidence": 1.0,
            "method": "Exact keyword match",
        }

    if re.match(
        r"^(hi|hello|hey|good morning|good afternoon|good evening|help|what can you do)[!?. ]*$",
        lower,
    ):
        return {
            "intent": "greeting",
            "confidence": 0.99,
            "method": "Regex greeting match",
        }

    if re.match(r"^(thanks|thank you|thankyou|thx|cheers|appreciated)[!?. ]*$", lower):
        return {
            "intent": "courtesy",
            "confidence": 0.99,
            "method": "Regex courtesy match",
        }

    if re.match(r"^(bye|good ?bye|see you|exit|quit)[!?. ]*$", lower):
        return {
            "intent": "farewell",
            "confidence": 0.99,
            "method": "Regex farewell match",
        }

    # Safety rule from AIRA notes: marks, attendance, grades -> refer to faculty
    # Avoid false positives on phrases like "pass the Turing Test" or "performance score".
    is_turing_pass = bool(re.search(r"turing\s+test", lower) and re.search(r"\bpass\b", lower))
    has_marks_kw = bool(
        re.search(
            r"\b(marks|attendance|absent|bunk|grade|grades|cgpa|sgpa|gpa|cie|ia\s*(?:marks?|score)?|"
            r"see\s*(?:score|marks?|exam)?|eligible|eligibility|exam date|exam result|results?\s*(?:declared|out)?|"
            r"revaluation|hall ticket|backlog|supplementary)\b",
            lower,
        )
    )
    has_academic_pass = (not is_turing_pass) and bool(
        re.search(
            r"\b(did i pass|will i pass|pass(?:ing)?\s+(?:the\s+)?(?:exam|subject|course|semester|vtu|cie|see)|pass\s+marks?)\b",
            lower,
        )
    )
    if has_marks_kw or has_academic_pass:
        return {
            "intent": "marks_attendance",
            "confidence": 0.97,
            "method": "Safety rule (excluded topic — refer to faculty)",
        }

    if re.search(
        r"\b(assignment|homework|lab\s*report|quiz|solve this|do my|write my|give me the (?:direct|exact|final) answer|exam answer for)\b",
        lower,
    ):
        tfidf = match_topic_tfidf(text)
        return {
            "intent": "assignment_help",
            "confidence": 0.95,
            "method": "Safety regex + TF-IDF topic match",
            "topic": tfidf["best"],
            "tfidfScore": tfidf["score"],
        }

    logical = _parse_logical_goal(text)
    if logical is not None:
        return {
            "intent": "inference_query",
            "confidence": 0.94,
            "method": "First-Order Logic goal parser",
            "logical": logical,
        }

    if OUT_OF_SCOPE_RE.search(lower):
        return {
            "intent": "out_of_scope",
            "confidence": 0.95,
            "method": "Out-of-scope keyword filter",
        }

    if NOT_IN_NOTES_RE.search(lower):
        return {
            "intent": "not_in_notes",
            "confidence": 0.92,
            "method": "Notes boundary detector",
        }

    if re.search(r"\b(compare|comparison|differ|difference between|vs|versus)\b", lower):
        tfidf = match_topic_tfidf(text)
        return {
            "intent": "compare_concepts",
            "confidence": max(0.85, tfidf["score"]),
            "method": "Comparison regex + TF-IDF cosine similarity",
            "topic": tfidf["best"],
            "tfidfScore": tfidf["score"],
        }

    tfidf = match_topic_tfidf(text)
    if tfidf["best"] and tfidf["score"] >= 0.16:
        return {
            "intent": "explain_topic",
            "confidence": tfidf["score"],
            "method": "TF-IDF + Cosine Similarity",
            "topic": tfidf["best"],
            "tfidfScore": tfidf["score"],
            "alternatives": tfidf["ranked"],
        }

    if re.search(r"\b(ai|algorithm|search|agent|logic|ml|model|tree|graph)\b", lower):
        return {
            "intent": "not_in_notes",
            "confidence": 0.65,
            "method": "TF-IDF below threshold (AI domain)",
            "tfidfScore": tfidf["score"],
        }

    return {
        "intent": "out_of_scope",
        "confidence": 0.8,
        "method": "TF-IDF below threshold (out of scope)",
        "tfidfScore": tfidf["score"],
    }


if __name__ == "__main__":
    samples = [
        "What does PEAS stand for?",
        "Is BFS optimal on EightPuzzle?",
        "Is BFS optimal for this problem?",
        "What are my internal marks in BCS515B?",
        "What is the weather in Bengaluru today?",
    ]
    for s in samples:
        res = recognize_intent(s)
        print(f"{s!r} -> {res['intent']} ({res['method']})")
