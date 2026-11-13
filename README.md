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

### World Bank data flow

The agent uses three tools in [tools/world_bank.py](agenticfactchecker/tools/world_bank.py):

1. `list_indicators_world_bank`: choose a measure from the local catalogue.
2. `get_country_codes_world_bank`: resolve country names to World Bank codes.
3. `get_indicator_data_world_bank`: fetch the chosen measures, countries and years.
   It returns values with units, missing years and the request URLs for citations.

The first two tools are independent and can run together; the third uses their
results. For example, to check UK GDP growth in 2023, find the GDP growth indicator,
resolve the United Kingdom to `GBR`, then fetch that indicator for 2023.

The tool module loads the catalogue once and keeps two dictionaries: one grouped
by topic for browsing, and one keyed by indicator code for validation and fetching.
Country matching happens directly in the country tool.
[utils/world_bank.py](agenticfactchecker/tools/utils/world_bank.py) handles HTTP
retries and the cached country list. The data request and pagination loop live
directly in `get_indicator_data_world_bank`.
API and response errors propagate to the shared tool runner in
[tools/common.py](agenticfactchecker/tools/common.py), which returns a
`[Tool Failure]` message. The World Bank tools do not catch and reformat those
errors themselves.

In the [catalogue](agenticfactchecker/tools/utils/world_bank_indicators.json),
`source` is a World Bank database ID (`2` means World Development Indicators),
not the name of the original organisation that supplied a figure.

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
