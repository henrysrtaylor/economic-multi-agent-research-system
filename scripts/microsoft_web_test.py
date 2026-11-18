import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

def test_webiq_news():
    url = os.getenv("WEBIQ_API_URL")
    api_key = os.getenv("WEBIQ_API_KEY")
    if not api_key:
        print("Error: WEBIQ_API_KEY environment variable is not set.")
        print("Run: export WEBIQ_API_KEY='your_api_key' first.")
        return
    
    headers = {
        "x-apikey": api_key,
        "content-type": "application/json"
    }
    
    payload = {
    "language": "en",
    "mode": "advanced",
    "maxResponseLength": 5000,
    "maxCitations": 3,
    
    "query": "Latest US government and political party news",
    "region": "US",
    "responseFilter": ["web", "news"],
    }

    print(f"Querying Microsoft Web IQ for: '{payload['query']}'...\n")
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        
        for i, item in enumerate(data.get("results", []), 1):
            evidence = item.get("evidence", {})
            citations = item.get("citations", [])
            
            ev_type = evidence.get("type", "unknown")
            ev_content = evidence.get("content", "")
            
            # Structured/media evidence returns a dict; text evidence returns a string
            if isinstance(ev_content, dict):
                ev_content = json.dumps(ev_content)
                
            print(f"{i}. [{ev_type.upper()}]")
            if citations:
                for cite in citations:
                    src = cite.get("contentSource", "web").upper()
                    print(f"   Source ({src}): {cite.get('title')}")
                    print(f"   URL:           {cite.get('url')}")
                    print(f"   Updated:       {cite.get('lastUpdatedAt', 'Not provided')}")
                    print(f"   Crawled:       {cite.get('crawledAt', 'Not provided')}")
            print(f"   Passage:\n{ev_content}")
            print("-" * 60)
            
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error: {http_err}")
        print(f"Details: {response.text}")
    except Exception as err:
        print(f"Error: {err}")

if __name__ == "__main__":
    test_webiq_news()