import dash
from dash import html, Input, Output
import dash_bootstrap_components as dbc

from processing import simulation, stats
from tabs import tab_overview, tab_utilization, tab_attendance, tab_robod, tab_scenario, tab_findings
from utils import filters
from utils.components import empty_state, num
from utils.data_loader import load_all_data

import plotly.graph_objects as go
import plotly.io as pio

pio.templates["smart"] = go.layout.Template(
    layout=dict(
        font=dict(family="DM Sans, sans-serif", color="#16213a", size=12),
        colorway=["#257de0", "#f97316", "#14b8a6", "#8b5cf6", "#f59e0b", "#ec4899"],
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(gridcolor="#edf1f7", linecolor="#d5deec", zeroline=False, ticks="outside", tickcolor="#d5deec"),
        yaxis=dict(gridcolor="#edf1f7", linecolor="#d5deec", zeroline=False),
        hoverlabel=dict(bgcolor="white", bordercolor="#d5deec", font=dict(family="DM Sans, sans-serif", size=13, color="#16213a")),
        legend=dict(bgcolor="rgba(255,255,255,0)", font=dict(size=12)),
        title=dict(font=dict(size=15)),
    )
)
pio.templates.default = "plotly_white+smart"

DATA = load_all_data()
SIM_ATT, SLOTS = simulation.prepare(DATA["att"])
ROOMS = DATA["att"].groupby("RoomName")["NumSeats"].first().sort_values()
SIM_BASE = (SIM_ATT, SLOTS, ROOMS)
STATS = stats.compute(DATA["att"], DATA["robod"])

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
    title="Smart Occupancy & Space Management",
)
server = app.server

UNSW_TABS = {
    "overview": tab_overview.layout,
    "utilization": tab_utilization.layout,
    "attendance": tab_attendance.layout,
}
TABS = [
    ("overview", "Gambaran Umum"),
    ("utilization", "Utilisasi Ruang"),
    ("attendance", "Kehadiran"),
    ("robod", "ROBOD & Energi"),
    ("scenario", "Skenario Realokasi"),
    ("findings", "Temuan & Rekomendasi"),
]

# Halaman yang tidak bergantung pada filter dibangun sekali saat start.
STATIC_PAGES = {
    "findings": tab_findings.layout({**DATA, "stats": STATS, "sim_base": SIM_BASE}),
}
CONTROL_BARS = {"unsw-filters": set(UNSW_TABS), "robod-filters": {"robod"}, "scenario-filters": {"scenario"}}

header = html.Div(
    [
        html.Div("📊", className="header-logo"),
        html.Div(
            [
                html.H1("Smart Occupancy & Space Management", className="header-title"),
                html.P(
                    "Analisis utilisasi ruang perkuliahan, kehadiran, simulasi realokasi, dan data sensor ROBOD",
                    className="header-subtitle",
                ),
            ],
            className="header-text",
        ),
    ],
    className="app-header",
)

# Tab hanya berisi navigasi; isi halaman dirender lewat callback agar grafik dibuat saat tab terlihat
# dan lebarnya selalu pas.
tabs = dbc.Tabs(
    [dbc.Tab(label=label, tab_id=tab_id) for tab_id, label in TABS],
    id="main-tabs",
    active_tab="overview",
)

footer = html.Div(
    [
        html.Span("Sumber: Dataset UNSW Attendance dan ROBOD"),
        html.Span(" | ", className="footer-sep"),
        html.Span("Kelompok 7 - KS5104 Analitik dan Visualisasi Data"),
    ],
    className="dashboard-footer",
)

# Header, tab, dan filter global menempel bersama di atas saat halaman di-scroll.
app.layout = html.Div(
    [
        html.Div(
            [
                header,
                html.Div(
                    [
                        html.Div(tabs, className="tabs-bar"),
                        html.Div([filters.filter_bar(), tab_robod.controls(), tab_scenario.controls()], id="filter-wrap"),
                    ],
                    className="sticky-inner",
                ),
            ],
            className="sticky-top-area",
        ),
        html.Div(html.Div(id="tab-content", className="tab-page"), className="main-content"),
        footer,
    ],
    className="app-container",
)

FILTER_INPUTS = [
    Input("f-year", "value"),
    Input("f-size", "value"),
    Input("f-day", "value"),
    Input("f-ctype", "value"),
    Input("f-week", "value"),
]


@app.callback(
    Output("tab-content", "children"),
    Input("main-tabs", "active_tab"),
    *FILTER_INPUTS,
    Input("r-room", "value"),
    Input("r-scope", "value"),
    Input("s-scenario", "value"),
    Input("s-buffer", "value"),
)
def render_tab(active_tab, years, sizes, days, ctype, weeks, rooms, scope, scenario, buffer_pct):
    if active_tab in STATIC_PAGES:
        return STATIC_PAGES[active_tab]
    if active_tab == "robod":
        return tab_robod.layout(DATA["robod"], rooms, scope)
    if active_tab == "scenario":
        return tab_scenario.layout(SIM_BASE, scenario, buffer_pct)
    build = UNSW_TABS.get(active_tab, tab_overview.layout)
    att = filters.apply(DATA["att"], years, sizes, days, ctype, weeks)
    if att.empty:
        return empty_state()
    return build({**DATA, "att": att})


@app.callback(
    [Output(bar_id, "style") for bar_id in CONTROL_BARS] + [Output("filter-wrap", "style")],
    Input("main-tabs", "active_tab"),
)
def toggle_controls(active_tab):
    shown = [active_tab in tabs_ for tabs_ in CONTROL_BARS.values()]
    hide = {"display": "none"}
    return [{} if s else hide for s in shown] + [{} if any(shown) else hide]


@app.callback(
    Output("f-year", "value"),
    Output("f-size", "value"),
    Output("f-day", "value"),
    Output("f-ctype", "value"),
    Output("f-week", "value"),
    Input("f-reset", "n_clicks"),
    prevent_initial_call=True,
)
def reset_filters(_):
    d = filters.DEFAULTS
    return d["years"], d["sizes"], d["days"], d["ctype"], d["weeks"]


@app.callback(Output("f-summary", "children"), *FILTER_INPUTS)
def filter_summary(years, sizes, days, ctype, weeks):
    att = filters.apply(DATA["att"], years, sizes, days, ctype, weeks)
    total = len(DATA["att"])
    n = len(att)
    if n == total:
        return f"{num(total, 0)} sesi"
    return f"{num(n, 0)} dari {num(total, 0)} sesi"


@app.callback(Output("s-example-detail", "children"), Input("s-example", "value"), Input("s-example-data", "data"))
def render_example(choice, rows):
    return tab_scenario.example_detail(rows, choice)


if __name__ == "__main__":
    app.run(debug=True, port=8050)
    