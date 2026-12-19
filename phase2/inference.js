// Phase 2 Inference Engine (Modules 4 & 5)
// Implements custom unify(), forwardChain(), backwardChain(), and resolveCNF()
// with full substitution tracking and proof tree construction.

export function isVariable(term) {
  return typeof term === "string" && term.startsWith("?");
}

export function termToString(term) {
  if (Array.isArray(term)) {
    const [pred, ...args] = term;
    return `${pred}(${args.map(termToString).join(", ")})`;
  }
  return String(term);
}

export function formatTheta(theta) {
  if (!theta || Object.keys(theta).length === 0) return "{}";
  const seen = new Set();
  const entries = [];
  for (const [k, v] of Object.entries(theta)) {
    if (k.startsWith("?__")) continue;
    const cleanKey = k.replace(/_\d+$/, "");
    const cleanVal = termToString(v);
    const pair = `${cleanKey}/${cleanVal}`;
    if (!seen.has(pair)) {
      seen.add(pair);
      entries.push(pair);
    }
  }
  return entries.length ? `{${entries.join(", ")}}` : "{}";
}

// Apply variable bindings recursively to an expression
export function substitute(expr, theta) {
  if (!theta) return expr;
  if (isVariable(expr)) {
    if (Object.prototype.hasOwnProperty.call(theta, expr)) {
      return substitute(theta[expr], theta);
    }
    return expr;
  }
  if (Array.isArray(expr)) {
    return expr.map((item) => substitute(item, theta));
  }
  return expr;
}

// Occurs check prevents cyclic bindings like ?x = f(?x)
function occursCheck(varName, x, theta) {
  if (varName === x) return true;
  if (isVariable(x) && Object.prototype.hasOwnProperty.call(theta, x)) {
    return occursCheck(varName, theta[x], theta);
  }
  if (Array.isArray(x)) {
    return x.some((el) => occursCheck(varName, el, theta));
  }
  return false;
}

function unifyVar(varName, x, theta) {
  if (Object.prototype.hasOwnProperty.call(theta, varName)) {
    return unify(theta[varName], x, theta);
  }
  if (isVariable(x) && Object.prototype.hasOwnProperty.call(theta, x)) {
    return unify(varName, theta[x], theta);
  }
  if (occursCheck(varName, x, theta)) {
    return null;
  }
  return { ...theta, [varName]: x };
}

/**
 * First-Order Logic Unification: unify(x, y, theta)
 * Matches two logical terms/atoms and returns an extended substitution map, or null on failure.
 */
export function unify(x, y, theta = {}) {
  if (theta === null) return null;
  if (x === y) return theta;

  if (isVariable(x)) return unifyVar(x, y, theta);
  if (isVariable(y)) return unifyVar(y, x, theta);

  if (Array.isArray(x) && Array.isArray(y)) {
    if (x.length !== y.length) return null;
    let current = theta;
    for (let i = 0; i < x.length; i += 1) {
      current = unify(x[i], y[i], current);
      if (current === null) return null;
    }
    return current;
  }

  return null;
}

let renameCounter = 0;
function standardizeRule(rule) {
  renameCounter += 1;
  const suffix = `_${renameCounter}`;
  const renameTerm = (t) => {
    if (isVariable(t)) return `${t}${suffix}`;
    if (Array.isArray(t)) return t.map(renameTerm);
    return t;
  };
  return {
    ...rule,
    head: renameTerm(rule.head),
    body: rule.body.map(renameTerm),
  };
}

const BUILTIN_PREDS = new Set(["ge", "gt", "le", "lt", "eq", "neq"]);

function evalBuiltin(atom, theta) {
  const resolved = substitute(atom, theta);
  const [op, a, b] = resolved;
  if (isVariable(a) || isVariable(b)) return null;
  const na = Number(a);
  const nb = Number(b);
  const bothNumeric = !Number.isNaN(na) && !Number.isNaN(nb);

  switch (op) {
    case "ge":
      return bothNumeric && na >= nb ? theta : null;
    case "gt":
      return bothNumeric && na > nb ? theta : null;
    case "le":
      return bothNumeric && na <= nb ? theta : null;
    case "lt":
      return bothNumeric && na < nb ? theta : null;
    case "eq":
      return a === b ? theta : null;
    case "neq":
      return a !== b ? theta : null;
    default:
      return null;
  }
}

