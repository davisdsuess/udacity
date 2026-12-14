# UdaPlay — An AI Research Agent for the Video Game Industry

Solution to the **UdaPlay** project of Udacity's Agentic AI Nanodegree (nd900), course 3 *Building Agents*.
UdaPlay answers questions about video games (release dates, platforms, publishers, ...). It first searches a
local ChromaDB vector database of games, lets an LLM judge decide whether the retrieved documents are good
enough, falls back to a web search when they are not, keeps the conversation of a session in memory and
answers with citations.

The first commit of this repo is the unchanged Udacity starter (`udacity/cd14524-building-agents-public`,
folder `project/`, plus the course's `LICENSE.md`).

| Part | Notebook (executed, with outputs) | HTML export |
|---|---|---|
| 1 — Offline RAG: build the vector DB | [`starter/Udaplay_01_starter_project.ipynb`](starter/Udaplay_01_starter_project.ipynb) | [`html/Udaplay_01_starter_project.html`](html/Udaplay_01_starter_project.html) |
| 2 — Agent with tools, state machine, memory | [`starter/Udaplay_02_starter_project.ipynb`](starter/Udaplay_02_starter_project.ipynb) | [`html/Udaplay_02_starter_project.html`](html/Udaplay_02_starter_project.html) |

## How the rubric is met

| Rubric point | Where / how |
|---|---|
| Load, process and format the game JSON files | NB 1, `load_games()` validates the six fields of all 15 files; `format_game()` builds the indexed text (`[Platform] Name (Year) - Genre. Publisher. Description`) |
| Persistent vector DB with embeddings | NB 1, `chromadb.PersistentClient(path="chromadb")`, collection `udaplay` (cosine), `OpenAIEmbeddingFunction` through `OPENAI_BASE_URL`. The notebook drops and rebuilds the collection, so the git-ignored `chromadb/` folder is reproducible |
| Semantic search demo | NB 1, five natural-language queries with ids and distances, two metadata-filtered searches, reload from disk with a new client |
| Tool 1: retrieve from the vector DB | NB 2, `retrieve_game(query)` (`@tool`), returns Name, Platform, YearOfRelease, Genre, Publisher, Description, a citable id (`udaplay:NNN`) and the distance |
| Tool 2: evaluate the retrieval | NB 2, `evaluate_retrieval(question, retrieved_docs)`, an LLM judge with structured output parsed into the Pydantic `EvaluationReport(useful, description)` |
| Tool 3: web search through an API | NB 2, `game_web_search(question)`: Tavily API when `TAVILY_API_KEY` is set, otherwise the key-free `ddgs` package (DuckDuckGo and other public backends). No Tavily key was available, so all outputs come from the fallback. Results are `{title, url, content}` so answers can cite URLs |
| Internal first → evaluate → web fallback | NB 2, the agent instructions enforce the order; the trace of every query shows `retrieve_game → evaluate_retrieval (→ game_web_search only if useful=false)` |
| Stateful agent, multiple queries, remembers context | NB 2, `lib.agents.Agent` with `ShortTermMemory`: four queries in one session; query 4 ("Going back to the first game I asked about ...") is resolved from the session history |
| Workflow as a state machine | `lib.agents.Agent` is a `lib.state_machine.StateMachine` (`message_prep → llm_processor ⇄ tool_executor → termination`); the path is printed for every query. The stand-out agent is a second state machine with the tools as fixed nodes |
| Clear, structured, cited answers | Every final answer has **Answer / Reasoning / Sources**; sources are DB ids or URLs |
| ≥ 3 example queries with reasoning, tool usage, final answer and citations | NB 2, section *Running the agent*: per query the state-machine path, the agent's reasoning note per tool call, tool arguments and result previews, the final Markdown answer, plus a summary table |

**Stand-out suggestions implemented** (NB 2, section *Advanced*):

- **State machine with the tools as pre-defined nodes** (the starter's optional TODO):
  `contextualize → retrieve → evaluate → [web_search_and_remember] → answer`, with a conditional transition on
  `EvaluationReport.useful`.
- **Advanced memory:** web results are upserted into a second persistent ChromaDB collection,
  `udaplay_web_memory`; `retrieve` searches the games *and* this memory. A brand-new agent with a re-opened
  database client answers a rephrased question from memory without searching the web again.
- **Structured output:** the `answer` node returns a Pydantic `GameAnswer` (answer, reasoning, game_title,
  platforms, release_year, publisher, sources, confidence), shown both as Markdown and as JSON.

## Results (from the committed notebook run)

**Part 1.** 15 games indexed (384-dim local MiniLM embeddings, cosine distance). The right game is the top hit for
all four in-dataset test queries (distance 0.31–0.49), e.g. *"Which one was the first 3D platformer Mario game?"* →
Super Mario 64 (0.316). For *"Was Mortal Kombat X released for PlayStation 5?"* (not in the dataset) the nearest
document is Halo Infinite at 0.577: the signal the Part 2 judge uses to trigger the web search.

**Part 2, `lib.agents.Agent`, one session:**

| # | Query | Tool path | Answer and citations |
|---|---|---|---|
| 1 | When was Pokémon Gold and Silver released? | retrieve → evaluate (useful) | 1999, Game Boy Color · UdaPlay DB `udaplay:006` |
| 2 | Which one was the first 3D platformer Mario game? | retrieve → evaluate (not useful) → web | Super Mario 64, Nintendo 64, 1996 · `udaplay:009` + Super Mario Wiki |
| 3 | Was Mortal Kombat X released for PlayStation 5? | retrieve → evaluate (not useful) → web | No native PS5 release; released in 2015 for PS4, and the PS4 version is playable on PS5 · Wikipedia, Games Learning Society, PlayStation Store |
| 4 | Going back to the first game I asked about: on which platform did it launch, and who published it? | retrieve → evaluate (useful) | Game Boy Color, Nintendo · `udaplay:006` (the game was resolved from the session history) |

Each query took 27–49 s through the proxy. The judge is strict: for query 2 the DB record says "groundbreaking 3D
platformer" but not "first", so the agent confirmed this on the web.

**Stand-out agent:** session A wrote the results of two web searches into `udaplay_web_memory` (9 unique pages, upserted by URL). In session B, a
brand-new agent with the database re-opened from disk answered *"Which studio made Mortal Kombat X?"* from long-term
memory alone (5 memory hits, judge: useful, no web search): NetherRealm Studios, citing the stored Wikipedia and
Mortal Kombat Wiki entries. Every answer of this agent is also returned as a `GameAnswer` JSON object.

Because the proxy ignores `temperature` and the free search backends vary, a re-run can take different tool paths.

## How to run

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r starter/requirements.txt sentence-transformers notebook nbconvert ipykernel
cp .env.example .env                       # placeholder key + proxy URL, or put a real key there
python tools/codex_proxy.py --port 8793 &  # only for the proxy setup (needs a logged-in Codex CLI)
cd starter
jupyter nbconvert --to notebook --execute --inplace Udaplay_01_starter_project.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Udaplay_02_starter_project.ipynb
```

Run the notebooks from `starter/` and in order: Part 1 creates `starter/chromadb/` (git-ignored), Part 2 loads it.
With a real OpenAI or Vocareum key, set `OPENAI_API_KEY` / `OPENAI_BASE_URL` in `.env` and skip the proxy;
note that Part 1 must then be re-run, because the stored vectors must come from the same embedding model as the
queries. Add `TAVILY_API_KEY` to use Tavily instead of the DuckDuckGo fallback.

## LLM backend (honest note)

This project was **not** run with the classroom's Vocareum OpenAI key. All LLM calls went through
[`tools/codex_proxy.py`](tools/codex_proxy.py), a small local OpenAI-compatible server that answers every
`/v1/chat/completions` request through the Codex CLI on a ChatGPT subscription, and computes `/v1/embeddings`
locally. What that changes:

- The model is the Codex default GPT model, not `gpt-4o-mini`; the model names in the code are passed through
  but ignored. `temperature` is ignored as well, so reruns give different wording (and sometimes different
  tool paths).
- Tool calling and structured outputs (`beta.chat.completions.parse` with Pydantic) are emulated by the proxy
  with a JSON output schema; the lib code is unchanged.
- Embeddings are **local `all-MiniLM-L6-v2` vectors with 384 dimensions**, although Chroma's
  `OpenAIEmbeddingFunction` requests `text-embedding-ada-002`. Distances in the notebooks are therefore
  MiniLM cosine distances.
- Each chat call takes roughly 4–15 s, so one agent query takes about 15–70 s.
- Token counts printed by the lib are estimates by the proxy (characters / 4).

The proxy logs every call to `logs/codex_proxy.jsonl` (git-ignored).

## Changes to the starter

- `starter/Udaplay_01_starter_project.ipynb`, `starter/Udaplay_02_starter_project.ipynb`: all TODOs implemented
  and executed. The setup cells no longer require `TAVILY_API_KEY` (it is optional now) and use
  `find_dotenv(usecwd=True)` so a `.env` at the repo root is found.
- `starter/requirements.txt`: added `ddgs` (web-search fallback) and comments for the proxy/notebook extras.
- `starter/lib/` is unchanged.
- New: `tools/codex_proxy.py`, `.env.example`, `.gitignore`, `html/` exports, this README.

## License

Udacity starter code and data: see [LICENSE.md](LICENSE.md) (Udacity, CC BY-NC-ND 4.0).
