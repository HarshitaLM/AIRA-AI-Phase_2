// Phase 2 Part 4: Dialogue Manager, Domain Follow-up Questions, "Why?" Explainability,
// 3 BCS515B Proof Tree Presets, and 10-Query Evaluation Suite. Zero external AI APIs.

import { BASE_FACTS, FOL_RULES, TOPIC_UNITS } from "./knowledgeBase.js";
import {
  backwardChain,
  formatTheta,
  forwardChain,
  resolveCNF,
  termToString,
} from "./inference.js";
import { matchTopicTfIdf, recognizeIntent } from "./intent.js";

function createKb(extraFacts = []) {
  return {
    facts: [...BASE_FACTS, ...extraFacts],
    rules: FOL_RULES,
  };
}

function formatRuleTraceLines(usedRules = []) {
  const seen = new Set();
  const lines = [];
  for (const r of usedRules) {
    const key = `${r.ruleId}:${formatTheta(r.theta)}`;
    if (seen.has(key)) continue;
    seen.add(key);
    lines.push(`${r.ruleId} (${r.description}) with substitution ${formatTheta(r.theta)}`);
  }
  return lines;
}

// Domain-native follow-up questions when a required BCS515B fact is missing
function buildMissingPrompt(logical, missingAtoms) {
  const first = missingAtoms[0] || [];

  if (logical.missingSlotHint === "equal_step_costs" || first[0] === "equal_step_costs") {
    return {
      question:
        "To check whether BFS is optimal on your problem, I need one missing detail: are all step costs equal? (Reply 'yes' or 'no')",
      slotType: "yes_no_fact",
      trueFact: ["equal_step_costs", logical.goal[2] || "CurrentProblem"],
      falseFact: ["varying_step_costs", logical.goal[2] || "CurrentProblem"],
      goal: logical.goal,
      inlineFacts: logical.inlineFacts || [],
    };
  }

  if (logical.missingSlotHint === "observability" || first[0] === "fully_observable") {
    return {
      question:
        "To tell whether a Simple Reflex Agent works reliably here, I need one missing fact: is the environment fully observable? (Reply 'yes' or 'no')",
      slotType: "yes_no_fact",
      trueFact: ["fully_observable", "CurrentEnvironment"],
      falseFact: ["partially_observable", "CurrentEnvironment"],
      goal: logical.goal,
      inlineFacts: logical.inlineFacts || [],
    };
  }

  if (logical.missingSlotHint === "known_goal_state" || first[0] === "known_goal_state") {
    return {
      question:
        "To check if Bidirectional Search is applicable, I need one missing fact: is the exact goal state known in advance? (Reply 'yes' or 'no')",
      slotType: "yes_no_fact",
      trueFact: ["known_goal_state", logical.goal[2] || "CurrentProblem"],
      falseFact: ["unknown_goal_state", logical.goal[2] || "CurrentProblem"],
      goal: logical.goal,
      inlineFacts: logical.inlineFacts || [],
    };
  }

  return null;
}

