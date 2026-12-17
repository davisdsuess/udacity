# PriceScout: Agentic Analyst

Udacity *AI Engineering with Claude* (nd7426), course 2 *MCP in Action*, final project.

PriceScout is a terminal chatbot that researches what LLM inference providers charge.
You ask it a question in plain English; Claude decides which MCP tools to call, scrapes
the provider's pricing page with Firecrawl, answers from the scraped content, and stores
the prices it found in SQLite.

```
                 ┌──────────────────────────── starter_client.py ───────────────────────────┐
  "Compare …" ─▶ │ ChatSession ──▶ Claude (tool use) ──▶ tool_to_server ──▶ Server.execute_tool │
                 │      │                                                                     │
                 │      └─▶ DataExtractor ──▶ Claude (JSON) ──▶ sqlite.write_query            │
                 └────────┬──────────────────────────┬──────────────────────────┬────────────┘
                          │ stdio                    │ stdio                    │ stdio
             starter_server.py (Python)     mcp-server-sqlite (uvx)   server-filesystem (npx, Node.js)
             scrape_websites                read_query / write_query  read_file / list_directory …
             extract_scraped_info           → test.db                 → project folder
             → Firecrawl → scraped_content/
```

## What is in here

| File | What it does |
|---|---|
| [starter_server.py](starter_server.py) | Custom MCP server (FastMCP). `scrape_websites` scrapes each URL with Firecrawl, writes `scraped_content/{provider}_{format}.txt` and keeps `scraped_content/scraped_metadata.json` up to date; returns the providers that succeeded. `extract_scraped_info` finds a provider by name, URL or domain and returns its metadata plus the saved content as JSON. |
| [starter_client.py](starter_client.py) | MCP client. Loads `server_config.json`, starts the three servers over stdio, gives Claude all their tools, runs the tool-use loop, and after each answer has Claude extract the pricing plans and stores them through the SQLite server. `show data` prints the five newest rows. |
| [server_config.json](server_config.json) | The three MCP servers: `llm_inference` (this repo's server), `sqlite`, `filesystem`. |
| [tests/](tests/) | 34 unit tests with Firecrawl, MCP sessions and Claude replaced by fakes. |
| [evidence.md](evidence.md) | The three required test runs (scrape, comparison, `show data`), with screenshots in [evidence/](evidence/). |

## Setup

Needs Python 3.10+, [uv](https://docs.astral.sh/uv/) and Node.js (for `npx`).

```bash
uv sync
cp .env.example .env    # then put your ANTHROPIC_API_KEY and FIRECRAWL_API_KEY in .env
```

With the Udacity Vocareum key also set `ANTHROPIC_BASE_URL=https://claude.vocareum.com`.

## Run

Run from the project folder (the server paths and `scraped_content/` are relative to it):

```bash
uv run python starter_client.py
```

Then, at the `Query:` prompt:

```
scrape these sites: {'cloudrift': 'https://www.cloudrift.ai/inference', 'deepinfra': 'https://deepinfra.com/pricing', 'fireworks': 'https://fireworks.ai/pricing#serverless-pricing', 'groq': 'https://groq.com/pricing'}
How much does cloudrift ai (https://www.cloudrift.ai/inference) charge for deepseek v3?
How much does deepinfra (https://deepinfra.com/pricing) charge for deepseek v3
Compare cloudrift ai and deepinfra's costs for deepseek v3
show data
quit
```

## Tests

```bash
uv run pytest
```

## Notes on choices that differ from the starter

- **Model.** The instructions name `claude-sonnet-4-5-20250929`, which the Vocareum endpoint no
  longer serves. The chat loop uses `claude-sonnet-4-6`, the JSON extraction step uses the cheaper
  `claude-haiku-4-5-20251001`. Both can be changed in `.env` (`ANTHROPIC_MODEL`,
  `ANTHROPIC_EXTRACTION_MODEL`).
- **SQLite server.** `uvx mcp-server-sqlite` installs the newest `mcp` package, which no longer has
  the decorators that server uses, so it crashes on start. `server_config.json` runs it with
  `--with "mcp<2"`.
- **Tool results.** MCP returns content items with extra fields (`annotations`, `meta`) the
  Messages API does not accept, so the client passes on only their text. Errors from a tool, or a
  tool no server offers, go back to Claude as a `tool_result` with `is_error`, so the model can
  recover instead of the query failing.
- **System prompt.** Every question starts without memory, so in a first test run Claude scraped
  again for the comparison question, guessed wrong URLs and overwrote the good data. The client
  now sends a system prompt that lists the providers already in `scraped_metadata.json` and tells
  Claude to read them with `extract_scraped_info` and to scrape only what is missing (the course
  notes recommend this to save API credit).
- **Size cap for tool results.** `extract_scraped_info` returns markdown *and* HTML, as the rubric
  asks; DeepInfra's page alone is ~350 KB (~100k tokens). The client sends at most 60,000
  characters of one tool result to Claude. Markdown comes first in the JSON, so the full price
  table survives and only HTML is cut.
- **Extraction.** For a comparison Claude's extraction step returns a list of companies, not one
  object; both shapes are stored. JSON is parsed from the first `{` or `[`, and the extraction
  call has `max_tokens=4096` (1024 cut off the JSON for four providers).
- **Retry on unreadable API responses.** The Vocareum proxy sometimes answers HTTP 200 with extra
  bytes after the JSON body (`JSONDecodeError: Extra data`), mostly on long answers. The client
  retries such a call up to twice.
- **Loop guard.** One query stops after 10 rounds of tool use.
- **Matching in `extract_scraped_info`.** Name, URL and domain are compared case-insensitively and
  without scheme, `www.`, `#fragment` or trailing slash, so `cloudrift.ai` finds
  `www.cloudrift.ai`.
- **Metadata safety.** A failed re-scrape does not overwrite metadata from an earlier successful one.
- **Not committed:** `.env`, `test.db`, `scraped_content/`, `.venv/` (see `.gitignore`).

## Original task

From the Udacity starter README: build a chatbot that scrapes LLM inference serving websites to
research the cost of serving various LLMs, using an MCP server that calls Firecrawl and a SQLite
database, for these sites:

- cloudrift: https://www.cloudrift.ai/inference
- deepinfra: https://deepinfra.com/pricing
- fireworks: https://fireworks.ai/pricing#serverless-pricing
- groq: https://groq.com/pricing

Starter code: [udacity/cd14712-exercises](https://github.com/udacity/cd14712-exercises), `Project-Starter/`.
The first commit of this repo is that starter, unchanged, so `git diff` against it shows the solution.
