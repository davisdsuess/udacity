"""Unit tests for the two scraper tools, with Firecrawl replaced by a fake."""
import json
import os
from types import SimpleNamespace

import pytest

import starter_server


class FakeDocument:
    def __init__(self, data):
        self._data = data

    def model_dump(self):
        return self._data


class FakeFirecrawl:
    """Stands in for FirecrawlApp: returns canned pages, raises for 'broken' URLs."""

    pages = {}

    def __init__(self, api_key=None):
        self.api_key = api_key

    def scrape(self, url, formats=None):
        if "broken" in url:
            raise RuntimeError("scrape failed")
        page = self.pages.get(url, {})
        return FakeDocument({fmt: page.get(fmt) for fmt in formats} | {"metadata": page.get("metadata", {})})


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FIRECRAWL_API_KEY", "fc-test")
    monkeypatch.setattr(starter_server, "FirecrawlApp", FakeFirecrawl)
    FakeFirecrawl.pages = {
        "https://deepinfra.com/pricing": {
            "markdown": "# DeepInfra\nDeepSeek-V3 $0.38 / $0.89",
            "html": "<h1>DeepInfra</h1>",
            "metadata": {"title": "DeepInfra Pricing", "description": "Simple pricing"},
        },
        "https://www.cloudrift.ai/inference": {
            "markdown": "# CloudRift\nDeepSeek V3 $0.15",
            "html": "<h1>CloudRift</h1>",
            "metadata": {"title": "AI Inference", "description": "CloudRift inference"},
        },
        "https://empty.example/pricing": {"metadata": {"title": "Empty"}},
    }
    return tmp_path


def test_scrape_writes_files_and_metadata(workdir):
    result = starter_server.scrape_websites({
        "deepinfra": "https://deepinfra.com/pricing",
        "cloudrift": "https://www.cloudrift.ai/inference",
    })

    assert result == ["deepinfra", "cloudrift"]
    files = sorted(os.listdir("scraped_content"))
    assert files == [
        "cloudrift_html.txt", "cloudrift_markdown.txt",
        "deepinfra_html.txt", "deepinfra_markdown.txt",
        "scraped_metadata.json",
    ]
    meta = json.load(open("scraped_content/scraped_metadata.json"))
    deepinfra = meta["deepinfra"]
    for key in ("provider_name", "url", "domain", "scraped_at", "content_files", "title", "description"):
        assert key in deepinfra
    assert deepinfra["domain"] == "deepinfra.com"
    assert deepinfra["content_files"] == {"markdown": "deepinfra_markdown.txt", "html": "deepinfra_html.txt"}
    assert deepinfra["title"] == "DeepInfra Pricing"


def test_scrape_counts_only_successes(workdir):
    result = starter_server.scrape_websites({
        "deepinfra": "https://deepinfra.com/pricing",
        "broken": "https://broken.example/pricing",
        "empty": "https://empty.example/pricing",
    })

    assert result == ["deepinfra"]
    meta = json.load(open("scraped_content/scraped_metadata.json"))
    assert meta["broken"]["success"] is False and "error" in meta["broken"]
    assert meta["empty"]["success"] is False


def test_scrape_keeps_earlier_providers(workdir):
    starter_server.scrape_websites({"deepinfra": "https://deepinfra.com/pricing"})
    starter_server.scrape_websites({"cloudrift": "https://www.cloudrift.ai/inference"})

    meta = json.load(open("scraped_content/scraped_metadata.json"))
    assert set(meta) == {"deepinfra", "cloudrift"}


def test_failed_rescrape_does_not_hide_good_data(workdir):
    starter_server.scrape_websites({"deepinfra": "https://deepinfra.com/pricing"})
    starter_server.scrape_websites({"deepinfra": "https://broken.example/pricing"})

    meta = json.load(open("scraped_content/scraped_metadata.json"))
    assert meta["deepinfra"]["success"] is True


def test_scrape_without_api_key_raises(workdir, monkeypatch):
    monkeypatch.delenv("FIRECRAWL_API_KEY")
    with pytest.raises(ValueError):
        starter_server.scrape_websites({"deepinfra": "https://deepinfra.com/pricing"})


@pytest.mark.parametrize("identifier", [
    "deepinfra",                       # provider name
    "https://deepinfra.com/pricing",   # URL
    "deepinfra.com",                   # domain
    "DeepInfra",                       # case-insensitive
    "https://deepinfra.com/pricing/",  # trailing slash
])
def test_extract_matches_name_url_or_domain(workdir, identifier):
    starter_server.scrape_websites({"deepinfra": "https://deepinfra.com/pricing"})

    result = json.loads(starter_server.extract_scraped_info(identifier))

    assert result["provider_name"] == "deepinfra"
    assert result["content"]["markdown"].startswith("# DeepInfra")
    assert result["content"]["html"] == "<h1>DeepInfra</h1>"


def test_extract_matches_domain_with_www(workdir):
    starter_server.scrape_websites({"cloudrift": "https://www.cloudrift.ai/inference"})

    result = json.loads(starter_server.extract_scraped_info("cloudrift.ai"))

    assert result["provider_name"] == "cloudrift"


def test_extract_unknown_identifier(workdir):
    starter_server.scrape_websites({"deepinfra": "https://deepinfra.com/pricing"})

    assert starter_server.extract_scraped_info("groq") == (
        "There's no saved information related to identifier 'groq'."
    )


def test_extract_before_any_scrape(workdir):
    assert starter_server.extract_scraped_info("deepinfra") == (
        "There's no saved information related to identifier 'deepinfra'."
    )
