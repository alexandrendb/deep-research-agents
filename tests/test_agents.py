"""Unit tests for the Deep Research Agents system."""

from __future__ import annotations

import json
import pytest
from unittest.mock import AsyncMock, patch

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


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

class TestSource:
    def test_create_source(self):
        src = Source(
            id=1,
            title="Test Article",
            url="https://example.com/article",
            snippet="This is a test snippet.",
        )
        assert src.id == 1
        assert src.title == "Test Article"
        assert src.url == "https://example.com/article"

    def test_source_optional_date(self):
        src = Source(id=1, title="T", url="https://x.com")
        assert src.published_date is None


class TestClaim:
    def test_create_claim(self):
        claim = Claim(
            text="The earth orbits the sun",
            source_ids=[1, 2],
            confidence=ConfidenceLevel.HIGH,
        )
        assert claim.confidence == ConfidenceLevel.HIGH
        assert len(claim.source_ids) == 2


class TestCitation:
    def test_citation_defaults(self):
        c = Citation(source_ids=[1])
        assert c.confidence == ConfidenceLevel.MEDIUM
        assert c.claim == ""


class TestReportSection:
    def test_to_markdown(self):
        sec = ReportSection(
            heading="Introduction",
            content="This is the intro text [1].",
        )
        md = sec.to_markdown()
        assert "## Introduction" in md
        assert "This is the intro text [1]." in md


class TestResearchReport:
    def test_markdown_property(self):
        report = ResearchReport(
            title="Test Report",
            query="What is AI?",
            executive_summary="AI is artificial intelligence.",
            sections=[
                ReportSection(
                    heading="Overview",
                    content="AI has many applications [1].",
                ),
            ],
            sources=[
                Source(
                    id=1,
                    title="AI Wikipedia",
                    url="https://en.wikipedia.org/wiki/Artificial_intelligence",
                ),
            ],
        )
        md = report.markdown
        assert "# Test Report" in md
        assert "## Executive Summary" in md
        assert "## Overview" in md
        assert "## Sources" in md
        assert "[1] AI Wikipedia" in md


# ---------------------------------------------------------------------------
# Agent tests (mocked)
# ---------------------------------------------------------------------------

class TestSeniorResearcher:
    def test_init(self):
        from agents.researcher import SeniorResearcher
        agent = SeniorResearcher(verbose=False)
        assert agent.name == "Senior Researcher"
        assert "Senior Research" in agent.system_prompt

    def test_query_count_limit(self):
        from agents.researcher import SeniorResearcher
        agent = SeniorResearcher(verbose=False)
        agent._max_queries = 2
        agent._query_count = 2
        # Should indicate limit reached when called
        # (We'd need to mock web_search to fully test this)


class TestFactChecker:
    def test_init(self):
        from agents.fact_checker import FactChecker
        agent = FactChecker(verbose=False)
        assert agent.name == "Fact Checker"
        assert agent._max_queries == 5


class TestReportWriter:
    def test_init(self):
        from agents.writer import ReportWriter
        agent = ReportWriter(verbose=False)
        assert agent.name == "Report Writer"


# ---------------------------------------------------------------------------
# Orchestrator tests (mocked)
# ---------------------------------------------------------------------------

class TestOrchestrator:
    def test_init(self):
        from orchestrator import DeepResearchOrchestrator
        orch = DeepResearchOrchestrator(verbose=False)
        assert orch.researcher is not None
        assert orch.fact_checker is not None
        assert orch.writer is not None

    def test_build_report_fallback(self):
        from orchestrator import DeepResearchOrchestrator
        orch = DeepResearchOrchestrator(verbose=False)
        # When given invalid JSON, should still produce a report
        report = orch._build_report(
            "test query",
            "This is not JSON, just plain text output.",
            '{"sources": []}',
        )
        assert report.title == "Research Report: test query"
        assert report.query == "test query"
        assert len(report.sources) == 0

    def test_build_report_valid(self):
        from orchestrator import DeepResearchOrchestrator
        orch = DeepResearchOrchestrator(verbose=False)

        research_json = json.dumps({
            "sources": [
                {"id": 1, "title": "Source A", "url": "https://a.com", "snippet": "A"},
                {"id": 2, "title": "Source B", "url": "https://b.com", "snippet": "B"},
            ]
        })

        report_json = json.dumps({
            "title": "Test Research Report",
            "executive_summary": "This is the summary.",
            "sections": [
                {
                    "heading": "Section One",
                    "content": "Content with citations [1][2].",
                    "citations": [
                        {"source_ids": [1, 2], "claim": "Main claim"},
                    ],
                },
            ],
        })

        report = orch._build_report("test", report_json, research_json)
        assert report.title == "Test Research Report"
        assert len(report.sections) == 1
        assert len(report.sources) == 2
        assert report.sections[0].citations[0].source_ids == [1, 2]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
