#search_rag.py
import os
import sys
import time
import urllib.parse
from tavily import TavilyClient

# Add parent directory to path to allow importing core modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.configurations import TAVILY_API_KEY
from core.llm_engine import model, _get_safe_text

# Initialize Tavily Client
tavily_client = TavilyClient(api_key=TAVILY_API_KEY)

def generate_project_links(query: str, options: list = None) -> list:
    """
    Generates simple search links for Project Mode without using Tavily or RAG.
    Builds the search URL from the exact decision question and includes options
    in the search text to return clean external-link objects.
    """
    if not query:
        return []
    
    # Build search query integrating the decision question and options if useful
    search_text = query
    if options and isinstance(options, list):
        search_text = f"{query} " + " ".join(options)
        
    encoded_query = urllib.parse.quote(search_text)
    
    return [
        {
            "title": f"Google Search: {query}",
            "url": f"https://www.google.com/search?q={encoded_query}",
            "snippet": f"Research results and documentation for: {query}",
            "source_type": "Search Engine"
        },
        {
            "title": f"Stack Overflow: {query}",
            "url": f"https://stackoverflow.com/search?q={encoded_query}",
            "snippet": f"Community discussions, comparisons, and solutions for: {query}",
            "source_type": "Community Forum"
        }
    ]

def fetch_raw_links(keyword_list: list) -> list:
    """
    Takes a list of keywords from the JSON syllabus, constructs a natural-language query
    to maximize valid results, and fetches the top 5 raw results. Features a built-in fallback.
    """
    if not keyword_list:
        return []
        
    # First attempt: Combine all keywords (usually module keywords + subtopic)
    base_keywords = " ".join(keyword_list)
    # Tightened search query to prefer tutorial-style pages and documentation specifically
    search_query = f"{base_keywords} tutorial OR official documentation"
    
    try:
        # Add a delay to prevent Tavily API rate limiting on rapid sequential iterations
        time.sleep(1.5)
        # Using basic depth to adhere to the 1-credit efficiency layer
        response = tavily_client.search(
            query=search_query,
            search_depth="basic",
            max_results=5
        )
        results = response.get("results", [])

        # Fallback 1: If empty, try searching with just the subtopic (last element of the list)
        if not results and len(keyword_list) > 1:
            time.sleep(1.5)
            # Apply tightened search terms to the fallback as well
            subtopic_query = f"{keyword_list[-1]} tutorial OR documentation"
            fallback_response = tavily_client.search(
                query=subtopic_query,
                search_depth="basic",
                max_results=5
            )
            results = fallback_response.get("results", [])

        # Fallback 2: If still empty, try searching with just the module keywords (everything except the subtopic)
        if not results and len(keyword_list) > 1:
            time.sleep(1.5)
            module_query = f"{' '.join(keyword_list[:-1])} tutorial"
            fallback_response = tavily_client.search(
                query=module_query,
                search_depth="basic",
                max_results=5
            )
            results = fallback_response.get("results", [])

        return results
    except Exception as e:
        print(f"Tavily Search Error: {e}")
        return []


def validate_resources(tavily_results: list, module_topic: str, model=None) -> list:
    """
    Cleans and returns Tavily results directly as structured data.
    Classifies the resource type based on the URL.
    """
    if not isinstance(tavily_results, list) or len(tavily_results) == 0:
        return []

    cleaned_results = []
    for res in tavily_results:
        # Fallback safe assignment checks for missing dictionary keys
        title = res.get('title', 'Unknown Resource Source')
        url = res.get('url', '#')
        snippet = res.get('content', res.get('snippet', 'No detailed context description available.'))
        
        # Identify source type based on URL to simplify UI formatting
        if "youtube.com" in url.lower() or "youtu.be" in url.lower():
            source_type = "YouTube Video"
        else:
            source_type = "Website"
            
        cleaned_results.append({
            "title": title,
            "url": url,
            "snippet": snippet,
            "source_type": source_type
        })

    return cleaned_results