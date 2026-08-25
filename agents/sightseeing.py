import os
from typing_extensions import Annotated
from pydantic import Field
import serpapi
from agent_framework import tool


@tool(approval_mode="never_require")
def search_sightseeing(
    location: Annotated[str, Field(description="The location to get sightseeing options for, e.g. Bali")],
    date: Annotated[str, Field(description="The date for sightseeing in YYYY-MM-DD format")],
) -> list:
    """Search for sightseeing options in a given location and date using Google Maps."""
    api_key = os.getenv("SERPAPI_KEY")
    params = {
        "engine": "google_maps",
        "q": f"sightseeing in {location}",
    }
    try:
        client = serpapi.Client(api_key=api_key)
        results = client.search(params)
        return results.get("local_results", [])
    except Exception as e:
        return [{"error": str(e), "hint": "Check the location name is correctly spelled."}]
