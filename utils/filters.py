"""Filter global untuk tab berbasis data UNSW (Gambaran Umum, Utilisasi, Kehadiran)."""
from dash import html, dcc
import dash_bootstrap_components as dbc

from processing.translations import DAY_ORDER, DAY_LABEL

SIZE_ORDER = ["Kecil (35-110)", "Sedang (231-246)", "Besar (369-497)"]
CLASS_OPTIONS = [
    {"label": "Semua", "value": "all"},
    {"label": "Lecture", "value": "Lecture"},
    {"label": "Non-lecture", "value": "Non-lecture"},
]
DEFAULTS = {
    "years": [2017, 2018],
    "sizes": SIZE_ORDER,
    "days": DAY_ORDER,
    "ctype": "all",
    "weeks": [1, 13],
}


def _field(label, control, width):
    return dbc.Col(html.Div([html.Div(label, className="filter-label"), control]), xs=12, md=6, lg=width)


def filter_bar():
    return html.Div(
        [
            dbc.Row(
                [
                    _field("Tahun", dcc.Checklist(
                        id="f-year", options=[{"label": " 2017", "value": 2017}, {"label": " 2018", "value": 2018}],
                        value=DEFAULTS["years"], inline=True, className="filter-check",
                        inputClassName="filter-check-input", labelClassName="filter-check-label",
                    ), 2),
                    _field("Ukuran ruang", dcc.Dropdown(
                        id="f-size", options=[{"label": s, "value": s} for s in SIZE_ORDER],
                        value=DEFAULTS["sizes"], multi=True, clearable=False, placeholder="Pilih ukuran ruang",
                    ), 3),
                    _field("Hari", dcc.Dropdown(
                        id="f-day", options=[{"label": DAY_LABEL[d], "value": d} for d in DAY_ORDER],
                        value=DEFAULTS["days"], multi=True, clearable=False, placeholder="Pilih hari",
                    ), 3),
                    _field("Jenis kelas", dcc.RadioItems(
                        id="f-ctype", options=CLASS_OPTIONS, value=DEFAULTS["ctype"], inline=True,
                        className="filter-check", inputClassName="filter-check-input",
                        labelClassName="filter-check-label",
                    ), 2),
                    dbc.Col(html.Button("Reset filter", id="f-reset", n_clicks=0, className="filter-reset"),
                            xs=12, md=6, lg=2, className="d-flex align-items-end"),
                ],
                className="g-3",
            ),
            html.Div(
                [
                    html.Div("Rentang minggu perkuliahan", className="filter-label"),
                    dcc.RangeSlider(
                        id="f-week", min=1, max=13, step=1, value=DEFAULTS["weeks"],
                        marks={w: str(w) for w in range(1, 14)}, allowCross=False,
                    ),
                ],
                className="filter-week",
            ),
            html.Div(id="f-summary", className="filter-summary"),
        ],
        id="unsw-filters",
        className="filter-bar",
    )


def apply(att, years, sizes, days, ctype, weeks):
    years = years or []
    sizes = sizes or []
    days = days or []
    weeks = weeks or DEFAULTS["weeks"]
    out = att[
        att["year"].isin(years)
        & att["room_size"].astype(str).isin(sizes)
        & att["day"].isin(days)
        & att["week"].between(weeks[0], weeks[1])
    ]
    if ctype and ctype != "all":
        out = out[out["lecture"] == ctype]
    return out
