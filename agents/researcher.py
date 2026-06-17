"""Senior Researcher agent — explores topics and gathers sources."""

from __future__ import annotations

import json
import os

from agents.base import BaseAgent
from tools.web_search import web_search, format_search_results


SYSTEM_PROMPT = """\
You are a Senior Research Agent — an expert at investigating complex topics.

Your job:
1. Break the user's query into 2-5 focused sub-questions that together cover the topic.
2. For each sub-question, generate 1-2 effective search queries.
3. Use the web_search tool to find relevant, authoritative sources.
4. Extract key claims and facts from each source.
5. Assign numeric IDs to sources (starting from 1) for citation.

Output format — respond with ONLY valid JSON matching this schema:
{
  "sub_questions": [
    {
      "question": "...",
      "rationale": "why this matters",
      "search_queries": ["query1", "query2"]
    }
  ],
  "claims": [
    {
      "text": "A specific factual claim",
      "source_ids": [1, 3],
      "confidence": "high|medium|low"
    }
  ],
  "sources": [
    {
      "id": 1,
      "title": "Page Title",
      "url": "https://...",
      "snippet": "Relevant excerpt",
      "published_date": "2024-01-15"
    }
  ],
  "summary": "A 2-3 sentence overview of what was found"
}

Rules:
- Prefer authoritative sources (academic papers, government sites, major news outlets, official docs)
- Always include URLs — never fabricate them
- Each claim should reference at least one source ID
- Be thorough but focused — aim for 8-15 claims covering the topic
- Include publication dates when available
- If search results contradict each other, include both perspectives
"""


class SeniorResearcher(BaseAgent):
    """Breaks down queries, searches the web, and produces a research brief."""

    def __init__(self, verbose: bool = False) -> None:
        max_queries = int(os.environ.get("MAX_SEARCH_QUERIES", "10"))
        super().__init__(
            name="Senior Researcher",
            system_prompt=SYSTEM_PROMPT
            + f"\nYou may run at most {max_queries} web searches this session.",
            tools=[self._search],
            temperature=0.3,
            verbose=verbose,
        )
        self._query_count = 0
        self._max_queries = max_queries

    async def _search(self, query: str, num_results: int = 5) -> str:
        """Search the web for information. Returns formatted results."""
        if self._query_count >= self._max_queries:
            return (
                "Search limit reached. Work with the sources you already have."
            )

        self._query_count += 1
        self.log(
            f"🔍 Search #{self._query_count}/{self._max_queries}: {query}"
        )

        results = await web_search(query, num_results=num_results)
        return format_search_results(results)

    async def research(self, query: str) -> str:
        """Run the research phase and return raw JSON output."""
        self._query_count = 0
        self.log(f"Starting research on: {query}")

        prompt = (
            f"Research the following topic thoroughly. "
            f"Use the web_search tool to find reliable sources.\n\n"
            f"TOPIC: {query}"
        )

        result = await self.generate(
            prompt,
            response_mime_type="application/json",
        )

        self.log(f"Research complete — {self._query_count} searches used")
        return result
