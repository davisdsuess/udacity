# AgentsVille Trip Planner: A Multi-Agent Travel Assistant System

Udacity Agentic AI Nanodegree (nd900), Course 1 "Prompting for Effective LLM Reasoning and Planning", final project.

The notebook [`project_starter.ipynb`](project_starter.ipynb) builds a small multi-agent travel assistant
for the fictional city of AgentsVille:

1. **VacationInfo** (Pydantic) validates the travelers, dates and budget.
2. Mocked **weather and activity APIs** are queried for the trip dates from `VacationInfo`.
3. The **ItineraryAgent** (role + Chain-of-Thought prompt) turns all of this into a `TravelPlan` JSON
   object in a single LLM call.
4. **Evaluation functions** check dates, cost accuracy, budget, hallucinated activities, interest coverage
   and, with an LLM judge, whether each activity is compatible with the weather.
5. Four **tools** (`calculator_tool`, `get_activities_by_date_tool`, `run_evals_tool`, `final_answer_tool`).
6. The **ItineraryRevisionAgent** runs a ReAct loop (THOUGHT, ACTION as a JSON tool call, OBSERVATION) to
   incorporate the traveler feedback "I want to have at least two activities per day"; it must run
   `run_evals_tool` successfully before it may exit through `final_answer_tool`.
7. A narrated summary of the trip, just for fun.

The executed notebook with all outputs is also exported as [`project_starter.html`](project_starter.html).

## Which starter, and why

