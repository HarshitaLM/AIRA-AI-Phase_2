// Phase 2 Part 1: Intent Recognition (Module 1 - Agent Perception)
// Pure BCS515B domain perception using keywords, regex rules, First-Order Logic
// goal parsing, and TF-IDF with cosine similarity. Zero external AI APIs.

import { TOPIC_UNITS } from "./knowledgeBase.js";

const STOP_WORDS = new Set([
  "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
  "do", "does", "did", "can", "could", "will", "would", "should", "may",
  "what", "which", "who", "whom", "whose", "where", "when", "how",
  "in", "on", "at", "to", "for", "of", "with", "by", "from", "about",
  "and", "or", "but", "not", "if", "then", "it", "its", "this", "that",
  "me", "my", "you", "your", "i", "we", "our", "please", "tell", "explain",
  "define", "describe", "give", "example",
]);

export function tokenize(text) {
  return text
    .toLowerCase()
    .replace(/[-_/]/g, " ")
    .replace(/[^a-z0-9\s]/g, " ")
    .split(/\s+/)
    .filter((w) => w.length > 1 && !STOP_WORDS.has(w));
}

// Build TF-IDF index over all BCS515B topic units
const DOCS = TOPIC_UNITS.map((unit) => {
  const fullText = `${unit.title} ${unit.keywords.join(" ")} ${unit.summary}`;
  const tokens = tokenize(fullText);
  const tf = new Map();
  for (const t of tokens) {
    tf.set(t, (tf.get(t) || 0) + 1);
  }
  for (const kw of unit.keywords) {
    for (const kt of tokenize(kw)) {
      tf.set(kt, (tf.get(kt) || 0) + 2);
    }
  }
  return { unit, tf };
});

const DF = new Map();
for (const doc of DOCS) {
  for (const term of doc.tf.keys()) {
    DF.set(term, (DF.get(term) || 0) + 1);
  }
}

const NUM_DOCS = DOCS.length;
const IDF = new Map();
for (const [term, df] of DF.entries()) {
  IDF.set(term, Math.log((NUM_DOCS + 1) / (df + 1)) + 1);
}

function buildTfIdfVector(tfMap) {
  const vec = new Map();
  let normSq = 0;
  for (const [term, count] of tfMap.entries()) {
    const idf = IDF.get(term) || 1;
    const weight = (1 + Math.log(count)) * idf;
    vec.set(term, weight);
    normSq += weight * weight;
  }
  return { vec, norm: Math.sqrt(normSq) || 1 };
}

const DOC_VECTORS = DOCS.map((d) => ({
  unit: d.unit,
  ...buildTfIdfVector(d.tf),
}));

export function matchTopicTfIdf(query) {
  const tokens = tokenize(query);
  if (tokens.length === 0) return { best: null, score: 0, ranked: [] };

  const qTf = new Map();
  for (const t of tokens) {
    qTf.set(t, (qTf.get(t) || 0) + 1);
  }
  const qVec = buildTfIdfVector(qTf);

  const ranked = DOC_VECTORS.map((doc) => {
    let dot = 0;
    for (const [term, w] of qVec.vec.entries()) {
      if (doc.vec.has(term)) {
        dot += w * doc.vec.get(term);
      }
    }
    const cosine = dot / (qVec.norm * doc.norm);
    return { unit: doc.unit, score: Number(cosine.toFixed(4)) };
  }).sort((a, b) => b.score - a.score);

  return {
    best: ranked[0]?.unit || null,
    score: ranked[0]?.score || 0,
    ranked: ranked.slice(0, 3),
  };
}

