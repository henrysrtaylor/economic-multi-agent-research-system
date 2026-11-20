"""Explicit Azure AI Content Safety screening, independent of agent execution."""

from collections.abc import Callable, Sequence
from functools import lru_cache
from typing import Literal, TypedDict

import requests
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

from agenticfactchecker.chat.config import ChatConfig
from agenticfactchecker.tools.common import get_required_env

REQUEST_TIMEOUT = 45


class ModerationResult(TypedDict):
    severities: dict[str, int]
    blocked_categories: list[str]


def _validate_text(text: str) -> None:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string.")


@lru_cache(maxsize=1)
def _token_provider() -> Callable[[], str]:
    scope = get_required_env("CONTENT_SAFETY_TOKEN_SCOPE")
    return get_bearer_token_provider(DefaultAzureCredential(process_timeout=60), scope)


def _request(operation: str, payload: dict[str, object]) -> dict[str, object]:
    endpoint = get_required_env("CONTENT_SAFETY_ENDPOINT").rstrip("/")
    api_version = get_required_env("CONTENT_SAFETY_API_VERSION")
    if not endpoint.startswith("https://"):
        raise ValueError("CONTENT_SAFETY_ENDPOINT must use HTTPS.")
    token = _token_provider()()
    response = requests.post(
        f"{endpoint}/contentsafety/text:{operation}",
        params={"api-version": api_version},
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
        timeout=REQUEST_TIMEOUT,
        allow_redirects=False,
    )
    # Redirects must not forward credentials or count as successful screening.
    if response.status_code != 200:
        raise RuntimeError(
            f"Content Safety returned HTTP {response.status_code}; "
            "screening is unavailable."
        )
    data = response.json()
    if not isinstance(data, dict):
        raise RuntimeError("Content Safety returned an invalid response.")
    return data


def moderate_text(text: str) -> ModerationResult:
    """Return harm severities and blocked categories using ChatConfig thresholds."""
    _validate_text(text)
    if len(text) > 10_000:
        raise ValueError("Content Safety moderation accepts at most 10,000 characters.")
    limits = ChatConfig.CONTENT_SAFETY_THRESHOLDS.copy()
    if set(limits) != {"Hate", "Sexual", "SelfHarm", "Violence"} or any(
        type(value) is not int or value not in (2, 4, 6) for value in limits.values()
    ):
        raise ValueError(
            "Configure all four harm categories with thresholds 2, 4 or 6."
        )
    data = _request(
        "analyze",
        {
            "text": text,
            "categories": list(limits),
            "outputType": "FourSeverityLevels",
        },
    )
    analyses = data.get("categoriesAnalysis")
    if (
        not isinstance(analyses, list)
        or len(analyses) != len(limits)
        or any(
            not isinstance(item, dict)
            or not isinstance(item.get("category"), str)
            or item["category"] not in limits
            or type(item.get("severity")) is not int
            or item["severity"] not in (0, 2, 4, 6)
            for item in analyses
        )
        or len({item["category"] for item in analyses}) != len(limits)
    ):
        raise RuntimeError("Content Safety returned invalid or incomplete results.")
    severities = {item["category"]: item["severity"] for item in analyses}
    return {
        "severities": severities,
        "blocked_categories": [
            category for category in limits if severities[category] >= limits[category]
        ],
    }


def _attack_detected(analysis: object) -> bool:
    detected = analysis.get("attackDetected") if isinstance(analysis, dict) else None
    if not isinstance(detected, bool):
        raise RuntimeError("Content Safety returned invalid Prompt Shields results.")
    return detected


def shield_prompt(
    texts: Sequence[str], source: Literal["user", "external"]
) -> list[bool]:
    """Return one attack flag per text, using the detector for its source."""
    if source not in ("user", "external"):
        raise ValueError("source must be 'user' or 'external'.")
    if isinstance(texts, (str, bytes)) or not isinstance(texts, Sequence) or not texts:
        raise ValueError("texts must be a non-empty sequence of strings.")
    if source == "external" and len(texts) > 5:
        raise ValueError("Prompt Shields accepts at most five documents per request.")
    for text in texts:
        _validate_text(text)
    if source == "user":
        return [
            _attack_detected(
                _request("shieldPrompt", {"userPrompt": text}).get("userPromptAnalysis")
            )
            for text in texts
        ]
    data = _request("shieldPrompt", {"documents": list(texts)})
    analyses = data.get("documentsAnalysis")
    if not isinstance(analyses, list) or len(analyses) != len(texts):
        raise RuntimeError("Prompt Shields did not analyze every submitted document.")
    return [_attack_detected(item) for item in analyses]
