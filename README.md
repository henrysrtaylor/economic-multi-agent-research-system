# Agentic Fact Checker

EMARS: Economic Multi Agent Research System acts as a economic fact checker. Simply chat to the system and add a claim, which the system will research and critic its findings before providing you with a confidence of the claim. Targeting online disinformation, EMARS uses a multi-agent ReAct framework and MCP server.


![Demo](docs/images/demo.gif)


> Verdicts and confidence scores reflect retrieved evidence; original sources are not independently verified, scores are not definitive probabilities of truth, and decision models are an emerging technology.

## 🧩 Core Components

- Orchestrator: manages the conversation, delegates research and presents findings and decisions.
- Researcher: breaks claims into testable parts, gathers evidence and addresses review feedback.
- Research specialists: retrieve economic statistics from the World Bank and contextual evidence from web/news sources.
- Critic: reviews research for unsupported analysis, missing evidence and material limitations.
- Decision model: classifies the overall claim and sub-claims using the reviewed evidence, returning verdict labels and confidence scores.
- MCP tool server: exposes discoverable, allowlisted retrieval tools to the specialists.
- Screened chat and streaming: FastAPI and a console frontend provide input/output screening, progress updates and in-memory conversation history.
- Evaluation: golden cases, execution traces and model-based judges assess routing, verdicts and report quality.

## 🏗️ Architecture

### System overview

The console, backend and MCP server run as separate processes. The backend owns
the conversation and agent execution; MCP runs the retrieval tools.

```mermaid
flowchart LR
    Console["Console frontend"] -->|"POST /chat"| Backend["FastAPI backend and agents"]
    Backend -->|"SSE progress and final answer"| Console
    Backend --> Foundry["Foundry chat and decision APIs"]
    Backend -->|"Input/output moderation and user Prompt Shields"| Safety["Azure AI Content Safety"]
    Backend -->|"MCP over HTTP"| MCP["MCP tool server"]
    MCP --> WB["World Bank API"]
    MCP --> Web["Web IQ API"]
    MCP -->|"Document Prompt Shields"| Safety
```

Backend and MCP authenticate to Azure independently. World Bank retrieval is
public; Web IQ uses its own API key.

### Agent overview

Arrows show callable handoffs, with results returning to the caller. Research
and review produce an evidence report; only the decision component assigns
verdicts. The workflow is model-directed rather than a fixed execution graph.

```mermaid
flowchart TD
    subgraph Chat["CHAT_MODEL: role-specific prompts and settings"]
        Orchestrator --> Researcher
        Researcher --> WB["World Bank specialist"]
        Researcher --> Web["Web/news specialist"]
        Researcher --> Critic["Critic: no tools"]
    end

    WB -->|"MCP"| WBTools["Country, indicator and data tools"]
    Web -->|"MCP"| WebTool["Web/news search"]
    Orchestrator -->|"Claim and reviewed evidence"| Decision

    subgraph Native["DECISION_MODEL: native systemone API"]
        Decision["Verdict and category probabilities"]
    end
```

See [system architecture](docs/system-architecture.md) and
[agent and model architecture](docs/agent-model-architecture.md) for details.

## 💡 Potential Improvements

Ideas for future exploration; not currently planned.

- Topic screening guardrail: clarify the boundary between economic/political claims, and add an initial relevance check.
- Broader question evaluation: expand coverage of exploratory "how", "what" and "why" questions alongside claim verification and in addition to alternative causes when evidence rejects a proposed explanation.
- Trends and scenarios: explore forecasting, projections and what-if analysis.
- Additional data sources: investigate IMF and OECD integration for broader statistical and forecast coverage.
- Web interface: Streamlit frontend alongside the console.

## 📚 Documentation

- [System architecture](docs/system-architecture.md)
- [Agent and model architecture](docs/agent-model-architecture.md)
- [Evidence retrieval and tools](docs/evidence-retrieval.md)
- [Guardrails](docs/guardrails.md)
- [Streaming](docs/streaming.md)
- [Evaluation](docs/evaluation.md)
- [Configuration and deployment](docs/configuration-deployment.md)

## 📁 Project Structure

```text
economic-multi-agent-research-system/
├── .github/workflows/      # Continuous integration
├── agenticfactchecker/     # Python import package
│   ├── agents/            # Agent loops, builders and model configuration
│   ├── chat/              # Chat settings and shared payload models
│   ├── evaluation/        # Scoring, judges and result persistence
│   ├── mcp/               # MCP client, discovery and tool adapter
│   ├── prompts/           # Role prompts and decision rubric
│   ├── tools/             # Agent handoffs and retrieval tools
│   │   └── utils/         # World Bank indicator catalogue
│   └── utils/             # Screened pipeline and Content Safety utilities
├── app/
│   ├── backend.py         # FastAPI chat and SSE endpoint
│   ├── frontend.py        # Interactive console
│   └── mcp.py             # MCP tool server
├── docker/                # Backend, frontend and MCP Dockerfiles
├── docs/                  # Architecture, behaviour and deployment guides
├── eval/
│   ├── data/              # Golden evaluation dataset
│   ├── runs/              # Local evaluation outputs
│   └── run.py             # Evaluation entry point
├── tests/                 # Automated tests
├── .env.example           # Configuration template
├── compose.yaml           # Docker Compose services
├── pyproject.toml         # Package metadata, dependencies and tooling
├── README.md
└── uv.lock                # Locked dependencies
```

## 🚀 Getting Started

### Prerequisites

You need:

- Python 3.14 or later
- Git
- [uv](https://docs.astral.sh/uv/)
- [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) for local login
- Access to Foundry chat and decision deployments, an Azure AI Content Safety
  resource, and a Web IQ API key

PowerShell (Windows): install uv

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Bash (Linux/macOS): install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Clone the Repository

PowerShell

```powershell
git clone https://github.com/henrysrtaylor/economic-multi-agent-research-system.git
Set-Location economic-multi-agent-research-system
```

Bash

```bash
git clone https://github.com/henrysrtaylor/economic-multi-agent-research-system.git
cd economic-multi-agent-research-system
```

Existing clones can keep their directory names. Run the remaining commands from
your checkout's root.

### Install Dependencies

From the project root, create or update the local virtual environment and
install the project dependencies from the lockfile:

Bash and PowerShell

```bash
uv sync --locked
```

### Set Up the Environment File

Set up and populate a `.env` file in the repository root using
[.env.example](.env.example) as a reference. Add your Foundry endpoint and
deployment names, Content Safety settings and Web IQ key. Keep the example's
local host/port values unless you need different addresses.
Commit only placeholders in `.env.example`, never the real `.env`.
See [configuration and deployment](docs/configuration-deployment.md#configuration)
for settings and troubleshooting.

### Sign In to Azure

Use an identity authorised for your model deployments and Content Safety resource.

Bash and PowerShell

```bash
az login
```

Local processes can use this host login. Containers need separate logins; see
[Docker authentication](docs/configuration-deployment.md#azure-login-inside-docker).
Restart affected services after changing configuration or credentials.

### Start the Application

Run each command in a separate terminal from the repository root, starting
MCP and the backend before the frontend.

Bash and PowerShell

```bash
uv run --locked python -m app.mcp
uv run --locked python -m app.backend
uv run --locked python -m app.frontend
```

Chat in the frontend terminal; enter `exit` or `quit` to leave. With the example
settings, API documentation is available at `http://127.0.0.1:8000/docs`.
Keep the backend local and avoid overlapping requests for the same conversation.

For containers, follow the [Docker setup](docs/configuration-deployment.md#docker).
For scoring runs, see [evaluation](docs/evaluation.md).
