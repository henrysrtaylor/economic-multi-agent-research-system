"""Dog/cat demo using the OpenAI client with Foundry's native decision API.

Loads FOUNDRY_URL, FOUNDRY_TOKEN_SCOPE and DECISION_MODEL from .env.
Sign in with `az login`; CHAT_MODEL is for conversational agents.
"""

import json
from urllib.parse import urljoin

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI

from agenticfactchecker.tools.common import get_required_env


def main() -> None:
    base_url = urljoin(get_required_env("FOUNDRY_URL"), "/providers/microsoft/v1/")
    scope = get_required_env("FOUNDRY_TOKEN_SCOPE")
    model = get_required_env("DECISION_MODEL")
    payload = {
        "model": model,
        "state": (
            "Jim likes chasing balls and catching cats which are in mice costumes."
        ),
        "questions": {
            "animal": {
                "type": "choice",
                "instructions": "Based only on the supplied text, what is Jim?",
                "criteria": {"dog": "Jim is a dog.", "cat": "Jim is a cat."},
            }
        },
    }
    with DefaultAzureCredential(process_timeout=60) as credential:
        token_provider = get_bearer_token_provider(credential, scope)
        with OpenAI(
            base_url=base_url,
            api_key=token_provider,
            timeout=60,
            max_retries=0,
        ) as client:
            response = client.post("systemone", body=payload, cast_to=dict)
    print(json.dumps(response["answers"]["animal"], indent=2))


if __name__ == "__main__":
    main()
