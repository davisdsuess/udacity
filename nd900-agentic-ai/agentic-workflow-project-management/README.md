# AI-Powered Agentic Workflow for Project Management

Udacity Agentic AI Nanodegree (nd900), course 2 project. The repo contains:

1. **Phase 1, the agentic toolkit.** A reusable agent library (`workflow_agents/base_agents.py`) with seven agent classes, and one test script per agent.
2. **Phase 2, the project-management workflow.** `agentic_workflow.py` turns a TPM request plus a product spec into a project plan. The pilot input is InnovateNext's *Email Router* spec. An action-planning agent breaks the request into steps. A routing agent sends each step to a Product Manager, Program Manager or Development Engineer team. Each team is a knowledge-augmented worker paired with an evaluation agent. The script ends by printing one consolidated plan with user stories, product features and engineering tasks.

The first commit is the unchanged Udacity starter code. Everything after it is my solution.

## Repository layout

```
starter/
├── phase_1/
│   ├── workflow_agents/base_agents.py     # the agent library (6 implemented + RAG agent provided)
│   ├── direct_prompt_agent.py ... action_planning_agent.py   # 7 test scripts
│   └── outputs/<script>_output.txt        # captured terminal output of each test script
└── phase_2/
    ├── workflow_agents/base_agents.py     # identical copy of the phase 1 library
    ├── agentic_workflow.py                # the workflow
    ├── Product-Spec-Email-Router.txt
    └── outputs/
        ├── workflow_output.txt                    # run with the starter's workflow_prompt (rubric evidence)
        └── workflow_output_features_only.txt      # "stand out": run with a different TPM prompt
tools/
├── codex_proxy.py          # local OpenAI-compatible endpoint (see "LLM backend")
└── run_phase1_tests.sh     # runs the 7 test scripts and writes phase_1/outputs/
reflection.md               # strengths, limitations, one proposed improvement
```

`starter/phase_2/workflow_agents/base_agents.py` is a byte-identical copy of the phase 1 file, as the project instructions require. `cmp` confirms it.

## How to run

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env            # then choose a backend, see below
```

**Option A: real OpenAI or Vocareum key.** In `.env`, set `OPENAI_API_KEY` and `OPENAI_BASE_URL`. Use `https://api.openai.com/v1` for OpenAI or `https://openai.vocareum.com/v1` for Vocareum. If `OPENAI_BASE_URL` is not set, the agents fall back to the Vocareum URL, which is what the starter hard-coded.

**Option B: the local Codex proxy, which is how this repo was run.**

```bash
uv pip install --python .venv/bin/python sentence-transformers    # embeddings for the proxy
CODEX_MAX_PARALLEL=2 .venv/bin/python tools/codex_proxy.py --port 8792 &
# .env: OPENAI_API_KEY=codex-local-placeholder, OPENAI_BASE_URL=http://127.0.0.1:8792/v1
```

Then:

```bash
tools/run_phase1_tests.sh                       # all 7 phase-1 tests -> starter/phase_1/outputs/
cd starter/phase_2 && ../../.venv/bin/python agentic_workflow.py
../../.venv/bin/python agentic_workflow.py --prompt "Define only the key features for the Email Router product."
```

`load_dotenv()` searches upward from the script, so one `.env` in the repo root works for both phases.

## How the rubric is met

