import os
import json
import requests
from dotenv import load_dotenv

from agenticfactchecker.tools.common import post

url = 'https://api.microsoft.ai/v3/auto'


load_dotenv()

def tool_webiq(payload: dict) -> str:
    api_key = os.getenv("WEBIQ_API_KEY")
    
    if not api_key:
        return "[Tool Error]: WEBIQ_API_KEY environment variable is not set."
    
    headers = {
        "x-apikey": api_key,
        "content-type": "application/json"
    }
    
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


payload = {
    "language": "en",
    "mode": "advanced",
    "maxResponseLength": 5000,
    "maxCitations": 3,
    
    "query": "Latest US government and political party news",
    "region": "US",
    "responseFilter": ["web", "news"],
    }

if __name__ == "__main__":
    response = tool_webiq(payload)
    
    print(response)