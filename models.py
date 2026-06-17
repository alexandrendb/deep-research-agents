"""Pydantic data models for the Deep Research multi-agent system."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNSUPPORTED = "unsupported"


class AgentRole(str, Enum):
    RESEARCHER = "researcher"
    FACT_CHECKER = "fact_checker"
    WRITER = "writer"


# ---------------------------------------------------------------------------
# Source / Citation models
# ---------------------------------------------------------------------------

class Source(BaseModel):
    """A web source discovered during research."""
    id: int = Field(description="Numeric citation ID, e.g. [1]")
    title: str
    url: str
    snippet: str = ""
    published_date: str | None = None
    discovered_by: AgentRole = AgentRole.RESEARCHER


class Citation(BaseModel):
    """An inline citation linking a claim to one or more sources."""
    source_ids: list[int] = Field(description="Source IDs referenced, e.g. [1, 2]")
    claim: str = ""
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM


# ---------------------------------------------------------------------------
# Research data models
# ---------------------------------------------------------------------------

class SubQuestion(BaseModel):
    """A decomposed sub-question from the original query."""
    question: str
    rationale: str = ""
    search_queries: list[str] = Field(default_factory=list)


class Claim(BaseModel):
    """A factual claim extracted from research."""
    text: str
    source_ids: list[int] = Field(default_factory=list)
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    verification_notes: str = ""
    contradicting_sources: list[int] = Field(default_factory=list)


class ResearchBrief(BaseModel):
    """Output of the Senior Researcher agent."""
    original_query: str
    sub_questions: list[SubQuestion]
    claims: list[Claim]
    sources: list[Source]
    summary: str = ""
    search_queries_used: list[str] = Field(default_factory=list)


class VerificationResult(BaseModel):
    """Output of the Fact Checker agent."""
    verified_claims: list[Claim]
    disputed_claims: list[Claim]
    unsupported_claims: list[Claim]
    additional_sources: list[Source] = Field(default_factory=list)
    overall_confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    notes: str = ""


class ResearchReport(BaseModel):
    """Final output of the multi-agent pipeline."""
    title: str
    query: str
    executive_summary: str
    sections: list[ReportSection]
    sources: list[Source]
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def markdown(self) -> str:
        """Render the full report as Markdown."""
        lines: list[str] = []
        lines.append(f"# {self.title}\n")
        lines.append(f"## Executive Summary\n{self.executive_summary}\n")

        for section in self.sections:
            lines.append(section.to_markdown())

        lines.append("## Sources\n")
        for src in self.sources:
            lines.append(f"[{src.id}] {src.title}. {src.url}")

        return "\n".join(lines)


class ReportSection(BaseModel):
    """A section of the final report."""
    heading: str
    content: str
    citations: list[Citation] = Field(default_factory=list)

    def to_markdown(self) -> str:
        return f"## {self.heading}\n{self.content}\n"


# Forward-ref rebuild — required because ResearchReport references ReportSection
ResearchReport.model_rebuild()
