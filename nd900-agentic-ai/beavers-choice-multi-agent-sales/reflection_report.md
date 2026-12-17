# Reflection report: Beaver's Choice multi-agent sales system

## 1. The agent workflow diagram and why it looks like this

The diagram (`diagrams/agent_workflow.png`, Mermaid source in `diagrams/agent_workflow.mmd`)
shows five pydantic-ai agents, the tools each one may call, and the starter helper
functions behind every tool.

**Orchestrator.** The only agent that talks to the customer. It does no calculation of its
own. Its three tools each run one worker agent in a fixed order:

1. `delegate_inventory_check`
2. `delegate_quote`
3. `delegate_order_finalization`

It then writes the customer reply from the stored results.

**Inventory Agent.** Read-only. It maps the free-text request to exact catalog items
(`get_inventory_snapshot` → `get_all_inventory`). It checks every line with
`check_item_availability`, which uses `get_stock_level`, `get_supplier_delivery_date` and
`get_cash_balance`. For each line it decides two things:

- whether the line can be delivered by the customer's deadline;
- how much stock would have to be bought.

**Quoting Agent.** Prices only the lines the Inventory Agent marked as fulfillable
(`calculate_quote`, catalog prices plus a tiered bulk discount). It uses similar past quotes
(`find_similar_past_quotes` → `search_quote_history`) to explain the price.

**Sales Agent.** The only agent that writes to the database. It works in this order:

1. Books the supplier purchases for shortfalls and safety stock (`order_stock_from_supplier`
   → `create_transaction('stock_orders')`, `get_supplier_delivery_date`).
2. Books the sales (`record_sale` → `get_stock_level`, `create_transaction('sales')`).
3. Checks the result (`check_cash_balance`, `get_financial_snapshot` →
   `generate_financial_report`).

**Business Advisor (stand-out).** Runs once after all requests. It reads the financial
report and a transaction summary, and recommends operational changes
(`business_advisor_report.md`).

The architecture came from three decisions:

- **One responsibility per agent, split along the database.** Checking stock is read-only;
  pricing needs no database at all; booking is the only step that writes. Keeping the write
  in one agent means only the Sales Agent can create transactions, which makes the run easy
  to audit.
- **Orchestrator–worker instead of a free conversation between agents.** The order of the
  steps is fixed by the business: no quote before availability is known, and no booking
  before a quote exists. A central orchestrator with one delegation tool per step makes that
  order explicit. Within its step, each worker still decides which items to check and
  which tools to call.
- **Numbers never pass through the LLM.** All agents share one `RequestState` per request
  (pydantic-ai `deps`). Tools write stock levels, delivery dates, prices and transaction IDs
  into it, and later tools read them from there. For example, `record_sale` books the price
  that `calculate_quote` stored, not one a model typed.

  Output validators enforce the workflow:
  - The Inventory Agent cannot finish before every line was checked.
  - The Sales Agent cannot finish while a quoted line has no sale.
  - The Orchestrator cannot reply before the order is booked.
  - A reply that mentions internal terms such as supplier cost, margin, cash balance,
    agent names or errors is sent back for a rewrite.

## 2. Evaluation results (`test_results.csv`)

The system processed all 20 requests in `quote_requests_sample.csv` in one run. It made
240 LLM calls (13 per request), at about 65 s per request through the local proxy.

| Outcome | Requests |
|---|---|
| Fully fulfilled | 6 (1, 4, 5, 6, 10, 12) |
| Partially fulfilled (some lines declined) | 12 |
| Not fulfilled | 2 (15, 18) |
| Requests that changed the cash balance | 18 of 20 |

Financially, over the 20 requests:

| | Value |
|---|---|
| Cash | $45,059.70 → $49,121.43 |
| Inventory value | $4,940.30 → $4,426.75 |
| Sales | 36 transactions, $12,032.40 |
| Supplier orders | 30, $7,970.67 |

Of the 14 requests with declined lines:

