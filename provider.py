"""Automatio search (POST /api/v1/tools/web_search) and page reading (POST /api/v1/tools/web_read_url).

Credential: ``AUTOMATIO_API_KEY``, read through Hermes's secret scope.
API reference: https://automatio.ai/openapi.json
"""

from __future__ import annotations

from typing import Any

import httpx

from agent.secret_scope import get_secret
from agent.web_search_provider import WebSearchProvider

BASE_URL = "https://automatio.ai"
KEY_URL = "https://automatio.ai/integrations?tab=api-keys"
TIMEOUT = 90


def _key() -> str:
    return (get_secret("AUTOMATIO_API_KEY") or "").strip()


def _call(tool: str, body: dict[str, Any]) -> dict[str, Any]:
    """Run one Automatio tool and return its ``data``. Raises ValueError with the API's own words."""
    key = _key()
    if not key:
        raise ValueError(f"AUTOMATIO_API_KEY is not set. Create a key at {KEY_URL}")
    response = httpx.post(
        f"{BASE_URL}/api/v1/tools/{tool}",
        json=body,
        headers={"Authorization": f"Bearer {key}", "User-Agent": "hermes-web-automatio/1.0"},
        timeout=TIMEOUT,
    )
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    if response.status_code >= 400 or payload.get("success") is False:
        remedy = payload.get("remedy")
        parts = [payload.get("error"), remedy.get("action") if isinstance(remedy, dict) else None]
        said = " ".join(str(part) for part in parts if part)
        raise ValueError(said or f"HTTP {response.status_code}")
    data = payload.get("data")
    return data if isinstance(data, dict) else {}


class AutomatioWebSearchProvider(WebSearchProvider):
    """Automatio as a Hermes ``web_search`` and ``web_extract`` backend."""

    @property
    def name(self) -> str:
        return "automatio"

    @property
    def display_name(self) -> str:
        return "Automatio"

    def is_available(self) -> bool:
        try:
            return bool(_key())
        except Exception:  # an unscoped secret lookup must not break the picker
            return False

    def supports_search(self) -> bool:
        return True

    def supports_extract(self) -> bool:
        return True

    def search(self, query: str, limit: int = 5) -> dict[str, Any]:
        try:
            data = _call("web_search", {"query": query})
        except (ValueError, httpx.HTTPError) as exc:
            return {"success": False, "error": f"Automatio search failed: {exc}"}
        results = [row for row in data.get("results") or [] if isinstance(row, dict)]
        web = [
            {
                "title": str(row.get("title") or ""),
                "url": str(row.get("url") or ""),
                "description": str(row.get("description") or ""),
                "position": position,
            }
            for position, row in enumerate(results[: max(1, int(limit))], start=1)
        ]
        return {"success": True, "data": {"web": web}}

    def extract(self, urls: list[str], **kwargs: Any) -> list[dict[str, Any]]:
        documents: list[dict[str, Any]] = []
        for url in urls:
            try:
                data = _call("web_read_url", {"url": url})
            except (ValueError, httpx.HTTPError) as exc:
                documents.append({"url": url, "title": "", "content": "", "raw_content": "", "error": str(exc)})
                continue
            text = str(data.get("content") or "")
            documents.append(
                {
                    "url": url,
                    "title": str(data.get("title") or ""),
                    "content": text,
                    "raw_content": text,
                    "metadata": {"sourceURL": url},
                }
            )
        return documents
