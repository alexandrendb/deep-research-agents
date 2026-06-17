#!/usr/bin/env python3
"""Deep Research Agents — Multi-agent AI research system powered by Gemini.

Usage:
    python main.py "Your research question here"
    python main.py "What are the latest advances in CRISPR?" --output report.md
    python main.py "Compare GraphQL vs REST APIs" --verbose --skip-verify
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from dotenv import load_dotenv
from rich.console import Console

console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Deep Research Agents — comprehensive reports with citations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "query",
        type=str,
        help="The research question or topic to investigate",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Write the report to a file (e.g., report.md)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed agent activity and raw outputs",
    )
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="Skip the fact-checking phase (faster but less reliable)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output the report as JSON instead of Markdown",
    )
    return parser.parse_args()


async def main() -> None:
    load_dotenv()
    args = parse_args()

    # Validate environment
    import os
    missing = []
    if not os.environ.get("GOOGLE_API_KEY"):
        missing.append("GOOGLE_API_KEY")
    if not os.environ.get("SERPER_API_KEY"):
        missing.append("SERPER_API_KEY")
    if missing:
        console.print(
            f"[red]Error: Missing environment variables: {', '.join(missing)}[/red]\n"
            f"Copy .env.example to .env and fill in your API keys."
        )
        sys.exit(1)

    from orchestrator import DeepResearchOrchestrator

    orch = DeepResearchOrchestrator(verbose=args.verbose)

    report = await orch.research(
        args.query,
        skip_verification=args.skip_verify,
    )

    # Format output
    if args.json:
        import json
        output = report.model_dump_json(indent=2)
    else:
        output = report.markdown

    # Write to file or stdout
    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        console.print(f"\n[green]Report saved to {args.output}[/green]")
    else:
        console.print("\n" + "=" * 60 + "\n")
        console.print(output)


if __name__ == "__main__":
    asyncio.run(main())
