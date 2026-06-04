"""
app.py  —  SPT Dashboard (Dash + Plotly)
=========================================
Run locally:
    python app.py

Production (Docker / Azure):
    gunicorn app:server -b 0.0.0.0:8000 --workers 4
"""

import dash
from dash import dcc, html, Input, Output, callback, dash_table
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# ── Data ──────────────────────────────────────────────────────────────────────
# Switch to live SharePoint data by replacing the two lines below:
#   from data.sharepoint_connector import fetch_projects_from_sharepoint
#   df = fetch_projects_from_sharepoint()
from sample_data import generate_projects, generate_monthly_spend, get_kpis, STATUS_COLORS
df_all = generate_projects(120)
monthly_spend = generate_monthly_spend(df_all)

# ── App init ──────────────────────────────────────────────────────────────────
app = dash.Dash(
    __name__,
    title="SPT Project Dashboard",
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
server = app.server  # expose Flask server for Gunicorn

# ── Colour palette ────────────────────────────────────────────────────────────
PALETTE = {
    "bg":        "#0F1923",
    "surface":   "#162130",
    "border":    "#1E3048",
    "accent":    "#00C8FF",
    "accent2":   "#00E5B0",
    "text":      "#E8F0FE",
    "muted":     "#7A90A8",
    "active":    "#2ECC71",
    "completed": "#3498DB",
    "hold":      "#E67E22",
    "planning":  "#9B59B6",
}

CARD_STYLE = {
    "background": PALETTE["surface"],
    "border": f'1px solid {PALETTE["border"]}',
    "borderRadius": "12px",
    "padding": "24px",
    "boxShadow": "0 4px 24px rgba(0,0,0,0.4)",
}

# ── Reusable components ───────────────────────────────────────────────────────
def kpi_card(title, value, sub, color):
    return html.Div([
        html.P(title, style={"color": PALETTE["muted"], "fontSize": "11px",
                              "textTransform": "uppercase", "letterSpacing": "1.5px",
                              "margin": "0 0 8px"}),
        html.H2(value, style={"color": color, "fontSize": "32px", "fontWeight": "700",
                               "margin": "0 0 4px", "fontFamily": "'DM Mono', monospace"}),
        html.P(sub, style={"color": PALETTE["muted"], "fontSize": "12px", "margin": 0}),
    ], style={**CARD_STYLE, "flex": "1", "minWidth": "160px"})


def section_header(title):
    return html.H3(title, style={
        "color": PALETTE["text"], "fontSize": "14px", "fontWeight": "600",
        "textTransform": "uppercase", "letterSpacing": "2px",
        "margin": "0 0 16px", "paddingBottom": "10px",
        "borderBottom": f'1px solid {PALETTE["border"]}',
    })


# ── Layout ────────────────────────────────────────────────────────────────────
app.layout = html.Div(style={"background": PALETTE["bg"], "minHeight": "100vh",
                               "fontFamily": "'Inter', 'Segoe UI', sans-serif",
                               "color": PALETTE["text"]}, children=[

    # ── Google Fonts ──
    html.Link(rel="stylesheet",
              href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Inter:wght@300;400;500;600;700&display=swap"),

    # ── Header ────────────────────────────────────────────────────────────────
    html.Div([
        html.Div([
            html.Div([
                html.Span("◈", style={"color": PALETTE["accent"], "fontSize": "22px", "marginRight": "10px"}),
                html.Span("SPT", style={"color": PALETTE["accent"], "fontWeight": "700", "fontSize": "20px"}),
                html.Span(" Project Intelligence", style={"color": PALETTE["text"], "fontSize": "20px"}),
            ], style={"display": "flex", "alignItems": "center"}),
            html.P("Geotechnical Dashboard  ·  Live Project Monitoring",
                   style={"color": PALETTE["muted"], "fontSize": "12px", "margin": "4px 0 0"}),
        ]),
        html.Div([
            html.Div(id="last-updated", style={"color": PALETTE["muted"], "fontSize": "12px", "textAlign": "right"}),
        ])
    ], style={
        "background": PALETTE["surface"],
        "borderBottom": f'1px solid {PALETTE["border"]}',
        "padding": "20px 32px",
        "display": "flex", "justifyContent": "space-between", "alignItems": "center",
    }),

    # ── Filters bar ──────────────────────────────────────────────────────────
    html.Div([
        html.Div([
            html.Label("Region", style={"color": PALETTE["muted"], "fontSize": "11px",
                                         "textTransform": "uppercase", "letterSpacing": "1px",
                                         "display": "block", "marginBottom": "6px"}),
            dcc.Dropdown(
                id="filter-region",
                options=[{"label": r, "value": r} for r in sorted(df_all["region"].unique())],
                multi=True, placeholder="All regions",
                style={"background": PALETTE["bg"], "border": f'1px solid {PALETTE["border"]}',
                       "borderRadius": "8px", "color": PALETTE["text"]},
            ),
        ], style={"flex": "1"}),
        html.Div([
            html.Label("Status", style={"color": PALETTE["muted"], "fontSize": "11px",
                                         "textTransform": "uppercase", "letterSpacing": "1px",
                                         "display": "block", "marginBottom": "6px"}),
            dcc.Dropdown(
                id="filter-status",
                options=[{"label": s, "value": s} for s in sorted(df_all["status"].unique())],
                multi=True, placeholder="All statuses",
                style={"background": PALETTE["bg"], "border": f'1px solid {PALETTE["border"]}',
                       "borderRadius": "8px"},
            ),
        ], style={"flex": "1"}),
        html.Div([
            html.Label("Category", style={"color": PALETTE["muted"], "fontSize": "11px",
                                           "textTransform": "uppercase", "letterSpacing": "1px",
                                           "display": "block", "marginBottom": "6px"}),
            dcc.Dropdown(
                id="filter-category",
                options=[{"label": c, "value": c} for c in sorted(df_all["category"].unique())],
                multi=True, placeholder="All categories",
                style={"background": PALETTE["bg"], "border": f'1px solid {PALETTE["border"]}',
                       "borderRadius": "8px"},
            ),
        ], style={"flex": "1"}),
    ], style={
        "background": PALETTE["surface"],
        "borderBottom": f'1px solid {PALETTE["border"]}',
        "padding": "16px 32px",
        "display": "flex", "gap": "24px",
    }),

    # ── Main content ─────────────────────────────────────────────────────────
    html.Div(style={"padding": "28px 32px"}, children=[

        # KPI row
        html.Div(id="kpi-row", style={"display": "flex", "gap": "16px", "marginBottom": "24px",
                                       "flexWrap": "wrap"}),

        # Row 1: Map + Status donut
        html.Div([
            html.Div([
                section_header("Project Locations — Site Map"),
                dcc.Graph(id="map-chart", style={"height": "420px"},
                          config={"displayModeBar": False}),
            ], style={**CARD_STYLE, "flex": "2"}),
            html.Div([
                section_header("Status Breakdown"),
                dcc.Graph(id="status-donut", style={"height": "420px"},
                          config={"displayModeBar": False}),
            ], style={**CARD_STYLE, "flex": "1"}),
        ], style={"display": "flex", "gap": "16px", "marginBottom": "16px", "flexWrap": "wrap"}),

        # Row 2: Budget bar + Monthly spend line
        html.Div([
            html.Div([
                section_header("Budget vs Spend by Region"),
                dcc.Graph(id="budget-bar", style={"height": "320px"},
                          config={"displayModeBar": False}),
            ], style={**CARD_STYLE, "flex": "1"}),
            html.Div([
                section_header("Monthly Spend Trend"),
                dcc.Graph(id="spend-trend", style={"height": "320px"},
                          config={"displayModeBar": False}),
            ], style={**CARD_STYLE, "flex": "1"}),
        ], style={"display": "flex", "gap": "16px", "marginBottom": "16px", "flexWrap": "wrap"}),

        # Row 3: SPT scatter + Category bar
        html.Div([
            html.Div([
                section_header("SPT N-Value vs Depth"),
                dcc.Graph(id="spt-scatter", style={"height": "320px"},
                          config={"displayModeBar": False}),
            ], style={**CARD_STYLE, "flex": "1"}),
            html.Div([
                section_header("Projects by Category"),
                dcc.Graph(id="category-bar", style={"height": "320px"},
                          config={"displayModeBar": False}),
            ], style={**CARD_STYLE, "flex": "1"}),
        ], style={"display": "flex", "gap": "16px", "marginBottom": "16px", "flexWrap": "wrap"}),

        # Row 4: Data table
        html.Div([
            section_header("Project Register"),
            html.Div(id="project-table"),
        ], style=CARD_STYLE),

    ]),
])


# ── Shared filter helper ──────────────────────────────────────────────────────
def apply_filters(regions, statuses, categories):
    df = df_all.copy()
    if regions:
        df = df[df["region"].isin(regions)]
    if statuses:
        df = df[df["status"].isin(statuses)]
    if categories:
        df = df[df["category"].isin(categories)]
    return df


def chart_layout(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=PALETTE["text"], size=12),
        margin=dict(t=20, b=10, l=10, r=10),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=PALETTE["muted"])),
        xaxis=dict(gridcolor=PALETTE["border"], zerolinecolor=PALETTE["border"]),
        yaxis=dict(gridcolor=PALETTE["border"], zerolinecolor=PALETTE["border"]),
    )
    return fig


