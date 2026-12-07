# Travel Assistant (Simple Guide)

This project is a multi-agent travel planner built with the Microsoft Agent Framework.

In simple words:
- You ask for a trip.
- Multiple agents collect flight, hotel, sightseeing, and attraction data.
- The app combines everything into a travel plan and cost estimate.
- An admin page shows observability data like tool calls, timings, errors, and token usage.

---

## What you need

- Python 3.11+
- Azure OpenAI endpoint, key, and deployment name
- SerpAPI key

---

## Run from scratch (step by step)

### 1) Clone and open project

```bash
git clone https://github.com/kavsrd13/Travel-Assistant.git
cd Travel-Assistant
```

### 2) Create virtual environment

```bash
# Windows
uv venv .venv --python 3.11

# macOS/Linux (same command works if uv is installed)
uv venv .venv --python 3.11
```

> If you do not have `uv`, install it or use `python -m venv .venv` and `pip install -r requirements.txt`.

### 3) Install dependencies

```bash
# Using uv (recommended)
uv pip install --python .venv/bin/python -r requirements.txt
```

Windows PowerShell alternative:

```powershell
uv pip install --python '.\.venv\Scripts\python.exe' -r requirements.txt
```

### 4) Configure environment variables

Create `.env` from `.env.example` and fill values:

```env
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4.1
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/openai/v1
SERPAPI_KEY=your_serpapi_key
```

Set admin login in the same `.env`:

```env
ADMIN_USERNAME=admin
ADMIN_PASSWORD_SALT=...
ADMIN_PASSWORD_HASH=...
```

Generate secure admin hash values:

```bash
python admin_auth.py
```

### 5) Start the app

```bash
.venv/bin/python -m streamlit run app.py
```

Open:
- User app: `http://localhost:8501`
- Admin page: `http://localhost:8501/Admin`

Windows PowerShell alternative:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### 6) (Optional) Run tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Windows PowerShell alternative:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Main files

- `app.py` → main Streamlit app
- `main.py` → CLI run
- `pages/1_Admin.py` → admin observability dashboard
- `telemetry_store.py` → local telemetry DB logic
- `agent_middleware.py` → tool/model telemetry middleware

---

## Security note

- Do **not** commit `.env`.
- If keys were shared publicly, rotate them.
