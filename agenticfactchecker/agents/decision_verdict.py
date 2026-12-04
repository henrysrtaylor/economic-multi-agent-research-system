"""One-shot verdict classification using Foundry's native decision API."""

import json
from datetime import date

from openai import AsyncOpenAI  # OpenAI

from agenticfactchecker.prompts.decision_verdict import decision_verdict


class DecisionVerdictAgent:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self.client = client
        self.model = model
        # Decision questions and criteria act as the system prompt.
        self.system_prompt = decision_verdict

    async def run(self, claim: str, evidence_report: str) -> str:
        """Return a verdict and probabilities based only on the supplied report."""
        if not claim.strip() or not evidence_report.strip():
            raise ValueError("Both claim and evidence_report must be non-empty.")

        payload = {
            "model": self.model,
            "state": {
                "claim": claim,
                "report": evidence_report,
                "current_date": date.today().isoformat(),
            },
            "questions": self.system_prompt,
        }
        response = await self.client.post("systemone", body=payload, cast_to=dict)
        return json.dumps(response["answers"]["verdict"], indent=2)
