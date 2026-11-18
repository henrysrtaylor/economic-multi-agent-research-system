import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

def tool_webiq(payload: json) -> str:
    url = os.getenv("WEBIQ_API_URL")
    api_key = os.getenv("WEBIQ_API_KEY")
    
    if not api_key or not url:
        return "[Tool Error]: WEBIQ_API_KEY or WEBIQ_API_URL environment variable is not set."
    
    headers = {
        "x-apikey": api_key,
        "content-type": "application/json"
    }
    
    try:
                                
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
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
            
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error: {http_err}")
        print(f"Details: {response.text}")
    except Exception as err:
        print(f"Error: {err}")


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