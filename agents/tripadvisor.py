import os
import serpapi
from typing_extensions import Annotated
from pydantic import Field
from agent_framework import tool


@tool(approval_mode="never_require")
def search_tripadvisor(
    location: Annotated[str, Field(description="The location to search for attractions on TripAdvisor")],
) -> dict:
    """Search for top attractions and places on TripAdvisor for a given location."""
    api_key = os.getenv("SERPAPI_KEY")
    params = {
        "engine": "tripadvisor",
        "q": location,
        "ssrc": "a"
    }
    try:
        client = serpapi.Client(api_key=api_key)
        results = client.search(params)
        places = results.get("places", [])
        return {
            "location": location,
            "results": places,
            "result_count": len(places)
        }
    except Exception as e:
        return {
            "error": str(e),
            "location": location,
            "results": []
        }
