import os
import asyncio
from dotenv import load_dotenv

from agent_framework import Agent
from agent_framework.orchestrations import MagenticBuilder
from agent_framework_openai import OpenAIChatCompletionClient
from agents.flightsearch import search_flights
from agents.hotels import search_hotels
from agents.sightseeing import search_sightseeing
from agents.tripadvisor import search_tripadvisor
from agents.cost_calculator import calculate_trip_cost
from agents.itinerary_generator import generate_itinerary


# Load environment variables
load_dotenv()

ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

if not ENDPOINT:
    raise ValueError("AZURE_OPENAI_ENDPOINT is missing in .env")
if not DEPLOYMENT_NAME:
    raise ValueError("AZURE_OPENAI_DEPLOYMENT_NAME is missing in .env")
if not API_KEY:
    raise ValueError("AZURE_OPENAI_API_KEY is missing in .env")

# Create Azure OpenAI chat client
azure_chat_client = OpenAIChatCompletionClient(
    model=DEPLOYMENT_NAME,
    api_key=API_KEY,
    api_version=API_VERSION,
    azure_endpoint=ENDPOINT,
)

# Create participant agents
flight_agent = Agent(
    name="FlightAgent",
    description="Handles flight search and booking",
    instructions="Search for flights based on user criteria.",
    client=azure_chat_client,
    tools=[search_flights]
)

hotel_agent = Agent(
    name="HotelAgent",
    description="Handles hotel search and booking",
    instructions="Search for hotels based on user criteria for dates availability and price.",
    client=azure_chat_client,
    tools=[search_hotels]
)


sightseeing_agent = Agent(
    name="SightseeingAgent",
    description="Handles sightseeing recommendations",
    instructions="Suggest sightseeing options based on location and date.",
    client=azure_chat_client,
    tools=[search_sightseeing]
)



tripadvisor_agent = Agent(
    name="TripAdvisorAgent",
    description="Handles TripAdvisor attraction recommendations",
    instructions="Suggest top places and activities using TripAdvisor-style travel data.",
    client=azure_chat_client,
    tools=[search_tripadvisor]
)

cost_calculator_agent = Agent(
    name="CostCalculatorAgent",
    description="Calculates the total cost of the travel plan",
    instructions="Calculate the approximate total cost of flights, hotels, and activities by taking information of flight prices, hotel rates, and activity costs.",
    client=azure_chat_client,
    tools=[calculate_trip_cost]
)

itinerary_agent = Agent(
    name="ItineraryAgent",
    description="Creates a structured day-by-day itinerary with itemized costs",
    instructions=(
        "Generate a detailed day-by-day travel itinerary using information from other agents. "
        "Include a morning, afternoon, and evening plan for each day. "
        "Add an itemized cost breakdown table at the end with individual costs for flights, hotels, "
        "each activity/attraction, meals estimate, and local transport estimate. "
        "Show the grand total at the bottom."
    ),
    client=azure_chat_client,
    tools=[generate_itinerary]
)

manager_agent = Agent(
    name="MagenticManager",
    description="Orchestrator that coordinates travel planning workflow",
    instructions=(
        "Coordinate the team to complete travel planning tasks efficiently and use cost calculator agent to estimate total trip cost based on flight, hotel, and activity information"
        "Also use multiple agent back and forth to refine the travel plan and ensure all agents have the necessary information to perform their tasks effectively.the final objective is to save cost and time, "
        "Finally, use the ItineraryAgent to compile a complete day-by-day itinerary with an itemized cost table. "
        "create a travel report summarizing all arrangements in tabular format."
    ),
    
    client=azure_chat_client,
)

# Build Magentic workflow
workflow = MagenticBuilder(
    participants=[
        flight_agent,
        hotel_agent,
        sightseeing_agent,
        tripadvisor_agent,
        cost_calculator_agent,
        itinerary_agent,
    ],
    manager_agent=manager_agent,
    intermediate_outputs=True,
    max_round_count=10,
    max_stall_count=3,
    max_reset_count=2,
).build()


async def run_travel_workflow(task: str):
    async for event in workflow.run(task, stream=True):
        if hasattr(event, "data") and hasattr(event.data, "agent_response"):
            response = getattr(event.data.agent_response, "text", None)
            if response:
                print("\n--- Agent Response ---\n")
                print(response)


if __name__ == "__main__":
    task = (
        "Plan a trip from Delhi to Bali, including economy flight options,and budget hotels recommendations, "
        "sightseeing suggestions, and top attractions for 01 June 2026 to 10 June 2026. Also, provide an estimated total cost for the trip in INR"
    )
    asyncio.run(run_travel_workflow(task))