# ── Callbacks ────────────────────────────────────────────────────────────────
@app.callback(
    Output("kpi-row", "children"),
    Output("map-chart", "figure"),
    Output("status-donut", "figure"),
    Output("budget-bar", "figure"),
    Output("spend-trend", "figure"),
    Output("spt-scatter", "figure"),
    Output("category-bar", "figure"),
    Output("project-table", "children"),
    Output("last-updated", "children"),
    Input("filter-region", "value"),
    Input("filter-status", "value"),
    Input("filter-category", "value"),
)
def update_all(regions, statuses, categories):
    df = apply_filters(regions, statuses, categories)
    kpis = get_kpis(df)

    # ── KPI cards ─────────────────────────────────────────────────────────────
    kpi_cards = [
        kpi_card("Total Projects", str(kpis["total_projects"]), "Across all regions", PALETTE["accent"]),
        kpi_card("Active", str(kpis["active"]), "Currently in progress", PALETTE["active"]),
        kpi_card("Completed", str(kpis["completed"]), "Successfully delivered", PALETTE["completed"]),
        kpi_card("On Hold", str(kpis["on_hold"]), "Pending resumption", PALETTE["hold"]),
        kpi_card("Avg Progress", f'{kpis["avg_progress"]:.0f}%', "Across active projects", PALETTE["accent2"]),
        kpi_card("Total Budget", f'₹{kpis["total_budget"]/1e7:.1f}Cr', "Sanctioned amount", PALETTE["planning"]),
        kpi_card("Total Spent", f'₹{kpis["total_spent"]/1e7:.1f}Cr', f'{kpis["total_spent"]/kpis["total_budget"]*100:.0f}% utilised', PALETTE["accent"]),
    ]

    # ── Map ───────────────────────────────────────────────────────────────────
    fig_map = px.scatter_mapbox(
        df, lat="lat", lon="lng",
        color="status", size="budget",
        hover_name="project_name",
        hover_data={"project_id": True, "region": True, "manager": True,
                    "progress": True, "lat": False, "lng": False},
        color_discrete_map=STATUS_COLORS,
        zoom=4, height=400,
        size_max=22,
    )
    fig_map.update_layout(
        mapbox_style="carto-darkmatter",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=0, b=0, l=0, r=0),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=PALETTE["text"])),
    )

    # ── Status donut ──────────────────────────────────────────────────────────
    status_counts = df["status"].value_counts().reset_index()
    status_counts.columns = ["status", "count"]
    fig_donut = px.pie(status_counts, names="status", values="count", hole=0.6,
                       color="status", color_discrete_map=STATUS_COLORS)
    fig_donut.update_traces(textposition="outside", textinfo="percent+label",
                             marker=dict(line=dict(color=PALETTE["bg"], width=2)))
    chart_layout(fig_donut)

    # ── Budget vs Spend bar ───────────────────────────────────────────────────
    region_fin = df.groupby("region")[["budget", "spent"]].sum().reset_index()
    fig_budget = go.Figure()
    fig_budget.add_trace(go.Bar(name="Budget", x=region_fin["region"],
                                 y=region_fin["budget"] / 1e7,
                                 marker_color=PALETTE["accent"], opacity=0.6))
    fig_budget.add_trace(go.Bar(name="Spent", x=region_fin["region"],
                                 y=region_fin["spent"] / 1e7,
                                 marker_color=PALETTE["accent2"]))
    fig_budget.update_layout(barmode="group", yaxis_title="₹ Crore")
    chart_layout(fig_budget)

    # ── Monthly spend trend ───────────────────────────────────────────────────
    # Re-filter monthly spend by selected regions
    ms = monthly_spend.copy()
    if regions:
        ms = ms[ms["region"].isin(regions)]
    ms_agg = ms.groupby("month")["spend"].sum().reset_index()
    ms_agg["month_dt"] = pd.to_datetime(ms_agg["month"])
    ms_agg = ms_agg.sort_values("month_dt")
    fig_trend = px.area(ms_agg, x="month", y=ms_agg["spend"] / 1e5,
                         labels={"y": "₹ Lakh", "month": ""},
                         color_discrete_sequence=[PALETTE["accent"]])
    fig_trend.update_traces(fillcolor=f'rgba(0,200,255,0.15)', line_color=PALETTE["accent"])
    fig_trend.update_layout(yaxis_title="₹ Lakh")
    chart_layout(fig_trend)

    # ── SPT scatter ───────────────────────────────────────────────────────────
    fig_spt = px.scatter(df, x="depth_m", y="spt_value",
                          color="region", size="spt_value",
                          hover_data=["project_name", "manager"],
                          labels={"depth_m": "Depth (m)", "spt_value": "SPT N-value"},
                          color_discrete_sequence=px.colors.qualitative.Plotly)
    chart_layout(fig_spt)

    # ── Category bar ──────────────────────────────────────────────────────────
    cat_counts = df.groupby(["category", "status"]).size().reset_index(name="count")
    fig_cat = px.bar(cat_counts, x="category", y="count", color="status",
                      color_discrete_map=STATUS_COLORS, barmode="stack",
                      labels={"count": "Projects", "category": ""})
    chart_layout(fig_cat)

    # ── Data table ────────────────────────────────────────────────────────────
    table_df = df[["project_id", "project_name", "region", "status", "manager",
                   "progress", "budget", "spent"]].copy()
    table_df["budget"] = table_df["budget"].apply(lambda x: f"₹{x/1e5:.1f}L")
    table_df["spent"]  = table_df["spent"].apply(lambda x: f"₹{x/1e5:.1f}L")
    table_df["progress"] = table_df["progress"].apply(lambda x: f"{x}%")
    table_df.columns = ["ID", "Project", "Region", "Status", "Manager", "Progress", "Budget", "Spent"]

    data_table = dash_table.DataTable(
        data=table_df.to_dict("records"),
        columns=[{"name": c, "id": c} for c in table_df.columns],
        page_size=10,
        style_table={"overflowX": "auto"},
        style_cell={"background": PALETTE["surface"], "color": PALETTE["text"],
                     "border": f'1px solid {PALETTE["border"]}',
                     "fontFamily": "Inter, sans-serif", "fontSize": "12px",
                     "padding": "10px 14px", "textAlign": "left"},
        style_header={"background": PALETTE["border"], "color": PALETTE["accent"],
                       "fontWeight": "600", "textTransform": "uppercase",
                       "fontSize": "11px", "letterSpacing": "1px"},
        style_data_conditional=[
            {"if": {"filter_query": '{Status} = "Active"'},   "borderLeft": f'3px solid {PALETTE["active"]}'},
            {"if": {"filter_query": '{Status} = "Completed"'},"borderLeft": f'3px solid {PALETTE["completed"]}'},
            {"if": {"filter_query": '{Status} = "On Hold"'},  "borderLeft": f'3px solid {PALETTE["hold"]}'},
            {"if": {"filter_query": '{Status} = "Planning"'}, "borderLeft": f'3px solid {PALETTE["planning"]}'},
            {"if": {"row_index": "odd"}, "background": "#111C28"},
        ],
        filter_action="native",
        sort_action="native",
    )

    import datetime
    last_updated = f"Last refreshed: {datetime.datetime.now().strftime('%d %b %Y, %H:%M')}"

    return kpi_cards, fig_map, fig_donut, fig_budget, fig_trend, fig_spt, fig_cat, data_table, last_updated


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8051)
