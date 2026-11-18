# Agentic Fact Checker

# political / economic focus?

To work on:

- JEV/ Decision model? to also predict if its true or not?
- Containerise chat and backend and MCP?
- MCP host?
- evaluation setup
- Future trends? OECD SDMX, IMF Data API / DataMapper API or even linear reg?
- frontend streamlit?
- better final report format
- async tool calls?
- Better tests
- add disclaimer to readme and also in cli or frontend - not responsinle for unfactual info nor controversial opionions. Use as a reasearch tool
- disclaimer to readme and front end saying - decision based on found evidence from sources. Not vertified the original source. label based on provided infomation, indicator of confidence but should not be treated as definitive probability. Also decision models are a new space.
- guardrails?
- memory?
- change name? Economic multi agent research system? emars
- if reject or something, any evidence what caused this? ie did migration cause NHS spending to icnrease >> NO, but here is what could have instead
- This has happened up to now so what will happen if this trend continues based on X, Y, Z

----------------------- 

- Foundry intergrated with hosted agents??
- Explore patterns of message queues rather than just tool calls?

<!-- 
1. IMF Data API / DataMapper API (Best for Global Outlooks)
API Availability: Yes.

How it works: The IMF provides robust public APIs utilizing the SDMX standard ([https://api.imf.org/external/sdmx/3.0](https://api.imf.org/external/sdmx/3.0)) as well as a dedicated DataMapper API ([https://www.imf.org/external/datamapper/api/v2](https://www.imf.org/external/datamapper/api/v2)).

What you can pull: You can programmatically query multi-year outlook datasets (like the World Economic Outlook) for GDP growth forecasts, inflation projections, and financial balances by country code without needing an API key.

2. OECD SDMX REST API (Best for Developed Country Outlooks)
API Availability: Yes.

How it works: The OECD hosts its massive Economic Outlook forecasting datasets directly on its public SDMX-JSON REST API ([https://sdmx.oecd.org/public/rest](https://sdmx.oecd.org/public/rest)).

What you can pull: Semiannual projections for member countries (including the UK and USA) covering growth, employment, and fiscal gaps. Because it uses standard SDMX paths, it follows the same architecture style as the OECD historical toolset. -->

## Related Projects

- [Secure Azure ML environment](https://github.com/henrysrtaylor/azure-secure-ml-env): Infrastructure for securely hosting ML workloads.
- [Azure RAG workflow accelerator](https://github.com/henrysrtaylor/azure-rag-accelerator): Retrieval-augmented generation workflows with your data.

## Core Components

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
Topic names in the tool description and runtime validation come from the
catalogue; adding a topic does not require updating a separate type definition.
Country matching and the cached country list live in the tool module.
[tools/common.py](agenticfactchecker/tools/common.py) handles HTTP requests and
retries. The data request and pagination loop live directly in
`get_indicator_data_world_bank`.
API and response errors propagate to the shared tool runner in
[tools/common.py](agenticfactchecker/tools/common.py), which returns a
`[Tool Failure]` message. The World Bank tools do not catch and reformat those
errors themselves.

In the [catalogue](agenticfactchecker/tools/utils/world_bank_indicators.json),
`source` is a World Bank database ID (`2` means World Development Indicators),
not the name of the original organisation that supplied a figure.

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
The application loads `.env` automatically, and existing process environment
variables take precedence. Restart the application after changing configuration.
The real `.env` is ignored by Git; commit only placeholders in `.env.example`.

| Variable | Purpose |
| --- | --- |
| `MODEL_HOST` | `local` for an OpenAI-compatible API (including Ollama), or `azure` for Entra ID authentication |
| `LLM_BASE_URL` | Your model provider's OpenAI-compatible API base URL |
| `LLM_MODEL` | Model or deployment name |
| `LLM_API_KEY` | Model provider API key; for a keyless local server, use a non-empty placeholder; Azure mode uses Entra ID instead |
| `WEBIQ_API_URL` | Web IQ Auto endpoint; changing to a specialized search endpoint also requires adapting the request and response format |
| `WEBIQ_API_KEY` | Your Web IQ API key |
| `WORLD_BANK_API_URL` | World Bank API base URL; no API key is required |
| `AZURE_TOKEN_SCOPE` | Token scope for your Azure deployment, used only in Azure mode |

Service URLs and the Azure scope have public defaults in the template, not
hardcoded fallbacks in Python. Required settings are checked when the relevant
service is used. Agent tuning and request limits remain in their Python modules.

## Development

Run the configured checks with:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
