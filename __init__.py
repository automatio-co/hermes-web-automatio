"""Automatio web search and page reading for Hermes Agent."""

from __future__ import annotations

try:
    from .provider import AutomatioWebSearchProvider
except ImportError:  # loaded by file path, without a parent package
    from provider import AutomatioWebSearchProvider  # type: ignore[no-redef]


def register(ctx) -> None:
    """Hermes plugin entry point."""
    ctx.register_web_search_provider(AutomatioWebSearchProvider())