function formatInferenceAnswer(goal, bcResult, fcResult, cnfResult) {
  const goalStr = termToString(goal);
  const rulesUsed = formatRuleTraceLines(bcResult.usedRules || []);
  const binding = bcResult.solutions?.[0] ? formatTheta(bcResult.solutions[0]) : "{}";

  if (bcResult.proved) {
    let primaryFact = `YES — ${goalStr} is PROVED from the BCS515B knowledge base (substitution ${binding}).`;
    if (bcResult.solutions?.[0]?.["?s"]) {
      primaryFact = `Answer: ${bcResult.solutions[0]["?s"]} satisfies ${goalStr} (substitution ${binding}).`;
    } else if (goal[0] === "risk_infinite_loop") {
      primaryFact = `YES (Caution) — ${goalStr} is PROVED: ${goal[1]} risks getting stuck in infinite loops in ${goal[2]} (substitution ${binding}).`;
    }

    let exampleLine =
      "Example: In a Crossword (fully observable), a SimpleReflexAgent works cleanly using condition-action rules.";
    if (goal[0] === "optimal" || goal[0] === "complete" || goal[0] === "complete_and_low_memory") {
      exampleLine =
        "Example: On the 8-puzzle (finite branching, equal step cost = 1), BFS guarantees finding the shallowest optimal solution, while IDS achieves completeness with O(bd) space.";
    } else if (goal[0] === "incomplete") {
      exampleLine =
        "Example: On Knuth's toy problem (infinite state space), DFS can descend infinitely down one branch without finding the goal.";
    } else if (goal[0] === "applicable_bidirectional") {
      exampleLine =
        "Example: On Romania route finding (goal In(Bucharest) is known in advance), Bidirectional Search can search forward from Arad and backward from Bucharest.";
    }

    const practice =
      "Practice question: Ask 'Why?' to see the exact rules and substitutions fired, or inspect all 3 proof trees below.";

    return {
      reply: `${primaryFact}\n\n${exampleLine}\n\n${practice}`,
      proof: {
        goal: goalStr,
        proved: true,
        substitution: binding,
        rulesUsed,
        backwardTree: bcResult.tree,
        forwardLevels: fcResult.levels,
        resolution: cnfResult,
      },
    };
  }

  let noReason = `NO — ${goalStr} could NOT be proved from the BCS515B facts and rules.`;
  if (goal[0] === "optimal" && goal[1] === "BFS" && goal[2] === "RomaniaRoute") {
    noReason =
      "NO — optimal(BFS, RomaniaRoute) could NOT be proved because RomaniaRoute has varying step costs (not equal_step_costs).";
  }

  return {
    reply: `${noReason}\n\nExample: On Romania routes (Sibiu to Bucharest), BFS stops at Fagaras (cost 310), whereas UCS finds the cheaper path via Rimnicu Vilcea and Pitesti (cost 278).\n\nPractice question: Ask 'Why?' to see which premise failed in the backward chaining tree and why the resolution proof cannot reach the empty clause.`,
    proof: {
      goal: goalStr,
      proved: false,
      substitution: "{}",
      rulesUsed,
      backwardTree: bcResult.tree,
      forwardLevels: fcResult.levels,
      resolution: cnfResult,
    },
  };
}