function factKey(fact) {
  return JSON.stringify(fact);
}

function matchRuleBody(body, index, theta, facts) {
  if (index >= body.length) {
    return [theta];
  }
  const literal = body[index];
  if (BUILTIN_PREDS.has(literal[0])) {
    const nextTheta = evalBuiltin(literal, theta);
    if (!nextTheta) return [];
    return matchRuleBody(body, index + 1, nextTheta, facts);
  }

  const results = [];
  for (const fact of facts) {
    const nextTheta = unify(literal, fact, theta);
    if (nextTheta !== null) {
      results.push(...matchRuleBody(body, index + 1, nextTheta, facts));
    }
  }
  return results;
}

/**
 * Forward Chaining: forwardChain(kb, goal, maxSteps)
 * Data-driven: starts from kb.facts, fires rules level-by-level until goal is derived or fixpoint.
 */
export function forwardChain(kb, goal = null, maxSteps = 8) {
  const knownFacts = [...kb.facts];
  const seen = new Set(knownFacts.map(factKey));
  const levels = [];
  const matchedGoals = [];

  if (goal) {
    for (const f of knownFacts) {
      const th = unify(goal, f, {});
      if (th !== null) matchedGoals.push({ fact: f, theta: th });
    }
  }

  for (let step = 1; step <= maxSteps; step += 1) {
    const newlyDerived = [];
    const firings = [];

    for (const rule of kb.rules) {
      const substitutions = matchRuleBody(rule.body, 0, {}, knownFacts);
      for (const th of substitutions) {
        const derivedFact = substitute(rule.head, th);
        if (derivedFact.some((arg) => isVariable(arg))) continue;
        const key = factKey(derivedFact);
        if (!seen.has(key)) {
          seen.add(key);
          newlyDerived.push(derivedFact);
          firings.push({
            ruleId: rule.id,
            description: rule.description,
            premises: rule.body.map((b) => substitute(b, th)),
            derived: derivedFact,
            theta: th,
          });
        }
      }
    }

    if (newlyDerived.length === 0) break;

    knownFacts.push(...newlyDerived);
    levels.push({ step, firings });

    if (goal) {
      for (const f of newlyDerived) {
        const th = unify(goal, f, {});
        if (th !== null) matchedGoals.push({ fact: f, theta: th });
      }
      if (matchedGoals.length > 0) {
        return {
          proved: true,
          goal,
          matches: matchedGoals,
          levels,
          totalFacts: knownFacts.length,
        };
      }
    }
  }

  return {
    proved: matchedGoals.length > 0,
    goal,
    matches: matchedGoals,
    levels,
    totalFacts: knownFacts.length,
  };
}

/**
 * Backward Chaining: backwardChain(kb, goal, theta, visited)
 * Goal-driven: works backward from goal through rules to facts, returning proof trees & missing facts.
 */
