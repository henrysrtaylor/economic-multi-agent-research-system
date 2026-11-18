"""Dog/cat decision demo using Ollama or Microsoft Foundry's native API.

Ollama: install version 0.35 or later and run `ollama pull nimble`.
Foundry: set the resource URL and deployment below, then sign in with `az login`.
"""

import json

import requests

PROVIDER = "foundry"  # "foundry" or "ollama"
OLLAMA_URL = "http://localhost:11434/v1/systemone"
OLLAMA_MODEL = "nimble"
FOUNDRY_URL = (
    "https://foundry-aimllearningsandbox-gsvju7.services.ai.azure.com"
    "/providers/microsoft/v1/systemone"
)
FOUNDRY_DEPLOYMENT = "Decision-1.1"


def main() -> None:
    headers = {"Content-Type": "application/json"}
    if PROVIDER == "ollama":
        url, model = OLLAMA_URL, OLLAMA_MODEL
    elif PROVIDER == "foundry":
        from azure.identity import DefaultAzureCredential

        if "<resource>" in FOUNDRY_URL or FOUNDRY_DEPLOYMENT == "your-deployment-name":
            raise ValueError("Set FOUNDRY_URL and FOUNDRY_DEPLOYMENT before running.")
        url, model = FOUNDRY_URL, FOUNDRY_DEPLOYMENT
        with DefaultAzureCredential() as credential:
            token = credential.get_token(
                "https://cognitiveservices.azure.com/.default"
            ).token
        headers["Authorization"] = f"Bearer {token}"
    else:
        raise ValueError("PROVIDER must be 'foundry' or 'ollama'.")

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