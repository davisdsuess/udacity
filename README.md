# The Beaver's Choice Paper Company: multi-agent sales system

Udacity Agentic AI Nanodegree (nd900), course 4 project. The fictional Beaver's Choice Paper
Company (called "Munder Difflin" in the starter code) gets text requests from customers for
paper supplies. A team of five [pydantic-ai](https://ai.pydantic.dev/) agents reads each
request, checks stock and supplier lead times, prices the order with bulk discounts, books
the supplier purchases and sales in the SQLite database, and writes a reply to the customer.

| File | What it is |
|---|---|
| `project_starter.py` | Starter helpers (unchanged) plus the complete multi-agent system and the evaluation runner |
| `diagrams/agent_workflow.png` / `.mmd` | Workflow diagram of agents, tools, helper functions and data flow (Mermaid source + rendered PNG) |
| `test_results.csv` | Results of the full run over `quote_requests_sample.csv` (20 requests) |
| `run_log.txt` | Console log of that run, including the live trace of every agent step and tool call |
| `business_advisor_report.md` | Report of the Business Advisor agent written at the end of the run |
| `reflection_report.md` | Reflection: architecture, evaluation results, strengths, weaknesses, improvements |
| `tools/codex_proxy.py` | Local OpenAI-compatible endpoint used as the LLM backend (see below) |

The original starter is the first commit of this repository, unchanged.

## Architecture

![Agent workflow](diagrams/agent_workflow.png)

| # | Agent | Responsibility | Tools → starter helpers |
|---|---|---|---|
| 1 | **Orchestrator** | Customer contact. Delegates to the workers in order and writes the customer reply. | `delegate_inventory_check`, `delegate_quote`, `delegate_order_finalization` (each runs a worker agent) |
| 2 | **Inventory Agent** | Maps the free-text request to exact catalog items, checks stock, works out reorder needs and the earliest delivery date against the customer's deadline. Read-only. | `get_inventory_snapshot` → `get_all_inventory`; `check_item_availability` → `get_stock_level`, `get_supplier_delivery_date`, `get_cash_balance` |
| 3 | **Quoting Agent** | Prices the fulfillable lines, applies the bulk discount and explains the price using similar past quotes. | `find_similar_past_quotes` → `search_quote_history`; `calculate_quote` (catalog prices) |
| 4 | **Sales Agent** | Books the accepted order: supplier purchases for shortfalls and safety stock, then the sales. | `check_cash_balance` → `get_cash_balance`; `order_stock_from_supplier` → `create_transaction('stock_orders')`, `get_supplier_delivery_date`; `record_sale` → `get_stock_level`, `create_transaction('sales')`; `get_financial_snapshot` → `generate_financial_report` |
| 5 | **Business Advisor** (stand-out) | Runs once after all requests, reviews transactions and finances, recommends operational changes. | `get_financial_report` → `generate_financial_report`; `get_transaction_summary` |

Design decisions:

- **Numbers never pass through the LLM.** Tools compute stock, delivery dates, prices and
  transactions and store them in a per-request `RequestState` (a small blackboard passed as
  pydantic-ai `deps`). Agents decide which tools to call and write the explanations, but
  `record_sale` books the price stored by `calculate_quote`, not a price the model typed.
- **Output validators enforce the workflow.** The Inventory Agent cannot finish before
  every matched line was checked with the same quantity; the Sales Agent cannot finish
  while a quoted line has no sale; the Orchestrator cannot reply before the order is booked,
  and a reply containing internal terms (supplier cost, margin, cash balance, agent names,
  errors) is sent back for a rewrite.
- **Tools are idempotent per item,** so a retried request never books a sale twice.
- **Live terminal trace** (stand-out, light version of the suggested animation): every
  delegation and tool call prints a line such as
  `[Sales Agent] record_sale(Cardstock) -> 100 units, $15.00`, see `run_log.txt`.

### Business rules (internal, documented assumptions)

| Rule | Value |
|---|---|
| Catalog | the 46 items in `paper_supplies`; anything else (balloons, tickets, A3/A5 formats, ...) is "not carried" |
| Customer price | catalog `unit_price` (matches the historical quotes) |
| Bulk discount on total units of the order | 5 % from 1,000, 10 % from 5,000, 15 % from 10,000 units |
| Supplier cost | 60 % of the catalog price (the starter has no cost price; without one every discounted sale would lose money) |
| Reorder rule | if stock after the order would fall below `min_stock_level`, buy up to 2 × `min_stock_level` (items we do not stock: buy exactly the shortfall) |
| Delivery date | from stock: request date + 1 day; with a shortfall: `get_supplier_delivery_date(qty)` + 1 day |
| Fulfilment | a line is booked only if the delivery date is on or before the customer's deadline and the purchase keeps at least $5,000 cash |
| Orders | every request is treated as a purchase order: feasible lines are quoted and booked immediately, infeasible lines are declined with a reason (partial fulfilment) |
| Timing | supplier purchases and sales are booked on the request date (the starter's stock functions count transactions up to a date) |

## Rubric mapping

| Rubric point | Where |
|---|---|
| Diagram: all agents (max 5), distinct responsibilities, orchestration and data flow | `diagrams/agent_workflow.png` (+ `.mmd` source); explained in `reflection_report.md` |
| Diagram: tools per agent, purpose and starter helper functions, agent ↔ tool interactions | same diagram: every tool box names its purpose and the helper(s) it calls |
| Orchestrator + distinct workers (inventory, quoting, sales) matching the diagram, recommended framework | `project_starter.py`, section "Agents"; pydantic-ai |
| Tools defined with framework conventions; all seven helpers used | `@agent.tool` functions in `project_starter.py`; `create_transaction`, `get_all_inventory`, `get_stock_level`, `get_supplier_delivery_date`, `get_cash_balance`, `generate_financial_report`, `search_quote_history` are all called from tools |
| Evaluation on the full `quote_requests_sample.csv`, results in `test_results.csv` | `test_results.csv`, `run_log.txt`; see Results |
| ≥ 3 cash changes, ≥ 3 fulfilled, not all fulfilled with reasons | see Results |
| Reflection report with diagram explanation, evaluation discussion, ≥ 2 improvements | `reflection_report.md` |
| Transparent customer outputs, rationale, no sensitive internals | `response` column of `test_results.csv`; Orchestrator instructions + `validate_customer_reply` |
| Readable, commented, modular code | `project_starter.py` (sections, docstrings, snake_case, PascalCase models) |
| Stand-out | Business Advisor agent (`business_advisor_report.md`) and live terminal trace |

## Results

One complete run over all 20 requests of `quote_requests_sample.csv` (240 LLM calls, about
65 s per request, 20 minutes in total):

| Rubric check | Result |
|---|---|
| Requests that change the cash balance (≥ 3) | **18** |
| Fully fulfilled requests (≥ 3) | **6**, plus 12 partially fulfilled |
| Not all fulfilled, with reasons | **2** declined entirely (15, 18); declined lines in 14 requests, each with its reason in the reply |

| | Start | End |
|---|---|---|
| Cash | $45,059.70 | $49,121.43 |
| Inventory value | $4,940.30 | $4,426.75 |

Over the run the system booked 36 sales ($12,032.40) and 30 supplier orders ($7,970.67).

There were two reasons for declined lines:
- the item is not carried (A3/A5 formats, balloons, tickets, cardboard, napkins): 10 requests;
- the supplier cannot deliver before the customer's deadline: 9 requests.

A pattern check of all 20 replies finds no internal terms (margin, supplier cost, cash
balance, agent names, errors). The replies are in the `response` column of
`test_results.csv`. Strengths, weaknesses and improvements are discussed in
`reflection_report.md`; the Business Advisor's recommendations are in
`business_advisor_report.md`.

## How to run

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env        # then set the key / base URL
.venv/bin/python project_starter.py   # ~20 min through the proxy; writes test_results.csv
```

`.env` needs `OPENAI_API_KEY` and `OPENAI_BASE_URL`. With a real OpenAI key use
`https://api.openai.com/v1`; with the Udacity key `https://openai.vocareum.com/v1`
(`UDACITY_OPENAI_API_KEY` is also accepted). `OPENAI_MODEL` (default `gpt-4o-mini`) selects
the model. The script must be started from the repository root (it reads the CSV files and
creates `munder_difflin.db` there).

To use the local proxy instead of a key:

```bash
CODEX_MAX_PARALLEL=2 .venv/bin/python tools/codex_proxy.py --port 8794 &
# .env: OPENAI_API_KEY=codex-local-placeholder, OPENAI_BASE_URL=http://127.0.0.1:8794/v1
```

## LLM backend note

This project was run with a local OpenAI-compatible proxy (`tools/codex_proxy.py`) that
answers every chat completion through the Codex CLI on a ChatGPT subscription, not with the
Vocareum key. What that changes:

- The model is the Codex default GPT model, not `gpt-4o-mini`; the requested model name is
  only passed through. Temperature and other sampling settings are ignored.
- Tool calling is emulated: the proxy asks Codex for a JSON object with `content` and
  `tool_calls` (structured output) and converts it to the OpenAI format. pydantic-ai's tool
  calls, parallel tool calls and structured output tools worked without changes to the proxy.
- Each call takes about 4–8 s; one customer request (12–13 LLM calls) took about 65 s.
- No embeddings are used in this project.

The code itself is backend-agnostic: with a real key and base URL in `.env` it runs unchanged.

## License

Starter code and data © Udacity, see `LICENSE.md` (CC BY-NC-ND 4.0).
