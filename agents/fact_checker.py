"""Fact Checker agent — validates claims and cross-references sources."""

from __future__ import annotations

import json

from agents.base import BaseAgent
from tools.web_search import web_search, format_search_results


SYSTEM_PROMPT = """\
You are a Fact Checker Agent — an expert at verifying claims and detecting misinformation.

You receive a research brief (JSON) containing claims, sources, and sub-questions.

Your job:
1. For each claim, assess whether the cited sources actually support it.
2. Use the web_search tool to independently verify HIGH-VALUE claims (the most
   important or surprising ones). Search for contradicting evidence.
3. Classify each claim as: high / medium / low confidence, or unsupported.
4. Flag any claims where sources contradict each other.
5. Discover additional supporting sources if needed.

Output format — respond with ONLY valid JSON matching this schema:
{
  "verified_claims": [
    {
      "text": "The claim text",
      "source_ids": [1, 3],
      "confidence": "high",
      "verification_notes": "Confirmed by multiple independent sources"
    }
  ],
  "disputed_claims": [
    {
      "text": "A contested claim",
      "source_ids": [2],
      "confidence": "low",
      "verification_notes": "Source [2] says X but source [5] says Y",
      "contradicting_sources": [5]
    }
  ],
  "unsupported_claims": [
    {
      "text": "A claim with no solid evidence",
      "source_ids": [],
      "confidence": "unsupported",
      "verification_notes": "No authoritative source found to confirm this"
    }
  ],
  "additional_sources": [
    {
      "id": 20,
      "title": "New source found during verification",
      "url": "https://...",
      "snippet": "Relevant excerpt"
    }
  ],
  "overall_confidence": "high|medium|low",
  "notes": "Any general observations about the research quality"
}

Rules:
- Be rigorous — do NOT accept claims at face value
- Prioritize verifying the most important/surprising claims
- Search for contradicting evidence, not just confirming evidence
- If a claim is broadly supported, mark it "high" confidence
- If sources disagree, mark it "low" confidence and explain
- If no source supports a claim, move it to "unsupported"
- Do NOT add new claims — only evaluate what was given to you
"""


class FactChecker(BaseAgent):
    """Validates claims, cross-references sources, and flags issues."""

    def __init__(self, verbose: bool = False) -> None:
        super().__init__(
            name="Fact Checker",
            system_prompt=SYSTEM_PROMPT,
            tools=[self._search],
            temperature=0.2,
            verbose=verbose,
        )
        self._query_count = 0
        self._max_queries = 5  # Fact checker gets fewer searches

    async def _search(self, query: str, num_results: int = 5) -> str:
        """Search the web to verify or contradict a claim."""
        if self._query_count >= self._max_queries:
            return "Search limit reached. Evaluate based on available information."

        self._query_count += 1
        self.log(
            f"🔍 Verification search #{self._query_count}: {query}"
        )

        results = await web_search(query, num_results=num_results)
        return format_search_results(results)

    async def verify(self, research_brief_json: str) -> str:
        """Verify claims from the research brief. Returns raw JSON."""
        self._query_count = 0
        self.log("Starting verification pass")

        prompt = (
            "Below is a research brief in JSON format. "
            "Verify the claims, cross-reference sources, and flag any issues.\n\n"
            f"RESEARCH BRIEF:\n{research_brief_json}"
        )

        result = await self.generate(
            prompt,
            response_mime_type="application/json",
        )

        self.log(f"Verification complete — {self._query_count} searches used")
        return result
