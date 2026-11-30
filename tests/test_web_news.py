import json
from unittest.mock import Mock

import pytest

from agenticfactchecker.tools import web_news
from agenticfactchecker.utils import content_safety


@pytest.fixture
def web_api(monkeypatch: pytest.MonkeyPatch) -> tuple[Mock, Mock]:
    """Supply fake credentials, one API result, and a harmless screening result."""
    monkeypatch.setenv("WEBIQ_API_KEY", "test-only-key")
    monkeypatch.setenv("WEBIQ_API_URL", "https://web-api.example.test/search")
    response = Mock()
    response.json.return_value = {
        "results": [
            {
                "evidence": {"type": "news", "content": "GDP increased by 1%."},
                "citations": [
                    {
                        "title": "GDP release",
                        "url": "https://source.example.test/gdp",
                        "lastUpdatedAt": "2026-01-15",
                    }
                ],
            }
        ]
    }
    post = Mock(return_value=response)
    shield = Mock(return_value=[False])
    monkeypatch.setattr(web_news, "post", post)
    # search_web_news imports shield_prompt inside the function.
    monkeypatch.setattr(content_safety, "shield_prompt", shield)
    return post, shield


def test_web_search_formats_and_screens_evidence(web_api: tuple[Mock, Mock]) -> None:
    """Send the expected search request and format and screen returned evidence."""
    post, shield = web_api

    result = web_news.search_web_news.invoke(
        {"query": "UK GDP in 2025", "region": "GB", "responseFilter": ["news"]}
    )

    evidence = json.loads(result)
    assert evidence == [
        {
            "type": "news",
            "source": [
                "Title: GDP release | URL: https://source.example.test/gdp | "
                "LastUpdated: 2026-01-15"
            ],
            "content": "GDP increased by 1%.",
        }
    ]
    post.assert_called_once_with(
        "https://web-api.example.test/search",
        {
            "language": "en",
            "mode": "advanced",
            "maxResponseLength": 5000,
            "maxCitations": 3,
            "query": "UK GDP in 2025",
            "region": "GB",
            "responseFilter": ["news"],
        },
        headers={"x-apikey": "test-only-key", "content-type": "application/json"},
    )
    shield.assert_called_once_with(
        [json.dumps(evidence[0], ensure_ascii=False)], source="external"
    )


def test_web_search_withholds_evidence_when_screening_blocks(
    web_api: tuple[Mock, Mock],
) -> None:
    """Report quarantine without exposing evidence or source URLs when blocked."""
    post, shield = web_api
    shield.return_value = [True]

    result = web_news.search_web_news.invoke(
        {"query": "UK GDP in 2025", "region": "GB", "responseFilter": ["news"]}
    )
    
    assert isinstance(result, str)
    assert "[Tool Failure]: Web/news evidence was quarantined" in result 
    assert "GDP increased by 1%." not in result
    assert "https://source.example.test/gdp" not in result

    post.assert_called_once_with(
        "https://web-api.example.test/search",
        {
            "language": "en",
            "mode": "advanced",
            "maxResponseLength": 5000,
            "maxCitations": 3,
            "query": "UK GDP in 2025",
            "region": "GB",
            "responseFilter": ["news"],
        },
        headers={"x-apikey": "test-only-key", "content-type": "application/json"},
    )
    shield.assert_called_once()
    