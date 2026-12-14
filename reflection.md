# Reflection: strengths and limitations of the agentic workflow

This reflection is based on the runs captured in `starter/phase_1/outputs/` and `starter/phase_2/outputs/`. All runs went through the local Codex proxy described in the README.

## Strengths

- **Reusable building blocks.** The workflow script contains no product-specific logic beyond the spec file and the role definitions. The same seven agent classes ran the phase-1 toy tests (capitals, Rome, eggs) and the Email Router plan.
- **The plan adapts to the request.** With the starter prompt ("complete project plan … user stories, product features, and engineering tasks"), the action planner produced 5 steps covering stories, features, tasks and a final assembly/coverage check. With "Define only the key features for the Email Router product", it produced only 2 steps: identify the user stories, then group them into features. The planner's knowledge says features are built from stories, so it kept the stories step but dropped all engineering work. That run made 5 chat calls and took 89 s, against 11 calls and 264 s for the full plan. Its consolidated plan reports "(no step of this workflow was routed to this role)" for engineering tasks instead of inventing any.
- **Quality gates per role.** Each team's output passes an evaluator with explicit criteria before it enters the plan. In phase 1 the evaluator turned "Dear students, … the capital of France is London." into the requested bare city name. The deterministic structure check gives a second, non-LLM opinion on the final plan. The full run scored stories 20/20, feature blocks 14/14 and task blocks 41/41.
- **Traceability.** Every step prints its routing scores, every evaluator verdict and every correction. The final plan labels which step produced each entry, so a TPM can see where each part came from.

## Limitations

- **Routing on short step text with small embeddings is fragile.** In the full run, step 1 ("Review the Email Router product specification to identify the functionality it describes") matched no role well and went to the Program Manager with a similarity of only 0.155. The assembly step went to the Development Engineer, which produced a second, revised task list. Neither choice is wrong, but the plan ends up with two feature lists and two task lists that a human has to reconcile. In phase 1, the starter's math description lost to "Answer a question about Texas" until it was reworded. The 384-dimensional MiniLM embeddings make this worse than OpenAI embeddings would, but the root cause is the design: routing has no threshold and no "none of these" option.
- **Workers know nothing they are not told.** The provided Program Manager and Dev Engineer knowledge only says *how* features and tasks are defined. In the first run, without shared context, the Program Manager first asked for user stories. After the evaluator's correction it produced features for an imagined "task management app", and the evaluator accepted them because they had the right fields. The evaluators check form, not grounding. The fix in this repo is to share the spec, the accepted user stories and an output template with those workers.
- **Format can pass while missing the intended structure.** Before the output template was added, the evaluator accepted markdown tables and "**Feature Name** — …" bullets as meeting the "Feature Name: …" structure. An LLM judge interprets criteria loosely, so a deterministic check is a useful complement.
- **One user story slipped through in an earlier run.** "As an IT administrator, I want to use feedback … to improve model performance over time." has no "so that" clause, yet the evaluator answered "Yes". The regex structure check caught it (20/21).
- **No determinism.** The proxy ignores `temperature=0`, so step lists, routes and iteration counts change between runs.

## Proposed improvement: dependency-aware orchestration with a routing threshold

Replace the flat "for each step: route" loop with a small orchestrator:

1. The action planner returns steps tagged with the artifact they produce (stories, features or tasks) and the artifacts they depend on.
2. The router accepts a step only if its best similarity is above a threshold, for example 0.3 for MiniLM, and the margin over the runner-up is clear. Otherwise it falls back to an LLM classifier, or to a "TPM/assembler" role that merges existing artifacts instead of regenerating them.
3. Artifacts are stored by type, so a "group stories into features" step automatically receives the accepted stories as input. The assembly step then merges and de-duplicates instead of producing a second task list.

This would remove the duplicate sections seen in the full run. It would make the context sharing explicit instead of a hand-written helper, and it would keep weak routes (such as the 0.155 match above) from silently deciding who does the work.
