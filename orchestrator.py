"""Multi-agent orchestrator — coordinates the Research → Verify → Write pipeline."""

from __future__ import annotations

import json
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from agents import SeniorResearcher, FactChecker, ReportWriter
from models import (
    Claim,
    ConfidenceLevel,
    Citation,
    ResearchBrief,
    ResearchReport,
    ReportSection,
    Source,
    VerificationResult,
)

console = Console()


class DeepResearchOrchestrator:
    """Coordinates three specialized agents to produce a research report.

    Pipeline:
        1. Senior Researcher → ResearchBrief (JSON)
        2. Fact Checker      → VerificationResult (JSON)
        3. Report Writer      → ResearchReport (JSON → Markdown)
    """

    def __init__(self, verbose: bool = False) -> None:
        self.verbose = verbose
        self.researcher = SeniorResearcher(verbose=verbose)
        self.fact_checker = FactChecker(verbose=verbose)
        self.writer = ReportWriter(verbose=verbose)

    async def research(
        self,
        query: str,
        *,
        skip_verification: bool = False,
    ) -> ResearchReport:
        """Run the full research pipeline and return a structured report.

        Args:
            query: The research question or topic.
            skip_verification: If True, skip the fact-checking step.

        Returns:
            A ResearchReport with title, sections, sources, and markdown.
        """
        console.print(
            Panel(
                f"[bold]{query}[/bold]",
                title="🔬 Deep Research",
                border_style="blue",
            )
        )

        # ----- Phase 1: Research -----
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(
                "[cyan]Phase 1 — Senior Researcher gathering sources...",
                total=None,
            )
            research_json = await self.researcher.research(query)
            progress.update(task, description="[green]✓ Research complete")

        if self.verbose:
            console.print(
                Panel(research_json[:2000] + "..." if len(research_json) > 2000 else research_json,
                      title="📄 Research Brief (raw)")
            )

        # ----- Phase 2: Verification -----
        verification_json = "{}"
        if not skip_verification:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task(
                    "[cyan]Phase 2 — Fact Checker verifying claims...",
                    total=None,
                )
                verification_json = await self.fact_checker.verify(research_json)
                progress.update(task, description="[green]✓ Verification complete")

            if self.verbose:
                console.print(
                    Panel(verification_json[:2000] + "..." if len(verification_json) > 2000 else verification_json,
                          title="✅ Verification Result (raw)")
                )

        # ----- Phase 3: Report Writing -----
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(
                "[cyan]Phase 3 — Report Writer drafting report...",
                total=None,
            )
            report_json = await self.writer.write(research_json, verification_json)
            progress.update(task, description="[green]✓ Report complete")

        # ----- Parse & Build Report -----
        report = self._build_report(query, report_json, research_json)

        console.print(
            Panel(
                f"[green]✓ Report generated: {report.title}\n"
                f"  {len(report.sections)} sections • "
                f"{len(report.sources)} sources",
                title="✅ Done",
                border_style="green",
            )
        )

        return report

    def _build_report(
        self,
        query: str,
        report_json: str,
        research_json: str,
    ) -> ResearchReport:
        """Parse JSON outputs into a structured ResearchReport."""
        try:
            report_data = json.loads(report_json)
        except json.JSONDecodeError:
            # If the model returned non-JSON, wrap it
            report_data = {
                "title": f"Research Report: {query}",
                "executive_summary": report_json[:500],
                "sections": [],
            }

        try:
            research_data = json.loads(research_json)
        except json.JSONDecodeError:
            research_data = {}

        # Parse sources from research brief
        sources: list[Source] = []
        for s in research_data.get("sources", []):
            try:
                sources.append(Source(
                    id=s.get("id", 0),
                    title=s.get("title", "Untitled"),
                    url=s.get("url", ""),
                    snippet=s.get("snippet", ""),
                    published_date=s.get("published_date"),
                ))
            except Exception:
                continue

        # Add any additional sources from verification
        # (These would come from the fact checker if we parsed it separately)

        # Parse sections
        sections: list[ReportSection] = []
        for sec in report_data.get("sections", []):
            citations = []
            for c in sec.get("citations", []):
                citations.append(Citation(
                    source_ids=c.get("source_ids", []),
                    claim=c.get("claim", ""),
                ))
            sections.append(ReportSection(
                heading=sec.get("heading", "Untitled"),
                content=sec.get("content", ""),
                citations=citations,
            ))

        return ResearchReport(
            title=report_data.get("title", f"Research: {query}"),
            query=query,
            executive_summary=report_data.get("executive_summary", ""),
            sections=sections,
            sources=sources,
            generated_at=datetime.utcnow(),
            metadata={
                "model": self.researcher.model,
                "phase_count": 3,
            },
        )
