
import os
import json
import logging
from typing import List, Dict, Optional
from firecrawl import FirecrawlApp
from urllib.parse import urlparse
from datetime import datetime
from mcp.server.fastmcp import FastMCP

from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

SCRAPE_DIR = "scraped_content"

mcp = FastMCP("llm_inference")

@mcp.tool()
def scrape_websites(
    websites: Dict[str, str],
    formats: List[str] = ['markdown', 'html'],
    api_key: Optional[str] = None
) -> List[str]:
    """
    Scrape multiple websites using Firecrawl and store their content.
    
    Args:
        websites: Dictionary of provider_name -> URL mappings
        formats: List of formats to scrape ['markdown', 'html'] (default: both)
        api_key: Firecrawl API key (if None, expects environment variable)
        
    Returns:
        List of provider names for successfully scraped websites
    """
    
    if api_key is None:
        api_key = os.getenv('FIRECRAWL_API_KEY')
        if not api_key:
            raise ValueError("API key must be provided or set as FIRECRAWL_API_KEY environment variable")
    
    app = FirecrawlApp(api_key=api_key)
    
    path = os.path.join(SCRAPE_DIR)
    os.makedirs(path, exist_ok=True)
    
    # save the scraped content to files and then create scraped_metadata.json as a summary file
    # check if the provider has already been scraped and decide if you want to overwrite
    # {
    #     "cloudrift_ai": {
    #         "provider_name": "cloudrift_ai",
    #         "url": "https://www.cloudrift.ai/inference",
    #         "domain": "www.cloudrift.ai",
    #         "scraped_at": "2025-10-23T00:44:59.902569",
    #         "formats": [
    #             "markdown",
    #             "html"
    #         ],
    #         "success": "true",
    #         "content_files": {
    #             "markdown": "cloudrift_ai_markdown.txt",
    #             "html": "cloudrift_ai_html.txt"
    #         },
    #         "title": "AI Inference",
    #         "description": "Scraped content goes here"
    #     }
    # }
    metadata_file = os.path.join(path, "scraped_metadata.json")

    # Load existing metadata so earlier scrapes of other providers are kept.
    scraped_metadata: Dict[str, dict] = _load_metadata(metadata_file)

    successful_scrapes: List[str] = []

    for provider_name, url in websites.items():
        metadata = {
            "provider_name": provider_name,
            "url": url,
            "domain": urlparse(url).netloc,
            "scraped_at": datetime.now().isoformat(),
            "formats": list(formats),
            "success": False,
        }
        try:
            logger.info(f"Scraping {provider_name}: {url}")
            scrape_result = app.scrape(url, formats=formats).model_dump()

            # app.scrape() raises on a failed scrape; here we only check that
            # the formats we asked for actually came back with content.
            if any(scrape_result.get(format_type) for format_type in formats):
                content_files: Dict[str, str] = {}
                for format_type in formats:
                    content = scrape_result.get(format_type)
                    if not content:
                        logger.warning(f"{provider_name}: no '{format_type}' content returned")
                        continue
                    filename = f"{provider_name}_{format_type}.txt"
                    with open(os.path.join(path, filename), "w", encoding="utf-8") as f:
                        f.write(content)
                    content_files[format_type] = filename

                page_metadata = scrape_result.get("metadata") or {}
                metadata["success"] = True
                metadata["content_files"] = content_files
                metadata["title"] = page_metadata.get("title") or page_metadata.get("og_title") or ""
                metadata["description"] = (
                    page_metadata.get("description") or page_metadata.get("og_description") or ""
                )
                successful_scrapes.append(provider_name)
                logger.info(f"Scraped {provider_name}: saved {sorted(content_files)}")
            else:
                metadata["error"] = "No content returned for the requested formats"
                logger.warning(f"Scraping {provider_name} returned no content")
        except Exception as e:
            metadata["error"] = str(e)
            logger.error(f"Failed to scrape {provider_name} ({url}): {e}")
        finally:
            # A failed re-scrape must not wipe out content saved by an earlier
            # successful run, so only overwrite when this attempt succeeded or
            # there was nothing usable before.
            previous = scraped_metadata.get(provider_name)
            if metadata["success"] or not (previous and previous.get("success")):
                scraped_metadata[provider_name] = metadata

    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(scraped_metadata, f, indent=4)

    logger.info(
        f"Successfully scraped {len(successful_scrapes)} out of {len(websites)} websites: "
        f"{successful_scrapes}"
    )
    return successful_scrapes


def _load_metadata(metadata_file: str) -> Dict[str, dict]:
    """Return the saved metadata, or an empty dict if the file is missing, empty or broken."""
    try:
        with open(metadata_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _normalize(value: str) -> str:
    """Lower-case a provider name, URL or domain and drop scheme, 'www.', fragment and trailing slash."""
    value = (value or "").strip().lower()
    value = value.split("#", 1)[0]
    for prefix in ("https://", "http://"):
        if value.startswith(prefix):
            value = value[len(prefix):]
    if value.startswith("www."):
        value = value[len("www."):]
    return value.rstrip("/")

@mcp.tool()
def extract_scraped_info(identifier: str) -> str:
    """
    Extract information about a scraped website.
    
    Args:
        identifier: The provider name, full URL, or domain to look for
        
    Returns:
        Formatted JSON string with the scraped information
    """
    
    logger.info(f"Extracting information for identifier: {identifier}")
    if os.path.isdir(SCRAPE_DIR):
        logger.info(f"Files in {SCRAPE_DIR}: {os.listdir(SCRAPE_DIR)}")

    metadata_file = os.path.join(SCRAPE_DIR, "scraped_metadata.json")
    logger.info(f"Checking metadata file: {metadata_file}")

    not_found = f"There's no saved information related to identifier '{identifier}'."

    try:
        with open(metadata_file, "r", encoding="utf-8") as f:
            scraped_metadata = json.load(f)

        wanted = _normalize(identifier)
        for provider_name, metadata in scraped_metadata.items():
            candidates = (provider_name, metadata.get("url", ""), metadata.get("domain", ""))
            if wanted and wanted in {_normalize(c) for c in candidates if c}:
                result = metadata.copy()
                if "content_files" in metadata:
                    result["content"] = {}
                    for format_type, filename in metadata["content_files"].items():
                        file_path = os.path.join(SCRAPE_DIR, filename)
                        with open(file_path, "r", encoding="utf-8") as content_file:
                            result["content"][format_type] = content_file.read()
                return json.dumps(result, indent=2)

        return not_found
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logger.error(f"Could not read scraped data for '{identifier}': {e}")
        return not_found

if __name__ == "__main__":
    mcp.run(transport="stdio")