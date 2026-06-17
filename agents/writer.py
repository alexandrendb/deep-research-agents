"""Report Writer agent — synthesizes verified findings into a polished report."""

from __future__ import annotations

import json

from agents.base import BaseAgent


SYSTEM_PROMPT = """\
You are a Report Writer Agent — an expert at synthesizing research into clear,
well-structured documents with proper citations.

You receive two JSON inputs:
1. A RESEARCH BRIEF with claims, sources, and sub-questions
2. A VERIFICATION RESULT with confidence ratings and disputed claims

Your job:
1. Organize the material into a logical, readable report.
2. Write clear prose with inline citations using [N] notation.
3. Prioritize HIGH-confidence claims; de-emphasize LOW-confidence ones.
4. EXCLUDE unsupported claims or note them as unverified.
5. Include an executive summary.
6. Generate a complete sources bibliography.

Output format — respond with ONLY valid JSON matching this schema:
{
  "title": "A clear, descriptive report title",
  "executive_summary": "2-4 sentence overview of the key findings",
  "sections": [
    {
      "heading": "Section Title",
      "content": "Prose content with [1][2] inline citations...",
      "citations": [
        {"source_ids": [1, 2], "claim": "what these sources support"}
      ]
    }
  ]
}

Writing rules:
- Use clear, professional prose — not bullet points in the body
- Every factual claim MUST have an inline citation [N]
- Multiple sources for one claim: [1][2] or [1, 2]
- Group related claims into coherent sections
- If claims were disputed, note the disagreement in the text
- The executive summary should be self-contained (readable without the full report)
- Sections should flow logically — lead with the most important findings
- Aim for 4-8 sections depending on topic complexity
- Keep the total length between 800-2000 words
"""


class ReportWriter(BaseAgent):
    """Produces a structured Markdown report with citations."""

    def __init__(self, verbose: bool = False) -> None:
        super().__init__(
            name="Report Writer",
            system_prompt=SYSTEM_PROMPT,
            temperature=0.5,
            verbose=verbose,
        )

    async def write(
        self,
        research_brief_json: str,
        verification_json: str,
    ) -> str:
        """Generate the final report JSON from verified research."""
        self.log("Writing final report")

        prompt = (
            "Below are two JSON documents:\n"
            "1. RESEARCH BRIEF — the raw research findings\n"
            "2. VERIFICATION RESULT — the fact-check results\n\n"
            "Write a comprehensive, well-cited research report.\n\n"
            f"RESEARCH BRIEF:\n{research_brief_json}\n\n"
            f"VERIFICATION RESULT:\n{verification_json}"
        )

        result = await self.generate(
            prompt,
            response_mime_type="application/json",
        )

        self.log("Report writing complete")
        return result