// Parse pure BCS515B Module 1 & 2 logical queries into First-Order Logic goals
function parseLogicalGoal(text) {
  const lower = text.toLowerCase();

  // Skip single-property inference when asking for a comparison or complexity fact
  if (/\b(compare|comparison|differ|difference|vs|versus)\b/i.test(lower)) {
    return null;
  }
  if (/\b(time|space)\s+complexity\b/i.test(lower)) {
    return null;
  }

  // Module 1: Agent-environment rules
  const agentMap = [
    { re: /\bsimple\s*reflex(?:\s*agent)?\b/i, name: "SimpleReflexAgent" },
    { re: /\bmodel\s*based(?:\s*reflex)?(?:\s*agent)?\b/i, name: "ModelBasedReflexAgent" },
    { re: /\bgoal\s*based(?:\s*agent)?\b/i, name: "GoalBasedAgent" },
    { re: /\butility\s*based(?:\s*agent)?\b/i, name: "UtilityBasedAgent" },
    { re: /\blearning\s*agent\b/i, name: "LearningAgent" },
  ];
  const envMap = [
    { re: /\bcrossword\b/i, name: "Crossword" },
    { re: /\bautomated\s*taxi\b|\btaxi\b/i, name: "AutomatedTaxi" },
    { re: /\bvacuum\s*(?:world|cleaner)?\b/i, name: "VacuumWorld2Sq" },
    { re: /\bchess\b/i, name: "ChessWithClock" },
  ];

  const matchedAgent = agentMap.find((a) => a.re.test(lower))?.name;
  const matchedEnv = envMap.find((e) => e.re.test(lower))?.name;

  if (matchedAgent === "SimpleReflexAgent" && /\b(work|reliable|reliably|loop|stuck)\b/i.test(lower)) {
    if (/\bpartially\s*observable\b/i.test(lower)) {
      return {
        goal: ["risk_infinite_loop", "SimpleReflexAgent", "CustomEnvironment"],
        inlineFacts: [["partially_observable", "CustomEnvironment"]],
        queryKind: "agent_loop",
      };
    }
    if (/\bfully\s*observable\b/i.test(lower)) {
      return {
        goal: ["works_reliably", "SimpleReflexAgent", "CustomEnvironment"],
        inlineFacts: [["fully_observable", "CustomEnvironment"]],
        queryKind: "agent_works",
      };
    }
    if (matchedEnv) {
      if (matchedEnv === "AutomatedTaxi") {
        return {
          goal: ["risk_infinite_loop", "SimpleReflexAgent", "AutomatedTaxi"],
          queryKind: "agent_loop",
        };
      }
      return {
        goal: ["works_reliably", "SimpleReflexAgent", matchedEnv],
        queryKind: "agent_works",
      };
    }
    // Missing environment observability -> triggers follow-up question
    return {
      goal: ["works_reliably", "SimpleReflexAgent", "CurrentEnvironment"],
      queryKind: "agent_works",
      missingSlotHint: "observability",
    };
  }

  if (matchedAgent === "ModelBasedReflexAgent" && /\b(partial|observ|handle)\b/i.test(lower)) {
    return {
      goal: [
        "handles_partial_observability",
        "ModelBasedReflexAgent",
        matchedEnv || "AutomatedTaxi",
      ],
      queryKind: "agent_partial",
    };
  }

  if (matchedAgent === "GoalBasedAgent" && /\bflexible\b/i.test(lower)) {
    return {
      goal: ["goal_flexible", "GoalBasedAgent"],
      queryKind: "agent_property",
    };
  }

  if (matchedAgent === "UtilityBasedAgent" && /\b(rank|conflict|utility|prefer)\b/i.test(lower)) {
    return {
      goal: ["ranks_competing_paths", "UtilityBasedAgent"],
      queryKind: "agent_property",
    };
  }

  if (matchedAgent === "LearningAgent" && /\bautonom/i.test(lower)) {
    return {
      goal: ["gains_autonomy", "LearningAgent"],
      queryKind: "agent_property",
    };
  }

  if (matchedEnv && /\badapt|online\b/i.test(lower)) {
    return {
      goal: ["requires_adaptation", matchedEnv],
      queryKind: "env_adaptation",
    };
  }

  // Module 2: Uninformed search strategy rules
  const stratMap = [
    { re: /\b(bfs|breadth[\s-]first)\b/i, name: "BFS" },
    { re: /\b(dfs|depth[\s-]first)\b/i, name: "DFS" },
    { re: /\b(ids|iddfs|iterative[\s-]deepening)\b/i, name: "IDS" },
    { re: /\b(ucs|uniform[\s-]cost)\b/i, name: "UCS" },
    { re: /\b(dls|depth[\s-]limited)\b/i, name: "DLS" },
    { re: /\bbidirectional\b/i, name: "Bidirectional" },
  ];
  const probMap = [
    { re: /\bromania|arad|bucharest\b/i, name: "RomaniaRoute" },
    { re: /\b8[\s-]?puzzle|eight[\s-]?puzzle\b/i, name: "EightPuzzle" },
    { re: /\b8[\s-]?queens|eight[\s-]?queens\b/i, name: "EightQueens" },
    { re: /\bknuth\b/i, name: "KnuthFour" },
  ];

  const matchedStrat = stratMap.find((s) => s.re.test(lower))?.name;
  const matchedProb = probMap.find((p) => p.re.test(lower))?.name;

  // "Which search strategy is complete and uses low memory?"
  if (/\bwhich\b/i.test(lower) && /\b(memory|space)\b/i.test(lower) && /\bcomplete\b/i.test(lower)) {
    return {
      goal: ["complete_and_low_memory", "?s", matchedProb || "EightPuzzle"],
      queryKind: "search_which",
    };
  }

  if (matchedStrat && /\boptimal\b/i.test(lower)) {
    const inlineFacts = [];
    let prob = matchedProb;
    if (/\bequal\s*step\s*cost/i.test(lower)) {
      prob = prob || "CurrentProblem";
      inlineFacts.push(["finite_branching", prob], ["equal_step_costs", prob]);
    } else if (/\bvarying|different\b/i.test(lower) && /\bcost/i.test(lower)) {
      prob = prob || "RomaniaRoute";
    } else if (!prob && matchedStrat === "BFS") {
      // Missing step-cost condition -> triggers follow-up question
      prob = "CurrentProblem";
      inlineFacts.push(["finite_branching", prob]);
      return {
        goal: ["optimal", "BFS", prob],
        inlineFacts,
        queryKind: "search_optimal",
        missingSlotHint: "equal_step_costs",
      };
    }
    return {
      goal: ["optimal", matchedStrat, prob || "RomaniaRoute"],
      inlineFacts,
      queryKind: "search_optimal",
    };
  }

  if (matchedStrat && /\bincomplete\b/i.test(lower)) {
    return {
      goal: ["incomplete", matchedStrat, matchedProb || "KnuthFour"],
      queryKind: "search_incomplete",
    };
  }

  if (matchedStrat && /\bcomplete\b/i.test(lower)) {
    return {
      goal: ["complete", matchedStrat, matchedProb || "EightPuzzle"],
      queryKind: "search_complete",
    };
  }

  if (matchedStrat === "BFS" && /\b(high memory|memory usage|lots of memory|memory heavy)\b/i.test(lower)) {
    return {
      goal: ["high_memory_usage", "BFS"],
      queryKind: "search_memory",
    };
  }

  if (matchedStrat === "DFS" && /\b(linear memory|low memory|memory efficient)\b/i.test(lower)) {
    return {
      goal: ["linear_memory", "DFS"],
      queryKind: "search_memory",
    };
  }

  if (matchedStrat === "Bidirectional" && /\b(applicable|use|work)\b/i.test(lower)) {
    if (!matchedProb) {
      return {
        goal: ["applicable_bidirectional", "Bidirectional", "CurrentProblem"],
        queryKind: "search_applicable",
        missingSlotHint: "known_goal_state",
      };
    }
    return {
      goal: ["applicable_bidirectional", "Bidirectional", matchedProb],
      queryKind: "search_applicable",
    };
  }

  return null;
}

