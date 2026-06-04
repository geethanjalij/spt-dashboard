"""
sample_data.py
--------------
Generates realistic sample data for the SPT dashboard.
Replace generate_projects() with a live SharePoint fetch — see sharepoint_connector.py.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

REGIONS = ["North", "South", "East", "West", "Central"]
STATUSES = ["Active", "Completed", "On Hold", "Planning"]
CATEGORIES = ["Infrastructure", "Environmental", "Structural", "Geotechnical", "Hydraulic"]
MANAGERS = ["Anil Kumar", "Priya Sharma", "Ravi Menon", "Sneha Nair", "Vikram Iyer"]

# Approximate lat/lng clusters for Indian regions (for map visual)
REGION_COORDS = {
    "North":   {"lat_range": (28.0, 32.0), "lng_range": (74.0, 80.0)},
    "South":   {"lat_range": (10.0, 14.0), "lng_range": (76.0, 80.5)},
    "East":    {"lat_range": (20.0, 25.0), "lng_range": (84.0, 90.0)},
    "West":    {"lat_range": (18.0, 24.0), "lng_range": (69.0, 74.0)},
    "Central": {"lat_range": (20.0, 24.0), "lng_range": (77.0, 82.0)},
}

STATUS_COLORS = {
    "Active":    "#2ECC71",
    "Completed": "#3498DB",
    "On Hold":   "#E67E22",
    "Planning":  "#9B59B6",
}

def generate_projects(n=120):
    """Generate n sample SPT projects."""
    rows = []
    start_base = datetime(2022, 1, 1)

    for i in range(n):
        region = random.choice(REGIONS)
        coords = REGION_COORDS[region]
        status = random.choices(STATUSES, weights=[40, 30, 15, 15])[0]
        start_date = start_base + timedelta(days=random.randint(0, 900))
        duration = random.randint(30, 730)
        end_date = start_date + timedelta(days=duration)
        budget = round(random.uniform(5, 500) * 1e5, 2)  # ₹5L – ₹5Cr
        spent_pct = {"Active": random.uniform(0.2, 0.8),
                     "Completed": random.uniform(0.9, 1.05),
                     "On Hold": random.uniform(0.1, 0.5),
                     "Planning": random.uniform(0.0, 0.1)}[status]
        spent = round(budget * spent_pct, 2)
        progress = min(100, int(spent_pct * 100))

        rows.append({
            "project_id":    f"SPT-{1000 + i}",
            "project_name":  f"{random.choice(CATEGORIES)} Project {1000 + i}",
            "region":        region,
            "status":        status,
            "category":      random.choice(CATEGORIES),
            "manager":       random.choice(MANAGERS),
            "start_date":    start_date.strftime("%Y-%m-%d"),
            "end_date":      end_date.strftime("%Y-%m-%d"),
            "budget":        budget,
            "spent":         spent,
            "progress":      progress,
            "lat":           round(random.uniform(*coords["lat_range"]), 4),
            "lng":           round(random.uniform(*coords["lng_range"]), 4),
            "spt_value":     round(random.uniform(1.5, 45.0), 1),  # SPT N-value
            "depth_m":       round(random.uniform(1.0, 30.0), 1),
        })

    return pd.DataFrame(rows)


def generate_monthly_spend(projects_df):
    """Aggregate monthly spend across all projects."""
    records = []
    for _, row in projects_df.iterrows():
        months = pd.date_range(row["start_date"], row["end_date"], freq="MS")
        if len(months) == 0:
            continue
        per_month = row["spent"] / len(months)
        for m in months:
            records.append({"month": m.strftime("%Y-%m"), "spend": per_month,
                             "region": row["region"], "category": row["category"]})
    df = pd.DataFrame(records)
    return df.groupby(["month", "region"])["spend"].sum().reset_index()


def get_kpis(df):
    return {
        "total_projects":   len(df),
        "active":           len(df[df["status"] == "Active"]),
        "completed":        len(df[df["status"] == "Completed"]),
        "on_hold":          len(df[df["status"] == "On Hold"]),
        "total_budget":     df["budget"].sum(),
        "total_spent":      df["spent"].sum(),
        "avg_progress":     df["progress"].mean(),
    }
