import pandas as pd
import numpy as np
import os
import time
import dotenv
import ast
from sqlalchemy.sql import text
from datetime import datetime, timedelta
from typing import Dict, List, Union
from sqlalchemy import create_engine, Engine

# Create an SQLite database
db_engine = create_engine("sqlite:///munder_difflin.db")

# List containing the different kinds of papers 
paper_supplies = [
    # Paper Types (priced per sheet unless specified)
    {"item_name": "A4 paper",                         "category": "paper",        "unit_price": 0.05},
    {"item_name": "Letter-sized paper",              "category": "paper",        "unit_price": 0.06},
    {"item_name": "Cardstock",                        "category": "paper",        "unit_price": 0.15},
    {"item_name": "Colored paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Glossy paper",                     "category": "paper",        "unit_price": 0.20},
    {"item_name": "Matte paper",                      "category": "paper",        "unit_price": 0.18},
    {"item_name": "Recycled paper",                   "category": "paper",        "unit_price": 0.08},
    {"item_name": "Eco-friendly paper",               "category": "paper",        "unit_price": 0.12},
    {"item_name": "Poster paper",                     "category": "paper",        "unit_price": 0.25},
    {"item_name": "Banner paper",                     "category": "paper",        "unit_price": 0.30},
    {"item_name": "Kraft paper",                      "category": "paper",        "unit_price": 0.10},
    {"item_name": "Construction paper",               "category": "paper",        "unit_price": 0.07},
    {"item_name": "Wrapping paper",                   "category": "paper",        "unit_price": 0.15},
    {"item_name": "Glitter paper",                    "category": "paper",        "unit_price": 0.22},
    {"item_name": "Decorative paper",                 "category": "paper",        "unit_price": 0.18},
    {"item_name": "Letterhead paper",                 "category": "paper",        "unit_price": 0.12},
    {"item_name": "Legal-size paper",                 "category": "paper",        "unit_price": 0.08},
    {"item_name": "Crepe paper",                      "category": "paper",        "unit_price": 0.05},
    {"item_name": "Photo paper",                      "category": "paper",        "unit_price": 0.25},
    {"item_name": "Uncoated paper",                   "category": "paper",        "unit_price": 0.06},
    {"item_name": "Butcher paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Heavyweight paper",                "category": "paper",        "unit_price": 0.20},
    {"item_name": "Standard copy paper",              "category": "paper",        "unit_price": 0.04},
    {"item_name": "Bright-colored paper",             "category": "paper",        "unit_price": 0.12},
    {"item_name": "Patterned paper",                  "category": "paper",        "unit_price": 0.15},

    # Product Types (priced per unit)
    {"item_name": "Paper plates",                     "category": "product",      "unit_price": 0.10},  # per plate
    {"item_name": "Paper cups",                       "category": "product",      "unit_price": 0.08},  # per cup
    {"item_name": "Paper napkins",                    "category": "product",      "unit_price": 0.02},  # per napkin
    {"item_name": "Disposable cups",                  "category": "product",      "unit_price": 0.10},  # per cup
    {"item_name": "Table covers",                     "category": "product",      "unit_price": 1.50},  # per cover
    {"item_name": "Envelopes",                        "category": "product",      "unit_price": 0.05},  # per envelope
    {"item_name": "Sticky notes",                     "category": "product",      "unit_price": 0.03},  # per sheet
    {"item_name": "Notepads",                         "category": "product",      "unit_price": 2.00},  # per pad
    {"item_name": "Invitation cards",                 "category": "product",      "unit_price": 0.50},  # per card
    {"item_name": "Flyers",                           "category": "product",      "unit_price": 0.15},  # per flyer
    {"item_name": "Party streamers",                  "category": "product",      "unit_price": 0.05},  # per roll
    {"item_name": "Decorative adhesive tape (washi tape)", "category": "product", "unit_price": 0.20},  # per roll
    {"item_name": "Paper party bags",                 "category": "product",      "unit_price": 0.25},  # per bag
    {"item_name": "Name tags with lanyards",          "category": "product",      "unit_price": 0.75},  # per tag
    {"item_name": "Presentation folders",             "category": "product",      "unit_price": 0.50},  # per folder

    # Large-format items (priced per unit)
    {"item_name": "Large poster paper (24x36 inches)", "category": "large_format", "unit_price": 1.00},
    {"item_name": "Rolls of banner paper (36-inch width)", "category": "large_format", "unit_price": 2.50},

    # Specialty papers
    {"item_name": "100 lb cover stock",               "category": "specialty",    "unit_price": 0.50},
    {"item_name": "80 lb text paper",                 "category": "specialty",    "unit_price": 0.40},
    {"item_name": "250 gsm cardstock",                "category": "specialty",    "unit_price": 0.30},
    {"item_name": "220 gsm poster paper",             "category": "specialty",    "unit_price": 0.35},
]

# Given below are some utility functions you can use to implement your multi-agent system

def generate_sample_inventory(paper_supplies: list, coverage: float = 0.4, seed: int = 137) -> pd.DataFrame:
    """
    Generate inventory for exactly a specified percentage of items from the full paper supply list.

    This function randomly selects exactly `coverage` × N items from the `paper_supplies` list,
    and assigns each selected item:
    - a random stock quantity between 200 and 800,
    - a minimum stock level between 50 and 150.

    The random seed ensures reproducibility of selection and stock levels.

    Args:
        paper_supplies (list): A list of dictionaries, each representing a paper item with
                               keys 'item_name', 'category', and 'unit_price'.
        coverage (float, optional): Fraction of items to include in the inventory (default is 0.4, or 40%).
        seed (int, optional): Random seed for reproducibility (default is 137).

    Returns:
        pd.DataFrame: A DataFrame with the selected items and assigned inventory values, including:
                      - item_name
                      - category
                      - unit_price
                      - current_stock
                      - min_stock_level
    """
    # Ensure reproducible random output
    np.random.seed(seed)

    # Calculate number of items to include based on coverage
    num_items = int(len(paper_supplies) * coverage)

    # Randomly select item indices without replacement
    selected_indices = np.random.choice(
        range(len(paper_supplies)),
        size=num_items,
        replace=False
    )

    # Extract selected items from paper_supplies list
    selected_items = [paper_supplies[i] for i in selected_indices]

    # Construct inventory records
    inventory = []
    for item in selected_items:
        inventory.append({
            "item_name": item["item_name"],
            "category": item["category"],
            "unit_price": item["unit_price"],
            "current_stock": np.random.randint(200, 800),  # Realistic stock range
            "min_stock_level": np.random.randint(50, 150)  # Reasonable threshold for reordering
        })

    # Return inventory as a pandas DataFrame
    return pd.DataFrame(inventory)