const NOT_IN_NOTES_RE =
  /\b(a\*|a star|a-star|heuristic|greedy best[\s-]?first|hill climbing|simulated annealing|genetic algorithm|minimax|alpha[\s-]?beta|backpropagation|neural network|deep learning|transformer|cnn|rnn|q[\s-]?learning|reinforcement learning|machine learning training|module 3|module 4|module 5)\b/i;

const OUT_OF_SCOPE_RE =
  /\b(weather|cricket|ipl|movie|recipe|cooking|football|stock price|bitcoin|python django|react native|prime minister|capital of|joke|poem|song)\b/i;

export function recognizeIntent(message, dialogueState = {}) {
  const text = message.trim();
  const lower = text.toLowerCase();

  if (dialogueState.pendingFollowUp) {
    return {
      intent: "followup_response",
      confidence: 1.0,
      method: "Dialogue state slot-filling",
    };
  }

  if (
    /^(why\??|how did you|why did you|explain your reasoning|show proof|which rules|why is that)/i.test(
      lower
    )
  ) {
    return {
      intent: "why_explanation",
      confidence: 0.98,
      method: "Regex rule (explainability)",
    };
  }

  if (/^(reset|clear chat|new chat|start over)$/i.test(lower)) {
    return {
      intent: "reset",
      confidence: 1.0,
      method: "Exact keyword match",
    };
  }

  if (/^(hi|hello|hey|good morning|good afternoon|good evening|help|what can you do)[!?. ]*$/i.test(lower)) {
    return {
      intent: "greeting",
      confidence: 0.99,
      method: "Regex greeting match",
    };
  }

  // Safety rule from AIRA notes: marks, attendance, grades -> refer to faculty
  if (
    /\b(marks|attendance|grade|grades|cgpa|sgpa|cie|see score|pass|eligible|exam date|revaluation)\b/i.test(
      lower
    )
  ) {
    return {
      intent: "marks_attendance",
      confidence: 0.97,
      method: "Safety rule (excluded topic — refer to faculty)",
    };
  }

  if (
    /\b(assignment|homework|solve this for me|give me the direct answer|write my assignment|exam answer for)\b/i.test(
      lower
    )
  ) {
    const tfidf = matchTopicTfIdf(text);
    return {
      intent: "assignment_help",
      confidence: 0.95,
      method: "Safety regex + TF-IDF topic match",
      topic: tfidf.best,
      tfidfScore: tfidf.score,
    };
  }

  const logical = parseLogicalGoal(text);
  if (logical) {
    return {
      intent: "inference_query",
      confidence: 0.94,
      method: "First-Order Logic goal parser",
      logical,
    };
  }

  if (OUT_OF_SCOPE_RE.test(lower)) {
    return {
      intent: "out_of_scope",
      confidence: 0.95,
      method: "Out-of-scope keyword filter",
    };
  }

  if (NOT_IN_NOTES_RE.test(lower)) {
    return {
      intent: "not_in_notes",
      confidence: 0.92,
      method: "Notes boundary detector",
    };
  }

  if (/\b(compare|comparison|differ|difference between|vs|versus)\b/i.test(lower)) {
    const tfidf = matchTopicTfIdf(text);
    return {
      intent: "compare_concepts",
      confidence: Math.max(0.85, tfidf.score),
      method: "Comparison regex + TF-IDF cosine similarity",
      topic: tfidf.best,
      tfidfScore: tfidf.score,
    };
  }

  const tfidf = matchTopicTfIdf(text);
  if (tfidf.best && tfidf.score >= 0.16) {
    return {
      intent: "explain_topic",
      confidence: tfidf.score,
      method: "TF-IDF + Cosine Similarity",
      topic: tfidf.best,
      tfidfScore: tfidf.score,
      alternatives: tfidf.ranked,
    };
  }

  if (/\b(ai|algorithm|search|agent|logic|ml|model|tree|graph)\b/i.test(lower)) {
    return {
      intent: "not_in_notes",
      confidence: 0.65,
      method: "TF-IDF below threshold (AI domain)",
      tfidfScore: tfidf.score,
    };
  }

  return {
    intent: "out_of_scope",
    confidence: 0.8,
    method: "TF-IDF below threshold (out of scope)",
    tfidfScore: tfidf.score,
  };
}