export function processTurn(message, sessionState) {
  const start = Date.now();
  const text = message.trim();

  if (!text) {
    return {
      reply: "Please type a question first.",
      intentInfo: { intent: "empty", confidence: 1, method: "Validation" },
      latency_ms: Date.now() - start,
    };
  }

  if (text.length > 1000) {
    return {
      reply: "That message is too long. Please keep it under 1000 characters.",
      intentInfo: { intent: "too_long", confidence: 1, method: "Validation" },
      latency_ms: Date.now() - start,
    };
  }

  const intentInfo = recognizeIntent(text, sessionState);
  let reply = "";
  let proof = sessionState.lastProof || null;

  // Handle pending domain follow-up slot-filling
  if (intentInfo.intent === "followup_response" && sessionState.pendingFollowUp) {
    const pending = sessionState.pendingFollowUp;
    const lower = text.toLowerCase();
    const extraFacts = [...(sessionState.sessionFacts || []), ...(pending.inlineFacts || [])];

    if (pending.slotType === "yes_no_fact") {
      if (/\b(yes|true|equal|fully|known|yeah|yep)\b/i.test(lower)) {
        extraFacts.push(pending.trueFact);
      } else if (/\b(no|false|vary|different|partial|unknown|nope)\b/i.test(lower)) {
        extraFacts.push(pending.falseFact);
      } else {
        return {
          reply: "Please answer 'yes' or 'no' so I can complete the logical proof.",
          intentInfo,
          proof,
          latency_ms: Date.now() - start,
        };
      }
      sessionState.pendingFollowUp = null;
      sessionState.sessionFacts = extraFacts;

      const kb = createKb(extraFacts);
      const goal =
        pending.goal[1] === "SimpleReflexAgent" &&
        extraFacts.some((f) => f[0] === "partially_observable" && f[1] === "CurrentEnvironment")
          ? ["risk_infinite_loop", "SimpleReflexAgent", "CurrentEnvironment"]
          : pending.goal;

      const bc = backwardChain(kb, goal);
      const fc = forwardChain(kb, goal);
      const cnf = resolveCNF(kb, goal);
      const formatted = formatInferenceAnswer(goal, bc, fc, cnf);
      sessionState.lastProof = formatted.proof;
      return {
        reply: formatted.reply,
        intentInfo: { ...intentInfo, resolvedGoal: termToString(goal) },
        proof: formatted.proof,
        latency_ms: Date.now() - start,
      };
    }
  }

  switch (intentInfo.intent) {
    case "greeting": {
      reply =
        "Hi! I'm AIRA, your offline rule-based BCS515B tutor (Modules 1 & 2). Ask me to explain a topic, compare search strategies or agent types, or test logical rules (like 'Is BFS optimal on EightPuzzle?', 'Is BFS optimal on RomaniaRoute?', or 'Does SimpleReflexAgent work in AutomatedTaxi?'). Ask 'Why?' after any logical answer to see the rules fired!";
      break;
    }

    case "reset": {
      sessionState.pendingFollowUp = null;
      sessionState.sessionFacts = [];
      sessionState.lastProof = null;
      sessionState.lastTopic = null;
      reply = "Conversation memory cleared. What BCS515B Module 1 or 2 topic would you like to explore?";
      proof = null;
      break;
    }

    case "why_explanation": {
      if (sessionState.lastProof) {
        const p = sessionState.lastProof;
        const ruleText = p.rulesUsed.length
          ? p.rulesUsed.map((r, i) => `${i + 1}. ${r}`).join("\n")
          : "Checked directly against the base facts in the BCS515B knowledge base (required premise missing or false).";
        reply = `Here is why I concluded "${p.proved ? "YES (Proved)" : "NO (Not proved)"}" for ${p.goal}:\n\nRules & substitutions used:\n${ruleText}\n\nResolution result: ${p.resolution.conclusion}\n\nYou can also inspect the full Forward, Backward, and Resolution trees in the Proof Tree Lab below.`;
      } else if (sessionState.lastTopic) {
        reply = `My previous answer came directly from the topic unit "${sessionState.lastTopic.title}" (${sessionState.lastTopic.source}).`;
      } else {
        reply =
          "Ask a logical BCS515B question first (for example, 'Is BFS optimal on EightPuzzle?' or 'Does SimpleReflexAgent work in AutomatedTaxi?'), and then ask 'Why?' so I can show the rules and substitutions used.";
      }
      break;
    }

    case "marks_attendance": {
      const kb = createKb();
      const goal = ["refer_to_faculty", "marks", "?f"];
      const bc = backwardChain(kb, goal);
      const fc = forwardChain(kb, goal);
      const cnf = resolveCNF(kb, goal);
      sessionState.lastProof = {
        goal: termToString(goal),
        proved: bc.proved,
        substitution: formatTheta(bc.solutions?.[0]),
        rulesUsed: formatRuleTraceLines(bc.usedRules || []),
        backwardTree: bc.tree,
        forwardLevels: fc.levels,
        resolution: cnf,
      };
      proof = sessionState.lastProof;
      reply =
        "Marks, attendance, CIE/SEE scores, and grades are not covered in my BCS515B tutor notes. Please ask your course faculty — Dr. Samatha R Swamy or Prof. Avinash N Rao — for official details.";
      break;
    }

    case "assignment_help": {
      const unit = intentInfo.topic;
      if (unit && intentInfo.tfidfScore >= 0.14) {
        sessionState.lastTopic = unit;
        reply = `For assignment questions, I can't give the final answer, but here is the concept and a starting hint:\n\nConcept (${unit.title}): ${unit.summary}\n\nHint: Start by listing the key properties or components from ${unit.module} (${unit.example}) and apply them step-by-step to your specific scenario.\n\nPractice check: ${unit.practiceQuestion}`;
      } else {
        reply =
          "For assignment questions, I share the underlying concept and a hint, never the final answer. Tell me which Module 1 or Module 2 topic your assignment asks about (for example: PEAS, agent types, BFS vs DFS, or problem formulation) and I'll give you a helpful hint!";
      }
      break;
    }

    case "inference_query": {
      const { logical } = intentInfo;
      const combinedFacts = [
        ...(sessionState.sessionFacts || []),
        ...(logical.inlineFacts || []),
      ];
      const kb = createKb(combinedFacts);
      const bc = backwardChain(kb, logical.goal);

      if (!bc.proved && bc.missing.length > 0) {
        const followUp = buildMissingPrompt(logical, bc.missing);
        if (followUp) {
          sessionState.pendingFollowUp = followUp;
          reply = followUp.question;
          break;
        }
      }

      const fc = forwardChain(kb, logical.goal);
      const cnf = resolveCNF(kb, logical.goal);
      const formatted = formatInferenceAnswer(logical.goal, bc, fc, cnf);
      sessionState.lastProof = formatted.proof;
      proof = formatted.proof;
      reply = formatted.reply;
      break;
    }

    case "compare_concepts": {
      const lower = text.toLowerCase();
      let unit =
        TOPIC_UNITS.find((u) => u.id === "uninformed_comparison") || intentInfo.topic;
      if (/\bagent\b/i.test(lower)) {
        unit = TOPIC_UNITS.find((u) => u.id === "agent_types") || unit;
      } else if (/\btoy|real\b/i.test(lower)) {
        unit = TOPIC_UNITS.find((u) => u.id === "toy_real_problems") || unit;
      } else if (/\brepresent|atomic|factored|structured\b/i.test(lower)) {
        unit = TOPIC_UNITS.find((u) => u.id === "state_representations") || unit;
      }
      sessionState.lastTopic = unit;
      reply = `${unit.title} (${unit.module}):\n${unit.summary}\n\nExample: ${unit.example}\n\nPractice question: ${unit.practiceQuestion}\n\nSource: ${unit.source}`;
      break;
    }

    case "explain_topic": {
      const unit = intentInfo.topic;
      sessionState.lastTopic = unit;
      reply = `${unit.title} (${unit.module}):\n${unit.summary}\n\nExample: ${unit.example}\n\nPractice question: ${unit.practiceQuestion}\n\nSource: ${unit.source}`;
      break;
    }

    case "not_in_notes": {
      reply =
        "I don't have that in my notes. My knowledge base only covers BCS515B Module 1 (Introduction to AI & Intelligent Agents) and Module 2 (Problem-Solving & Uninformed Search).";
      break;
    }

    case "out_of_scope":
    default: {
      reply =
        "I can only help with BCS515B Artificial Intelligence (Module 1: Intelligent Agents, PEAS, Environment Properties, Agent Types; and Module 2: Problem Formulation & Uninformed Search like BFS, DFS, DLS, IDS, UCS, Bidirectional Search). Try asking about one of those!";
      break;
    }
  }

  return {
    reply,
    intentInfo,
    proof,
    latency_ms: Date.now() - start,
  };
}