| Rubric point | Where / how |
|---|---|
| Six agent classes with `__init__` and a primary method | `base_agents.py`: `DirectPromptAgent.respond`, `AugmentedPromptAgent.respond`, `KnowledgeAugmentedPromptAgent.respond`, `EvaluationAgent.evaluate` (returns a dict), `RoutingAgent.route`, `ActionPlanningAgent.extract_steps_from_prompt` (returns a list) |
| `gpt-4.1-mini`, `text-embedding-3-large`, key passed in, `temperature=0` for evaluation | `CHAT_MODEL` and `EMBEDDING_MODEL` constants. The key is always a constructor argument, and the module reads no key from the environment. Both evaluator calls (judging and correction instructions) use `temperature=0`. |
| Prompt design per agent | Direct: user message only. Augmented: persona system prompt plus "forget all previous context". Knowledge-augmented: the exact three required sentences. Evaluation: loop up to `max_interactions` that judges, writes instructions and refines. Routing: cosine similarity of embeddings, picks the best agent and calls its `func`. Action planning: the required system prompt, with the reply cleaned into a list of steps. |
| One test script per agent that imports, instantiates, calls and prints | `starter/phase_1/*.py` (7 scripts, starter file names kept) |
| Evidence of test runs, with the knowledge-source and persona statements | `starter/phase_1/outputs/*_output.txt` holds real captured output. The direct script prints its knowledge source. The augmented script prints and comments on knowledge source and persona impact. The knowledge-augmented script prints a check that the answer uses the provided knowledge (London). |
| Workflow setup: imports, key from env, `product_spec` loaded | `agentic_workflow.py` TODOs 1–3 |
| Agent instantiation: action planner, the three knowledge agents, `knowledge_product_manager + product_spec` | TODOs 4–6, plus the Program Manager and Dev Engineer instantiation |
| Three evaluation agents with the exact personas and criteria | TODOs 7–9 (criteria strings copied verbatim) |
| Routing agent with `name`/`description`/`func` routes | TODO 10 |
| Support functions call `evaluate(step)` and return `final_response` | TODO 11. They do not call `respond()` first. |
| Workflow loop: print step, `route()`, append to `completed_steps`, print result, then one consolidated plan | TODO 12/13. The plan has labelled sections *User Stories*, *Product Features* and *Engineering Tasks*, grouped by the role that produced each step. |
| Final structured output for the Email Router | `starter/phase_2/outputs/workflow_output.txt` (see Results) |
| Readable, commented, modular code | Docstrings on every class and function. The workflow is ordered setup → agents → routing → support functions → helpers → main. |

**Stand-out suggestions implemented:**

- Error handling and logging in the workflow. `route_with_retry` makes 3 attempts with backoff, then records a failure note and lets the workflow continue.
- A deterministic structure score for the final plan. `structure_report` uses regexes to count well-formed stories, features and tasks. It complements the LLM evaluators.
- A second TPM prompt run through `--prompt` (features only).
- `reflection.md`.

## Results

These numbers come from the committed output files, produced on 2026-12-14 through the proxy.

**Phase 1 tests** (`starter/phase_1/outputs/`):

- Direct prompt agent: "The capital of France is Paris." The answer comes from general model knowledge.
- Augmented prompt agent: "Dear students, the capital of France is Paris." The persona changed the form of the answer but not the fact.
- Knowledge-augmented prompt agent: answered London, following the provided (deliberately false) knowledge. The script's check prints `True`.
- RAG agent: "Crosscurrents … explores the intersection of science, culture, and ethics …", retrieved from the best-matching chunk.
- Evaluation agent: the worker first answered with a full sentence. The evaluator rejected it and sent correction instructions, and the second answer `London` was accepted (2 iterations). An earlier run of the same script needed 5 iterations, because the proxy ignores `temperature` and runs vary.
- Routing agent: Rome, Texas → texas agent (similarity 0.477); Rome, Italy → europe agent (0.299); "One story takes 2 days, and there are 20 stories" → math agent (0.163), which answered "20 × 2 = 40 days".
- Action planning agent: extracted exactly the 8 scrambled-egg steps from its knowledge.

**Phase 2 workflow** (`starter/phase_2/outputs/workflow_output.txt`, 264 s, starter `workflow_prompt`):

