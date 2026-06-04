"""
sharepoint_connector.py
-----------------------
Fetches SharePoint list data to replace sample_data.generate_projects().

PREREQUISITES
-------------
pip install Office365-REST-Python-Client msal pandas

AZURE APP REGISTRATION (do this once)
--------------------------------------
1. Go to portal.azure.com → Azure Active Directory → App Registrations → New Registration
2. Name it e.g. "SPT Dashboard App"
3. Under "API permissions" → Add a permission → SharePoint → Delegated → "Sites.Read.All"
4. Grant admin consent
5. Under "Certificates & Secrets" → New client secret → copy the value
6. Note down: Tenant ID, Client ID, Client Secret, and your SharePoint site URL

Set these as environment variables (never hardcode):
    SHAREPOINT_SITE_URL  = "https://yourorg.sharepoint.com/sites/SPTProjects"
    SHAREPOINT_LIST_NAME = "Projects"         # exact name of the SharePoint list
    AZURE_TENANT_ID      = "xxxxxxxx-xxxx-..."
    AZURE_CLIENT_ID      = "xxxxxxxx-xxxx-..."
    AZURE_CLIENT_SECRET  = "your-secret-value"

HOW TO USE IN app.py
---------------------
Replace the sample data block:

    # --- BEFORE (sample data) ---
    from data.sample_data import generate_projects
    df = generate_projects()

    # --- AFTER (live SharePoint) ---
    from data.sharepoint_connector import fetch_projects_from_sharepoint
    df = fetch_projects_from_sharepoint()

CACHING RECOMMENDATION
-----------------------
Wrap the fetch call with Flask-Caching or a simple time-based in-memory cache so that
every Dash callback doesn't re-query SharePoint (rate limits apply):

    from flask_caching import Cache
    cache = Cache(server, config={"CACHE_TYPE": "SimpleCache", "CACHE_DEFAULT_TIMEOUT": 300})

    @cache.cached(key_prefix="projects_df")
    def get_projects():
        return fetch_projects_from_sharepoint()
"""

import os
import pandas as pd
from office365.runtime.auth.authentication_context import AuthenticationContext
from office365.sharepoint.client_context import ClientContext


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_client_context() -> ClientContext:
    """Authenticate to SharePoint using Azure AD app credentials."""
    site_url     = os.environ["SHAREPOINT_SITE_URL"]
    tenant_id    = os.environ["AZURE_TENANT_ID"]
    client_id    = os.environ["AZURE_CLIENT_ID"]
    client_secret = os.environ["AZURE_CLIENT_SECRET"]

    authority_url = f"https://login.microsoftonline.com/{tenant_id}"
    ctx_auth = AuthenticationContext(authority_url)
    ctx_auth.acquire_token_for_app(client_id=client_id, client_secret=client_secret)
    return ClientContext(site_url, ctx_auth)


def _list_to_dataframe(sp_list) -> pd.DataFrame:
    """Convert a SharePoint list query result into a Pandas DataFrame."""
    items = sp_list.get_items()
    rows = []
    for item in items:
        rows.append(item.properties)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def fetch_projects_from_sharepoint(list_name: str = None) -> pd.DataFrame:
    """
    Fetch all items from a SharePoint list and return as a DataFrame.

    The column names in the returned DataFrame will match the internal SharePoint
    field names (e.g. "Title", "ProjectStatus", "Region").  Rename them to match
    the dashboard's expected schema (project_id, status, region, lat, lng, etc.)
    using the COLUMN_MAP below.

    Parameters
    ----------
    list_name : str, optional
        SharePoint list internal name.  Defaults to SHAREPOINT_LIST_NAME env var.

    Returns
    -------
    pd.DataFrame  with columns matching generate_projects() output.
    """

    list_name = list_name or os.environ.get("SHAREPOINT_LIST_NAME", "Projects")

    ctx = _get_client_context()
    sp_list = ctx.web.lists.get_by_title(list_name)
    df_raw = _list_to_dataframe(sp_list)

    # -----------------------------------------------------------------
    # COLUMN MAP  —  adjust left-hand keys to match your SP field names
    # -----------------------------------------------------------------
    COLUMN_MAP = {
        "Title":           "project_name",
        "ProjectID":       "project_id",
        "Region":          "region",
        "ProjectStatus":   "status",
        "Category":        "category",
        "ProjectManager":  "manager",
        "StartDate":       "start_date",
        "EndDate":         "end_date",
        "Budget":          "budget",
        "SpentAmount":     "spent",
        "ProgressPct":     "progress",
        "Latitude":        "lat",
        "Longitude":       "lng",
        "SPTValue":        "spt_value",
        "DepthMeters":     "depth_m",
    }

    df = df_raw.rename(columns={k: v for k, v in COLUMN_MAP.items() if k in df_raw.columns})

    # Type coercions
    for col in ["budget", "spent", "lat", "lng", "spt_value", "depth_m"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["start_date", "end_date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d")
    if "progress" in df.columns:
        df["progress"] = pd.to_numeric(df["progress"], errors="coerce").fillna(0).astype(int)

    return df


# ---------------------------------------------------------------------------
# Quick test  —  run:  python sharepoint_connector.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    df = fetch_projects_from_sharepoint()
    print(f"Fetched {len(df)} projects from SharePoint")
    print(df.head())