export function backwardChain(kb, goal, theta = {}, visited = new Set()) {
  const instantiatedGoal = substitute(goal, theta);
  const goalStr = factKey(instantiatedGoal);

  if (visited.has(goalStr)) {
    return {
      proved: false,
      solutions: [],
      missing: [],
      tree: {
        goal: termToString(instantiatedGoal),
        status: "NO",
        reason: "Cycle avoided",
        children: [],
      },
    };
  }

  if (BUILTIN_PREDS.has(instantiatedGoal[0])) {
    const resTheta = evalBuiltin(instantiatedGoal, theta);
    const hasVar = instantiatedGoal.slice(1).some(isVariable);
    if (hasVar) {
      return {
        proved: false,
        solutions: [],
        missing: [instantiatedGoal],
        tree: {
          goal: termToString(instantiatedGoal),
          status: "MISSING",
          reason: "Unbound variable in comparison",
          children: [],
        },
      };
    }
    return {
      proved: resTheta !== null,
      solutions: resTheta ? [resTheta] : [],
      missing: [],
      tree: {
        goal: termToString(instantiatedGoal),
        status: resTheta ? "YES" : "NO",
        reason: resTheta ? "Comparison satisfied" : "Comparison failed",
        children: [],
      },
    };
  }

  const factSolutions = [];
  for (const fact of kb.facts) {
    const match = unify(instantiatedGoal, fact, theta);
    if (match !== null) {
      factSolutions.push(match);
    }
  }
  if (factSolutions.length > 0) {
    return {
      proved: true,
      solutions: factSolutions,
      missing: [],
      tree: {
        goal: termToString(instantiatedGoal),
        status: "YES",
        reason: `Known fact (theta = ${formatTheta(factSolutions[0])})`,
        children: [],
      },
    };
  }

  const nextVisited = new Set(visited);
  nextVisited.add(goalStr);

  let bestFailureTree = null;
  const collectedMissing = [];

  for (const rawRule of kb.rules) {
    const rule = standardizeRule(rawRule);
    const headMatch = unify(rule.head, instantiatedGoal, theta);
    if (headMatch === null) continue;

    const bodyResult = proveBody(kb, rule.body, 0, headMatch, nextVisited);
    if (bodyResult.proved) {
      return {
        proved: true,
        solutions: bodyResult.solutions,
        missing: [],
        usedRules: [
          {
            ruleId: rawRule.id,
            description: rawRule.description,
            theta: bodyResult.solutions[0],
          },
          ...(bodyResult.usedRules || []),
        ],
        tree: {
          goal: termToString(instantiatedGoal),
          status: "YES",
          ruleId: rawRule.id,
          ruleDescription: rawRule.description,
          substitution: formatTheta(bodyResult.solutions[0]),
          children: bodyResult.trees,
        },
      };
    }

    if (bodyResult.missing.length > 0) {
      collectedMissing.push(...bodyResult.missing);
    }
    bestFailureTree = {
      goal: termToString(instantiatedGoal),
      status: bodyResult.missing.length > 0 ? "MISSING" : "NO",
      ruleId: rawRule.id,
      ruleDescription: rawRule.description,
      children: bodyResult.trees,
    };
  }

  if (bestFailureTree) {
    return {
      proved: false,
      solutions: [],
      missing: collectedMissing,
      tree: bestFailureTree,
    };
  }

  return {
    proved: false,
    solutions: [],
    missing: [instantiatedGoal],
    tree: {
      goal: termToString(instantiatedGoal),
      status: "NO",
      reason: "Not present in known facts or derivable by any rule",
      children: [],
    },
  };
}

function proveBody(kb, body, index, theta, visited) {
  if (index >= body.length) {
    return { proved: true, solutions: [theta], missing: [], trees: [], usedRules: [] };
  }

  const subgoal = body[index];
  const res = backwardChain(kb, subgoal, theta, visited);

  if (!res.proved) {
    return {
      proved: false,
      solutions: [],
      missing: res.missing,
      trees: [res.tree],
      usedRules: [],
    };
  }

  for (const nextTheta of res.solutions) {
    const rest = proveBody(kb, body, index + 1, nextTheta, visited);
    if (rest.proved) {
      return {
        proved: true,
        solutions: rest.solutions,
        missing: [],
        trees: [res.tree, ...rest.trees],
        usedRules: [...(res.usedRules || []), ...(rest.usedRules || [])],
      };
    }
  }

  return {
    proved: false,
    solutions: [],
    missing: res.missing,
    trees: [res.tree],
    usedRules: [],
  };
}

function formatLiteral(lit) {
  return `${lit.neg ? "NOT " : ""}${termToString(lit.atom)}`;
}

function formatClause(literals) {
  if (literals.length === 0) return "Empty Clause (contradiction)";
  return literals.map(formatLiteral).join(" OR ");
}

function clauseSignature(literals) {
  return literals
    .map((l) => `${l.neg ? "-" : "+"}${factKey(l.atom)}`)
    .sort()
    .join("|");
}

/**
 * Proof by Contradiction (Resolution in CNF): resolveCNF(kb, goal)
 * Uses linear input resolution starting from NOT(goal), cancelling one matching
 * literal at each step against a grounded rule or fact clause, producing both
 * a step list AND a binary resolution proof tree (matching BCS515B Module 5).
 */