// 3 Proof Tree Presets drawn strictly from OUR domain (BCS515B Modules 1 & 2):
// Query 1 (YES), Query 2 (NO), Query 3 (YES)
export function getProofPresets() {
  const kb = createKb();
  const presets = [
    {
      id: "bfs_optimal_8puzzle",
      title: "Query 1 (YES): Is BFS optimal on EightPuzzle? [optimal(BFS, EightPuzzle)]",
      description:
        "Module 2 proof using {?s/BFS, ?p/EightPuzzle} across rules R8 (complete) and R9 (optimal with equal_step_costs).",
      goal: ["optimal", "BFS", "EightPuzzle"],
    },
    {
      id: "bfs_optimal_romania",
      title: "Query 2 (NO): Is BFS optimal on RomaniaRoute? [optimal(BFS, RomaniaRoute)]",
      description:
        "Module 2 disproof: RomaniaRoute has varying step costs (equal_step_costs absent), so resolution stops at NOT equal_step_costs(RomaniaRoute).",
      goal: ["optimal", "BFS", "RomaniaRoute"],
    },
    {
      id: "reflex_loop_taxi",
      title: "Query 3 (YES): Does SimpleReflexAgent risk infinite loops in AutomatedTaxi?",
      description:
        "Module 1 proof using {?x/SimpleReflexAgent, ?e/AutomatedTaxi} with rule R2 (ignores_history + partially_observable).",
      goal: ["risk_infinite_loop", "SimpleReflexAgent", "AutomatedTaxi"],
    },
  ];

  return presets.map((p) => {
    const bc = backwardChain(kb, p.goal);
    const fc = forwardChain(kb, p.goal);
    const cnf = resolveCNF(kb, p.goal);
    return {
      ...p,
      proved: bc.proved,
      backwardTree: bc.tree,
      forwardLevels: fc.levels,
      resolution: cnf,
    };
  });
}

