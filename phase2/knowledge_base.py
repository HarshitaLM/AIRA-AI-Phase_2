"""Phase 2 Knowledge Base for AIRA (BCS515B: Artificial Intelligence, Modules 1 & 2).

Pure domain knowledge converted strictly from knowledge/knowledge.md into
First-Order Logic facts (tuples), 18 rules with variables (Rule dataclass),
and 18 study topic units.
Note: Marks, attendance, and grades are NOT covered (referred to faculty).
Zero external AI APIs.
"""

from dataclasses import dataclass
from typing import Any, List, Tuple


@dataclass(frozen=True)
class Rule:
    id: str
    module: str
    description: str
    head: Tuple[Any, ...]
    body: List[Tuple[Any, ...]]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "module": self.module,
            "description": self.description,
            "head": list(self.head),
            "body": [list(atom) for atom in self.body],
        }


BASE_FACTS: List[Tuple[Any, ...]] = [
    # Course metadata
    ("course", "BCS515B", "Artificial Intelligence"),
    ("semester", "BCS515B", "Semester V"),
    ("scheme", "BCS515B", "2022 Scheme VTU"),
    ("institution", "BCS515B", "RVITM Bengaluru"),
    ("faculty", "BCS515B", "Dr. Samatha R Swamy"),
    ("faculty", "BCS515B", "Prof. Avinash N Rao"),
    ("covers_module", "BCS515B", "Module 1"),
    ("covers_module", "BCS515B", "Module 2"),
    ("excluded_topic", "BCS515B", "marks"),
    ("excluded_topic", "BCS515B", "attendance"),
    ("excluded_topic", "BCS515B", "grades"),
    # Module 1: Intelligent Agents (properties & components)
    ("agent_type", "SimpleReflexAgent"),
    ("uses_only_current_percept", "SimpleReflexAgent"),
    ("ignores_history", "SimpleReflexAgent"),
    ("agent_type", "ModelBasedReflexAgent"),
    ("tracks_internal_state", "ModelBasedReflexAgent"),
    ("has_world_model", "ModelBasedReflexAgent"),
    ("agent_type", "GoalBasedAgent"),
    ("has_world_model", "GoalBasedAgent"),
    ("uses_explicit_goal", "GoalBasedAgent"),
    ("agent_type", "UtilityBasedAgent"),
    ("uses_utility_function", "UtilityBasedAgent"),
    ("handles_conflicting_goals", "UtilityBasedAgent"),
    ("agent_type", "LearningAgent"),
    ("has_component", "LearningAgent", "PerformanceElement"),
    ("has_component", "LearningAgent", "LearningElement"),
    ("has_component", "LearningAgent", "Critic"),
    ("has_component", "LearningAgent", "ProblemGenerator"),
    ("learns_from_experience", "LearningAgent"),
    # Module 1: Task Environments
    ("environment", "Crossword"),
    ("fully_observable", "Crossword"),
    ("single_agent", "Crossword"),
    ("deterministic", "Crossword"),
    ("static", "Crossword"),
    ("discrete", "Crossword"),
    ("environment", "AutomatedTaxi"),
    ("partially_observable", "AutomatedTaxi"),
    ("multi_agent", "AutomatedTaxi"),
    ("stochastic", "AutomatedTaxi"),
    ("dynamic", "AutomatedTaxi"),
    ("continuous", "AutomatedTaxi"),
    ("environment", "VacuumWorld2Sq"),
    ("fully_observable", "VacuumWorld2Sq"),
    ("deterministic", "VacuumWorld2Sq"),
    ("state_count", "VacuumWorld2Sq", 8),
    ("environment", "ChessWithClock"),
    ("fully_observable", "ChessWithClock"),
    ("multi_agent", "ChessWithClock"),
    ("deterministic", "ChessWithClock"),
    ("semidynamic", "ChessWithClock"),
    ("discrete", "ChessWithClock"),
    # Module 2: Uninformed Search Strategies
    ("search_strategy", "BFS"),
    ("uninformed", "BFS"),
    ("frontier_type", "BFS", "FIFO"),
    ("expands_shallowest", "BFS"),
    ("time_complexity", "BFS", "O(b^d)"),
    ("space_complexity", "BFS", "O(b^d)"),
    ("search_strategy", "DFS"),
    ("uninformed", "DFS"),
    ("frontier_type", "DFS", "LIFO"),
    ("expands_deepest", "DFS"),
    ("time_complexity", "DFS", "O(b^m)"),
    ("space_complexity", "DFS", "O(bm)"),
    ("search_strategy", "DLS"),
    ("uninformed", "DLS"),
    ("has_depth_limit", "DLS"),
    ("time_complexity", "DLS", "O(b^l)"),
    ("space_complexity", "DLS", "O(bl)"),
    ("search_strategy", "IDS"),
    ("uninformed", "IDS"),
    ("iterates_depth_limit", "IDS"),
    ("time_complexity", "IDS", "O(b^d)"),
    ("space_complexity", "IDS", "O(bd)"),
    ("search_strategy", "UCS"),
    ("uninformed", "UCS"),
    ("frontier_type", "UCS", "PriorityQueue_g"),
    ("expands_lowest_cost", "UCS"),
    ("goal_test_on_pop", "UCS"),
    ("search_strategy", "Bidirectional"),
    ("uninformed", "Bidirectional"),
    ("runs_forward_and_backward", "Bidirectional"),
    ("time_complexity", "Bidirectional", "O(b^(d/2))"),
    ("space_complexity", "Bidirectional", "O(b^(d/2))"),
    # Module 2: Search Problems from BCS515B notes
    ("problem", "RomaniaRoute"),
    ("finite_branching", "RomaniaRoute"),
    ("positive_step_costs", "RomaniaRoute"),
    ("varying_step_costs", "RomaniaRoute"),
    ("known_goal_state", "RomaniaRoute"),
    ("problem", "EightPuzzle"),
    ("finite_branching", "EightPuzzle"),
    ("equal_step_costs", "EightPuzzle"),
    ("positive_step_costs", "EightPuzzle"),
    ("reachable_states", "EightPuzzle", 181440),
    ("known_goal_state", "EightPuzzle"),
    ("problem", "EightQueens"),
    ("finite_branching", "EightQueens"),
    ("equal_step_costs", "EightQueens"),
    ("problem", "KnuthFour"),
    ("infinite_state_space", "KnuthFour"),
]

