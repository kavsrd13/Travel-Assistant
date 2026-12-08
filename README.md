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

---

## Deploy to Azure Container Apps

The app is packaged in the included `Dockerfile`. The GitHub Actions workflow builds
from that Dockerfile and deploys the app to Azure Container Apps whenever code is
pushed to `main`. You can also start a deployment manually from the Actions tab.

### One-time Azure setup

1. Install the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli)
   and sign in:

   ```bash
   az login
   ```

2. Create a resource group. Choose a region that supports Azure Container Apps:

   ```bash
   az group create --name travel-assistant-rg --location eastus
   ```

3. Bootstrap the Container App once from the repository root. This creates the
   app, environment, and supporting registry; use the same resource group and
   location that you will configure in GitHub:

   ```bash
   az containerapp up --name travel-assistant --resource-group travel-assistant-rg --location eastus --source . --ingress external --target-port 8501
   ```

4. Create a GitHub Actions service principal with Contributor access to only
   this resource group. In PowerShell:

   ```powershell
   $SUBSCRIPTION_ID = az account show --query id --output tsv
   az ad sp create-for-rbac --name travel-assistant-github --role Contributor --scopes "/subscriptions/$SUBSCRIPTION_ID/resourceGroups/travel-assistant-rg" --json-auth
   ```

   Copy the complete JSON response into the GitHub repository secret
   `AZURE_CREDENTIALS`. Keep this secret private.

5. Grant the service principal permission to push the updated image to the
   registry created during bootstrap. Replace the client ID with the `clientId`
   value from the JSON response:

   ```powershell
   $CLIENT_ID = "<clientId from the JSON response>"
   $ACR_NAME = az acr list --resource-group travel-assistant-rg --query "[0].name" --output tsv
   $ACR_ID = az acr show --name $ACR_NAME --query id --output tsv
   az role assignment create --assignee $CLIENT_ID --role AcrPush --scope $ACR_ID
   ```

### GitHub configuration

In the repository's **Settings → Secrets and variables → Actions**, add:

**Secrets**

| Name | Value |
| --- | --- |
| `AZURE_CREDENTIALS` | JSON from the service-principal command above |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI key |
| `SERPAPI_KEY` | SerpAPI key |

For the protected admin dashboard, also add `ADMIN_USERNAME`,
`ADMIN_PASSWORD_SALT`, and `ADMIN_PASSWORD_HASH`. Generate the password hash
locally with `python admin_auth.py`; do not store the plaintext admin password.

**Variables**

| Name | Example |
| --- | --- |
| `AZURE_RESOURCE_GROUP` | `travel-assistant-rg` |
| `AZURE_LOCATION` | `eastus` |
| `AZURE_CONTAINER_APP_NAME` | `travel-assistant` (lowercase letters, digits, hyphens) |
| `AZURE_OPENAI_ENDPOINT` | `https://your-resource.openai.azure.com/openai/v1` |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Your deployed model name |
| `AZURE_OPENAI_API_VERSION` | `2024-12-01-preview` |

After setting these values, push a commit to `main`. The **Deploy Travel Assistant
to Azure** workflow builds the container, provisions or updates the Container App,
configures its runtime settings, and prints the app URL in the workflow logs.

### Local container smoke test

```bash
docker build -t travel-assistant .
docker run --rm -p 8501:8501 --env-file .env travel-assistant
```

Open `http://localhost:8501`.

### Deployment notes

- `.env`, local virtual environments, and local telemetry data are excluded from
  the image build.
- Production payload capture is disabled by default. Keep
  `ENABLE_SENSITIVE_DATA=false` unless you have a deliberate, secure reason to
  retain conversation and tool payloads.
- The app's SQLite telemetry database is stored in the container's temporary
  filesystem and is not durable across replacement or restart. Use a persistent
  database or mounted storage if production telemetry retention is required.
- External ingress makes the travel-planning page publicly reachable; it does not
  currently require traveler sign-in. Add access control and request limits before
  sharing it broadly, since visitors can trigger usage billed to your API accounts.
- The workflow allows the app to scale to zero and caps it at two replicas as a
  basic cost guard. Review the Container Apps scaling and pricing settings for
  your expected traffic.
- Container Apps and Azure OpenAI/SerpAPI usage can incur charges.
