import os
import asyncio
import inspect
import uuid
from dotenv import load_dotenv

from agent_framework import Agent
from agent_framework.openai import OpenAIChatCompletionClient
from agent_framework.orchestrations import MagenticBuilder
from agent_middleware import TokenUsageMiddleware, ToolAuditMiddleware
from agents.flightsearch import search_flights
from agents.hotels import search_hotels
from agents.sightseeing import search_sightseeing
from agents.tripadvisor import search_tripadvisor
from agents.cost_calculator import calculate_trip_cost
from agents.itinerary_generator import generate_itinerary
from observability import configure_observability
from telemetry_store import finish_run, start_run
from workflow_stream import stream_agent_messages


# Load environment variables
load_dotenv()
configure_observability()
RUN_ID = str(uuid.uuid4())


def create_agent(**kwargs):
    agent_name = kwargs["name"]
    return Agent(
        **kwargs,
        middleware=[
            ToolAuditMiddleware(run_id=RUN_ID, agent_name=agent_name),
            TokenUsageMiddleware(run_id=RUN_ID, agent_name=agent_name),
        ],
    )

ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")


client_kwargs = {
    "model": DEPLOYMENT_NAME,
    "api_key": API_KEY,
}
if ENDPOINT.rstrip("/").endswith("/openai/v1"):
    client_kwargs["base_url"] = ENDPOINT
else:
    client_kwargs["azure_endpoint"] = ENDPOINT
    client_kwargs["api_version"] = API_VERSION

azure_chat_client = OpenAIChatCompletionClient(**client_kwargs)

# Create participant agents
flight_agent = create_agent(
    name="FlightAgent",
    description="Handles flight search and booking",
    instructions="Search for flights based on user criteria.",
    client=azure_chat_client,
    tools=[search_flights]
)

hotel_agent = create_agent(
    name="HotelAgent",
    description="Handles hotel search and booking",
    instructions="Search for hotels based on user criteria for dates availability and price.",
    client=azure_chat_client,
    tools=[search_hotels]
)


sightseeing_agent = create_agent(
    name="SightseeingAgent",
    description="Handles sightseeing recommendations",
    instructions="Suggest sightseeing options based on location and date.",
    client=azure_chat_client,
    tools=[search_sightseeing]
)



tripadvisor_agent = create_agent(
    name="TripAdvisorAgent",
    description="Handles TripAdvisor attraction recommendations",
    instructions="Suggest top places and activities using TripAdvisor-style travel data.",
    client=azure_chat_client,
    tools=[search_tripadvisor]
)

cost_calculator_agent = create_agent(
    name="CostCalculatorAgent",
    description="Calculates the total cost of the travel plan",
    instructions="Calculate the approximate total cost of flights, hotels, and activities by taking information of flight prices, hotel rates, and activity costs.",
    client=azure_chat_client,
    tools=[calculate_trip_cost]
)

itinerary_agent = create_agent(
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

manager_agent = create_agent(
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
participants = [
    flight_agent,
    hotel_agent,
    sightseeing_agent,
    tripadvisor_agent,
    cost_calculator_agent,
    itinerary_agent,
]
supported_params = set(inspect.signature(MagenticBuilder.__init__).parameters)
builder_kwargs = {
    "participants": participants,
    "manager_agent": manager_agent,
}
for key, value in {
    "intermediate_output_from": participants,
    "intermediate_outputs": True,
    "max_round_count": 10,
    "max_stall_count": 3,
    "max_reset_count": 2,
}.items():
    if key in supported_params:
        builder_kwargs[key] = value
workflow = MagenticBuilder(**builder_kwargs).build()


async def run_travel_workflow(task: str):
    start_run(task, DEPLOYMENT_NAME or "unknown", run_id=RUN_ID)
    try:
        async for agent_name, response in stream_agent_messages(workflow, task, RUN_ID):
            print(f"\n--- {agent_name} ---\n")
            print(response)
    except Exception as error:
        finish_run(RUN_ID, "failed", type(error).__name__)
        raise
    else:
        finish_run(RUN_ID, "completed")


if __name__ == "__main__":
    task = (
        "Plan a trip from Delhi to Bali, including economy flight options,and budget hotels recommendations, "
        "sightseeing suggestions, and top attractions for 01 June 2026 to 10 June 2026. Also, provide an estimated total cost for the trip in INR"
    )
    asyncio.run(run_travel_workflow(task))