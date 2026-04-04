
"""
API Health Check Script for TravelAssistant Project
Checks: Google Flights, Google Hotels, Google Maps (Sightseeing), TripAdvisor
"""


import os
import serpapi
import pprint
from dotenv import load_dotenv

load_dotenv()

pp = pprint.PrettyPrinter(indent=2, width=120)

API_KEY = os.getenv("SERPAPI_KEY")

def check_flights():
    params = {
        "engine": "google_flights",
        "departure_id": "CDG",
        "arrival_id": "JFK",
        "currency": "USD",
        "type": "2",
        "outbound_date": "2026-04-03"
    }
    try:
        client = serpapi.Client(api_key=API_KEY)
        results = client.search(params)
        print("\n=== Flights API ===")
        if results.get("best_flights"):
            print("Status: OK\nBest Flights:")
            pp.pprint(results["best_flights"])
        else:
            print("Status: No results")
    except Exception as e:
        print("Status: ERROR\nFlights API Error:", e)

def check_hotels():
    params = {
        "engine": "google_hotels",
        "q": "Bali Resorts",
        "check_in_date": "2026-04-07",
        "check_out_date": "2026-04-12"
    }
    try:
        client = serpapi.Client(api_key=API_KEY)
        results = client.search(params)
        print("\n=== Hotels API ===")
        if results.get("properties"):
            print("Status: OK\nProperties:")
            pp.pprint(results["properties"])
        else:
            print("Status: No results")
    except Exception as e:
        print("Status: ERROR\nHotels API Error:", e)

def check_sightseeing():
    params = {
        "engine": "google_maps",
        "q": "sightseeing in Bali",
        "date": "2026-04-08"
    }
    try:
        client = serpapi.Client(api_key=API_KEY)
        results = client.search(params)
        print("\n=== Sightseeing API ===")
        if results.get("local_results"):
            print("Status: OK\nLocal Results:")
            pp.pprint(results["local_results"])
        else:
            print("Status: No results")
    except Exception as e:
        print("Status: ERROR\nSightseeing API Error:", e)

def check_tripadvisor():
    params = {
        "engine": "tripadvisor",
        "q": "Rome",
        "ssrc": "a"
    }
    try:
        client = serpapi.Client(api_key=API_KEY)
        results = client.search(params)
        print("\n=== TripAdvisor API ===")
        if results.get("places"):
            print("Status: OK\nPlaces:")
            pp.pprint(results["places"])
        else:
            print("Status: No results")
    except Exception as e:
        print("Status: ERROR\nTripAdvisor API Error:", e)

# New method to test specific flight details by flight number
def check_specific_flight(flight_number, departure_id, arrival_id, date):
    params = {
        "engine": "google_flights",
        "departure_id": departure_id,
        "arrival_id": arrival_id,
        "flight_number": flight_number,
        "outbound_date": date,
        "currency": "USD",
        "type": "2"
    }
    try:
        client = serpapi.Client(api_key=API_KEY)
        results = client.search(params)
        print(f"\n=== Specific Flight: {flight_number} ===")
        if results.get("best_flights"):
            print("Status: OK\nBest Flights:")
            pp.pprint(results["best_flights"])
        else:
            print("Status: No results")
    except Exception as e:
        print(f"Status: ERROR\nFlight {flight_number} API Error:", e)

if __name__ == "__main__":
    print("\n==============================\n   API Health Check Results\n==============================")
    check_flights()
    check_hotels()
    check_sightseeing()
    check_tripadvisor()
    # Example: test a specific flight (customize as needed)
    check_specific_flight("AF006", "CDG", "JFK", "2026-04-03")