# 18 First-Order Logic Rules with variables (?x, ?e, ?s, ?p, ?q, ?f)
# Every single rule belongs strictly to BCS515B Modules 1 & 2.
FOL_RULES: List[Rule] = [
    # Module 1: Intelligent Agents & Task Environments
    Rule(
        id="R1",
        module="Module 1",
        description="If an agent uses only the current percept and the environment is fully observable, then the agent works reliably there.",
        head=("works_reliably", "?x", "?e"),
        body=[
            ("uses_only_current_percept", "?x"),
            ("fully_observable", "?e"),
        ],
    ),
    Rule(
        id="R2",
        module="Module 1",
        description="If an agent ignores percept history and the environment is only partially observable, then the agent risks getting stuck in infinite loops.",
        head=("risk_infinite_loop", "?x", "?e"),
        body=[
            ("ignores_history", "?x"),
            ("partially_observable", "?e"),
        ],
    ),
    Rule(
        id="R3",
        module="Module 1",
        description="If an agent tracks an internal state and the environment is partially observable, then the agent can handle partial observability.",
        head=("handles_partial_observability", "?x", "?e"),
        body=[
            ("tracks_internal_state", "?x"),
            ("partially_observable", "?e"),
        ],
    ),
    Rule(
        id="R4",
        module="Module 1",
        description="If an agent uses explicit goals and has a world model, then it stays flexible when goals change.",
        head=("goal_flexible", "?x"),
        body=[
            ("uses_explicit_goal", "?x"),
            ("has_world_model", "?x"),
        ],
    ),
    Rule(
        id="R5",
        module="Module 1",
        description="If an agent uses a utility function and handles conflicting goals, then it can rank competing paths.",
        head=("ranks_competing_paths", "?x"),
        body=[
            ("uses_utility_function", "?x"),
            ("handles_conflicting_goals", "?x"),
        ],
    ),
    Rule(
        id="R6",
        module="Module 1",
        description="If an agent learns from experience, then it gains autonomy even when prior knowledge is incomplete.",
        head=("gains_autonomy", "?x"),
        body=[("learns_from_experience", "?x")],
    ),
    Rule(
        id="R7",
        module="Module 1",
        description="If an environment is both stochastic (unpredictable) and dynamic (changes while thinking), then it requires online adaptation.",
        head=("requires_adaptation", "?e"),
        body=[
            ("stochastic", "?e"),
            ("dynamic", "?e"),
        ],
    ),
    # Module 2: Uninformed Search Properties
    Rule(
        id="R8",
        module="Module 2",
        description="If a search strategy expands the shallowest node first using a FIFO queue and the problem has finite branching, then it is complete on that problem.",
        head=("complete", "?s", "?p"),
        body=[
            ("expands_shallowest", "?s"),
            ("frontier_type", "?s", "FIFO"),
            ("finite_branching", "?p"),
        ],
    ),
    Rule(
        id="R9",
        module="Module 2",
        description="If a search strategy is complete on a problem, expands the shallowest nodes first, and every step has the same cost, then it is optimal on that problem.",
        head=("optimal", "?s", "?p"),
        body=[
            ("complete", "?s", "?p"),
            ("expands_shallowest", "?s"),
            ("equal_step_costs", "?p"),
        ],
    ),
    Rule(
        id="R10",
        module="Module 2",
        description="If a search strategy uses O(b^d) space, then it has high memory usage.",
        head=("high_memory_usage", "?s"),
        body=[("space_complexity", "?s", "O(b^d)")],
    ),
    Rule(
        id="R11",
        module="Module 2",
        description="If a search strategy uses a LIFO stack and the problem has an infinite state space, then it is incomplete on that problem.",
        head=("incomplete", "?s", "?p"),
        body=[
            ("frontier_type", "?s", "LIFO"),
            ("infinite_state_space", "?p"),
        ],
    ),
    Rule(
        id="R12",
        module="Module 2",
        description="If a search strategy uses O(bm) space, then it has low, linear memory usage.",
        head=("linear_memory", "?s"),
        body=[("space_complexity", "?s", "O(bm)")],
    ),
    Rule(
        id="R13",
        module="Module 2",
        description="If a search strategy repeatedly increases its depth limit and the problem has finite branching, then it is complete on that problem.",
        head=("complete", "?s", "?p"),
        body=[
            ("iterates_depth_limit", "?s"),
            ("finite_branching", "?p"),
        ],
    ),
    Rule(
        id="R14",
        module="Module 2",
        description="If a search strategy is complete on a problem and uses only O(bd) space, then it gives both completeness and low memory.",
        head=("complete_and_low_memory", "?s", "?p"),
        body=[
            ("complete", "?s", "?p"),
            ("space_complexity", "?s", "O(bd)"),
        ],
    ),
    Rule(
        id="R15",
        module="Module 2",
        description="If a search strategy always expands the lowest-cost path so far and all step costs are positive, then it is complete on that problem.",
        head=("complete", "?s", "?p"),
        body=[
            ("expands_lowest_cost", "?s"),
            ("positive_step_costs", "?p"),
        ],
    ),
    Rule(
        id="R16",
        module="Module 2",
        description="If a search strategy expands the lowest-cost path, checks for the goal when removing a node from the queue, and all step costs are positive, then it is optimal on that problem.",
        head=("optimal", "?s", "?p"),
        body=[
            ("expands_lowest_cost", "?s"),
            ("goal_test_on_pop", "?s"),
            ("positive_step_costs", "?p"),
        ],
    ),
    Rule(
        id="R17",
        module="Module 2",
        description="If a search strategy searches forward and backward at the same time and the goal state is known in advance, then it can be used on that problem.",
        head=("applicable_bidirectional", "?s", "?p"),
        body=[
            ("runs_forward_and_backward", "?s"),
            ("known_goal_state", "?p"),
        ],
    ),
    # Safety & Scope Policy (from AIRA's own course notes)
    Rule(
        id="R18",
        module="Safety & Scope",
        description="If a question asks about marks, attendance, or grades, refer the student to the course faculty.",
        head=("refer_to_faculty", "?q", "?f"),
        body=[
            ("excluded_topic", "BCS515B", "?q"),
            ("faculty", "BCS515B", "?f"),
        ],
    ),
]

