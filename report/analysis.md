# Classical Planning: Air Cargo Experiments

Udacity AI Nanodegree (nd898), Project 2: Build a Forward-Planning Agent.

All 11 search configurations were run on air cargo problems 1 and 2, and all 11 were attempted on problems 3 and 4 with a limit of 45 minutes per run. On problem 4, A\* with `h_pg_maxlevel` and with `h_pg_setlevel` did not finish within that limit. Every other run completed, so problems 3 and 4 have three uninformed searches, four greedy best-first heuristics and at least two A\* heuristics (`h_unmet_goals`, `h_pg_levelsum`), more than the required one, two and two.

**Setup.** The runs used `run_search.py` unchanged, called once per problem and search by `experiments/run_experiments.py` (raw output in `experiments/raw/`, metrics in `experiments/results.csv`). The interpreter was CPython 3.9.6 on an Apple-silicon Mac. Three runs executed in parallel, and the machine was shared with other workloads, so absolute times are noisy (expect roughly ±30 %). Node counts and plan lengths are deterministic. The number of actions in the domain is 20, 72, 88 and 104 for problems 1 to 4.

## 1. Node expansions vs. number of actions

{{CHART_EXPANSIONS}}

{{TABLE_EXPANSIONS}}

**Discussion.** The uninformed searches grow exponentially with domain size. Breadth-first search expands 43 nodes on P1 (20 actions), 3,343 on P2, 14,663 on P3 and 99,736 on P4 (104 actions): a 5× larger domain costs about 2,300× more expansions. Uniform cost search behaves the same way and is slightly worse (113,339 on P4), because with unit action costs it is breadth-first search with a priority queue. Depth-first graph search expands relatively few nodes on P1–P3, but only because it stops at the first goal it finds. On P4 it still needed 25,174 expansions.

Heuristics change the growth rate dramatically. Greedy best-first search with any of the four heuristics stays between 6 and 107 expansions on every problem, nearly flat as the domain grows. A\* sits in between. `h_unmet_goals` reduces the BFS expansions by at most a factor of about 3 (34,330 vs. 99,736 on P4), and on P1 not at all (50 vs. 43). The planning-graph heuristic `h_pg_levelsum` cuts them by almost two orders of magnitude (1,208 on P4, 83× fewer). Among the A\* heuristics, `h_pg_levelsum` is the most informed. `h_pg_setlevel` (3,423 on P3) and `h_pg_maxlevel` (9,580 on P3) are admissible but much weaker, so they expand more nodes.

## 2. Search time vs. number of actions

{{CHART_TIME}}

{{TABLE_TIME}}

**Discussion.** Time combines the number of expansions with the cost of evaluating the heuristic once per node, and the two trends pull in opposite directions. `h_unmet_goals` is almost free to compute, so greedy search with it is the fastest configuration on every problem: 0.013 s on P4. The planning-graph heuristics build a planning graph with mutexes for every node, and this cost grows with the number of actions. One evaluation of `h_pg_setlevel` is so expensive that greedy search with it is the slowest greedy variant (84 s on P4), even though it expands only 107 nodes. For A\*, the cost multiplies with the expansion count. A\* with `h_pg_levelsum` took 236 s on P4, slower than breadth-first search (20 s) despite 80× fewer expansions. A\* with `h_pg_maxlevel` or `h_pg_setlevel` needed 18 and 29 minutes on P3 and did not finish within 45 minutes on P4. Uninformed search times grow exponentially with the node counts: BFS took 0.002 s, 0.9 s, 5 s and 20 s on P1 to P4, and depth-first search took 903 s on P4, because its 24,132-step plan is very expensive to build and check.

## 3. Plan length (optimality)

{{CHART_PLAN}}

{{TABLE_PLAN}}

**Discussion.** The optimal plan lengths are 6, 9, 12 and 14 actions. Breadth-first and uniform cost search always return them, because all actions cost 1. So do A\* with the admissible heuristics `h_unmet_goals`, `h_pg_maxlevel` and `h_pg_setlevel`, on every problem they finished. A\* with `h_pg_levelsum` is optimal on P1–P3 but returns 15 actions on P4. This is expected: level-sum assumes subgoal independence, adds up level costs and can overestimate, so it is not admissible. Greedy best-first search ignores the path cost, so its plans get worse as problems grow. Greedy search is optimal on P1 and P2, but on P3 it returns 13–17 actions, and on P4 17–23 actions against the optimal 14. Depth-first search returns absurd plans that grow with the size of the domain: 20, 619, 392 and 24,132 actions.

## 4. Questions

**Which algorithm or algorithms would be most appropriate for planning in a very restricted domain (i.e., one that has only a few actions) that needs to operate in real time?**
Greedy best-first search with the `h_unmet_goals` heuristic. On P1 (20 actions) it finished in about 1 ms with 7 expansions and still found the optimal 6-step plan. With so few actions, breadth-first search is also practical (2 ms, 43 expansions) and guarantees an optimal plan. The planning-graph heuristics are too expensive per node for real-time use, even in tiny domains (36–583 ms on P1).

**Which algorithm or algorithms would be most appropriate for planning in very large domains (e.g., planning delivery routes for all UPS drivers in the U.S. on a given day)?**
Greedy best-first search with a cheap heuristic such as `h_unmet_goals`. Its expansion count stayed almost flat (7 → 29 from P1 to P4), and it ran in milliseconds, while every uninformed search and every A\* variant grew exponentially. The plans are not optimal (18 instead of 14 actions on P4), but in a domain of that size an optimal plan is out of reach anyway. A good plan found quickly, possibly improved afterwards with local search, is the practical choice. If plan quality matters more and some time is available, greedy search with `h_pg_levelsum` found shorter plans with fewer expansions (17 actions on P4 in 4 s).

**Which algorithm or algorithms would be most appropriate for planning problems where it is important to find only optimal plans?**
A\* with an admissible heuristic. In these experiments `h_unmet_goals` was the best trade-off: optimal on all four problems and fast (12 s on P4), because it is admissible when every action achieves at most one goal literal, as in air cargo, where each Unload achieves exactly one goal. `h_pg_setlevel` and `h_pg_maxlevel` are also admissible and need far fewer expansions per problem than BFS, but the planning-graph cost makes them impractical beyond P3. Breadth-first and uniform cost search are also optimal for unit-cost actions but scale worst in memory and expansions. `h_pg_levelsum` should not be used when optimality is required: it returned a 15-step plan on P4, where the optimum is 14.