- 10 asked for at least one item the company does not carry: A3 and A5 formats, balloons,
  tickets, cardboard, napkins.
- 9 had at least one line that the supplier could not deliver before the customer's
  deadline.

Some requests had both reasons. Every declined line is named in the reply together with
its reason, and where it makes sense the reply offers an alternative: A4 or letter size
instead of A3, poster paper instead of poster board, or a later date.

**Strengths shown by the results**

- **Correct partial fulfilment.** Request 3 booked 10,000 A4 sheets and 500 reams of copy
  paper by the April 15 deadline. It declined the 5,000 A3 sheets with an explanation and
  an alternative.
- **Explained prices.** 18 of 20 replies state whether a bulk discount applies and why, for
  example "Your 7,000 units qualified for a 10% bulk discount, saving you $125.00"
  (request 20).
- **Deadlines are respected.** No line was booked for delivery after the customer's
  deadline. Requests 15 and 18 were declined entirely, and the reply gives the earliest
  possible date.
- **No internal information in replies.** A pattern check of all 20 responses for margin,
  supplier cost, cash balance, agent names and errors finds nothing. The replies contain
  order number, items, unit prices, discount, total, delivery date, and reasons for
  declined lines, and nothing about the customer beyond the request itself.
- **Traceable bookings.** `run_log.txt` shows every delegation and tool call with its
  result, for example `[Sales Agent] record_sale(Cardstock) -> 100 units, $15.00`. Every
  amount in a reply can be traced back to a tool result.

**Weaknesses shown by the results**

- **A4 paper ran out of stock.** The run declined 19,000 A4 sheets across 6 requests. A4
  stock stayed at about 270 sheets: each order bought only what that order needed. Large
  quantities then hit the supplier's 7-day lead time for orders of 1,000 or more units.
- **Safety stock can lengthen the delivery date.** When stock is short, the reorder
  quantity includes the top-up to 2 × `min_stock_level`, and the delivery date is
  calculated from that larger quantity. In request 18 the 12-sheet shortfall of colored
  paper became a 298-sheet order with a 4-day lead time instead of 1 day. In that case the
  shorter order would still have missed the April 15 deadline by one day, but the rule can
  push a line past its deadline.
- **Partial quantities are not offered.** In request 13 the customer wanted 500 A4 sheets
  by April 10. 270 were in stock, but the line was declined as a whole, and the reply only
  offers to check a smaller quantity.
- **Unclear specifications** (heavyweight cardstock, recycled content) are mapped to the
  nearest catalog item and only flagged as "unconfirmed" in the reply. They are not
  clarified with the customer.

## 3. Suggestions for improvement

1. **Deliver from stock first, and order safety stock separately.** If a line cannot
   arrive in full by the deadline, offer the quantity in stock now and the rest at the
   supplier date. Order the customer's shortfall on its own, so that its delivery date
   depends only on that quantity, and order the safety stock separately. In this run that
   would have delivered part of the declined lines: for example 270 of the 500 A4 sheets
   in request 13, and 296 sheets of cardstock plus 188 sheets of colored paper in
   request 18, which was declined entirely. It needs a new field in the inventory report
   (`deliverable_by_deadline`) and changes to the reorder and quoting rules.
2. **Demand-based reorder points.** Replace the fixed rule (buy up to 2 × `min_stock_level`
   after each sale) with reorder points based on recent demand and supplier lead time. The
   Business Advisor already finds the items involved (A4, copy paper); its recommendations
   could feed a scheduled restocking job, which would then cover future large orders.
3. **Customer agent for negotiation (stand-out idea not yet built).** A customer agent
   could take the customer context from the sample file. It would accept a later date,
   accept a substitute, or ask about unclear specifications before the order is booked,
   instead of the system only flagging them in the reply.
4. **Quote-only mode.** All requests are treated as purchase orders and booked immediately.
   A request flagged as an inquiry could stop after the Quoting Agent and store a quote
   that a later request can accept.
