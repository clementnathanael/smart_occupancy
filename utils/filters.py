"""Filter global untuk tab berbasis data UNSW (Gambaran Umum, Utilisasi, Kehadiran)."""
from dash import html, dcc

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


def field(label, control, grow=False):
    """Satu kolom filter: label di atas, kontrol dengan tinggi seragam di bawah. grow mengisi sisa ruang."""
    head = html.Div(label, className="filter-label") if isinstance(label, str) else label
    return html.Div([head, html.Div(control, className="filter-control")],
                    className="filter-field grow" if grow else "filter-field")


SEGMENT = dict(inline=True, className="segment", inputClassName="segment-input", labelClassName="segment-item")


def multi_toggle(cid, options, value):
    """Pilihan ganda sebagai deretan tombol: semua opsi terlihat dan cukup satu klik."""
    return dcc.Checklist(id=cid, options=options, value=value, **SEGMENT)


def single_toggle(cid, options, value):
    return dcc.RadioItems(id=cid, options=options, value=value, **SEGMENT)


def control_bar(children, bar_id):
    return html.Div(children, id=bar_id, className="filter-bar")


def filter_bar():
    return control_bar([
        field("Tahun", multi_toggle("f-year", [{"label": str(y), "value": y} for y in DEFAULTS["years"]],
                                    DEFAULTS["years"])),
        field("Ukuran ruang", multi_toggle(
            "f-size", [{"label": s.split(" ")[0], "value": s} for s in SIZE_ORDER], DEFAULTS["sizes"])),
        field("Hari", multi_toggle(
            "f-day", [{"label": DAY_LABEL[d][:3], "value": d} for d in DAY_ORDER], DEFAULTS["days"])),
        field("Jenis kelas", dcc.Dropdown(
            id="f-ctype", options=CLASS_OPTIONS, value=DEFAULTS["ctype"], clearable=False,
            searchable=False, className="filter-dropdown",
        )),
        field("Minggu", dcc.RangeSlider(
            id="f-week", min=1, max=13, step=1, value=DEFAULTS["weeks"],
            marks={1: "1", 7: "7", 13: "13"}, allowCross=False,
            tooltip={"placement": "bottom", "always_visible": False},
        ), grow=True),
        field(html.Div(id="f-summary", className="filter-label filter-summary"),
              html.Button("Reset", id="f-reset", n_clicks=0, className="btn-quiet")),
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