# Curated Topic Study Units extracted strictly from knowledge/knowledge.md
TOPIC_UNITS: List[dict] = [
    {
        "id": "course_info",
        "title": "BCS515B Course Information",
        "module": "Course Info",
        "keywords": ["course", "bcs515b", "syllabus", "rvitm", "faculty", "professor", "samatha", "avinash", "semester", "vtu"],
        "summary": "BCS515B is Artificial Intelligence (Semester V, 2022 Scheme, VTU) in the Department of Information Science and Engineering at RV Institute of Technology and Management (RVITM), Bengaluru. Notes cover Module 1 (Introduction to AI & Intelligent Agents) and Module 2 (Problem-Solving & Uninformed Search).",
        "example": "You can ask me about PEAS descriptions, types of agents, problem formulation, or compare BFS, DFS, IDS, and UCS.",
        "practiceQuestion": "Which two modules of BCS515B are covered in these tutor notes?",
        "source": "Course Notes, Header (Prof. Samatha R Swamy & Prof. Avinash N Rao)",
    },
    {
        "id": "what_is_ai",
        "title": "What is AI & Four Approaches",
        "module": "Module 1",
        "keywords": ["what is ai", "artificial intelligence", "four approaches", "turing test", "cognitive modeling", "laws of thought", "acting humanly", "thinking humanly", "thinking rationally", "acting rationally"],
        "summary": "AI builds machines that act intelligently and studies how intelligence works. Definitions fall along two axes (thinking vs acting, human-like vs rational): (1) Acting humanly (Turing Test: NLP, knowledge representation, reasoning, ML; Total Turing Test adds vision and robotics), (2) Thinking humanly (cognitive modeling, e.g. Newell & Simon's GPS), (3) Thinking rationally (Aristotle's syllogisms & formal logic), and (4) Acting rationally (rational agent approach — preferred because rationality is mathematically well-defined).",
        "example": "In the Turing Test, a human interrogator exchanges typed messages with a human and a machine; if the interrogator cannot tell them apart, the machine passes.",
        "practiceQuestion": "Why is the rational-agent approach preferred over the laws-of-thought approach in AI?",
        "source": "Module 1 Class Notes; Russell & Norvig, AIMA Ch. 1",
    },
    {
        "id": "applications_ai",
        "title": "Applications of AI",
        "module": "Module 1",
        "keywords": ["applications", "stanley", "darpa", "deep blue", "dart", "roomba", "remote agent", "spam", "speech recognition"],
        "summary": "Real-world AI applications in the notes include robotic vehicles (STANLEY winning the 2005 DARPA Grand Challenge), speech recognition, autonomous planning (NASA's Remote Agent), game playing (IBM Deep Blue beating Kasparov), spam filtering, logistics planning (DART), robotics (Roomba), and machine translation.",
        "example": "NASA's Remote Agent planned and scheduled spacecraft operations autonomously without step-by-step human commands.",
        "practiceQuestion": "Which autonomous car mentioned in Module 1 won the 2005 DARPA Grand Challenge?",
        "source": "Module 1 Class Notes; AIMA Ch. 1",
    },
    {
        "id": "agent_percept",
        "title": "Agent, Environment, Percept & Agent Function",
        "module": "Module 1",
        "keywords": ["agent", "environment", "percept", "percept sequence", "sensors", "actuators", "agent function", "agent program", "vacuum"],
        "summary": "An agent perceives its environment through sensors and acts upon it through actuators. A percept is the sensor input at one instant, while a percept sequence is the complete history of percepts. The agent function is the abstract mathematical mapping from percept sequences to actions, whereas the agent program is the concrete code implementing it.",
        "example": "In the 2-square vacuum-cleaner world (A and B), sensors detect location and dirt; actions are Left, Right, Suck, and NoOp. Rule: if dirty then Suck, else move to the other square.",
        "practiceQuestion": "What is the difference between an agent function and an agent program?",
        "source": "Module 1 Class Notes; AIMA Ch. 2",
    },
    {
        "id": "rationality_autonomy",
        "title": "Rationality, Performance Measure & Autonomy",
        "module": "Module 1",
        "keywords": ["rational", "rationality", "performance measure", "omniscience", "autonomy", "learning", "information gathering"],
        "summary": "A rational agent chooses the action expected to maximize its performance measure given four things: (1) performance measure, (2) prior knowledge, (3) available actions, and (4) percept sequence so far. Unlike omniscience (knowing actual outcomes, which is impossible), rationality maximizes expected performance and includes information gathering and learning for autonomy.",
        "example": "Rewarding a vacuum agent for dirt collected is bad because it could dump dirt and clean it again; awarding 1 point per clean square per time step aligns with what we actually want.",
        "practiceQuestion": "Name the four factors that determine whether an agent's action is rational at a given moment.",
        "source": "Module 1 Class Notes; AIMA Ch. 2",
    },
    {
        "id": "peas",
        "title": "PEAS Description of a Task Environment",
        "module": "Module 1",
        "keywords": ["peas", "performance", "actuators", "sensors", "automated taxi", "task environment"],
        "summary": "PEAS stands for Performance measure, Environment, Actuators, and Sensors — the four components used to specify any task environment before designing an agent.",
        "example": "For an automated taxi: Performance = safe, fast, legal, comfortable, profitable; Environment = roads, traffic, pedestrians, weather; Actuators = steering, accelerator, brakes, display; Sensors = cameras, sonar, GPS, speedometer.",
        "practiceQuestion": "How would you write a PEAS description for a medical diagnosis system?",
        "source": "Module 1 Class Notes; AIMA Ch. 2",
    },
    {
        "id": "environment_properties",
        "title": "Properties of Task Environments",
        "module": "Module 1",
        "keywords": ["properties", "observable", "partially observable", "deterministic", "stochastic", "episodic", "sequential", "static", "dynamic", "semidynamic", "discrete", "continuous", "single agent", "multiagent", "known", "unknown"],
        "summary": "Task environments are classified along 7 dimensions: (1) Fully vs Partially observable, (2) Single-agent vs Multi-agent (cooperative/competitive), (3) Deterministic vs Stochastic (nondeterministic omits probabilities), (4) Episodic vs Sequential, (5) Static vs Dynamic (semidynamic if only score changes with time), (6) Discrete vs Continuous, and (7) Known vs Unknown.",
        "example": "A crossword puzzle is fully observable, single-agent, deterministic, sequential, static, and discrete. Automated taxi driving is partially observable, multi-agent, stochastic, sequential, dynamic, and continuous.",
        "practiceQuestion": "Why is chess with a clock classified as semidynamic rather than static or dynamic?",
        "source": "Module 1 Class Notes; AIMA Ch. 2",
    },
    {
        "id": "agent_types",
        "title": "Types of Agent Programs",
        "module": "Module 1",
        "keywords": ["agent types", "simple reflex", "model-based", "goal-based", "utility-based", "learning agent", "table-driven", "critic", "problem generator", "update-state"],
        "summary": "Table-driven agents fail because lookup tables grow astronomically. The four core agent programs are: (1) Simple reflex (condition-action rules on current percept only; fails in partially observable worlds), (2) Model-based reflex (maintains internal state via UPDATE-STATE + world model), (3) Goal-based (uses goal info + search/planning; flexible), and (4) Utility-based (scores outcomes via a utility function to handle tradeoffs & uncertainty). A Learning agent adds Performance element, Learning element, Critic, and Problem generator.",
        "example": "If the car ahead brakes, a simple reflex taxi brakes immediately; a goal-based taxi needs its destination at a junction to pick left or right; a utility-based taxi trades off speed vs safety.",
        "practiceQuestion": "Which component of a learning agent suggests exploratory actions to gain new experience?",
        "source": "Module 1 Class Notes; AIMA Ch. 2",
    },
    {
        "id": "state_representations",
        "title": "Atomic, Factored & Structured State Representations",
        "module": "Module 1",
        "keywords": ["atomic", "factored", "structured", "state representation", "represent the world"],
        "summary": "Agent components represent states in three ways of increasing expressiveness: (1) Atomic — indivisible black boxes (e.g., city names; used in search and MDPs), (2) Factored — sets of variables/values (e.g., GPS + fuel; used in CSPs, Bayes nets, ML), and (3) Structured — explicit objects and relationships (used in first-order logic, relational DBs, NLP).",
        "example": "In Romania route finding, state In(Arad) is atomic; in an automated taxi, (GPS=x, Fuel=40%) is factored; 'Truck1 is blocking Lane2' is structured.",
        "practiceQuestion": "Which state representation is used by uninformed search algorithms like BFS and DFS?",
        "source": "Module 1 Class Notes; AIMA Ch. 2",
    },
    {
        "id": "problem_formulation",
        "title": "Problem-Solving Agent & Five Problem Components",
        "module": "Module 2",
        "keywords": ["problem-solving", "well-defined", "five components", "initial state", "transition model", "goal test", "path cost", "abstraction", "arad", "bucharest", "romania", "formulate"],
        "summary": "A problem-solving agent follows 'formulate, search, execute'. A well-defined problem has 5 components: (1) Initial state (e.g., In(Arad)), (2) Actions(s), (3) Transition model RESULT(s, a), (4) Goal test, and (5) Path cost (sum of step costs c(s, a, s')). Abstraction removes unnecessary details while staying valid and useful.",
        "example": "In the 8-puzzle: states = tile positions + blank (181,440 reachable); actions = move blank Left/Right/Up/Down; goal test = target tile order; path cost = 1 per move.",
        "practiceQuestion": "What are the 5 formal components of a well-defined search problem?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
    {
        "id": "toy_real_problems",
        "title": "Toy Problems vs Real-World Problems",
        "module": "Module 2",
        "keywords": ["toy problem", "real-world", "8-puzzle", "8-queens", "knuth", "tsp", "traveling salesperson", "vacuum world formulation"],
        "summary": "Toy problems have concise exact specs to benchmark algorithms: Vacuum world (n * 2^n states; 8 states for 2 squares), 8-puzzle (181,440 reachable states, NP-complete), 8-queens (incremental without conflicts reduces space from 1.8x10^14 to 2,057 states), and Knuth's toy problem (starting from 4 using factorial, sqrt, floor -> infinite state space). Real-world problems include airline travel, touring, TSP (NP-hard), and continuous robot navigation.",
        "example": "In 8-queens, restricting placement to one queen per leftmost column on non-attacked squares shrinks the search space from 1.8x10^14 down to 2,057 states.",
        "practiceQuestion": "How many states exist in a 2-square vacuum world problem formulation?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
    {
        "id": "search_tree_frontier",
        "title": "Search Tree, Frontier, Explored Set & Performance Criteria",
        "module": "Module 2",
        "keywords": ["search tree", "frontier", "explored set", "closed list", "graph-search", "tree-search", "node", "completeness", "optimality", "branching factor", "complexity"],
        "summary": "Expanding a node generates successors from legal actions. The frontier is the queue of generated but unexpanded nodes; adding an explored set (closed list) turns TREE-SEARCH into GRAPH-SEARCH to avoid redundant paths. Each node stores STATE, PARENT, ACTION, and PATH-COST g(n). Performance is measured by Completeness, Optimality, Time complexity, and Space complexity using branching factor b, shallowest goal depth d, and max path length m.",
        "example": "Unlike a state (a world configuration), a search node is bookkeeping data; two different search tree nodes can hold the same state if reached via different paths.",
        "practiceQuestion": "What is the difference between TREE-SEARCH and GRAPH-SEARCH?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
    {
        "id": "bfs",
        "title": "Breadth-First Search (BFS)",
        "module": "Module 2",
        "keywords": ["bfs", "breadth-first", "breadth first", "fifo", "shallowest"],
        "summary": "BFS expands the root, then all depth-1 nodes, then depth-2, using a FIFO queue frontier and applying the goal test on generation. It is complete (for finite b) and optimal when all step costs are equal. Time complexity is O(b^d) and space complexity is O(b^d). Its main drawback is high memory consumption rather than time.",
        "example": "In an unweighted maze, BFS checks all 1-step paths, then 2-step paths, guaranteeing the path with the fewest steps.",
        "practiceQuestion": "Why is memory usually a bigger bottleneck than time in Breadth-First Search?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
    {
        "id": "dfs_dls",
        "title": "Depth-First Search (DFS) & Depth-Limited Search (DLS)",
        "module": "Module 2",
        "keywords": ["dfs", "depth-first", "depth first", "lifo", "stack", "dls", "depth-limited", "depth limited", "cutoff"],
        "summary": "DFS always expands the deepest node using a LIFO stack frontier. It uses very little memory O(bm) and takes time O(b^m), but is neither complete (can loop in infinite paths) nor optimal. Depth-Limited Search (DLS) fixes infinite paths with a depth limit l (Time O(b^l), Space O(bl)), distinguishing 'failure' (no solution) from 'cutoff' (none within limit l), though incomplete if l < d.",
        "example": "With b=10 and m=12, DFS stores only O(bm) = ~120 nodes instead of billions in BFS, making it memory-light.",
        "practiceQuestion": "What are the two kinds of failure a Depth-Limited Search can return?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
    {
        "id": "ids",
        "title": "Iterative Deepening Depth-First Search (IDS)",
        "module": "Module 2",
        "keywords": ["ids", "iddfs", "iterative deepening"],
        "summary": "IDS runs Depth-Limited Search repeatedly with limits l = 0, 1, 2, ... until the goal is found at depth d. It combines the completeness of BFS (with finite b) and the low memory O(bd) of DFS! It is optimal when path cost is non-decreasing with depth, with Time O(b^d) — re-generating top nodes adds only ~11% overhead (123,450 vs 111,110 nodes for b=10, d=5).",
        "example": "IDS explores depth 0, then restarts up to depth 1, then depth 2, finding a depth-3 goal without ever storing an entire level in memory.",
        "practiceQuestion": "Why does Iterative Deepening Search have O(b^d) time despite repeating earlier depths?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
    {
        "id": "ucs",
        "title": "Uniform-Cost Search (UCS)",
        "module": "Module 2",
        "keywords": ["ucs", "uniform-cost", "uniform cost", "priority queue", "sibiu", "pitesti", "fagaras", "path cost"],
        "summary": "UCS expands the node with the lowest cumulative path cost g(n) using a priority queue. Two key differences from BFS: (1) the goal test runs when a node is popped for expansion (not when generated), and (2) if a cheaper path to a frontier node is found, it replaces the costlier one. It is complete and optimal whenever all step costs are positive.",
        "example": "From Sibiu to Bucharest, the route via Fagaras costs 310, while via Rimnicu Vilcea and Pitesti costs 278 — UCS holds off on Fagaras and picks the 278-cost route.",
        "practiceQuestion": "Why does Uniform-Cost Search apply the goal test when popping a node instead of when generating it?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
    {
        "id": "bidirectional",
        "title": "Bidirectional Search",
        "module": "Module 2",
        "keywords": ["bidirectional", "forward and backward", "meet in the middle"],
        "summary": "Bidirectional search runs two simultaneous searches: forward from the initial state and backward from the goal state, stopping when the two frontiers meet. Time and space drop dramatically to O(b^(d/2)). However, it is hard to implement and requires the goal state to be known in advance.",
        "example": "If b=10 and d=6, single-direction BFS checks ~1,000,000 nodes, whereas bidirectional search checks ~2 x 1,000 = 2,000 nodes.",
        "practiceQuestion": "What requirement on the goal makes Bidirectional Search inapplicable to some problems like 8-queens?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
    {
        "id": "uninformed_comparison",
        "title": "Comparison of Uninformed Search Strategies",
        "module": "Module 2",
        "keywords": ["compare", "comparison", "summary", "table", "which search", "uninformed search"],
        "summary": "Side-by-side comparison:\n• BFS: Complete (finite b), Optimal (equal costs), Time O(b^d), Space O(b^d)\n• UCS: Complete (step cost > 0), Optimal, Time/Space depend on path costs\n• DFS: Not complete, Not optimal, Time O(b^m), Space O(bm)\n• DLS: Incomplete if l < d, Not optimal, Time O(b^l), Space O(bl)\n• IDS: Complete (finite b), Optimal (non-decreasing cost), Time O(b^d), Space O(bd)\n• Bidirectional: Time O(b^(d/2)), Space O(b^(d/2))",
        "example": "Rule of thumb: BFS is safest for shallow equal-cost paths, DFS saves memory, IDS gives both completeness & low memory, and UCS handles varying step costs.",
        "practiceQuestion": "Which uninformed search strategy is both complete (finite b) and uses only O(bd) space?",
        "source": "Module 2 Class Notes; AIMA Ch. 3",
    },
]


if __name__ == "__main__":
    print(
        f"AIRA BCS515B Knowledge Base loaded: "
        f"{len(FOL_RULES)} FOL rules, {len(BASE_FACTS)} base facts, {len(TOPIC_UNITS)} topic units."
    )
