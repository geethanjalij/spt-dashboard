# SPT Project Dashboard

A production-ready geotechnical project intelligence dashboard built with **Python Dash + Plotly**, deployed on **Azure App Service**.

---

## Features

| Feature | Details |
|---|---|
| Interactive site map | Plotly scatter_mapbox with project status colour-coding |
| KPI cards | Total, Active, Completed, On Hold, Budget utilisation |
| Status donut | Project distribution by status |
| Budget vs Spend | Regional grouped bar chart |
| Monthly spend trend | Area chart with time axis |
| SPT N-value scatter | Depth vs N-value by region |
| Category breakdown | Stacked bar by project category |
| Project register | Filterable, sortable data table |
| Global filters | Region, Status, Category dropdowns |

---

## Project Structure

```
spt_dashboard/
├── app.py                          # Main Dash application
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .gitignore
├── data/
│   ├── sample_data.py              # Sample data generator (replace with SharePoint)
│   └── sharepoint_connector.py    # Live SharePoint data fetcher
└── .github/
    └── workflows/
        └── deploy.yml              # CI/CD: GitHub → ACR → Azure App Service
```

---

## Quick Start (local)

```bash
# 1. Clone and enter the project
git clone https://github.com/YOUR_ORG/spt-dashboard.git
cd spt-dashboard

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py
# Open http://localhost:8050
```

Or with Docker:

```bash
docker compose up --build
# Open http://localhost:8050
```

---

## Switching to Live SharePoint Data

1. Complete the Azure App Registration (see `data/sharepoint_connector.py` for full steps).
2. Set environment variables:

```bash
export SHAREPOINT_SITE_URL="https://yourorg.sharepoint.com/sites/SPTProjects"
export SHAREPOINT_LIST_NAME="Projects"
export AZURE_TENANT_ID="xxxx"
export AZURE_CLIENT_ID="xxxx"
export AZURE_CLIENT_SECRET="xxxx"
```

3. In `app.py`, replace:

```python
# BEFORE
from data.sample_data import generate_projects
df_all = generate_projects(120)

# AFTER
from data.sharepoint_connector import fetch_projects_from_sharepoint
df_all = fetch_projects_from_sharepoint()
```

4. Uncomment `Office365-REST-Python-Client` and `msal` in `requirements.txt`.

---

## Deploying to Azure App Service

### One-time setup

```bash
# 1. Create resource group
az group create --name spt-rg --location eastus

# 2. Create Azure Container Registry
az acr create --resource-group spt-rg --name sptdashboardacr --sku Basic --admin-enabled true

# 3. Create App Service Plan (B2 for dev, P1v3 for prod)
az appservice plan create --name spt-plan --resource-group spt-rg \
  --is-linux --sku B2

# 4. Create Web App
az webapp create --resource-group spt-rg --plan spt-plan \
  --name spt-dashboard-app \
  --deployment-container-image-name sptdashboardacr.azurecr.io/spt-dashboard:latest

# 5. Link ACR to App Service
az webapp config container set --name spt-dashboard-app \
  --resource-group spt-rg \
  --docker-custom-image-name sptdashboardacr.azurecr.io/spt-dashboard:latest \
  --docker-registry-server-url https://sptdashboardacr.azurecr.io \
  --docker-registry-server-user $(az acr credential show --name sptdashboardacr --query username -o tsv) \
  --docker-registry-server-password $(az acr credential show --name sptdashboardacr --query passwords[0].value -o tsv)

# 6. Enable Easy Auth (Azure AD SSO)
az webapp auth microsoft update \
  --name spt-dashboard-app --resource-group spt-rg \
  --client-id YOUR_AAD_APP_CLIENT_ID \
  --issuer https://sts.windows.net/YOUR_TENANT_ID/
```

### GitHub Actions secrets required

| Secret | Value |
|---|---|
| `ACR_LOGIN_SERVER` | `sptdashboardacr.azurecr.io` |
| `ACR_USERNAME` | ACR admin username |
| `ACR_PASSWORD` | ACR admin password |
| `AZURE_CREDENTIALS` | JSON from `az ad sp create-for-rbac ...` |

---

## Azure Pricing

See the main technical document for full pricing breakdown. Quick summary:

| SKU | Monthly cost | Suitable for |
|---|---|---|
| B1 | ~$13 | Dev/test only |
| B2 | ~$55 | Small team (< 5 users) |
| B3 | ~$110 | Team up to 15 users |
| P1v3 | ~$140 | Production, auto-scale |

---

## License

Internal use only — SPT Projects.