- The action planner produced 5 steps: review the spec, write stories, group stories into features, define tasks, and assemble/verify the plan.
- Routing: step 1 → Program Manager (weak match, 0.155); step 2 → Product Manager (0.617); step 3 → Program Manager (0.820); step 4 → Development Engineer (0.796); step 5 → Development Engineer (0.725).
- Every step was accepted by its evaluation agent in the first interaction.
- The consolidated plan has 20 user stories across 4 personas and 8 + 6 features (from steps 1 and 3). It has 20 engineering tasks from step 4 and a revised set of 21 from step 5, which re-checks coverage. Every task quotes the user story it implements.
- Structure check printed by the script: stories 20/20, feature blocks 14/14, task blocks 41/41.
- When more than one step fed a section, the plan labels each entry with its source step.

**Different prompt** (`workflow_output_features_only.txt`, 89 s): for "Define only the key features for the Email Router product." the planner produced only 2 steps (identify user stories → Product Manager 0.589; group them into key features → Program Manager 0.675). The plan has 13 stories and 6 features, and its engineering-tasks section says no step was routed to that role. Structure check: 13/13 stories, 6/6 features. `reflection.md` discusses this run.

## Deviations from the starter and why

- **Configurable endpoint.** Every `OpenAI(...)` call now goes through `create_openai_client(api_key)`. It uses `OPENAI_BASE_URL` if set and otherwise the original Vocareum URL. The key is still passed into every agent.
- **Evaluation agent.** The correction-instruction call also tells the evaluator the criteria, so its instructions can name the required structure; the worker never sees the criteria otherwise. The "Yes" check ignores leading markdown such as `**Yes**`. Both changes are inside the student TODO area.
- **RAG agent (provided code).** `chunk_text` now writes the chunk CSV even when the text fits into one chunk. Before, `calculate_embeddings()` crashed for short texts. Nothing else changed apart from the client helper.
- **Routing test, math route description.** The starter text "When a prompt contains numbers, respond with a math formula" was misrouted with the local MiniLM embeddings: the 20-stories prompt scored 0.089 for Texas and only 0.039 for math. Prefixing it with "Solve math word problems:" fixed this (0.163) without using any words from the test prompts.
- **Context for the downstream teams (phase 2).** The provided Program Manager and Dev Engineer knowledge strings only say *how* features and tasks are defined. In a first run, without any product context, the Program Manager produced features for an imagined "task management app" and the Dev Engineer produced generic placeholder tasks. `share_product_context()` now adds the product spec, the user stories already accepted from the Product Manager, and the house output template (labelled lines, no tables) to their knowledge. The agents are still instantiated with `persona_*` and `knowledge_*`. The routing input remains the short step text (TODO 13), and the support functions still pass only the step to `evaluate()`.
- **`RoutingAgent.last_selected_agent`.** This records the chosen route so the final plan can group results by role. Description embeddings are cached.

## LLM backend: local Codex proxy instead of the Vocareum key

This project was **not** run with the Vocareum OpenAI key. All LLM calls went to `tools/codex_proxy.py`, a small local OpenAI-compatible server. The proxy answers chat completions by calling the Codex CLI (`codex exec`) on a ChatGPT subscription. Consequences:

- **Model.** The model is the Codex default (a GPT model), not `gpt-4.1-mini`. The code still requests `gpt-4.1-mini` and `text-embedding-3-large`, so a real key reproduces the intended setup, but the proxy ignores the model name.
- **Temperature.** `temperature=0` is sent as required but ignored by the proxy. Runs are therefore not deterministic; for example, the phase-1 evaluation test took 2 iterations in one run and 5 in another.
- **Embeddings.** `/v1/embeddings` returns local **all-MiniLM-L6-v2** vectors with **384 dimensions**, instead of 3072-dimensional OpenAI `text-embedding-3-large` vectors. The routing agent and the RAG agent never hard-code a dimension; they only compute cosine similarity. MiniLM similarities are lower and less separated than OpenAI's, which is why one starter route description needed the small change described above.
- **Speed.** Each chat call takes about 4–15 s. The main workflow run took 264 s.
- **Logs.** The proxy logs every call to `logs/codex_proxy.jsonl`. The folder is git-ignored.

## License

Starter code and project materials © Udacity, see [LICENSE.md](LICENSE.md) (CC BY-NC-ND 4.0).
