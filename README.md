# Travel Itinerary Planner Agent

An AI-powered travel planning system that designs detailed travel itineraries using real-time flight, hotel, sightseeing, and TripAdvisor attraction data — powered by **Microsoft Agent Framework** and **SerpAPI**.

## Features

- **Real-time Flight Search**: Google Flights API via SerpAPI
- **Hotel Discovery**: Google Hotels API via SerpAPI
- **Sightseeing Recommendations**: Google Maps API via SerpAPI
- **TripAdvisor Integration**: TripAdvisor API via SerpAPI
- **Cost Calculator**: Estimates total trip cost with currency conversion
- **Magentic Orchestration**: Dynamic multi-agent workflow coordinated by a manager agent

## Architecture

### Orchestration Pattern: Magentic Multi-Agent Workflow

The system uses 6 specialized agents orchestrated via the Magentic pattern:

| Agent | Role | Tool |
|-------|------|------|
| FlightAgent | Searches flights | `search_flights` (Google Flights) |
| HotelAgent | Searches hotels | `search_hotels` (Google Hotels) |
| SightseeingAgent | Finds sightseeing spots | `search_sightseeing` (Google Maps) |
| TripAdvisorAgent | Finds top attractions | `search_tripadvisor` (TripAdvisor) |
| CostCalculatorAgent | Estimates total cost | `calculate_trip_cost` |
| MagenticManager | Orchestrates all agents | — |

### Workflow
1. User provides trip details (origin, destination, dates, preferences)
2. Manager delegates to specialist agents in parallel/sequence
3. Each agent uses its SerpAPI-backed tool to fetch real-time data
4. CostCalculator aggregates all costs into a final estimate
5. Manager compiles a comprehensive travel report

## Project Structure

```
TravelAssistant/
├── main.py                  # CLI entry point — runs workflow in terminal
├── app.py                   # Streamlit web UI
├── agents/
│   ├── __init__.py
│   ├── flightsearch.py      # Google Flights search tool
│   ├── hotels.py            # Google Hotels search tool
│   ├── sightseeing.py       # Google Maps sightseeing tool
│   ├── tripadvisor.py       # TripAdvisor search tool
│   └── cost_calculator.py   # Trip cost calculator tool
├── Test/
│   └── check_apis.py        # API health check script
├── .env.example             # Template for environment variables
├── .gitignore
└── README.md
```

## Prerequisites

- Python 3.10+
- An **Azure OpenAI** resource with a deployed model (e.g. `gpt-4.1`)
- A **SerpAPI** account and API key ([serpapi.com](https://serpapi.com))

## Setup & Installation

### 1. Clone the repository

```bash
git clone https://github.com/kavsrd13/Travel-Assistant.git
cd Travel-Assistant
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install agent-framework agent-framework-openai agent-framework-orchestrations serpapi python-dotenv pydantic streamlit
```

### 4. Configure environment variables

Copy the example env file and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env` with your actual values:

```
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4.1
AZURE_OPENAI_API_KEY=your-azure-openai-api-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
SERPAPI_KEY=your-serpapi-key
```

### 5. Run the application

**Option A — Web UI (Streamlit):**

```bash
streamlit run app.py
```

This opens a beautiful chat-based interface at `http://localhost:8501`.

**Option B — Terminal / CLI:**

```bash
python main.py
```

## Test API Connectivity

To verify your SerpAPI key works with all engines:

```bash
python Test/check_apis.py
```

## Screenshot

The Streamlit UI features:
- Dark-themed gradient design with a chat interface
- Sidebar showing all 6 agents and their roles
- Quick-start prompt buttons for common travel queries
- Real-time agent collaboration indicator
- Agent-labeled responses with icons

## License

MIT

### Environment Variables

Create a `.env` file:
```
AZURE_AI_PROJECT_ENDPOINT=<your-azure-ai-foundry-endpoint>
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4.1
```

## Usage

### Run the Magentic Orchestrator

```bash
python orchestrator.py
```

This will:
- Run the Magentic multi-agent workflow
- Execute a sample travel planning query
- Display flight, hotel, sightseeing, and TripAdvisor results

### Run the Streamlit App

```bash
streamlit run travel_streamlit_app.py
```

Then open your browser and interact with the AI travel planner through the chat interface.

## Example Queries

- "Plan a 5-day trip to Paris from New York departing March 15, 2026"
- "Find me hotels in Bali for a week in April"
- "What are the top attractions in Tokyo?"
- "Search round-trip flights from LAX to London in May"

## Agent Details

- **Name**: TravelItineraryPlanner
- **Model**: GPT-4.1
- **Tools**: 4 (Flights, Hotels, Sightseeing, TripAdvisor)
- **Deployment**: Azure AI Foundry (persistent)
- **Authentication**: Azure CLI credentials

## API Keys

The project uses SerpAPI for real-time travel data. The API key is included in the code for demonstration purposes.

## License

Educational/Demo Project
