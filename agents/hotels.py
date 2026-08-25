import os
import serpapi
from typing_extensions import Annotated
from pydantic import Field
from agent_framework import tool


@tool(approval_mode="never_require")
def search_hotels(
    query: Annotated[str, Field(description="Hotel search query, e.g. 'budget hotels in Bali'")],
    check_in_date: Annotated[str, Field(description="Check-in date in YYYY-MM-DD format")],
    check_out_date: Annotated[str, Field(description="Check-out date in YYYY-MM-DD format")],
    currency: Annotated[str, Field(description="Currency code, e.g. USD, INR")] = "USD",
) -> list:
    """Search for hotels at a destination with check-in and check-out dates using Google Hotels."""
    api_key = os.getenv("SERPAPI_KEY")
    params = {
        "engine": "google_hotels",
        "q": query,
        "check_in_date": check_in_date,
        "check_out_date": check_out_date,
        "currency": currency,
    }
    try:
        client = serpapi.Client(api_key=api_key)
        results = client.search(params)
        properties = results.get("properties", [])
        if not properties:
            return [{"info": "No hotels found. Try a different location or date range."}]
        return properties
    except Exception as e:
        return [{"error": str(e), "hint": "Check that check_in_date and check_out_date are in YYYY-MM-DD format and are future dates."}]