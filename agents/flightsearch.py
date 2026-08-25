import os
import re
import serpapi
from typing_extensions import Annotated
from pydantic import Field
from agent_framework import tool


def _normalize_date(date_str: str) -> str:
    """Convert common date formats to YYYY-MM-DD required by SerpAPI."""
    date_str = date_str.strip()
    # Already correct
    if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return date_str
    # DD-MM-YYYY or DD/MM/YYYY
    m = re.match(r'^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$', date_str)
    if m:
        return f"{m.group(3)}-{m.group(2).zfill(2)}-{m.group(1).zfill(2)}"
    # YYYY/MM/DD
    m = re.match(r'^(\d{4})/(\d{1,2})/(\d{1,2})$', date_str)
    if m:
        return f"{m.group(1)}-{m.group(2).zfill(2)}-{m.group(3).zfill(2)}"
    return date_str


@tool(approval_mode="never_require")
def search_flights(
    departure_id: Annotated[str, Field(description="IATA airport code of departure city, e.g. DEL")],
    arrival_id: Annotated[str, Field(description="IATA airport code of arrival city, e.g. DPS")],
    outbound_date: Annotated[str, Field(description="Departure date in YYYY-MM-DD format")],
    return_date: Annotated[str, Field(description="Return date in YYYY-MM-DD format, leave empty for one-way")] = "",
    flight_type: Annotated[str, Field(description="Flight type: 1 for round trip, 2 for one way")] = "1",
    currency: Annotated[str, Field(description="Currency code, e.g. USD, INR")] = "USD",
) -> list:
    """Search for flights between two airports on given dates using Google Flights."""
    api_key = os.getenv("SERPAPI_KEY")
    outbound_date = _normalize_date(outbound_date)
    if return_date:
        return_date = _normalize_date(return_date)
    params = {
        "engine": "google_flights",
        "departure_id": departure_id.upper().strip(),
        "arrival_id": arrival_id.upper().strip(),
        "outbound_date": outbound_date,
        "type": flight_type,
        "currency": currency,
    }
    if return_date:
        params["return_date"] = return_date
    else:
        # round-trip requires return_date; fall back to one-way
        params["type"] = "2"
    try:
        client = serpapi.Client(api_key=api_key)
        results = client.search(params)
        flights = results.get("best_flights", results.get("other_flights", []))
        if not flights:
            return [{"info": "No flights found for this route and date. Try different dates."}]
        return flights
    except Exception as e:
        # Return the real error so the LLM can understand and retry with corrected params
        return [{"error": str(e), "hint": "Ensure dates are YYYY-MM-DD, IATA codes are correct, and outbound_date is a future date."}]