export function resolveCNF(kb, goal) {
  const fc = forwardChain(kb, goal, 6);
  const bc = backwardChain(kb, goal);

  const clauses = [];
  const clauseBySig = new Map();

  const addClause = (label, literals) => {
    const sig = clauseSignature(literals);
    if (clauseBySig.has(sig)) return clauseBySig.get(sig);
    const entry = {
      id: `C${clauses.length + 1}`,
      label,
      literals,
      text: formatClause(literals),
    };
    clauses.push(entry);
    clauseBySig.set(sig, entry);
    return entry;
  };

  // Extract grounded rules and facts relevant to the proof (or closest attempt for NO)
  const goalEntities = new Set(
    goal.slice(1).filter((a) => typeof a === "string" && !isVariable(a))
  );

  // Build rule clauses from fired forward rules touching the goal entities
  for (const lvl of fc.levels) {
    for (const firing of lvl.firings) {
      const touchesGoal =
        goalEntities.size === 0 ||
        firing.derived.slice(1).some((arg) => goalEntities.has(arg));
      if (!touchesGoal) continue;
      const nonBuiltinPremises = firing.premises.filter(
        (p) => !BUILTIN_PREDS.has(p[0])
      );
      if (nonBuiltinPremises.length === 0) continue;
      addClause(firing.ruleId, [
        ...nonBuiltinPremises.map((p) => ({ neg: true, atom: p })),
        { neg: false, atom: firing.derived },
      ]);
    }
  }

  // Ensure direct rule for the goal is included even when proof fails (for NO queries)
  for (const rule of kb.rules) {
    const th = unify(rule.head, goal, {});
    if (th !== null) {
      const groundedHead = substitute(rule.head, th);
      const nonBuiltin = rule.body
        .filter((b) => !BUILTIN_PREDS.has(b[0]))
        .map((b) => substitute(b, th))
        .filter((b) => !b.some(isVariable));
      if (!groundedHead.some(isVariable) && nonBuiltin.length > 0) {
        addClause(rule.id, [
          ...nonBuiltin.map((p) => ({ neg: true, atom: p })),
          { neg: false, atom: groundedHead },
        ]);
      }
    }
  }

  // Keep only facts referenced by rules or goal entities
  const referencedAtoms = new Set();
  for (const c of clauses) {
    for (const l of c.literals) referencedAtoms.add(factKey(l.atom));
  }
  const factSet = new Set(kb.facts.map(factKey));
  for (const f of kb.facts) {
    if (referencedAtoms.has(factKey(f)) || factKey(f) === factKey(goal)) {
      addClause("Fact", [{ neg: false, atom: f }]);
    }
  }

  // Build resolved goal atom (if goal had variables, use proved binding when available)
  const effectiveGoal =
    bc.proved && bc.solutions[0] ? substitute(goal, bc.solutions[0]) : goal;

  // Negated query clause C_neg
  const negatedClause = addClause("Negated Query", [
    { neg: true, atom: effectiveGoal },
  ]);

  // Linear resolution: repeatedly resolve current negative clause against matching clause
  function resolvePair(litsA, litsB) {
    for (const l1 of litsA) {
      for (const l2 of litsB) {
        if (l1.neg !== l2.neg && factKey(l1.atom) === factKey(l2.atom)) {
          const combined = [
            ...litsA.filter((l) => l !== l1),
            ...litsB.filter((l) => l !== l2),
          ];
          const dedup = [];
          const seenLit = new Set();
          for (const l of combined) {
            const k = `${l.neg ? "-" : "+"}${factKey(l.atom)}`;
            if (!seenLit.has(k)) {
              seenLit.add(k);
              dedup.push(l);
            }
          }
          return { cancelled: termToString(l1.atom), literals: dedup };
        }
      }
    }
    return null;
  }

  // Prefer resolving using exact derived clause ordering (depth-first shortest proof)
  const baseClauses = clauses.filter((c) => c.id !== negatedClause.id);

  function findResolutionPath(currentClause, usedRuleIds, depth, maxDepth) {
    if (depth > maxDepth) return null;

    // Order candidates: prefer unit facts first, then Horn rules matching the leftmost literal
    const firstNeg = currentClause.literals.find((l) => l.neg);
    const candidates = baseClauses
      .map((c) => {
        const res = resolvePair(currentClause.literals, c.literals);
        if (!res) return null;
        let priority = 3;
        if (c.literals.length === 1 && !c.literals[0].neg) {
          priority = factSet.has(factKey(c.literals[0].atom)) ? 0 : 1;
        } else if (firstNeg && c.literals.some((l) => !l.neg && factKey(l.atom) === factKey(firstNeg.atom))) {
          priority = 1;
        }
        return { clause: c, res, priority };
      })
      .filter(Boolean)
      .sort((a, b) => a.priority - b.priority || a.res.literals.length - b.res.literals.length);

    let bestPartial = {
      proved: false,
      chain: [],
      remaining: currentClause,
    };

    for (const cand of candidates) {
      if (cand.clause.literals.length > 1 && usedRuleIds.has(cand.clause.id)) {
        continue;
      }
      if (cand.res.literals.length === 0) {
        return {
          proved: true,
          chain: [
            {
              fromClause: currentClause,
              withClause: cand.clause,
              cancelled: cand.res.cancelled,
              resultLiterals: [],
              resultText: "Empty clause (□) — Contradiction",
            },
          ],
          remaining: null,
        };
      }

      const nextUsed = new Set(usedRuleIds);
      if (cand.clause.literals.length > 1) nextUsed.add(cand.clause.id);
      const nextClause = {
        id: `R${depth + 1}`,
        label: `Step ${depth + 1}`,
        literals: cand.res.literals,
        text: formatClause(cand.res.literals),
      };

      const sub = findResolutionPath(nextClause, nextUsed, depth + 1, maxDepth);
      const stepRec = {
        fromClause: currentClause,
        withClause: cand.clause,
        cancelled: cand.res.cancelled,
        resultLiterals: cand.res.literals,
        resultText: nextClause.text,
      };
      if (sub && sub.proved) {
        return {
          proved: true,
          chain: [stepRec, ...sub.chain],
          remaining: null,
        };
      }
      if (sub) {
        const subLen = sub.remaining.literals.length;
        if (subLen < bestPartial.remaining.literals.length || bestPartial.chain.length === 0) {
          bestPartial = {
            proved: false,
            chain: [stepRec, ...sub.chain],
            remaining: sub.remaining,
          };
        }
      }
    }

    return bestPartial;
  }

  const outcome = findResolutionPath(negatedClause, new Set(), 0, 10);
  const proved = Boolean(outcome && outcome.proved);

  // Build flat steps table and nested binary resolution tree (result below left & right clauses)
  const steps = [];
  let tree = {
    id: negatedClause.id,
    label: negatedClause.label,
    text: negatedClause.text,
    status: "NEGATED_QUERY",
    left: null,
    right: null,
    cancelled: null,
  };

  if (outcome && outcome.chain.length > 0) {
    outcome.chain.forEach((step, idx) => {
      const isLast = idx === outcome.chain.length - 1;
      const stepId = `Step ${idx + 1}`;
      steps.push({
        id: stepId,
        left: idx === 0 ? step.fromClause.id : `Step ${idx}`,
        right: step.withClause.id,
        rightLabel: step.withClause.label,
        rightText: step.withClause.text,
        cancelled: step.cancelled,
        result: step.resultText,
      });

      tree = {
        id: stepId,
        label: isLast && proved ? "Contradiction" : stepId,
        text: step.resultText,
        status: isLast ? (proved ? "EMPTY_CLAUSE" : "DEAD_END") : "RESOLVENT",
        cancelled: step.cancelled,
        left: tree,
        right: {
          id: step.withClause.id,
          label: step.withClause.label,
          text: step.withClause.text,
          status: step.withClause.label === "Fact" ? "FACT" : "RULE",
          left: null,
          right: null,
          cancelled: null,
        },
      };
    });
  } else {
    tree = {
      id: "No-Match",
      label: "Stuck (No Resolution)",
      text: `Cannot resolve ${negatedClause.text}`,
      status: "DEAD_END",
      cancelled: null,
      left: tree,
      right: null,
    };
  }

  // Filter displayed CNF list to only the clauses used in the proof (plus negated query)
  const usedIds = new Set([negatedClause.id]);
  if (outcome) {
    for (const s of outcome.chain) usedIds.add(s.withClause.id);
  }
  const relevantClauses = clauses.filter((c) => usedIds.has(c.id));

  const deadEndReason =
    !proved && outcome?.remaining
      ? `Remaining unresolvable clause: ${outcome.remaining.text}.`
      : "";

  return {
    proved,
    goal: termToString(effectiveGoal),
    clauses: relevantClauses.length ? relevantClauses : clauses,
    steps,
    tree,
    conclusion: proved
      ? `Empty clause (□) reached in ${steps.length} step(s): ${termToString(effectiveGoal)} is PROVED by contradiction.`
      : `Empty clause cannot be reached: ${termToString(effectiveGoal)} is NOT proved. ${deadEndReason}`.trim(),
  };
}
