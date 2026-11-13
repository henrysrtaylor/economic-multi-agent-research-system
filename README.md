# Agentic Fact Checker

To work on:

- MCP
- ONS
- Sensible suggestions/ Reviewer. Ie: did not have these indicators but had these similar ones. Use these to report. More dynamic, so it acts like a real system which adapts and finds related info.
- Strong, weak accept reject.
- Explore agents rewritting from their sub run flow before returning
- Explore patterns of message queues
- Explore how multi agent systems can work together: as a tool only?
- Explore additional agents: web, newspaper
- Add streaming
- Explore showing logic tokens

## 🤝 Related Projects

- [Secure Azure ML environment](https://github.com/henrysrtaylor/azure-secure-ml-env): Infrastructure for securely hosting ML workloads.
- [Azure RAG workflow accelerator](https://github.com/henrysrtaylor/azure-rag-accelerator): Retrieval-augmented generation workflows with your data.

## 📋 Core Components

- sample

## 📈 Future Roadmap

- sample

## 📂 Project Structure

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

## 🚀 Getting Started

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

## 🛠️ Development

Run the configured checks with:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