def init_database(db_engine: Engine, seed: int = 137) -> Engine:    
    """
    Set up the Munder Difflin database with all required tables and initial records.

    This function performs the following tasks:
    - Creates the 'transactions' table for logging stock orders and sales
    - Loads customer inquiries from 'quote_requests.csv' into a 'quote_requests' table
    - Loads previous quotes from 'quotes.csv' into a 'quotes' table, extracting useful metadata
    - Generates a random subset of paper inventory using `generate_sample_inventory`
    - Inserts initial financial records including available cash and starting stock levels

    Args:
        db_engine (Engine): A SQLAlchemy engine connected to the SQLite database.
        seed (int, optional): A random seed used to control reproducibility of inventory stock levels.
                              Default is 137.

    Returns:
        Engine: The same SQLAlchemy engine, after initializing all necessary tables and records.

    Raises:
        Exception: If an error occurs during setup, the exception is printed and raised.
    """
    try:
        # ----------------------------
        # 1. Create an empty 'transactions' table schema
        # ----------------------------
        transactions_schema = pd.DataFrame({
            "id": [],
            "item_name": [],
            "transaction_type": [],  # 'stock_orders' or 'sales'
            "units": [],             # Quantity involved
            "price": [],             # Total price for the transaction
            "transaction_date": [],  # ISO-formatted date
        })
        transactions_schema.to_sql("transactions", db_engine, if_exists="replace", index=False)

        # Set a consistent starting date
        initial_date = datetime(2025, 1, 1).isoformat()

        # ----------------------------
        # 2. Load and initialize 'quote_requests' table
        # ----------------------------
        quote_requests_df = pd.read_csv("quote_requests.csv")
        quote_requests_df["id"] = range(1, len(quote_requests_df) + 1)
        quote_requests_df.to_sql("quote_requests", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 3. Load and transform 'quotes' table
        # ----------------------------
        quotes_df = pd.read_csv("quotes.csv")
        quotes_df["request_id"] = range(1, len(quotes_df) + 1)
        quotes_df["order_date"] = initial_date

        # Unpack metadata fields (job_type, order_size, event_type) if present
        if "request_metadata" in quotes_df.columns:
            quotes_df["request_metadata"] = quotes_df["request_metadata"].apply(
                lambda x: ast.literal_eval(x) if isinstance(x, str) else x
            )
            quotes_df["job_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("job_type", ""))
            quotes_df["order_size"] = quotes_df["request_metadata"].apply(lambda x: x.get("order_size", ""))
            quotes_df["event_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("event_type", ""))

        # Retain only relevant columns
        quotes_df = quotes_df[[
            "request_id",
            "total_amount",
            "quote_explanation",
            "order_date",
            "job_type",
            "order_size",
            "event_type"
        ]]
        quotes_df.to_sql("quotes", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 4. Generate inventory and seed stock
        # ----------------------------
        inventory_df = generate_sample_inventory(paper_supplies, seed=seed)

        # Seed initial transactions
        initial_transactions = []

        # Add a starting cash balance via a dummy sales transaction
        initial_transactions.append({
            "item_name": None,
            "transaction_type": "sales",
            "units": None,
            "price": 50000.0,
            "transaction_date": initial_date,
        })

        # Add one stock order transaction per inventory item
        for _, item in inventory_df.iterrows():
            initial_transactions.append({
                "item_name": item["item_name"],
                "transaction_type": "stock_orders",
                "units": item["current_stock"],
                "price": item["current_stock"] * item["unit_price"],
                "transaction_date": initial_date,
            })

        # Commit transactions to database
        pd.DataFrame(initial_transactions).to_sql("transactions", db_engine, if_exists="append", index=False)

        # Save the inventory reference table
        inventory_df.to_sql("inventory", db_engine, if_exists="replace", index=False)

        return db_engine

    except Exception as e:
        print(f"Error initializing database: {e}")
        raise

def create_transaction(
    item_name: str,
    transaction_type: str,
    quantity: int,
    price: float,
    date: Union[str, datetime],
) -> int:
    """
    This function records a transaction of type 'stock_orders' or 'sales' with a specified
    item name, quantity, total price, and transaction date into the 'transactions' table of the database.

    Args:
        item_name (str): The name of the item involved in the transaction.
        transaction_type (str): Either 'stock_orders' or 'sales'.
        quantity (int): Number of units involved in the transaction.
        price (float): Total price of the transaction.
        date (str or datetime): Date of the transaction in ISO 8601 format.

    Returns:
        int: The ID of the newly inserted transaction.

    Raises:
        ValueError: If `transaction_type` is not 'stock_orders' or 'sales'.
        Exception: For other database or execution errors.
    """
    try:
        # Convert datetime to ISO string if necessary
        date_str = date.isoformat() if isinstance(date, datetime) else date

        # Validate transaction type
        if transaction_type not in {"stock_orders", "sales"}:
            raise ValueError("Transaction type must be 'stock_orders' or 'sales'")

        # Prepare transaction record as a single-row DataFrame
        transaction = pd.DataFrame([{
            "item_name": item_name,
            "transaction_type": transaction_type,
            "units": quantity,
            "price": price,
            "transaction_date": date_str,
        }])

        # Insert the record into the database
        transaction.to_sql("transactions", db_engine, if_exists="append", index=False)

        # Fetch and return the ID of the inserted row
        result = pd.read_sql("SELECT last_insert_rowid() as id", db_engine)
        return int(result.iloc[0]["id"])

    except Exception as e:
        print(f"Error creating transaction: {e}")
        raise

def get_all_inventory(as_of_date: str) -> Dict[str, int]:
    """
    Retrieve a snapshot of available inventory as of a specific date.

    This function calculates the net quantity of each item by summing 
    all stock orders and subtracting all sales up to and including the given date.

    Only items with positive stock are included in the result.

    Args:
        as_of_date (str): ISO-formatted date string (YYYY-MM-DD) representing the inventory cutoff.

    Returns:
        Dict[str, int]: A dictionary mapping item names to their current stock levels.
    """
    # SQL query to compute stock levels per item as of the given date
    query = """
        SELECT
            item_name,
            SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END) as stock
        FROM transactions
        WHERE item_name IS NOT NULL
        AND transaction_date <= :as_of_date
        GROUP BY item_name
        HAVING stock > 0
    """

    # Execute the query with the date parameter
    result = pd.read_sql(query, db_engine, params={"as_of_date": as_of_date})

    # Convert the result into a dictionary {item_name: stock}
    return dict(zip(result["item_name"], result["stock"]))

def get_stock_level(item_name: str, as_of_date: Union[str, datetime]) -> pd.DataFrame:
    """
    Retrieve the stock level of a specific item as of a given date.

    This function calculates the net stock by summing all 'stock_orders' and 
    subtracting all 'sales' transactions for the specified item up to the given date.

    Args:
        item_name (str): The name of the item to look up.
        as_of_date (str or datetime): The cutoff date (inclusive) for calculating stock.

    Returns:
        pd.DataFrame: A single-row DataFrame with columns 'item_name' and 'current_stock'.
    """
    # Convert date to ISO string format if it's a datetime object
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # SQL query to compute net stock level for the item
    stock_query = """
        SELECT
            item_name,
            COALESCE(SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END), 0) AS current_stock
        FROM transactions
        WHERE item_name = :item_name
        AND transaction_date <= :as_of_date
    """

    # Execute query and return result as a DataFrame
    return pd.read_sql(
        stock_query,
        db_engine,
        params={"item_name": item_name, "as_of_date": as_of_date},
    )

def get_supplier_delivery_date(input_date_str: str, quantity: int) -> str:
    """
    Estimate the supplier delivery date based on the requested order quantity and a starting date.

    Delivery lead time increases with order size:
        - ≤10 units: same day
        - 11–100 units: 1 day
        - 101–1000 units: 4 days
        - >1000 units: 7 days

    Args:
        input_date_str (str): The starting date in ISO format (YYYY-MM-DD).
        quantity (int): The number of units in the order.

    Returns:
        str: Estimated delivery date in ISO format (YYYY-MM-DD).
    """
    # Debug log (comment out in production if needed)
    print(f"FUNC (get_supplier_delivery_date): Calculating for qty {quantity} from date string '{input_date_str}'")

    # Attempt to parse the input date
    try:
        input_date_dt = datetime.fromisoformat(input_date_str.split("T")[0])
    except (ValueError, TypeError):
        # Fallback to current date on format error
        print(f"WARN (get_supplier_delivery_date): Invalid date format '{input_date_str}', using today as base.")
        input_date_dt = datetime.now()

    # Determine delivery delay based on quantity
    if quantity <= 10:
        days = 0
    elif quantity <= 100:
        days = 1
    elif quantity <= 1000:
        days = 4
    else:
        days = 7

    # Add delivery days to the starting date
    delivery_date_dt = input_date_dt + timedelta(days=days)

    # Return formatted delivery date
    return delivery_date_dt.strftime("%Y-%m-%d")

def get_cash_balance(as_of_date: Union[str, datetime]) -> float:
    """
    Calculate the current cash balance as of a specified date.

    The balance is computed by subtracting total stock purchase costs ('stock_orders')
    from total revenue ('sales') recorded in the transactions table up to the given date.

    Args:
        as_of_date (str or datetime): The cutoff date (inclusive) in ISO format or as a datetime object.

    Returns:
        float: Net cash balance as of the given date. Returns 0.0 if no transactions exist or an error occurs.
    """
    try:
        # Convert date to ISO format if it's a datetime object
        if isinstance(as_of_date, datetime):
            as_of_date = as_of_date.isoformat()

        # Query all transactions on or before the specified date
        transactions = pd.read_sql(
            "SELECT * FROM transactions WHERE transaction_date <= :as_of_date",
            db_engine,
            params={"as_of_date": as_of_date},
        )

        # Compute the difference between sales and stock purchases
        if not transactions.empty:
            total_sales = transactions.loc[transactions["transaction_type"] == "sales", "price"].sum()
            total_purchases = transactions.loc[transactions["transaction_type"] == "stock_orders", "price"].sum()
            return float(total_sales - total_purchases)

        return 0.0

    except Exception as e:
        print(f"Error getting cash balance: {e}")
        return 0.0


def generate_financial_report(as_of_date: Union[str, datetime]) -> Dict:
    """
    Generate a complete financial report for the company as of a specific date.

    This includes:
    - Cash balance
    - Inventory valuation
    - Combined asset total
    - Itemized inventory breakdown
    - Top 5 best-selling products

    Args:
        as_of_date (str or datetime): The date (inclusive) for which to generate the report.

    Returns:
        Dict: A dictionary containing the financial report fields:
            - 'as_of_date': The date of the report
            - 'cash_balance': Total cash available
            - 'inventory_value': Total value of inventory
            - 'total_assets': Combined cash and inventory value
            - 'inventory_summary': List of items with stock and valuation details
            - 'top_selling_products': List of top 5 products by revenue
    """
    # Normalize date input
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # Get current cash balance
    cash = get_cash_balance(as_of_date)

    # Get current inventory snapshot
    inventory_df = pd.read_sql("SELECT * FROM inventory", db_engine)
    inventory_value = 0.0
    inventory_summary = []

    # Compute total inventory value and summary by item
    for _, item in inventory_df.iterrows():
        stock_info = get_stock_level(item["item_name"], as_of_date)
        stock = stock_info["current_stock"].iloc[0]
        item_value = stock * item["unit_price"]
        inventory_value += item_value

        inventory_summary.append({
            "item_name": item["item_name"],
            "stock": stock,
            "unit_price": item["unit_price"],
            "value": item_value,
        })

    # Identify top-selling products by revenue
    top_sales_query = """
        SELECT item_name, SUM(units) as total_units, SUM(price) as total_revenue
        FROM transactions
        WHERE transaction_type = 'sales' AND transaction_date <= :date
        GROUP BY item_name
        ORDER BY total_revenue DESC
        LIMIT 5
    """
    top_sales = pd.read_sql(top_sales_query, db_engine, params={"date": as_of_date})
    top_selling_products = top_sales.to_dict(orient="records")

    return {
        "as_of_date": as_of_date,
        "cash_balance": cash,
        "inventory_value": inventory_value,
        "total_assets": cash + inventory_value,
        "inventory_summary": inventory_summary,
        "top_selling_products": top_selling_products,
    }


def search_quote_history(search_terms: List[str], limit: int = 5) -> List[Dict]:
    """
    Retrieve a list of historical quotes that match any of the provided search terms.

    The function searches both the original customer request (from `quote_requests`) and
    the explanation for the quote (from `quotes`) for each keyword. Results are sorted by
    most recent order date and limited by the `limit` parameter.

    Args:
        search_terms (List[str]): List of terms to match against customer requests and explanations.
        limit (int, optional): Maximum number of quote records to return. Default is 5.

    Returns:
        List[Dict]: A list of matching quotes, each represented as a dictionary with fields:
            - original_request
            - total_amount
            - quote_explanation
            - job_type
            - order_size
            - event_type
            - order_date
    """
    conditions = []
    params = {}

    # Build SQL WHERE clause using LIKE filters for each search term
    for i, term in enumerate(search_terms):
        param_name = f"term_{i}"
        conditions.append(
            f"(LOWER(qr.response) LIKE :{param_name} OR "
            f"LOWER(q.quote_explanation) LIKE :{param_name})"
        )
        params[param_name] = f"%{term.lower()}%"

    # Combine conditions; fallback to always-true if no terms provided
    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # Final SQL query to join quotes with quote_requests
    query = f"""
        SELECT
            qr.response AS original_request,
            q.total_amount,
            q.quote_explanation,
            q.job_type,
            q.order_size,
            q.event_type,
            q.order_date
        FROM quotes q
        JOIN quote_requests qr ON q.request_id = qr.id
        WHERE {where_clause}
        ORDER BY q.order_date DESC
        LIMIT {limit}
    """

    # Execute parameterized query
    with db_engine.connect() as conn:
        result = conn.execute(text(query), params)
        return [dict(row._mapping) for row in result]

########################
########################
########################
# YOUR MULTI AGENT STARTS HERE
########################
########################
########################

# =====================================================================================
# Multi-agent sales system for the Beaver's Choice Paper Company
# (the starter calls the company "Munder Difflin"; the database file keeps that name).
#
# Framework: pydantic-ai. Five agents, all text based:
#   1. Orchestrator      - talks to the customer, delegates to the workers, writes the reply
#   2. Inventory Agent   - maps the request to catalog items, checks stock, reorder needs
#                          and supplier lead times against the customer's deadline
#   3. Quoting Agent     - prices the fulfillable lines, applies bulk discounts and uses
#                          the quote history to explain the price
#   4. Sales Agent       - finalises the order: supplier purchases for shortfalls and
#                          safety stock, then the sales transactions
#   5. Business Advisor  - runs once after all requests and recommends operational changes
#
# Numbers never travel through the LLM: tools compute stock, prices and transactions and
# store them in a per-request ``RequestState``; agents decide *what* to call and write the
# explanations. See diagrams/agent_workflow.png for the architecture.
# =====================================================================================

import json
import sys
from dataclasses import dataclass, field
from typing import Optional

from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.usage import UsageLimits

# Set up and load your env parameters and instantiate your model.
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")
dotenv.load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def build_model() -> OpenAIChatModel:
    """Create the chat model from OPENAI_BASE_URL / OPENAI_API_KEY (or the Udacity key).

    Any OpenAI-compatible endpoint works: the local Codex proxy (tools/codex_proxy.py),
    the Vocareum endpoint, or api.openai.com.
    """
    base_url = os.getenv("OPENAI_BASE_URL", "https://openai.vocareum.com/v1")
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("UDACITY_OPENAI_API_KEY") or "missing-key"
    return OpenAIChatModel(MODEL_NAME, provider=OpenAIProvider(base_url=base_url, api_key=api_key))


llm_model = build_model()

# ------------------------------------------------------------------------------------
# Business rules (internal; never shown to customers)
# ------------------------------------------------------------------------------------
CATALOG: Dict[str, dict] = {item["item_name"]: item for item in paper_supplies}

# Bulk discount tiers on the total number of units in an order: (minimum units, rate).
BULK_DISCOUNT_TIERS = [(10_000, 0.15), (5_000, 0.10), (1_000, 0.05), (0, 0.0)]

# Customers pay the catalog list price; our supplier charges this share of it.
SUPPLIER_COST_RATIO = 0.60

# Days to ship an order from our warehouse to the customer.
CUSTOMER_SHIPPING_DAYS = 1

# When stock would drop below the minimum level we replenish up to this multiple of it.
SAFETY_STOCK_MULTIPLIER = 2

# Supplier purchases may never push the cash balance below this reserve.
CASH_RESERVE = 5_000.0

# Guard rail against runaway agent loops (LLM requests per customer request).
MAX_LLM_REQUESTS_PER_CUSTOMER_REQUEST = 60

# When the LLM backend reports an exhausted quota (HTTP 429), wait and retry the same request
# for up to this many minutes before aborting the evaluation (0 = abort immediately).
LLM_QUOTA_WAIT_MINUTES = float(os.getenv("LLM_QUOTA_WAIT_MINUTES", "0"))
LLM_QUOTA_RETRY_SECONDS = 300


class LLMBackendUnavailable(RuntimeError):
    """The LLM backend is out of quota; continuing would only produce fallback replies."""


def _to_date(value: str) -> datetime:
    """Parse an ISO date (YYYY-MM-DD, time part ignored)."""
    return datetime.fromisoformat(str(value).split("T")[0])


def _iso(value: datetime) -> str:
    return value.strftime("%Y-%m-%d")


def min_stock_level_for(item_name: str) -> int:
    """Minimum stock level from the inventory reference table (0 for items we do not stock)."""
    rows = pd.read_sql(
        "SELECT min_stock_level FROM inventory WHERE item_name = :item_name",
        db_engine,
        params={"item_name": item_name},
    )
    return int(rows["min_stock_level"].iloc[0]) if not rows.empty else 0


def ensure_inventory_record(item_name: str) -> None:
    """Add a catalog item to the inventory reference table the first time we buy it.

    generate_financial_report() values only items listed in that table, so items sourced
    on demand would otherwise be invisible in the inventory value.
    """
    exists = pd.read_sql(
        "SELECT COUNT(*) AS n FROM inventory WHERE item_name = :item_name",
        db_engine,
        params={"item_name": item_name},
    )["n"].iloc[0]
    if not exists:
        item = CATALOG[item_name]
        pd.DataFrame([{
            "item_name": item_name,
            "category": item["category"],
            "unit_price": item["unit_price"],
            "current_stock": 0,
            "min_stock_level": 0,
        }]).to_sql("inventory", db_engine, if_exists="append", index=False)


def bulk_discount_rate(total_units: int) -> float:
    """Return the discount rate for an order with ``total_units`` units."""
    for minimum_units, rate in BULK_DISCOUNT_TIERS:
        if total_units >= minimum_units:
            return rate
    return 0.0


def catalog_listing() -> str:
    """Catalog names grouped by category, for the inventory agent's instructions."""
    lines = []
    for category in ("paper", "product", "large_format", "specialty"):
        names = [n for n, item in CATALOG.items() if item["category"] == category]
        lines.append(f"- {category}: " + "; ".join(names))
    return "\n".join(lines)


# ------------------------------------------------------------------------------------
# Shared per-request state (the "blackboard" the agents' tools read and write)
# ------------------------------------------------------------------------------------
class LineAvailability(BaseModel):
    """Result of check_item_availability for one catalog item (computed, not generated)."""
    item_name: str
    requested_quantity: int
    stock_on_hand: int
    min_stock_level: int
    reorder_quantity: int
    supplier_cost: float
    earliest_delivery_date: str
    need_by_date: str
    can_fulfill: bool
    customer_reason: str  # safe to show to the customer


class QuoteLine(BaseModel):
    item_name: str
    quantity: int
    unit_price: float
    list_total: float
    discounted_total: float


class Quote(BaseModel):
    lines: List[QuoteLine]
    total_units: int
    subtotal: float
    discount_rate: float
    discount_amount: float
    total: float
    delivery_date: str


class RequestedLine(BaseModel):
    """One product the customer asked for, as understood by the inventory agent."""
    requested_text: str = Field(description="The product as the customer wrote it, e.g. '200 sheets of A4 glossy paper'.")
    catalog_item: Optional[str] = Field(description="Exact catalog item name, or null if we do not carry the product.")
    quantity: int = Field(description="Quantity in catalog units (sheets, rolls, cups, ...).")
    note: str = Field(description="Assumptions (unit conversions, interpretation) or why there is no catalog match.")


class InventoryReport(BaseModel):
    """Structured output of the inventory agent."""
    need_by_date: str = Field(description="Customer deadline as YYYY-MM-DD.")
    lines: List[RequestedLine]


@dataclass
class RequestState:
    """Everything the agents learn and do while handling one customer request."""
    request_id: int
    request_text: str
    request_date: str
    customer_context: str = ""
    need_by_date: Optional[str] = None
    availability: Dict[str, LineAvailability] = field(default_factory=dict)
    requested_lines: List[RequestedLine] = field(default_factory=list)
    quote: Optional[Quote] = None
    quote_explanation: str = ""
    supplier_orders: Dict[str, int] = field(default_factory=dict)  # item -> transaction id
    sales: Dict[str, int] = field(default_factory=dict)  # item -> transaction id
    trace_log: List[str] = field(default_factory=list)

    @property
    def order_reference(self) -> str:
        return f"BCP-{self.request_id:04d}"

    def fulfillable_items(self) -> List[str]:
        """Matched, checked items that can be delivered by the deadline."""
        matched = {line.catalog_item for line in self.requested_lines if line.catalog_item}
        return [name for name, a in self.availability.items() if a.can_fulfill and name in matched]


def trace(state: RequestState, agent_name: str, message: str) -> None:
    """Print a live, readable trace line and keep it for the run log."""
    line = f"    [{agent_name}] {message}"
    state.trace_log.append(line)
    print(line, flush=True)


"""Set up tools for your agents to use, these should be methods that combine the database functions above
 and apply criteria to them to ensure that the flow of the system is correct."""

# ------------------------------------------------------------------------------------
# Agents (tools are attached below with decorators)
# ------------------------------------------------------------------------------------
inventory_agent = Agent(
    llm_model,
    name="inventory_agent",
    deps_type=RequestState,
    output_type=InventoryReport,
    retries=3,
    instructions=f"""You are the Inventory Agent of the Beaver's Choice Paper Company.
Your only job: turn the customer's request into catalog items and check whether each can be
delivered by the customer's deadline. You never price, sell or buy anything.

Product catalog (use these names EXACTLY, character for character):
{catalog_listing()}

Matching rules:
- Map each requested product to the single closest catalog item by product type.
  Synonyms: printer/copy/printing paper -> "Standard copy paper" (but "A4 paper" when the
  customer says A4 white/printer paper); glossy -> "Glossy paper"; matte -> "Matte paper";
  cardstock of any colour/weight -> "Cardstock"; colored/colorful/assorted paper -> "Colored paper";
  construction paper -> "Construction paper"; poster paper -> "Poster paper";
  posters or poster boards 24x36 -> "Large poster paper (24x36 inches)"; streamers -> "Party streamers";
  washi tape -> "Decorative adhesive tape (washi tape)"; napkins -> "Paper napkins";
  cups -> "Paper cups"; plates -> "Paper plates"; envelopes -> "Envelopes"; flyers -> "Flyers".
- Our sheet papers come in A4/letter size only. Other formats (A3, A5, ...) are NOT carried.
  Products outside the catalog (balloons, tickets, cardboard, ...) are NOT carried.
  For anything not carried set catalog_item to null and explain in note.
- Convert to catalog units: 1 ream = 500 sheets. If a pack size is not stated, treat each
  pack/packet/box as one unit and say so in note. Merge duplicates of the same catalog item.

Procedure:
1. Determine the customer's need-by date (YYYY-MM-DD). If none is given, use the request date
   plus 14 days.
2. Call check_item_availability once for EVERY matched line (you may call them in parallel).
   Optionally call get_inventory_snapshot to see what is in stock.
3. Return the InventoryReport with every requested product (matched and not carried).""",
)

quoting_agent = Agent(
    llm_model,
    name="quoting_agent",
    deps_type=RequestState,
    output_type=str,
    retries=3,
    instructions="""You are the Quoting Agent of the Beaver's Choice Paper Company.
Your only job is pricing. Steps:
1. Call find_similar_past_quotes with 1-3 short keywords from the request (e.g. a product
   type and the event type) to see how similar orders were priced in the past.
2. Call calculate_quote exactly once. It prices the fulfillable lines at list price and applies
   our standard bulk discount tiers (5% from 1,000 units, 10% from 5,000, 15% from 10,000).
3. Answer with a short customer-facing pricing explanation (2-4 sentences): unit prices,
   the discount tier and why it applies, and the total. You may mention that the price is in
   line with comparable past orders. Never mention supplier costs, margins or stock levels.""",
)

sales_agent = Agent(
    llm_model,
    name="sales_agent",
    deps_type=RequestState,
    output_type=str,
    retries=3,
    instructions="""You are the Sales Agent of the Beaver's Choice Paper Company.
Your only job is to finalise an accepted quote in the database. Steps:
1. For every quoted item whose reorder_quantity is greater than 0, call
   order_stock_from_supplier(item_name) first (calls may be parallel).
2. Then call record_sale(item_name) for every quoted item.
3. Call get_financial_snapshot once at the end.
4. Answer with a short internal confirmation: items sold, supplier orders placed, and any
   item that could not be completed with the reason returned by the tool.""",
)

business_advisor_agent = Agent(
    llm_model,
    name="business_advisor_agent",
    output_type=str,
    retries=2,
    instructions="""You are the Business Advisor of the Beaver's Choice Paper Company.
After a period of sales you review the company's transactions and financial position and
recommend concrete operational changes that improve efficiency and revenue (stocking,
pricing/discounts, product range, supplier ordering). Use the tools to get facts first.
Write a concise markdown report: 'Key figures', 'Observations', 'Recommendations'
(3-5 numbered, each tied to a figure). Internal audience, so internal numbers are fine.""",
)

orchestrator_agent = Agent(
    llm_model,
    name="orchestrator_agent",
    deps_type=RequestState,
    output_type=str,
    retries=3,
    instructions="""You are the Orchestrator and customer contact of the Beaver's Choice Paper Company.
Every customer message is a purchase request: if items can be delivered on time we quote
them and book the order right away. You do not compute anything yourself; you delegate:
1. Call delegate_inventory_check.
2. If at least one item can be fulfilled: call delegate_quote, then delegate_order_finalization.
   If nothing can be fulfilled, skip both.
3. Write the reply to the customer (plain text, friendly, concise) containing:
   - the order reference (only if an order was booked);
   - for each fulfilled item: the catalog product name, quantity, unit price and line total;
   - the bulk discount applied and why, and the final total;
   - the delivery date;
   - for each item we cannot supply: what it was and why (not carried, or not deliverable
     before their deadline), plus a helpful alternative where obvious.
Never reveal supplier costs, margins, cash balance, exact stock counts, internal tool or
agent names, or error messages. Do not invent prices or dates: use only what the tools return.
Do not include the customer's personal details; address them generically.""",
)


# ------------------------------------------------------------------------------------
# Tools for inventory agent
# ------------------------------------------------------------------------------------
@inventory_agent.tool
async def get_inventory_snapshot(ctx: RunContext[RequestState]) -> Dict[str, int]:
    """List every item currently in stock with its quantity, as of the request date."""
    snapshot = get_all_inventory(ctx.deps.request_date)
    trace(ctx.deps, "Inventory Agent", f"get_inventory_snapshot -> {len(snapshot)} items in stock")
    return {name: int(qty) for name, qty in snapshot.items()}


@inventory_agent.tool
async def check_item_availability(
    ctx: RunContext[RequestState], item_name: str, quantity: int, need_by_date: str
) -> dict:
    """Check whether a catalog item can be delivered to the customer by their deadline.

    Looks up current stock, works out whether a supplier order is needed (to cover a
    shortfall and restore the minimum stock level), and compares the earliest delivery date
    with the customer's deadline.

    Args:
        item_name: Exact catalog item name.
        quantity: Requested quantity in catalog units.
        need_by_date: Customer deadline, YYYY-MM-DD.
    """
    state = ctx.deps
    if item_name not in CATALOG:
        raise ModelRetry(f"'{item_name}' is not an exact catalog name. Use a catalog name or mark the product as not carried.")
    if quantity <= 0:
        raise ModelRetry("quantity must be a positive number of catalog units")
    try:
        deadline = _to_date(need_by_date)
    except ValueError:
        raise ModelRetry("need_by_date must be formatted YYYY-MM-DD")

    request_day = _to_date(state.request_date)
    stock = int(get_stock_level(item_name, state.request_date)["current_stock"].iloc[0])
    min_level = min_stock_level_for(item_name)

    # Reorder when stock after this order would fall below the minimum level.
    projected = stock - quantity
    reorder_quantity = SAFETY_STOCK_MULTIPLIER * min_level - projected if projected < min_level else 0
    supplier_cost = round(reorder_quantity * CATALOG[item_name]["unit_price"] * SUPPLIER_COST_RATIO, 2)

    if stock >= quantity:
        # Shipped from stock; a replenishment order (if any) does not delay the customer.
        delivery = request_day + timedelta(days=CUSTOMER_SHIPPING_DAYS)
    else:
        supplier_date = _to_date(get_supplier_delivery_date(state.request_date, reorder_quantity))
        delivery = supplier_date + timedelta(days=CUSTOMER_SHIPPING_DAYS)

    can_fulfill = delivery <= deadline
    reason = f"Available; earliest delivery {_iso(delivery)}."
    if not can_fulfill:
        reason = (f"Not enough stock for this quantity; restocking means the earliest delivery is "
                  f"{_iso(delivery)}, after the requested deadline of {_iso(deadline)}.")
    elif reorder_quantity > 0:
        cash = get_cash_balance(state.request_date)
        if cash - supplier_cost < CASH_RESERVE:
            can_fulfill = False
            reason = "We cannot source this quantity at the moment."

    record = LineAvailability(
        item_name=item_name, requested_quantity=quantity, stock_on_hand=stock,
        min_stock_level=min_level, reorder_quantity=int(reorder_quantity), supplier_cost=supplier_cost,
        earliest_delivery_date=_iso(delivery), need_by_date=_iso(deadline),
        can_fulfill=can_fulfill, customer_reason=reason,
    )
    state.availability[item_name] = record
    state.need_by_date = _iso(deadline)
    trace(state, "Inventory Agent",
          f"check_item_availability({item_name}, {quantity}) -> stock {stock}, reorder {record.reorder_quantity}, "
          f"delivery {record.earliest_delivery_date}, {'OK' if can_fulfill else 'NOT fulfillable'}")
    return {
        "item_name": item_name,
        "stock_on_hand": stock,
        "reorder_quantity": record.reorder_quantity,
        "earliest_delivery_date": record.earliest_delivery_date,
        "can_fulfill": can_fulfill,
        "reason": reason,
    }


@inventory_agent.output_validator
async def validate_inventory_report(ctx: RunContext[RequestState], report: InventoryReport) -> InventoryReport:
    """Every matched line must use a catalog name and have been checked with the same quantity."""
    for line in report.lines:
        if line.catalog_item is None:
            continue
        if line.catalog_item not in CATALOG:
            raise ModelRetry(f"'{line.catalog_item}' is not an exact catalog name.")
        checked = ctx.deps.availability.get(line.catalog_item)
        if checked is None or checked.requested_quantity != line.quantity:
            raise ModelRetry(f"Call check_item_availability for '{line.catalog_item}' with quantity {line.quantity} first.")
    ctx.deps.requested_lines = report.lines
    ctx.deps.need_by_date = report.need_by_date
    return report


# ------------------------------------------------------------------------------------
# Tools for quoting agent
# ------------------------------------------------------------------------------------
@quoting_agent.tool
async def find_similar_past_quotes(ctx: RunContext[RequestState], search_terms: List[str]) -> List[dict]:
    """Search the quote history for similar past orders.

    Args:
        search_terms: 1-3 short keywords, e.g. ["cardstock", "ceremony"].
    """
    results = search_quote_history(search_terms, limit=5)
    if not results:  # the helper ANDs the terms; fall back to single terms
        for term in search_terms:
            results += search_quote_history([term], limit=3)
            if len(results) >= 5:
                break
    trace(ctx.deps, "Quoting Agent", f"find_similar_past_quotes({search_terms}) -> {len(results)} matches")
    return [{
        "total_amount": r["total_amount"],
        "order_size": r["order_size"],
        "event_type": r["event_type"],
        "quote_explanation": str(r["quote_explanation"])[:300],
    } for r in results[:5]]


@quoting_agent.tool
async def calculate_quote(ctx: RunContext[RequestState]) -> dict:
    """Price all fulfillable items at catalog list price and apply the bulk discount tier.

    Takes no arguments: it uses the inventory check stored for this request.
    """
    state = ctx.deps
    items = state.fulfillable_items()
    if not items:
        raise ModelRetry("There are no fulfillable items to quote.")
    total_units = sum(state.availability[name].requested_quantity for name in items)
    rate = bulk_discount_rate(total_units)
    lines = []
    for name in items:
        qty = state.availability[name].requested_quantity
        unit_price = CATALOG[name]["unit_price"]
        list_total = round(qty * unit_price, 2)
        lines.append(QuoteLine(item_name=name, quantity=qty, unit_price=unit_price,
                               list_total=list_total, discounted_total=round(list_total * (1 - rate), 2)))
    subtotal = round(sum(line.list_total for line in lines), 2)
    total = round(sum(line.discounted_total for line in lines), 2)
    delivery = max(state.availability[name].earliest_delivery_date for name in items)
    state.quote = Quote(lines=lines, total_units=total_units, subtotal=subtotal, discount_rate=rate,
                        discount_amount=round(subtotal - total, 2), total=total, delivery_date=delivery)
    trace(state, "Quoting Agent",
          f"calculate_quote -> {len(lines)} lines, {total_units} units, discount {rate:.0%}, total ${total:,.2f}")
    return state.quote.model_dump()


@quoting_agent.output_validator
async def validate_quote_explanation(ctx: RunContext[RequestState], explanation: str) -> str:
    if ctx.deps.quote is None:
        raise ModelRetry("Call calculate_quote before answering.")
    ctx.deps.quote_explanation = explanation
    return explanation


# ------------------------------------------------------------------------------------
# Tools for ordering (sales) agent
# ------------------------------------------------------------------------------------
@sales_agent.tool
async def check_cash_balance(ctx: RunContext[RequestState]) -> float:
    """Current cash balance of the company as of the request date."""
    cash = get_cash_balance(ctx.deps.request_date)
    trace(ctx.deps, "Sales Agent", f"check_cash_balance -> ${cash:,.2f}")
    return round(cash, 2)


@sales_agent.tool
async def order_stock_from_supplier(ctx: RunContext[RequestState], item_name: str) -> dict:
    """Place the supplier order for a quoted item (quantity comes from the inventory check).

    Args:
        item_name: Exact catalog item name of a quoted item.
    """
    state = ctx.deps
    if state.quote is None or item_name not in {line.item_name for line in state.quote.lines}:
        raise ModelRetry(f"'{item_name}' is not part of the accepted quote.")
    if item_name in state.supplier_orders:
        return {"status": "already_ordered", "transaction_id": state.supplier_orders[item_name]}
    check = state.availability[item_name]
    if check.reorder_quantity <= 0:
        return {"status": "not_needed"}
    cash = get_cash_balance(state.request_date)
    if cash - check.supplier_cost < CASH_RESERVE:
        trace(state, "Sales Agent", f"order_stock_from_supplier({item_name}) refused: cash reserve")
        return {"status": "refused", "reason": "insufficient cash reserve for this purchase"}
    ensure_inventory_record(item_name)
    transaction_id = create_transaction(item_name, "stock_orders", check.reorder_quantity,
                                        check.supplier_cost, state.request_date)
    state.supplier_orders[item_name] = transaction_id
    trace(state, "Sales Agent",
          f"order_stock_from_supplier({item_name}) -> {check.reorder_quantity} units, ${check.supplier_cost:,.2f}")
    return {"status": "ordered", "units": check.reorder_quantity, "cost": check.supplier_cost,
            "supplier_delivery_date": get_supplier_delivery_date(state.request_date, check.reorder_quantity)}


@sales_agent.tool
async def record_sale(ctx: RunContext[RequestState], item_name: str) -> dict:
    """Record the sale of a quoted item at its quoted (discounted) price.

    Args:
        item_name: Exact catalog item name of a quoted item.
    """
    state = ctx.deps
    line = next((l for l in (state.quote.lines if state.quote else []) if l.item_name == item_name), None)
    if line is None:
        raise ModelRetry(f"'{item_name}' is not part of the accepted quote.")
    if item_name in state.sales:
        return {"status": "already_recorded", "transaction_id": state.sales[item_name]}
    stock = int(get_stock_level(item_name, state.request_date)["current_stock"].iloc[0])
    if stock < line.quantity:
        raise ModelRetry(f"Only {stock} units of '{item_name}' in stock; call order_stock_from_supplier first.")
    transaction_id = create_transaction(item_name, "sales", line.quantity, line.discounted_total, state.request_date)
    state.sales[item_name] = transaction_id
    trace(state, "Sales Agent", f"record_sale({item_name}) -> {line.quantity} units, ${line.discounted_total:,.2f}")
    return {"status": "sold", "units": line.quantity, "revenue": line.discounted_total}


@sales_agent.tool
async def get_financial_snapshot(ctx: RunContext[RequestState]) -> dict:
    """Cash balance, inventory value and total assets after the order (internal use)."""
    report = generate_financial_report(ctx.deps.request_date)
    trace(ctx.deps, "Sales Agent",
          f"get_financial_snapshot -> cash ${report['cash_balance']:,.2f}, inventory ${report['inventory_value']:,.2f}")
    return {key: round(float(report[key]), 2) for key in ("cash_balance", "inventory_value", "total_assets")}


@sales_agent.output_validator
async def validate_sales_confirmation(ctx: RunContext[RequestState], confirmation: str) -> str:
    missing = [l.item_name for l in ctx.deps.quote.lines if l.item_name not in ctx.deps.sales] if ctx.deps.quote else []
    if missing:
        raise ModelRetry(f"These quoted items have no sale recorded yet: {missing}. Order stock first if needed, then record_sale.")
    return confirmation


# ------------------------------------------------------------------------------------
# Tools for the business advisor agent
# ------------------------------------------------------------------------------------
@business_advisor_agent.tool_plain
async def get_financial_report(as_of_date: str) -> dict:
    """Financial report (cash, inventory value, top sellers, low-stock items) as of a date.

    Args:
        as_of_date: YYYY-MM-DD.
    """
    report = generate_financial_report(as_of_date)
    low_stock = []
    levels = pd.read_sql("SELECT item_name, min_stock_level FROM inventory", db_engine)
    minimums = dict(zip(levels["item_name"], levels["min_stock_level"]))
    for item in report["inventory_summary"]:
        if int(item["stock"]) < int(minimums.get(item["item_name"], 0)):
            low_stock.append({"item_name": item["item_name"], "stock": int(item["stock"])})
    return {
        "as_of_date": report["as_of_date"],
        "cash_balance": round(float(report["cash_balance"]), 2),
        "inventory_value": round(float(report["inventory_value"]), 2),
        "total_assets": round(float(report["total_assets"]), 2),
        "top_selling_products": report["top_selling_products"],
        "items_below_min_stock": low_stock,
    }


@business_advisor_agent.tool_plain
async def get_transaction_summary() -> dict:
    """Totals of sales and supplier purchases booked after the opening balance (2025-01-01)."""
    rows = pd.read_sql(
        """SELECT transaction_type, COUNT(*) AS n, SUM(units) AS units, ROUND(SUM(price), 2) AS amount
           FROM transactions WHERE item_name IS NOT NULL AND transaction_date > '2025-01-01T00:00:00'
           GROUP BY transaction_type""",
        db_engine,
    )
    return {"by_type": rows.to_dict(orient="records")}


# ------------------------------------------------------------------------------------
# Set up your agents and create an orchestration agent that will manage them.
# Delegation tools: the orchestrator hands work to the worker agents.
# ------------------------------------------------------------------------------------
@orchestrator_agent.tool
async def delegate_inventory_check(ctx: RunContext[RequestState]) -> dict:
    """Ask the Inventory Agent which requested items we carry and can deliver on time."""
    state = ctx.deps
    trace(state, "Orchestrator", "-> Inventory Agent: map items, check stock and deadlines")
    prompt = (f"Customer request (received {state.request_date}):\n{state.request_text}\n\n"
              f"Request date: {state.request_date}")
    result = await inventory_agent.run(prompt, deps=state, usage=ctx.usage)
    report = result.output
    items = []
    for line in report.lines:
        if line.catalog_item is None:
            items.append({"requested": line.requested_text, "status": "not carried", "note": line.note})
            continue
        check = state.availability[line.catalog_item]
        items.append({
            "requested": line.requested_text,
            "catalog_item": line.catalog_item,
            "quantity": line.quantity,
            "status": "can fulfill" if check.can_fulfill else "cannot fulfill",
            "earliest_delivery_date": check.earliest_delivery_date,
            "reason": check.customer_reason,
            "note": line.note,
        })
    fulfillable = len(state.fulfillable_items())
    trace(state, "Orchestrator", f"<- Inventory Agent: {fulfillable} of {len(report.lines)} lines fulfillable")
    return {"need_by_date": report.need_by_date, "items": items, "fulfillable_item_count": fulfillable}


@orchestrator_agent.tool
async def delegate_quote(ctx: RunContext[RequestState]) -> dict:
    """Ask the Quoting Agent to price the fulfillable items (with bulk discount)."""
    state = ctx.deps
    if not state.fulfillable_items():
        return {"error": "Nothing can be fulfilled, so there is nothing to quote."}
    trace(state, "Orchestrator", "-> Quoting Agent: price fulfillable items")
    prompt = (f"Customer request (received {state.request_date}):\n{state.request_text}\n\n"
              f"Fulfillable items: {state.fulfillable_items()}")
    result = await quoting_agent.run(prompt, deps=state, usage=ctx.usage)
    quote = state.quote
    trace(state, "Orchestrator", f"<- Quoting Agent: total ${quote.total:,.2f}")
    return {
        "lines": [{"item": l.item_name, "quantity": l.quantity, "unit_price": l.unit_price,
                   "line_total_before_discount": l.list_total} for l in quote.lines],
        "subtotal": quote.subtotal,
        "bulk_discount_rate": quote.discount_rate,
        "discount_amount": quote.discount_amount,
        "total": quote.total,
        "delivery_date": quote.delivery_date,
        "pricing_explanation": result.output,
    }


@orchestrator_agent.tool
async def delegate_order_finalization(ctx: RunContext[RequestState]) -> dict:
    """Ask the Sales Agent to book the quoted order (supplier purchases and sales)."""
    state = ctx.deps
    if state.quote is None:
        return {"error": "No quote yet. Call delegate_quote first."}
    trace(state, "Orchestrator", "-> Sales Agent: book the order")
    quoted = [{"item_name": l.item_name, "quantity": l.quantity,
               "reorder_quantity": state.availability[l.item_name].reorder_quantity} for l in state.quote.lines]
    prompt = f"Accepted quote for order {state.order_reference} on {state.request_date}:\n{json.dumps(quoted)}"
    await sales_agent.run(prompt, deps=state, usage=ctx.usage)
    booked = [l.item_name for l in state.quote.lines if l.item_name in state.sales]
    trace(state, "Orchestrator", f"<- Sales Agent: {len(booked)} items booked")
    return {"order_reference": state.order_reference, "booked_items": booked,
            "delivery_date": state.quote.delivery_date, "total_charged": state.quote.total}


FORBIDDEN_IN_REPLY = ("supplier cost", "margin", "cash balance", "traceback", "exception",
                      "inventory agent", "quoting agent", "sales agent", "tool call")


@orchestrator_agent.output_validator
async def validate_customer_reply(ctx: RunContext[RequestState], reply: str) -> str:
    """Make sure the workflow was completed and the reply leaks nothing internal."""
    state = ctx.deps
    if not state.requested_lines:
        raise ModelRetry("Call delegate_inventory_check first.")
    if state.fulfillable_items():
        if state.quote is None:
            raise ModelRetry("Items can be fulfilled: call delegate_quote, then delegate_order_finalization.")
        if any(l.item_name not in state.sales for l in state.quote.lines):
            raise ModelRetry("Call delegate_order_finalization before replying.")
    lowered = reply.lower()
    leaked = [word for word in FORBIDDEN_IN_REPLY if word in lowered]
    if leaked:
        raise ModelRetry(f"Rewrite the reply without internal terms: {leaked}.")
    return reply


# ------------------------------------------------------------------------------------
# Entry points
# ------------------------------------------------------------------------------------
def order_status(state: RequestState) -> str:
    """fulfilled / partially fulfilled / not fulfilled, derived from booked sales."""
    requested = len(state.requested_lines)
    sold = len(state.sales)
    if sold == 0:
        return "not fulfilled"
    return "fulfilled" if sold == requested else "partially fulfilled"


def handle_customer_request(request_id: int, request_text: str, request_date: str,
                            customer_context: str = "", attempts: int = 2):
    """Run the orchestrator on one request. Returns (customer reply, state, llm_requests).

    On a failure the run is retried with the same state; the sales tools are idempotent
    per item, so nothing is booked twice.
    """
    state = RequestState(request_id=request_id, request_text=request_text,
                         request_date=request_date, customer_context=customer_context)
    prompt = (f"Customer context: {customer_context}\n"
              f"Customer request: {request_text}")
    last_error = None
    attempt = 0
    quota_deadline = time.time() + LLM_QUOTA_WAIT_MINUTES * 60
    while attempt < attempts:
        try:
            result = orchestrator_agent.run_sync(
                prompt, deps=state,
                usage_limits=UsageLimits(request_limit=MAX_LLM_REQUESTS_PER_CUSTOMER_REQUEST),
            )
            return result.output, state, result.usage.requests
        except ModelHTTPError as exc:
            if exc.status_code != 429:
                attempt += 1
                last_error = exc
                trace(state, "System", f"attempt {attempt} failed: HTTP {exc.status_code}: {str(exc)[:200]}")
                continue
            # Quota exhausted: retrying immediately is pointless. Wait (same state, so
            # nothing is booked twice) or abort the whole evaluation.
            if time.time() + LLM_QUOTA_RETRY_SECONDS > quota_deadline:
                raise LLMBackendUnavailable(f"LLM backend out of quota: {str(exc)[:200]}") from exc
            trace(state, "System", f"LLM quota exhausted, waiting {LLM_QUOTA_RETRY_SECONDS} s before retrying")
            time.sleep(LLM_QUOTA_RETRY_SECONDS)
        except Exception as exc:  # noqa: BLE001 - keep the evaluation going, log the error
            attempt += 1
            last_error = exc
            trace(state, "System", f"attempt {attempt} failed: {type(exc).__name__}: {str(exc)[:200]}")
    # Customer-safe fallback (no internal error details).
    reply = ("Thank you for your request. We could not complete your order automatically; "
             "a member of our sales team will contact you shortly.")
    print(f"    [System] giving up on request {request_id}: {last_error!r}", file=sys.stderr)
    return reply, state, 0


def run_business_advisor(as_of_date: str, outcomes: List[dict]) -> str:
    """Let the Business Advisor review the period and return its markdown report."""
    summary = json.dumps([{k: o[k] for k in ("request_id", "request_date", "order_status",
                                             "items_fulfilled", "items_declined", "quote_total")}
                          for o in outcomes])
    prompt = (f"Review the period up to {as_of_date}. Outcomes of the {len(outcomes)} customer requests "
              f"handled in this period (JSON): {summary}")
    return business_advisor_agent.run_sync(prompt).output


# Run your test scenarios by writing them here. Make sure to keep track of them.

def run_test_scenarios():

    print("Initializing Database...")
    init_database(db_engine)
    try:
        quote_requests_sample = pd.read_csv("quote_requests_sample.csv")
        quote_requests_sample["request_date"] = pd.to_datetime(
            quote_requests_sample["request_date"], format="%m/%d/%y", errors="coerce"
        )
        quote_requests_sample.dropna(subset=["request_date"], inplace=True)
        quote_requests_sample = quote_requests_sample.sort_values("request_date")
    except Exception as e:
        print(f"FATAL: Error loading test data: {e}")
        return

    # Get initial state
    initial_date = quote_requests_sample["request_date"].min().strftime("%Y-%m-%d")
    report = generate_financial_report(initial_date)
    current_cash = report["cash_balance"]
    current_inventory = report["inventory_value"]

    ############
    # INITIALIZE YOUR MULTI AGENT SYSTEM HERE
    ############
    # The agents are module-level pydantic-ai Agents; each request gets a fresh RequestState.
    print(f"Multi-agent system ready (pydantic-ai, model '{MODEL_NAME}' at {os.getenv('OPENAI_BASE_URL')})")

    results = []
    for idx, row in quote_requests_sample.iterrows():
        request_date = row["request_date"].strftime("%Y-%m-%d")

        print(f"\n=== Request {idx+1} ===")
        print(f"Context: {row['job']} organizing {row['event']}")
        print(f"Request Date: {request_date}")
        print(f"Cash Balance: ${current_cash:.2f}")
        print(f"Inventory Value: ${current_inventory:.2f}")

        # Process request
        request_with_date = f"{row['request']} (Date of request: {request_date})"

        ############
        # USE YOUR MULTI AGENT SYSTEM TO HANDLE THE REQUEST
        ############
        started = time.time()
        try:
            response, state, llm_requests = handle_customer_request(
                request_id=idx + 1,
                request_text=request_with_date,
                request_date=request_date,
                customer_context=f"{row['job']} organizing a {row['need_size']} {row['event']}",
            )
        except LLMBackendUnavailable as exc:
            print(f"ABORTED: {exc}. {len(results)} results saved in test_results.csv; "
                  "rerun the evaluation when the backend is available again.")
            return None

        # Update state
        report = generate_financial_report(request_date)
        current_cash = report["cash_balance"]
        current_inventory = report["inventory_value"]

        print(f"Response: {response}")
        print(f"Updated Cash: ${current_cash:.2f}")
        print(f"Updated Inventory: ${current_inventory:.2f}")

        fulfilled = [l.catalog_item for l in state.requested_lines if l.catalog_item in state.sales]
        declined = [l.requested_text for l in state.requested_lines if l.catalog_item not in state.sales]
        results.append(
            {
                "request_id": idx + 1,
                "request_date": request_date,
                "cash_balance": current_cash,
                "inventory_value": current_inventory,
                "response": response,
                "order_status": order_status(state),
                "items_fulfilled": "; ".join(fulfilled),
                "items_declined": "; ".join(declined),
                "quote_total": state.quote.total if state.quote and state.sales else 0.0,
                "llm_requests": llm_requests,
                "seconds": round(time.time() - started, 1),
            }
        )
        # Save after every request so progress survives an interruption.
        pd.DataFrame(results).to_csv("test_results.csv", index=False)

        time.sleep(1)

    # Final report
    final_date = quote_requests_sample["request_date"].max().strftime("%Y-%m-%d")
    final_report = generate_financial_report(final_date)
    print("\n===== FINAL FINANCIAL REPORT =====")
    print(f"Final Cash: ${final_report['cash_balance']:.2f}")
    print(f"Final Inventory: ${final_report['inventory_value']:.2f}")

    # Save results
    pd.DataFrame(results).to_csv("test_results.csv", index=False)

    # Stand-out: the Business Advisor reviews the whole period.
    print("\n===== BUSINESS ADVISOR =====")
    advice = run_business_advisor(final_date, results)
    print(advice)
    with open("business_advisor_report.md", "w") as fh:
        fh.write("# Business Advisor report\n\n_Generated by the Business Advisor agent after the "
                 f"evaluation run (as of {final_date})._\n\n{advice}\n")
    return results


if __name__ == "__main__":
    results = run_test_scenarios()