The course repo [udacity/cd14526-Effective-Prompting-AgenticAIC1-exercises](https://github.com/udacity/cd14526-Effective-Prompting-AgenticAIC1-exercises)
has four AgentsVille notebook variants in `project/` (`Notebook_Project_Starter_...`, `RevProject_..._(Challenging)`,
`Rev2Project_..._(Challenging_Revised)` and an extension-less notebook file `Project Starter_ AgentsVille Trip Planner (Challenging)`). **None of them
uses the names in the rubric** (`ITINERARY_AGENT_SYSTEM_PROMPT`, `ACTIVITY_AND_WEATHER_ARE_COMPATIBLE_SYSTEM_PROMPT`,
`get_activities_by_date_tool`, `ITINERARY_REVISION_AGENT_SYSTEM_PROMPT`, `run_evals_tool`, `final_answer_tool`,
`VacationInfo`, `TravelPlan`); they are earlier drafts with a different structure (0 matches for each name), so none of them can be graded against this rubric, not even the most recent revision (`Rev2Project_...`).

The rubric matches the starter that the Udacity workspace hands out: `project_starter.ipynb` plus the helper
module `project_lib.py`, as described in the project instructions. That pair is not in the public course repo,
so it was first taken from two independent public uploads of the untouched workspace files
(`ru14/llm-agent-trip-planner` commit `40db9a6` "Add files via upload" and `Ashish-Soni08/AgentsVille-Trip-Planner`
commit `2c1e0c1` "Add official starter code"), which are byte-identical to each other. Both files were then
checked against a freshly started Udacity project workspace (classroom version 1.3.139, 2026-12-16): the workspace
holds only these two files, and both have the same SHA-256 as the files in this repo's first commit
(`project_lib.py` 34,913 bytes, `project_starter.ipynb` 62,282 bytes, 41 cells). So the starter here **is** the
classroom starter. The first commit of this repo contains exactly these two files plus the course repo's
`LICENSE.md`, unchanged.

## How the rubric is met

| Rubric point | Where | How |
|---|---|---|
| `ITINERARY_AGENT_SYSTEM_PROMPT`: role | cell "Specify the Chain-of-Thought (CoT) prompt" | "You are an expert travel planner (Itinerary Planning Agent) for the city of AgentsVille ..." |
| ... detailed daily plans via CoT | same | Six numbered reasoning steps (summary, weather per day, KEEP/SKIP for every activity of every day, constraint checks, explicit cost addition, final plan) and a matching ANALYSIS format |
| ... JSON output matching `TravelPlan` | same | FINAL OUTPUT section with a ```` ```json ```` block, plus `TravelPlan.model_json_schema()` embedded in the prompt |
| ... context (VacationInfo, weather, activities) | same | Weather and activities for the trip dates are embedded as JSON; the `VacationInfo` JSON is the user message (`get_itinerary`) |
| `ACTIVITY_AND_WEATHER_ARE_COMPATIBLE_SYSTEM_PROMPT`: role and task | cell "Use an LLM to determine whether an event should be avoided" | Weather-suitability evaluator; clear rules for IS_COMPATIBLE / IS_INCOMPATIBLE, "not enough information means compatible", indoor backups count |
| ... exact output format | same | `REASONING:` then `FINAL ANSWER:` with exactly one label; label words may not appear in the reasoning (the eval does a substring check) |
| ... examples | same | Four examples: outdoor + thunderstorm (incompatible), outdoor with indoor rain backup (compatible), indoor + thunderstorm (compatible), outdoor + sunny (compatible) |
| `get_activities_by_date_tool` docstring | cell "Tool to fetch activities for a given date and city" | Purpose and when to use it, `date (str)` as `YYYY-MM-DD` with the valid range, `city (str)` "AgentsVille", return type and keys, example call |
| `ITINERARY_REVISION_AGENT_SYSTEM_PROMPT`: role and revision task | cell "Define the ReAct system prompt" | "expert Itinerary Revision Agent"; task: incorporate the traveler feedback and pass every check of `run_evals_tool` |
| ... THINK-ACT-OBSERVE cycle | same | Explicit THINK / ACT / OBSERVE description plus a 7-step recommended procedure |
| ... all tools with purpose and parameters | same | Inserted **dynamically** with `get_tool_descriptions_string(ALL_TOOLS)` (docstrings), plus the argument shape for each tool |
| ... exact ACTION format | same | `{"tool_name": "[tool_name]", "arguments": {"arg1": "value1", ...}}`, one action per turn, no code fences, plus a worked example |
| ... exit via `final_answer_tool` | same | "Exit the cycle by calling final_answer_tool with the complete final TravelPlan as "final_output". This is the ONLY way to finish." |
| ... `run_evals_tool` before `final_answer_tool` | same | "You MUST run run_evals_tool on the exact itinerary you are about to return, and it must report success ... BEFORE you call final_answer_tool"; checked in the run by the added trace cell |
| `VacationInfo` model created properly | cell "Validate the data structure using Pydantic" | `travelers: List[Traveler]`, `destination: str`, `date_of_arrival` / `date_of_departure: datetime.date`, `budget: int`; all starter asserts pass |
| ... start and end dates read for weather and activities | cells calling `call_weather_api_mocked` / `call_activities_api_mocked` | `pd.date_range(start=vacation_info.date_of_arrival, end=vacation_info.date_of_departure, freq="D")` |
| `TravelPlan` schema in at least one prompt | both prompts | `json.dumps(TravelPlan.model_json_schema(), indent=2)` is in **both** `ITINERARY_AGENT_SYSTEM_PROMPT` and `ITINERARY_REVISION_AGENT_SYSTEM_PROMPT` |

Extras beyond the TODOs (marked "(Added)" in the notebook):

* **ReAct trace summary**: `summarize_react_trace()` lists the tool called in each THOUGHT/ACTION step and asserts
  that the last step is `final_answer_tool` and the one before it a successful `run_evals_tool`.
* **Stress test**: the revision agent also gets a deliberately flawed itinerary (one activity per day, an
  outdoor-only hike on the thunderstorm day, a wrong `total_cost`) and has to repair it with the tools.
* The client cell reads `OPENAI_API_KEY` / `OPENAI_BASE_URL` from the environment (`.env`), so no key is
  stored in the notebook.

## Results (from the executed notebook)

All numbers below come from the committed, executed notebook (one complete run, 75 LLM calls through the proxy,
about 12.5 minutes of model time).

**Initial itinerary (ItineraryAgent, one call)**

| Date | Weather | Activities | Cost |
|---|---|---|---:|
| 2025-06-10 | clear, 31 °C | FutureTech Breakfast Meet-Up; Serve & Savor: Tennis and Taste Luncheon; AgentsVille Twilight Writing Escape | 55 |
| 2025-06-11 | partly cloudy, 34 °C | Tech Lunch & Learn: AI Frontiers; Palette & Palate: Art Meets Cooking Experience | 45 |
| 2025-06-12 | thunderstorm, 28 °C | Soundtrack Picnic (indoor rain backup); Tech & Film Fusion Night (indoor) | 30 |
| | | **Total** | **130 / 130** |

* All 6 evaluation functions passed on the first try (dates, cost accuracy, budget, no hallucinated activities,
  interests of both travelers, weather compatibility for all 7 activities). The feedback judge rated the plan
  `FULLY_INCORPORATED` for "at least two activities per day".
* ReAct single-step check: the response contained `THOUGHT:`, `ACTION:` and `"tool_name"`.
* **ItineraryRevisionAgent on this plan:** 2 THOUGHT/ACTION steps, `run_evals_tool` (`success: True`) and then
  `final_answer_tool`; the re-check with all 7 evaluation functions passed.

**Stress test (flawed plan: one activity per day, outdoor-only hike in the thunderstorm, stated cost 50 vs. actual 58)**

| Step | Tool | Result |
|---:|---|---|
| 1 | `run_evals_tool` | `success: False`: cost 58 != 50; "Trail Tales" ruined by the thunderstorm |
| 2-4 | `get_activities_by_date_tool` | activities for 2025-06-12, 2025-06-10, 2025-06-11 |
| 5 | `calculator_tool` | 98.0 |
| 6 | `run_evals_tool` | `success: True` |
| 7 | `final_answer_tool` | loop ends |

Revised plan: Serve & Savor + Twilight Writing Escape (June 10), Morning Groove Dance Party + Art & Music Fusion Fest
(June 11), Soundtrack Picnic + Tech & Film Fusion Night (June 12); 2 activities per day, total 98 of 130, all 7
evaluation functions pass.

**Finding:** on the flawed plan the LLM feedback judge (`eval_traveler_feedback_is_incorporated`) did not flag the
one-activity-per-day days; it counted the parts of combined events (e.g. hiking plus writing) as separate
activities. The revision agent still added a second activity per day because its prompt states the feedback
directly. A deterministic per-day count would be the more reliable check for this feedback.

## How to run

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env          # then choose a backend, see below
```

**Option A, local Codex proxy (how this repo was run):** start the proxy from the repo root, keep the defaults
in `.env` (`OPENAI_BASE_URL=http://127.0.0.1:8791/v1`, placeholder key):

```bash
CODEX_MAX_PARALLEL=2 python tools/codex_proxy.py --port 8791 &
```

**Option B, a real key:** put an OpenAI key in `OPENAI_API_KEY` and set `OPENAI_BASE_URL=https://api.openai.com/v1`,
or use a Vocareum key with `OPENAI_BASE_URL=https://openai.vocareum.com/v1`.

Then execute the notebook (the kernel is the venv's `python3`):

```bash
PATH="$PWD/.venv/bin:$PATH" jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.timeout=3600 project_starter.ipynb
PATH="$PWD/.venv/bin:$PATH" jupyter nbconvert --to html project_starter.ipynb
```

The committed run made 75 LLM calls (57 of them the per-activity weather judge)
and took about 12.5 minutes of model time through the proxy.

## LLM backend

This project was **not** run with the Vocareum key or the OpenAI API. All LLM calls went through
[`tools/codex_proxy.py`](tools/codex_proxy.py), a small local OpenAI-compatible server that answers each
`/v1/chat/completions` request by running `codex exec` (Codex CLI, logged in with a ChatGPT subscription).
What that changes:

* The model is the Codex default GPT model for every call, whatever the notebook requests. `gpt-4.1-mini`
  (itinerary, ReAct agent, narration), `gpt-4.1-nano` (weather judge) and `gpt-4.1` (feedback judge) are
  therefore all the same model; the names in the notebook are unchanged and only label the calls.
* `temperature` and other sampling parameters are ignored.
* Codex is a reasoning model and keeps its chain of thought internal, and it tends to rewrite prescribed
  output formats in its own style. In the committed run the itinerary response came back as a short Markdown
  summary with a table and a `## FINAL OUTPUT` heading instead of the six labelled ANALYSIS steps; the
  ```` ```json ```` block, which is all `get_itinerary` parses, was valid. A non-reasoning model such as
  `gpt-4.1-mini` would be expected to write the ANALYSIS out step by step. The ReAct THOUGHT/ACTION format and the
  weather judge's REASONING/FINAL ANSWER format were followed exactly.
* The narration's text-to-speech call (`client.audio.speech`, `gpt-4o-mini-tts`) is not supported by the
  proxy; `narrate_my_trip` swallows that error by design, so the narration appears as text only.
* Each call took about 4 to 50 seconds.

## Files

| File | Purpose |
|---|---|
| `project_starter.ipynb` | The completed, executed project notebook |
| `project_starter.html` | HTML export of the executed notebook |
| `project_lib.py` | Starter helper module (unchanged): `ChatAgent`, mocked APIs, `narrate_my_trip` |
| `tools/codex_proxy.py` | Local OpenAI-compatible proxy to Codex CLI (see "LLM backend") |
| `requirements.txt` | Pinned packages from the starter's `%pip` cell plus Jupyter |
| `.env.example` | Template for `OPENAI_API_KEY` / `OPENAI_BASE_URL` |
| `LICENSE.md` | Udacity license of the course material |
