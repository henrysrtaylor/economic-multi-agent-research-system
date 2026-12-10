# Configuration and deployment

## Project name and clone directory

EMARS stands for Economic Multi-Agent Research System.
For a new checkout:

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

Git uses `economic-multi-agent-research-system` as the default directory name
for new clones. Existing clones can keep their current directory name; no folder
rename is required. Run the commands below from whichever directory contains
your checkout.

The Python distribution is named `economic-multi-agent-research-system`, but
the import package remains `agenticfactchecker`. Existing imports, module
commands and source paths therefore stay unchanged.

## Local setup

Use Python 3.14 or newer, `uv`, and an Azure identity with access to the
configured model deployments and Content Safety resource.
From the repository root:

Dependencies are sourced from public PyPI; `uv.lock` pins package versions and
artifact hashes.

Bash and PowerShell

```bash
uv sync --locked
az login
```

Set up and populate a `.env` file in the repository root using
[.env.example](../.env.example) as a reference. Add your resource endpoints,
deployment names and Web IQ key. Never commit credentials.

The application loads `.env` automatically. Existing process environment
variables take precedence; restart affected processes after configuration
changes, including changes to cached authentication settings.

## Configuration

[.env.example](../.env.example) lists the settings:

| Settings | Purpose |
| --- | --- |
| `FOUNDRY_URL`, `CHAT_MODEL`, `DECISION_MODEL`, `FOUNDRY_TOKEN_SCOPE` | Foundry endpoint, deployments and Entra token scope. |
| `JUDGE_MODEL` | Deployment used by evaluation judges. |
| `CONTENT_SAFETY_ENDPOINT`, `CONTENT_SAFETY_TOKEN_SCOPE`, `CONTENT_SAFETY_API_VERSION` | Moderation and Prompt Shields. Use the resource root, not the chat API path. |
| `WEBIQ_API_URL`, `WEBIQ_API_KEY` | Web/news retrieval endpoint and API key. |
| `WORLD_BANK_API_URL` | Public statistical API; no API key required. |
| `BACKEND_HOST`, `BACKEND_PORT`, `MCP_HOST`, `MCP_PORT` | Local service addresses. |

Azure clients use `DefaultAzureCredential`, not a model API key. Local Azure CLI
login is one supported credential source; deployed processes need their own
accessible identity and permissions.

Foundry uses `https://ai.azure.com/.default`; Content Safety separately uses
`https://cognitiveservices.azure.com/.default`. The Content Safety identity needs
Cognitive Services User or equivalent analysis permissions and network
access. Token refresh is automatic; these utilities do not provision resources.

Use a chat URL ending in `/openai/v1/`, not `/api/projects/...` or the native
decision endpoint. The decision client derives `/providers/microsoft/v1/`
from the Foundry URL. Chat v1 does not need an `api-version` query parameter;
Content Safety does require its configured REST version.

For an incorrect-audience 401, check `FOUNDRY_TOKEN_SCOPE`, including overriding
process variables. For a chat error requesting `api-version`, check the endpoint
path. Replacing Web IQ with another search API also requires adapting its request
and response formats, not just changing the URL.

Agent parameters live in [agents/config.py](../agenticfactchecker/agents/config.py).
History limits, tool budgets and moderation thresholds live in
[chat/config.py](../agenticfactchecker/chat/config.py).

## Run locally

Run each command in a separate terminal from the repository root:

Bash and PowerShell

```bash
uv run --locked python -m app.mcp
uv run --locked python -m app.backend
uv run --locked python -m app.frontend
```

Start MCP and the backend before sending a claim from the console frontend.
Use `exit` or `quit` to leave the frontend.
See [evaluation](evaluation.md) for evaluation dependencies and execution.

## Docker

The [Dockerfiles](../docker) define backend, MCP and console frontend images.
[Compose](../compose.yaml) builds `emars-backend` and `emars-mcp`; the frontend
expects an image already named `emars-frontend`.

The current Compose file is a starting point, not a complete deployment:

- Provide Azure authentication inside both backend and MCP containers where
  required. A host `az login` is not automatically available inside containers.
- Compose passes Content Safety settings to both services: the backend screens
  user input and answers, while MCP screens web/news evidence with Prompt Shields.
- Build `emars-frontend` separately and run the console with an interactive
  terminal; the current frontend service does not configure one.

Build and run the frontend after starting and authenticating the services below:

PowerShell

```powershell
docker build -f docker\Dockerfile.frontend -t emars-frontend .
docker compose run --rm --no-deps frontend
```

Bash

```bash
docker build -f docker/Dockerfile.frontend -t emars-frontend .
docker compose run --rm --no-deps frontend
```

### Azure login inside Docker

Both backend and MCP images include Azure CLI. For local development, start the
services and log in inside each running container:

Bash and PowerShell

```bash
docker compose up -d --build backend mcp
docker compose exec backend az login --use-device-code
docker compose exec mcp az login --use-device-code
docker compose exec backend az account show
docker compose exec mcp az account show
docker compose restart backend mcp
```

Open the URL printed by Azure CLI in your host browser and enter the displayed
device code yourself. Use an account with access to the configured Foundry and
Content Safety resources. Restarting the services after login gives their cached
credential objects a fresh start.

Each login is stored in its container's Azure CLI cache. A restart preserves it;
recreating or removing the container loses it because Compose does not mount a
persistent credential volume. Log in again after recreation. Do not copy token
caches into images or commit them.

Backend login does not authenticate MCP; its separate login enables Content
Safety's Prompt Shields checks on retrieved web/news evidence.
The backend identity needs Foundry and Content Safety access; the MCP identity
needs Content Safety access, not Foundry model access. The frontend needs no
Azure login.

For hosted deployments, prefer managed identity with the required resource
permissions over interactive user login.

The backend is published on host loopback port 8000. There is no production
authentication or durable history; do not expose it publicly as-is.
