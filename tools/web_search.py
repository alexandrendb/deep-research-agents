"""Web search tool using the Serper.dev API."""

from __future__ import annotations

import os
from typing import Any

import httpx


SERPER_URL = "https://google.serper.dev/search"


async def web_search(
    query: str,
    num_results: int = 5,
    search_type: str = "search",
) -> list[dict[str, Any]]:
    """Search the web using Serper.dev and return structured results.

    Args:
        query: The search query string.
        num_results: Number of results to return (1-10).
        search_type: One of "search", "news", "scholar".

    Returns:
        A list of dicts with keys: title, url, snippet, date (optional).
    """
    api_key = os.environ.get("SERPER_API_KEY", "")
    if not api_key:
        raise RuntimeError(
            "SERPER_API_KEY is not set. "
            "Get a free key at https://serper.dev"
        )

    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json",
    }

    payload: dict[str, Any] = {
        "q": query,
        "num": min(num_results, 10),
    }

    endpoint = SERPER_URL
    if search_type == "news":
        endpoint = "https://google.serper.dev/news"
    elif search_type == "scholar":
        endpoint = "https://google.serper.dev/scholar"

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(endpoint, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    results: list[dict[str, Any]] = []
    for item in data.get("organic", []):
        results.append({
            "title": item.get("title", ""),
            "url": item.get("link", ""),
            "snippet": item.get("snippet", ""),
            "date": item.get("date"),
            "position": item.get("position", 0),
        })

    return results


def format_search_results(results: list[dict[str, Any]]) -> str:
    """Format search results into a readable string for LLM consumption."""
    if not results:
        return "No results found."

    lines: list[str] = []
    for i, r in enumerate(results, 1):
        date_part = f" ({r['date']})" if r.get("date") else ""
        lines.append(
            f"{i}. **{r['title']}**{date_part}\n"
            f"   URL: {r['url']}\n"
            f"   {r['snippet']}"
        )
    return "\n\n".join(lines)
