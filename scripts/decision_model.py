"""Dog/cat decision demo using Microsoft Foundry's native API.

Loads FOUNDRY_URL, FOUNDRY_TOKEN_SCOPE and DECISION_MODEL from .env.
Sign in with `az login`; CHAT_MODEL is for conversational agents.
"""

import json
from urllib.parse import urljoin

import requests
from azure.identity import DefaultAzureCredential

from agenticfactchecker.tools.common import get_required_env

def main() -> None:
    url = urljoin(
        get_required_env("FOUNDRY_URL"), "/providers/microsoft/v1/systemone"
    )
    scope = get_required_env("FOUNDRY_TOKEN_SCOPE")
    model = get_required_env("DECISION_MODEL")
    with DefaultAzureCredential(process_timeout=60) as credential:
        token = credential.get_token(scope).token
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }

    payload = {
        "model": model,
        "state": "Jim likes chasing balls and catching cats which are in mice costumes.",
        "questions": {
            "animal": {
                "type": "choice",
                "instructions": "Based only on the supplied text, what is Jim?",
                "criteria": {"dog": "Jim is a dog.", "cat": "Jim is a cat."},
            }
        },
    }
    response = requests.post(url, json=payload, headers=headers, timeout=60)
    response.raise_for_status()
    print(json.dumps(response.json()["answers"]["animal"], indent=2))


if __name__ == "__main__":
    main()
    