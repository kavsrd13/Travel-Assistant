# Travel Itinerary Planner Agent

An AI-powered travel planning system that designs detailed travel itineraries using real-time flight, hotel, sightseeing, and TripAdvisor attraction data — powered by **Microsoft Agent Framework** and **SerpAPI**.

## Features

- **Real-time Flight Search**: Google Flights API via SerpAPI
- **Hotel Discovery**: Google Hotels API via SerpAPI
- **Sightseeing Recommendations**: Google Maps API via SerpAPI
- **TripAdvisor Integration**: TripAdvisor API via SerpAPI
- **Cost Calculator**: Estimates total trip cost with currency conversion
- **Magentic Orchestration**: Dynamic multi-agent workflow coordinated by a manager agent
- **OpenTelemetry**: Agent Framework traces, logs, and metrics with optional OTLP export
- **Admin dashboard**: Password-protected local view of runs, tool calls, durations, errors, and provider-reported token usage
- **Privacy-conscious audit trail**: SQLite metadata by default; prompt and tool-argument capture is opt-in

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
Travel-Assistant/
├── main.py                  # CLI entry point — runs workflow in terminal
├── app.py                   # Streamlit web UI
├── pages/
│   └── 1_Admin.py           # Password-protected local observability dashboard
├── admin_auth.py            # PBKDF2 admin password verification and setup
├── agent_middleware.py      # Agent Framework tool and token telemetry middleware
├── telemetry_store.py       # Local SQLite run and event store
├── observability.py         # Agent Framework OpenTelemetry initialization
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

- Python 3.11+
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
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example env file and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env` with your actual service credentials:

```
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4.1
AZURE_OPENAI_API_KEY=your-azure-openai-api-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
SERPAPI_KEY=your-serpapi-key
```

Generate a salted PBKDF2-SHA256 admin password hash and add the printed values to `.env`:

```bash
python admin_auth.py
```

Never commit `.env` or `.streamlit/secrets.toml`. The admin page is available from the Streamlit multipage navigation.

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

## Observability and admin access

The app initializes Microsoft Agent Framework OpenTelemetry instrumentation once per process. Configure standard OpenTelemetry exporter variables (for example `OTEL_EXPORTER_OTLP_ENDPOINT` and `OTEL_EXPORTER_OTLP_PROTOCOL`) to export traces, metrics, and logs to a collector. For local console exporters, set `ENABLE_CONSOLE_EXPORTERS=true`. Agent Framework reports token counts when the model provider returns usage details; actual token charges are not estimated because model pricing is not configured.

The admin dashboard reads the local SQLite database at `.data/agent_observability.sqlite3` (override with `TELEMETRY_DB_PATH`). It records run lifecycle, agent/tool names, status, duration, error type, and provider-reported token counts. Tool argument values and prompts are omitted by default; argument keys are retained with redacted values. To capture prompts and argument values for local development, explicitly set `ENABLE_SENSITIVE_DATA=true`. This setting also enables sensitive payloads in Agent Framework telemetry and can expose travel details in traces; use it only in a controlled environment and disable it before production.

This dashboard is a local-development foundation, not production identity or centralized audit infrastructure. SQLite is local to one host and the Streamlit session login is not a substitute for Entra ID, RBAC, TLS, rate limiting, or a shared database. Before exposing the app to multiple users, put it behind an enterprise identity-aware gateway and use managed telemetry/audit storage with access controls and retention policies.

## Human approval policy

The current travel tools perform searches and local calculations; they do not book, purchase, or modify reservations, so they do not pause for approval. When adding a side-effecting function tool, use Agent Framework's native `@tool(approval_mode="always_require")` support and handle `user_input_requests` with the same agent session. Do not approve requests based on a client-supplied boolean or disable the framework's approval-response binding. The search tools remain unapproved by design.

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

## Example Queries

- "Plan a 5-day trip to Paris from New York departing March 15, 2026"
- "Find me hotels in Bali for a week in April"
- "What are the top attractions in Tokyo?"
- "Search round-trip flights from LAX to London in May"

## License

MIT