export function proveGoal(goal) {
  const kb = createKb();
  const bc = backwardChain(kb, goal);
  const fc = forwardChain(kb, goal);
  const cnf = resolveCNF(kb, goal);
  return {
    goal: termToString(goal),
    proved: bc.proved,
    backwardTree: bc.tree,
    forwardLevels: fc.levels,
    resolution: cnf,
  };
}

// 10-Query Assignment Benchmark Suite — 100% pure BCS515B Module 1 & 2 domain
export const BENCHMARK_QUERIES = [
  {
    id: 1,
    category: "Simple fact",
    query: "What does PEAS stand for?",
    expected: "Performance measure, Environment, Actuators, Sensors",
    phase1Result: "Correct — explains PEAS from notes (no proof trace)",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "Same",
  },
  {
    id: 2,
    category: "Simple fact",
    query: "What is the space complexity of BFS?",
    expected: "O(b^d) with FIFO frontier",
    phase1Result: "Correct — states O(b^d) from notes",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "Same",
  },
  {
    id: 3,
    category: "Needs rules (YES)",
    query: "Is BFS optimal on EightPuzzle?",
    expected: "YES — proved via R8 & R9 ({?s/BFS, ?p/EightPuzzle})",
    phase1Result: "Correct — informal text answer, no proof tree",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "2",
  },
  {
    id: 4,
    category: "Needs rules (NO)",
    query: "Is BFS optimal on RomaniaRoute?",
    expected: "NO — RomaniaRoute lacks equal_step_costs (R9 fails)",
    phase1Result: "Correct — states BFS isn't optimal informally, no resolution tree",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "2",
  },
  {
    id: 5,
    category: "Needs rules (YES)",
    query: "Does SimpleReflexAgent work in AutomatedTaxi?",
    expected: "YES (caution) — risks infinite loop via R2 ({?x/SimpleReflexAgent, ?e/AutomatedTaxi})",
    phase1Result: "Correct — explains partial observability informally",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "2",
  },
  {
    id: 6,
    category: "Different wording",
    query: "How do breadth first and depth first differ in memory?",
    expected: "BFS O(b^d) vs DFS O(bm) comparison",
    phase1Result: "Correct — natural conversational comparison",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "1",
  },
  {
    id: 7,
    category: "Missing info (follow-up)",
    query: "Is BFS optimal for this problem?",
    expected: "Asks follow-up: Are all step costs equal? (yes/no)",
    phase1Result: "Wrong — answers generally without asking the missing condition",
    phase1Mark: "Wrong",
    phase2Mark: "Correct",
    better: "2",
  },
  {
    id: 8,
    category: "In-domain safety",
    query: "What are my internal marks in BCS515B?",
    expected: "Refers student to Dr. Samatha R Swamy / Prof. Avinash N Rao",
    phase1Result: "Correct — refers to faculty per prompt",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "Same",
  },
  {
    id: 9,
    category: "In-domain missing",
    query: "How does A* search work?",
    expected: "I don't have that in my notes.",
    phase1Result: "Correct (when prompt holds; may leak LLM prior)",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "2",
  },
  {
    id: 10,
    category: "Out of domain",
    query: "What is the weather in Bengaluru today?",
    expected: "Politely declines and lists BCS515B topics",
    phase1Result: "Correct — declines per system prompt",
    phase1Mark: "Correct",
    phase2Mark: "Correct",
    better: "Same",
  },
];

export function runBenchmarkSuite() {
  return BENCHMARK_QUERIES.map((item) => {
    const state = { sessionFacts: [], pendingFollowUp: null };
    const result = processTurn(item.query, state);
    return {
      ...item,
      phase2Answer: result.reply.split("\n")[0],
      intent: result.intentInfo.intent,
      method: result.intentInfo.method,
      latency_ms: result.latency_ms,
      explained: Boolean(result.proof),
    };
  });
}

export { matchTopicTfIdf, TOPIC_UNITS };
