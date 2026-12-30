"""Install the plugin into a fresh Hermes home, let Hermes load it, and run its own web tools."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
from pathlib import Path

home = Path(tempfile.mkdtemp())
os.environ["HERMES_HOME"] = str(home)
os.environ["AUTOMATIO_API_KEY"] = "test-key"
shutil.copytree(
    Path(__file__).resolve().parents[1],
    home / "plugins" / "web-automatio",
    ignore=shutil.ignore_patterns(".git", "tests", "__pycache__"),
)
(home / "config.yaml").write_text(
    "plugins:\n  enabled:\n    - web-automatio\nweb:\n  search_backend: automatio\n  extract_backend: automatio\n"
)

import httpx  # noqa: E402

seen: list[str] = []


def fake_post(url, json=None, headers=None, timeout=None):
    seen.append(url)
    if url.endswith("web_search"):
        body = {"success": True, "data": {"results": [{"title": "Fake", "url": "https://example.com/", "description": "d"}]}}
    else:
        body = {"success": True, "data": {"title": "Fake page", "content": "# Fake page"}}
    return httpx.Response(200, json=body)


httpx.post = fake_post

from hermes_cli.plugins import discover_plugins  # noqa: E402

discover_plugins()

from agent.web_search_registry import get_active_extract_provider, get_active_search_provider  # noqa: E402

assert get_active_search_provider().name == "automatio"
assert get_active_extract_provider().name == "automatio"

from tools.web_tools import web_extract_tool, web_search_tool  # noqa: E402

search = json.loads(web_search_tool("anything", limit=3))
assert search["data"]["web"][0]["title"] == "Fake", search
extract = web_extract_tool(["https://example.com/"])
if asyncio.iscoroutine(extract):
    extract = asyncio.run(extract)
assert "Fake page" in extract, extract
assert [u.rsplit("/", 1)[1] for u in seen] == ["web_search", "web_read_url"], seen
print("Hermes loaded the plugin, searched and extracted through it")
