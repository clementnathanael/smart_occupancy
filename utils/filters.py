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


def field(label, control, width, md=6):
    """Satu kolom filter: label di atas, kontrol dengan tinggi seragam di bawah.
    width bisa angka (dari 12), "auto" (selebar isi), atau True (mengisi sisa ruang)."""
    head = label if not isinstance(label, str) else html.Div(label, className="filter-label")
    return dbc.Col(html.Div([head, html.Div(control, className="filter-control")]), xs=12, md=md, lg=width)


def _checks(cid, options, value):
    return dcc.Checklist(id=cid, options=options, value=value, inline=True, className="filter-check",
                         inputClassName="filter-check-input", labelClassName="filter-check-label")


def control_bar(children, bar_id):
    return html.Div(dbc.Row(children, className="g-3"), id=bar_id, className="filter-bar filter-bar-global")


def filter_bar():
    return control_bar([
        field("Tahun", _checks("f-year", [{"label": str(y), "value": y} for y in DEFAULTS["years"]],
                               DEFAULTS["years"]), "auto"),
        field("Ukuran ruang", dcc.Dropdown(
            id="f-size", options=[{"label": s.split(" ")[0], "value": s} for s in SIZE_ORDER],
            value=DEFAULTS["sizes"], multi=True, clearable=False, searchable=False, placeholder="Pilih ukuran",
            className="filter-dropdown filter-size",
        ), "auto"),
        field("Hari", dcc.Dropdown(
            id="f-day", options=[{"label": DAY_LABEL[d][:3], "value": d} for d in DAY_ORDER],
            value=DEFAULTS["days"], multi=True, clearable=False, searchable=False, placeholder="Pilih hari",
            className="filter-dropdown filter-day",
        ), "auto"),
        field("Jenis kelas", dcc.Dropdown(
            id="f-ctype", options=CLASS_OPTIONS, value=DEFAULTS["ctype"], clearable=False,
            searchable=False, className="filter-dropdown filter-ctype",
        ), "auto"),
        field("Minggu", dcc.RangeSlider(
            id="f-week", min=1, max=13, step=1, value=DEFAULTS["weeks"],
            marks={1: "1", 7: "7", 13: "13"}, allowCross=False,
            tooltip={"placement": "bottom", "always_visible": False},
        ), True),
        field(html.Div(id="f-summary", className="filter-label filter-summary"),
              html.Button("Reset", id="f-reset", n_clicks=0, className="filter-reset"), "auto"),
    ], "unsw-filters")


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
