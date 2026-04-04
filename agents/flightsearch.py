import os
import serpapi
from typing_extensions import Annotated
from pydantic import Field
from agent_framework import tool


@tool(approval_mode="never_require")
def search_flights(
    departure_id: Annotated[str, Field(description="IATA airport code of departure city, e.g. DEL")],
    arrival_id: Annotated[str, Field(description="IATA airport code of arrival city, e.g. DPS")],
    outbound_date: Annotated[str, Field(description="Departure date in YYYY-MM-DD format")],
    return_date: Annotated[str, Field(description="Return date in YYYY-MM-DD format, optional")] = "",
    flight_type: Annotated[str, Field(description="Flight type: 1 for round trip, 2 for one way")] = "1",
    currency: Annotated[str, Field(description="Currency code, e.g. USD, INR")] = "USD",
) -> list:
    """Search for flights between two airports on given dates using Google Flights."""
    api_key = os.getenv("SERPAPI_KEY")
    params = {
        "engine": "google_flights",
        "departure_id": departure_id,
        "arrival_id": arrival_id,
        "outbound_date": outbound_date,
        "type": flight_type,
        "currency": currency,
    }
    if return_date:
        params["return_date"] = return_date
    try:
        client = serpapi.Client(api_key=api_key)
        results = client.search(params)
        return results.get("best_flights", results.get("other_flights", []))
    except Exception as e:
        return [{"error": str(e)}]