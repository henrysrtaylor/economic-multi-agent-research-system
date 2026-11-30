# Agentic Fact Checker

# political / economic focus?

To work on:

- evaluation setup
- Better tests
- async tool calls?
- streaming tool calls to frontend (plan in docs/streaming)
- MCP host?
- frontend streamlit?
- Containerise frontend and backend as microservices - network?
- Docker compoase both at once?
- change name? Economic multi agent research system? emars
- documentation
- add disclaimer to readme and also in cli or frontend - not responsinle for unfactual info nor controversial opionions. Use as a reasearch tool
- disclaimer to readme and front end saying - decision based on found evidence from sources. Not vertified the original source. label based on provided infomation, indicator of confidence but should not be treated as definitive probability. Also decision models are a new space.

----------------------- 

- on topic first pass guardrail for eco fact checking
- tool validation between - change contracts etc
- if reject or something, any evidence what caused this? ie did migration cause NHS spending to icnrease >> NO, but here is what could have instead - so speculate other causes?
- This has happened up to now so what will happen if this trend continues based on X, Y, Z
- Future trends? OECD SDMX, IMF Data API / DataMapper API or even linear reg?
- Why questions also not just claims fact checking, like how or what or why

----------------------- 

- Foundry intergrated with hosted agents??
- Explore patterns of message queues rather than just tool calls?
- memory?
- Foundry IQ/ Graph RAG.


## Related Projects

- [Secure Azure ML environment](https://github.com/henrysrtaylor/azure-secure-ml-env): Infrastructure for securely hosting ML workloads.
- [Azure RAG workflow accelerator](https://github.com/henrysrtaylor/azure-rag-accelerator): Retrieval-augmented generation workflows with your data.

## Core Components

- sample

## Documentation

- [Implementation notes](docs/notes.md): data flow, configuration, decision workflow, screening and budgets.
- [Evaluation plan](docs/evaluation.md).
- [Streaming plan](docs/streaming-tools.md).

## Future Roadmap

- sample

## Project Structure

```text
py-project-starter/
├── .github/
│   └── workflows/
│       └── ci.yml          # Continuous integration workflow
├── project_name/           # Application package
│   ├── utils/              # Reusable helper modules
│   ├── __init__.py         # Public package interface
│   └── main.py             # Application entry point
├── tests/                  # Test suite
├── docs/                   # Documentation
├── .env.example            # Environment variable template
├── .gitignore              # Git ignore rules
├── pyproject.toml          # Project and tool configuration
├── README.md               # Project documentation
└── uv.lock                 # Locked dependency versions
```

## Getting Started

### Prerequisites

You need:

- Python 3.12 or later
- Git
- [uv](https://docs.astral.sh/uv/)

Install uv on Windows:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Install uv on Linux or macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Clone the Repository

```powershell
git clone https://github.com/henrysrtaylor/algorithmic-chess-lab.git
cd algorithmic-chess-lab
```

### Install Dependencies

From the project root, create or update the local virtual environment and
install the project dependencies:

```powershell
uv sync
```

### Configure API access

Copy the template once, then edit your local `.env`:

```powershell
Copy-Item .env.example .env
```

Do not overwrite an existing `.env`; add any missing settings instead.
Replace the service and deployment placeholders with your own values, then run
`az login` with an authorised identity. Restart after changing configuration.
Commit only placeholders in `.env.example`, never the real `.env`.
See [API access notes](docs/notes.md#api-access) for settings and troubleshooting.

## Development

### Local backend and console frontend

Start the backend from the repository root:

```powershell
uv run --no-sync python scripts\backend.py
```

In another terminal, start the frontend:

```powershell
uv run python scripts\frontend.py
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.
Enter `exit` or `quit` to close the frontend.
Keep the backend bound to loopback and run only one investigation at a time.
See [local chat API notes](docs/notes.md#local-chat-api) for request formats and
backend behaviour, and [Content Safety notes](docs/notes.md#content-safety-utilities)
for screening configuration.

### Checks

Run the configured checks with:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
