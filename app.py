import dash
from dash import html, Input, Output
import dash_bootstrap_components as dbc

from tabs.tab_overview import layout as overview_layout
from tabs.tab_utilization import layout as utilization_layout
from tabs.tab_attendance import layout as attendance_layout
from tabs.tab_robod import layout as robod_layout
from tabs.tab_optimization import layout as optimization_layout
from utils.data_loader import load_all_data

DATA = load_all_data()

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
    title="Smart Occupancy & Space Management",
)
server = app.server

TABS = [
    ("overview", "Gambaran Umum", overview_layout),
    ("utilization", "Utilisasi Ruang", utilization_layout),
    ("attendance", "Kehadiran", attendance_layout),
    ("robod", "ROBOD & Energi", robod_layout),
    ("optimization", "Redistribusi Ruang", optimization_layout),
]
# Halaman dibangun sekali saat start; callback hanya memilih halaman yang aktif.
PAGES = {tab_id: build(DATA) for tab_id, _, build in TABS}

header = html.Div(
    [
        html.H1("Smart Occupancy & Space Management", className="header-title"),
        html.P(
            "Analisis utilisasi ruang perkuliahan, kehadiran, dan data sensor ROBOD",
            className="header-subtitle",
        ),
    ],
    className="app-header",
)

# Tab hanya berisi navigasi; isi halaman dirender lewat callback. Dengan begitu grafik
# dibuat saat tab terlihat, sehingga lebarnya selalu pas (grafik di tab tersembunyi
# sering salah ukuran karena lebar kontainernya masih 0).
tabs = dbc.Tabs(
    [dbc.Tab(label=label, tab_id=tab_id) for tab_id, label, _ in TABS],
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

app.layout = html.Div(
    [
        header,
        html.Div(
            [
                html.Div(tabs, className="tabs-bar"),
                html.Div(PAGES["overview"], id="tab-content", className="tab-page"),
            ],
            className="main-content",
        ),
        footer,
    ],
    className="app-container",
)


@app.callback(Output("tab-content", "children"), Input("main-tabs", "active_tab"))
def render_tab(active_tab):
    return PAGES.get(active_tab, PAGES["overview"])


if __name__ == "__main__":
    app.run(debug=True, port=8050)
