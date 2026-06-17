# 🔬 Deep Research Agents

A multi-agent AI research system powered by **Gemini 2.5** that automatically generates comprehensive, citation-backed reports on any topic.

Three specialized agents collaborate to produce high-quality research:

| Agent | Role | Capabilities |
|-------|------|-------------|
| 🧭 **Senior Researcher** | Explores the topic | Breaks down queries, searches the web, discovers key sources |
| ✅ **Fact Checker** | Validates accuracy | Cross-references claims, identifies contradictions, scores confidence |
| 📝 **Report Writer** | Produces the output | Synthesizes findings into a structured report with inline citations |

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  Orchestrator                     │
│                                                   │
│   ┌──────────┐   ┌────────────┐   ┌───────────┐ │
│   │ Senior   │──▶│ Fact       │──▶│ Report    │ │
│   │ Researcher│   │ Checker    │   │ Writer    │ │
│   └──────────┘   └────────────┘   └───────────┘ │
│        │               │                          │
│        ▼               ▼                          │
│   ┌─────────────────────────┐                    │
│   │     Web Search Tool     │                    │
│   └─────────────────────────┘                    │
└─────────────────────────────────────────────────┘
```

## Quick Start

### 1. Install

```bash
git clone https://github.com/yourusername/deep-research-agents.git
cd deep-research-agents
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your API keys
```

You need:
- **Google AI API key** — Get one at [aistudio.google.com](https://aistudio.google.com/apikey)
- **Serper API key** (for web search) — Get one at [serper.dev](https://serper.dev/) (free tier: 2,500 queries)

### 3. Run

```bash
# Basic usage
python main.py "What are the latest breakthroughs in nuclear fusion energy?"

# With output file
python main.py "Compare Rust vs Go for backend services in 2025" --output report.md

# Verbose mode
python main.py "History and future of quantum computing" --verbose
```

## Example Output

```markdown
# Nuclear Fusion Energy: Latest Breakthroughs

## Executive Summary
Recent years have seen transformative progress in nuclear fusion research,
most notably the National Ignition Facility's achievement of net energy gain
in December 2022 [1]. Private sector investment has accelerated...

## Key Findings

### 1. Ignition Achievement at NIF
The National Ignition Facility achieved fusion ignition on December 5, 2022,
producing 3.15 MJ of energy from 2.05 MJ of input [1][2]. This milestone...

### 2. Private Sector Acceleration
Companies like Commonwealth Fusion Systems and TAE Technologies have raised
over $6 billion in combined private funding [3]...

## Sources
[1] Nature, "Fusion ignition confirmed," 2023. https://nature.com/articles/...
[2] Science, "NIF achieves target gain," 2023. https://science.org/...
[3] Bloomberg, "Fusion startups attract record funding," 2024. ...
```

## How It Works

### Step 1 — Research Phase
The **Senior Researcher** receives your query and:
1. Breaks it into sub-questions
2. Searches the web for each sub-question
3. Extracts key facts and source URLs
4. Produces a structured research brief

### Step 2 — Verification Phase
The **Fact Checker** receives the research brief and:
1. Validates each claim against source material
2. Searches for contradicting evidence
3. Scores each claim's confidence (high/medium/low)
4. Flags unsupported or disputed claims

### Step 3 — Writing Phase
The **Report Writer** receives verified findings and:
1. Organizes material into a logical structure
2. Writes prose with inline citations `[1][2]`
3. Adds a sources bibliography
4. Generates an executive summary

## Project Structure

```
deep-research-agents/
├── main.py              # CLI entry point
├── orchestrator.py      # Multi-agent pipeline coordinator
├── models.py            # Pydantic data models
├── agents/
│   ├── __init__.py
│   ├── base.py          # Base agent with Gemini integration
│   ├── researcher.py    # Senior Researcher agent
│   ├── fact_checker.py  # Fact Checker agent
│   └── writer.py        # Report Writer agent
├── tools/
│   ├── __init__.py
│   └── web_search.py    # Serper web search tool
├── examples/
│   └── sample_output.md # Example research report
├── tests/
│   └── test_agents.py   # Unit tests
├── requirements.txt
├── .env.example
└── README.md
```

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Google AI API key | Required |
| `SERPER_API_KEY` | Serper.dev API key for web search | Required |
| `GEMINI_MODEL` | Model to use | `gemini-2.5-pro` |
| `MAX_SEARCH_QUERIES` | Max searches per research session | `10` |
| `MAX_SOURCES` | Max sources to cite in report | `20` |
| `OUTPUT_FORMAT` | `markdown` or `json` | `markdown` |

## Advanced Usage

### Python API

```python
from orchestrator import DeepResearchOrchestrator
import asyncio

async def main():
    orch = DeepResearchOrchestrator()
    report = await orch.research(
        "What is the current state of CRISPR gene therapy clinical trials?"
    )
    print(report.markdown)

asyncio.run(main())
```

### Custom Agents

```python
from agents.base import BaseAgent
from models import AgentConfig

class MyCustomAgent(BaseAgent):
    def __init__(self):
        super().__init__(AgentConfig(
            name="Custom Analyst",
            system_prompt="You analyze financial data...",
            tools=[my_custom_tool],
        ))
```

## Contributing

Contributions welcome! Areas that need work:
- Additional search providers (Brave, Bing, Tavily)
- Streaming output support
- Parallel sub-topic research
- PDF/DOCX export
- Web UI with Gradio or Streamlit

## License

MIT
