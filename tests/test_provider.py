"""Offline tests: the HTTP layer is replaced, Hermes's provider contract is real."""

from __future__ import annotations

import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import provider  # noqa: E402
from provider import AutomatioWebSearchProvider  # noqa: E402


class Response:
    def __init__(self, body, status_code=200):
        self._body = body
        self.status_code = status_code

    def json(self):
        return self._body


@pytest.fixture
def server(monkeypatch):
    state = {"calls": [], "answers": []}
    monkeypatch.setattr(provider, "get_secret", lambda name: "test-key" if name == "AUTOMATIO_API_KEY" else "")

    def post(url, json=None, headers=None, timeout=None):
        state["calls"].append({"url": url, "json": json, "headers": headers})
        answer = state["answers"].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(provider.httpx, "post", post)
    return state


def test_search_shape_and_limit(server):
    rows = [{"title": f"T{i}", "url": f"https://example.com/{i}", "description": "d"} for i in range(4)]
    server["answers"].append(Response({"success": True, "data": {"results": rows}}))
    out = AutomatioWebSearchProvider().search("paris", limit=2)
    assert out["success"] is True
    assert [r["position"] for r in out["data"]["web"]] == [1, 2]
    assert server["calls"][0]["url"].endswith("/api/v1/tools/web_search")
    assert server["calls"][0]["headers"]["Authorization"] == "Bearer test-key"


def test_search_error_carries_the_remedy(server):
    server["answers"].append(Response({"error": "No credits left.", "remedy": {"action": "Add credits."}}, 402))
    out = AutomatioWebSearchProvider().search("paris")
    assert out == {"success": False, "error": "Automatio search failed: No credits left. Add credits."}


def test_extract_keeps_going_after_one_failure(server):
    server["answers"].append(httpx.ConnectError("no route"))
    server["answers"].append(Response({"success": True, "data": {"title": "B", "content": "# B"}}))
    docs = AutomatioWebSearchProvider().extract(["https://a.example", "https://b.example"])
    assert docs[0]["error"] == "no route"
    assert docs[1]["content"] == "# B" and docs[1]["title"] == "B"


def test_no_key(monkeypatch):
    monkeypatch.setattr(provider, "get_secret", lambda name: "")
    p = AutomatioWebSearchProvider()
    assert p.is_available() is False
    assert "AUTOMATIO_API_KEY is not set" in p.search("x")["error"]
