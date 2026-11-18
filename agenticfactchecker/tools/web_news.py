"""Microsoft Web IQ tool for retrieving web and news evidence.

Searches the Auto API and returns JSON-formatted evidence with supporting
citations and available source dates. Requires the WEBIQ_API_KEY environment
variable.
"""

import os
import json

from langchain_core.tools import tool

from agenticfactchecker.tools.common import post


MAX_RESPONSE_LENGTH = 5000
MAX_CITATIONS = 3


@tool
def search_web_news(query: str, region: str, responseFilter: list) -> str:
    """Search web pages and news for evidence relevant to a claim or question.

    Use for current events or information needing external sources. Returns
    evidence and supporting citations, not a final fact-check verdict. One
    evidence item may have multiple citations.

    Args:
        query: Natural-language question or search terms. Include a timeframe
            when recency matters; it does not enforce a strict date filter.
        region: Supported two-letter country/region code. Shortlist:
            'GB' (United Kingdom), 'US' (United States), 'CA' (Canada),
            'AU' (Australia), 'FR' (France), 'DE' (Germany), 'IT' (Italy),
            'ES' (Spain), 'IN' (India), 'JP' (Japan), 'BR' (Brazil),
            'MX' (Mexico), 'ZA' (South Africa), 'CN' (China), 'RU' (Russia).
            Use 'GB', not 'UK', for the United Kingdom.
        responseFilter: Eligible result categories: ['web'], ['news'] or
            ['web', 'news']. Allowing both does not guarantee both are returned.

    Returns:
        JSON string containing a list of evidence objects with type, source
        and content fields. Each source string includes a title, URL and
        last-updated timestamp when available; this is not necessarily the
        publication date. An empty list means no evidence was returned.
        Returns a '[Tool Error]' message for a missing API key or invalid
        argument types.

    Raises:
        requests.RequestException: An HTTP request fails after any retries.
        ValueError: The API response cannot be decoded as JSON.
    """
    
    api_key = os.getenv("WEBIQ_API_KEY")
    
    if not api_key:
        return (
            "[Tool Error]: WEBIQ_API_KEY environment variable is not set."
            "Can not use tool."
        )
        
    if (
        not isinstance(query, str) or 
        not isinstance(region, str) or 
        not isinstance(responseFilter, list)
    ):
        return (
                "[Tool Error]: Tool parameters must be: "
                "query, str and region, str and responseFilter, list"
            )
        
    
    headers = {
        "x-apikey": api_key,
        "content-type": "application/json",
    }
    
    payload = {
        "language": "en",
        "mode": "advanced",
        "maxResponseLength": MAX_RESPONSE_LENGTH,
        "maxCitations": MAX_CITATIONS,
        "query": query,
        "region": region,
        "responseFilter": responseFilter,
    }
    
    url = "https://api.microsoft.ai/v3/auto"
    response = post(url, payload, headers=headers)
    data = response.json()
            
    formated_data = []
    for i, item in enumerate(data.get("results", []), 1):
        evidence = item.get("evidence", {})
        citations = item.get("citations", [])          
    
        source = [
            f"Title: {cite.get('title')} | "
            f"URL: {cite.get('url')} | "
            f"LastUpdated: {cite.get('lastUpdatedAt')}"
            for cite in citations
        ]
        content = evidence.get("content", "")
        type = evidence.get("type", "unknown")

        formated_data.append({
            "type": type,
            "source": source,
            "content": content,
        })
        
    return json.dumps(formated_data, indent=2, ensure_ascii=False)    
