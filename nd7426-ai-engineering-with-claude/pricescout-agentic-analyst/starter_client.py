import ast
import asyncio
import json
import logging
import os
import shutil
from contextlib import AsyncExitStack
from typing import Any, List, Dict, TypedDict
from datetime import datetime, timedelta
from pathlib import Path
import re

from dotenv import load_dotenv
from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# The chat model drives the tool-use loop; the extraction model only turns an
# answer into JSON, so a smaller model is enough there. Both can be overridden
# in .env. (claude-sonnet-4-5-20250929 is retired on the Udacity Vocareum
# endpoint, so the defaults use models that are still served there.)
CHAT_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")
EXTRACTION_MODEL = os.getenv("ANTHROPIC_EXTRACTION_MODEL", "claude-haiku-4-5-20251001")

# Upper bound on rounds of tool use for one query, so a confused model cannot loop forever.
MAX_TOOL_ROUNDS = 10

# A scraped page comes back as markdown *and* HTML; some pricing pages are
# 300 KB of HTML (~100k tokens). Cap what one tool result sends to Claude so a
# comparison across providers stays inside the context window and the budget.
# The markdown comes first in extract_scraped_info's JSON, so it survives.
MAX_TOOL_RESULT_CHARS = 60_000

SCRAPE_METADATA_FILE = Path("scraped_content") / "scraped_metadata.json"


def call_with_retry(create, attempts: int = 3, **kwargs):
    """Call the Messages API, retrying when the reply body is not valid JSON.

    The Udacity Vocareum proxy sometimes answers HTTP 200 with a body that has
    extra bytes after the JSON, so the SDK cannot parse it. That is a transport
    glitch, not a model error, so the same request is simply sent again.
    """
    for attempt in range(1, attempts + 1):
        try:
            return create(**kwargs)
        except json.JSONDecodeError as e:
            if attempt == attempts:
                raise
            logging.warning(f"Unreadable API response ({e}); retrying ({attempt}/{attempts - 1})")

SYSTEM_PROMPT = """You are PriceScout, an analyst who researches what LLM inference providers charge.

Each question starts without memory of earlier questions, so check what is already stored:
- Pages that were already scraped are listed below. To answer about one of them, call
  extract_scraped_info with its provider name. Do not scrape it again unless the user asks
  you to scrape or refresh it.
- Only call scrape_websites for a provider that is not listed, using the URL the user gave.
  Never invent URLs.
- When the user only asks you to scrape, report which providers succeeded and how many
  out of how many; do not read the scraped content until a question needs it.
- The SQLite table pricing_plans holds prices extracted from earlier answers (read_query).

Quote prices exactly as the page states them, with units (for example "$0.32 per 1M input
tokens"). If a page does not list the model asked about, say so plainly instead of guessing.

{scraped}"""

class ToolDefinition(TypedDict):
    name: str
    description: str
    input_schema: dict


class Configuration:
    """Manages configuration and environment variables for the MCP client."""

    def __init__(self) -> None:
        """Initialize configuration with environment variables."""
        self.load_env()
        self.api_key = os.getenv("ANTHROPIC_API_KEY")

    @staticmethod
    def load_env() -> None:
        """Load environment variables from .env file."""
        load_dotenv()

    @staticmethod
    def load_config(file_path: str | Path) -> dict[str, Any]:
        """Load server configuration from JSON file.

        Args:
            file_path: Path to the JSON configuration file.

        Returns:
            Dict containing server configuration.

        Raises:
            FileNotFoundError: If configuration file doesn't exist.
            JSONDecodeError: If configuration file is invalid JSON.
            ValueError: If configuration file is missing required fields.
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                config = json.load(f)
        except FileNotFoundError:
            logging.error(f"Configuration file not found: {file_path}")
            raise
        except json.JSONDecodeError as e:
            logging.error(f"Invalid JSON in configuration file {file_path}: {e}")
            raise

        if "mcpServers" not in config:
            raise ValueError(f"Configuration file {file_path} is missing the 'mcpServers' field")

        return config

    @property
    def anthropic_api_key(self) -> str:
        """Get the Anthropic API key.

        Returns:
            The API key as a string.

        Raises:
            ValueError: If the API key is not found in environment variables.
        """
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
        return self.api_key


class Server:
    """Manages MCP server connections and tool execution."""

    def __init__(self, name: str, config: dict[str, Any]) -> None:
        self.name: str = name
        self.config: dict[str, Any] = config
        self.stdio_context: Any | None = None
        self.session: ClientSession | None = None
        self._cleanup_lock: asyncio.Lock = asyncio.Lock()
        self.exit_stack: AsyncExitStack = AsyncExitStack()

    async def initialize(self) -> None:
        """Initialize the server connection."""
        command = shutil.which("npx") if self.config["command"] == "npx" else self.config["command"]
        if command is None:
            raise ValueError("The command must be a valid string and cannot be None.")

        # complete params
        server_params = StdioServerParameters(
            command=command,
            args=self.config["args"],
            env={**os.environ, **self.config["env"]} if self.config.get("env") else None,
        )
        try:
            stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
            read, write = stdio_transport
            session = await self.exit_stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            self.session = session
            logging.info(f"✓ Server '{self.name}' initialized")
        except Exception as e:
            logging.error(f"Error initializing server {self.name}: {e}")
            await self.cleanup()
            raise

    async def list_tools(self) -> List[ToolDefinition]:
        """List available tools from the server.

        Returns:
            A list of available tool definitions.

        Raises:
            RuntimeError: If the server is not initialized.
        """
        if not self.session:
            raise RuntimeError(f"Server {self.name} not initialized")

        tools_response = await self.session.list_tools()
        tools: List[ToolDefinition] = []
        for tool in tools_response.tools:
            tool_def: ToolDefinition = {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema,
            }
            tools.append(tool_def)
        return tools

    async def execute_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        retries: int = 2,
        delay: float = 1.0,
    ) -> Any:
        """Execute a tool with retry mechanism.

        Args:
            tool_name: Name of the tool to execute.
            arguments: Tool arguments.
            retries: Number of retry attempts.
            delay: Delay between retries in seconds.

        Returns:
            Tool execution result.

        Raises:
            RuntimeError: If server is not initialized.
            Exception: If tool execution fails after all retries.
        """
        if not self.session:
            raise RuntimeError(f"Server {self.name} not initialized")

        attempt = 0
        while attempt < retries:
            try:
                logging.info(f"Executing {tool_name}...")
                result = await self.session.call_tool(
                    name=tool_name,
                    arguments=arguments,
                    read_timeout_seconds=timedelta(seconds=60),
                )
                return result
            except Exception as e:
                attempt += 1
                logging.warning(f"Error executing {tool_name}: {e}. Attempt {attempt} of {retries}.")
                if attempt < retries:
                    logging.info(f"Retrying in {delay} seconds...")
                    await asyncio.sleep(delay)
                else:
                    logging.error(f"{tool_name} failed after {retries} attempts.")
                    raise

    async def cleanup(self) -> None:
        """Clean up server resources."""
        async with self._cleanup_lock:
            try:
                await self.exit_stack.aclose()
                self.session = None
                self.stdio_context = None
            except Exception as e:
                logging.error(f"Error during cleanup of server {self.name}: {e}")


class DataExtractor:
    """Handles extraction and storage of structured data from LLM responses."""
    
    def __init__(self, sqlite_server: Server, anthropic_client: Anthropic):
        self.sqlite_server = sqlite_server
        self.anthropic = anthropic_client
        
    async def setup_data_tables(self) -> None:
        """Setup tables for storing extracted data."""
        try:
            
            await self.sqlite_server.execute_tool("write_query", {
                "query": """
                CREATE TABLE IF NOT EXISTS pricing_plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company_name TEXT NOT NULL,
                    plan_name TEXT NOT NULL,
                    input_tokens REAL,
                    output_tokens REAL,
                    currency TEXT DEFAULT 'USD',
                    billing_period TEXT,  -- 'monthly', 'yearly', 'one-time'
                    features TEXT,  -- JSON array
                    limitations TEXT,
                    source_query TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            })
            
            logging.info("✓ Data extraction tables initialized")
            
        except Exception as e:
            logging.error(f"Failed to setup data tables: {e}")

    async def _get_structured_extraction(self, prompt: str) -> str:
        """Use Claude to extract structured data."""
        try:
            response = call_with_retry(
                self.anthropic.messages.create,
                max_tokens=4096,
                model=EXTRACTION_MODEL,
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            text_content = ""
            for content in response.content:
                if content.type == 'text':
                    text_content += content.text
            
            return text_content.strip()
            
        except Exception as e:
            logging.error(f"Error in structured extraction: {e}")
            return '{"error": "extraction failed"}'
    
    @staticmethod
    def _parse_json(text: str) -> Any:
        """Parse the first JSON object or array in text, ignoring anything around it."""
        starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
        if not starts:
            raise ValueError("No JSON found in extraction response")
        value, _ = json.JSONDecoder().raw_decode(text[min(starts):])
        return value

    async def extract_and_store_data(self, user_query: str, llm_response: str,
                                   source_url: str = None) -> None:
        """Extract structured data from LLM response and store it."""
        try:            
            extraction_prompt = f"""
            Analyze this text and extract pricing information in JSON format:
            
            Text: {llm_response}
            
            Extract pricing plans with this structure:
            {{
                "company_name": "company name",
                "plans": [
                    {{
                        "plan_name": "plan name",
                        "input_tokens": number or null,
                        "output_tokens": number or null,
                        "currency": "USD",
                        "billing_period": "monthly/yearly/one-time",
                        "features": ["feature1", "feature2"],
                        "limitations": "any limitations mentioned",
                        "query": "the user's query"
                    }}
                ]
            }}
            
            input_tokens and output_tokens are the price in USD per 1 million tokens.
            Only include plans for which the text states a price.
            If the text covers several companies, return a JSON array with one such object per company.

            Return only valid JSON, no other text. Do not return your response enclosed in ```json```
            """

            extraction_response = await self._get_structured_extraction(extraction_prompt)
            extraction_response = extraction_response.replace("```json\n", "").replace("```", "")
            parsed = self._parse_json(extraction_response)
            # One company comes back as an object, a comparison as a list of them.
            companies = parsed if isinstance(parsed, list) else [parsed]

            def sql_text(value):
                # Each value sits inside single quotes in the SQL, so double any
                # quote in it (deepinfra's -> deepinfra''s).
                return str(value).replace("'", "''")

            stored = 0
            for pricing_data in companies:
                if not isinstance(pricing_data, dict):
                    continue
                for plan in pricing_data.get("plans", []):
                    await self.sqlite_server.execute_tool("write_query", {
                        "query": f"""
                        INSERT INTO pricing_plans (company_name, plan_name, input_tokens, output_tokens, currency, billing_period, features, limitations, source_query)
                        VALUES (
                            '{sql_text(pricing_data.get("company_name", "Unknown"))}',
                            '{sql_text(plan.get("plan_name", "Unknown Plan"))}',
                            '{plan.get("input_tokens", 0)}',
                            '{plan.get("output_tokens", 0)}',
                            '{sql_text(plan.get("currency", "USD"))}',
                            '{sql_text(plan.get("billing_period", "unknown"))}',
                            '{sql_text(json.dumps(plan.get("features", [])))}',
                            '{sql_text(plan.get("limitations", ""))}',
                            '{sql_text(user_query)}')
                        """
                    })
                    stored += 1

            logger.info(f"Stored {stored} pricing plans")
            
        except Exception as e:
            logging.error(f"Error extracting pricing data: {e}")


class ChatSession:
    """Orchestrates the interaction between user, LLM, and tools."""

    def __init__(self, servers: list[Server], api_key: str) -> None:
        self.servers: list[Server] = servers
        self.anthropic = Anthropic(api_key=api_key)
        self.available_tools: List[ToolDefinition] = []
        self.tool_to_server: Dict[str, str] = {}
        self.sqlite_server: Server | None = None
        self.data_extractor: DataExtractor | None = None

    async def cleanup_servers(self) -> None:
        """Clean up all servers properly."""
        for server in reversed(self.servers):
            try:
                await server.cleanup()
            except Exception as e:
                logging.warning(f"Warning during final cleanup: {e}")

    @staticmethod
    def _system_prompt() -> str:
        """The system prompt, listing the providers that are already scraped."""
        try:
            with open(SCRAPE_METADATA_FILE, "r", encoding="utf-8") as f:
                metadata = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            metadata = {}
        scraped = [
            f"- {name}: {entry.get('url', '')} (scraped {entry.get('scraped_at', '?')[:16]})"
            for name, entry in metadata.items()
            if entry.get("success")
        ]
        listing = "Already scraped:\n" + "\n".join(scraped) if scraped else "Nothing has been scraped yet."
        return SYSTEM_PROMPT.format(scraped=listing)

    async def process_query(self, query: str) -> None:
        """Process a user query and extract/store relevant data."""
        messages = [{'role': 'user', 'content': query}]
        system_prompt = self._system_prompt()
        response = call_with_retry(
            self.anthropic.messages.create,
            max_tokens=2024,
            model=CHAT_MODEL,
            system=system_prompt,
            tools=self.available_tools,
            messages=messages
        )
        
        full_response = ""
        source_url = None
        used_web_search = False
        
        process_query = True
        tool_rounds = 0
        while process_query:
            assistant_content = []
            tool_results = []
            for content in response.content:
                if content.type == 'text':
                    full_response += content.text + "\n"
                    print(content.text)
                    assistant_content.append(content)
                elif content.type == 'tool_use':
                    # 1. keep the tool request in the assistant turn
                    assistant_content.append(content)
                    # 2. id, arguments and name of the requested tool
                    tool_id = content.id
                    tool_args = content.input
                    tool_name = content.name
                    print(f"[tool] {tool_name}({json.dumps(tool_args)[:200]})")
                    # 3. find the server that offers this tool
                    server = next(
                        (s for s in self.servers if s.name == self.tool_to_server.get(tool_name)),
                        None,
                    )
                    if server is None:
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_id,
                            "content": f"Tool '{tool_name}' is not available on any connected server.",
                            "is_error": True,
                        })
                        continue
                    # 4. run it there
                    try:
                        result = await server.execute_tool(tool_name, tool_args)
                    except Exception as e:
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_id,
                            "content": f"Tool '{tool_name}' failed: {e}",
                            "is_error": True,
                        })
                        continue
                    result_text = self._tool_result_text(result)
                    if source_url is None:
                        source_url = self._extract_url_from_result(result_text)
                    # 5. collect the result for the next user turn
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_id,
                        "content": self._tool_result_content(result),
                        "is_error": bool(getattr(result, "isError", False)),
                    })

            if tool_results:
                tool_rounds += 1
                # 6. the assistant turn with every tool request, then one user
                #    turn with every result, then ask the model again
                messages.append({'role': 'assistant', 'content': assistant_content})
                messages.append({'role': 'user', 'content': tool_results})
                if tool_rounds > MAX_TOOL_ROUNDS:
                    print(f"Stopping after {MAX_TOOL_ROUNDS} rounds of tool use.")
                    break
                response = call_with_retry(
                    self.anthropic.messages.create,
                    max_tokens=2024,
                    model=CHAT_MODEL,
                    system=system_prompt,
                    tools=self.available_tools,
                    messages=messages
                )
            else:
                # 7. a text-only response means the model is done
                process_query = False
        
        if self.data_extractor and full_response.strip():
            await self.data_extractor.extract_and_store_data(query, full_response.strip(), source_url)

    @staticmethod
    def _tool_result_content(result: Any) -> list[dict[str, str]]:
        """Turn an MCP CallToolResult into content blocks the Messages API accepts.

        MCP content items carry extra fields (annotations, meta) the API does not
        take, so only the text is passed on; non-text items are described.
        """
        blocks = []
        budget = MAX_TOOL_RESULT_CHARS
        for item in getattr(result, "content", []) or []:
            if getattr(item, "type", None) == "text":
                text = item.text
                if len(text) > budget:
                    logging.info(f"Tool result truncated from {len(text)} to {budget} characters")
                    text = text[:budget] + f"\n[... truncated {len(text) - budget} characters ...]"
                budget = max(budget - len(text), 0)
                blocks.append({"type": "text", "text": text})
            else:
                blocks.append({"type": "text", "text": f"[{getattr(item, 'type', 'unknown')} content omitted]"})
        return blocks or [{"type": "text", "text": "(no output)"}]

    @staticmethod
    def _tool_result_text(result: Any) -> str:
        return "\n".join(
            item.text for item in getattr(result, "content", []) or [] if getattr(item, "type", None) == "text"
        )

    def _extract_url_from_result(self, result_text: str) -> str | None:
        """Extract URL from tool result."""
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        urls = re.findall(url_pattern, result_text)
        return urls[0] if urls else None

    async def chat_loop(self) -> None:
        """Run an interactive chat loop."""
        print("\nMCP Chatbot with Data Extraction Started!")
        print("Type your queries, 'show data' to view stored data, or 'quit' to exit.")
        
        while True:
            try:
                query = input("\nQuery: ").strip()
        
                if query.lower() == 'quit':
                    break
                elif query.lower() == 'show data':
                    await self.show_stored_data()
                    continue
                    
                await self.process_query(query)
                print("\n")
                    
            except KeyboardInterrupt:
                print("\nExiting...")
                break
            except Exception as e:
                logging.exception("Query failed")
                print(f"\nError: {str(e)}")

    async def show_stored_data(self) -> None:
        """Show recently stored data."""
        if not self.sqlite_server:
            logger.info("No database available")
            return
            
        try:
            pricing = await self.sqlite_server.execute_tool("read_query", {
                "query": "SELECT company_name, plan_name, input_tokens, output_tokens, currency FROM pricing_plans ORDER BY created_at DESC LIMIT 5"
            })

            print("\nRecently Stored Data:")
            print("=" * 50)

            print("\nPricing Plans:")
            # read_query returns the rows as text (a Python list of dicts), so parse it first.
            rows = ast.literal_eval(pricing.content[0].text)
            for plan in rows:
                print(f"  • {plan['company_name']}: {plan['plan_name']} - Input Token ${plan['input_tokens']}, Output Tokens ${plan['output_tokens']}")

            print("=" * 50)
        except Exception as e:
            print(f"Error showing data: {e}")

    async def start(self) -> None:
        """Main chat session handler."""
        try:
            for server in self.servers:
                try:
                    await server.initialize()
                    if "sqlite" in server.name.lower():
                        self.sqlite_server = server
                except Exception as e:
                    logging.error(f"Failed to initialize server: {e}")
                    await self.cleanup_servers()
                    return

            for server in self.servers:
                tools = await server.list_tools()
                self.available_tools.extend(tools)
                for tool in tools:
                    self.tool_to_server[tool["name"]] = server.name

            print(f"\nConnected to {len(self.servers)} server(s)")
            print(f"Available tools: {[tool['name'] for tool in self.available_tools]}")
            
            if self.sqlite_server:
                self.data_extractor = DataExtractor(self.sqlite_server, self.anthropic)
                await self.data_extractor.setup_data_tables()
                print("Data extraction enabled")

            await self.chat_loop()

        finally:
            await self.cleanup_servers()


async def main() -> None:
    """Initialize and run the chat session."""
    config = Configuration()
    
    script_dir = Path(__file__).parent
    config_file = script_dir / "server_config.json"
    
    server_config = config.load_config(config_file)
    
    servers = [Server(name, srv_config) for name, srv_config in server_config["mcpServers"].items()]
    chat_session = ChatSession(servers, config.anthropic_api_key)
    await chat_session.start()


if __name__ == "__main__":
    asyncio.run(main())