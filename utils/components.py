"""Komponen tampilan yang dipakai ulang di semua tab."""
from dash import html, dcc
import dash_bootstrap_components as dbc

from utils.theme import GRAPH_CONFIG, CHART_H


def page_header(title, subtitle, eyebrow=None):
    return html.Div(
        [
            html.Div(eyebrow, className="page-eyebrow") if eyebrow else None,
            html.H2(title, className="page-title"),
            html.P(subtitle, className="page-subtitle"),
        ],
        className="page-header",
    )


def kpi_card(label, value):
    return html.Div(
        [html.Div(str(value), className="kpi-value"), html.Div(label, className="kpi-label")],
        className="kpi-card",
    )


def graph(fig):
    """dcc.Graph dengan tinggi mengikuti figure, sehingga kartu sejajar rapi."""
    height = fig.layout.height or CHART_H
    return dcc.Graph(figure=fig, config=GRAPH_CONFIG, style={"height": f"{height}px", "width": "100%"})


def chart_card(fig, title, subtitle=None, tag=None, note=None):
    """Kartu grafik: label (V1..V9), judul temuan, subjudul penjelasan, grafik, catatan opsional."""
    head = html.Div(
        [
            html.Span(tag, className="chart-tag") if tag else None,
            html.H3(title, className="chart-card-title"),
            html.P(subtitle, className="chart-card-subtitle") if subtitle else None,
        ],
        className="chart-card-head",
    )
    return html.Div(
        [head, graph(fig), html.P(note, className="chart-card-note") if note else None],
        className="chart-card",
    )


def chart_row(*cells):
    """Satu baris grafik. Tiap sel berupa (komponen, lebar_kolom_dari_12); di layar kecil menumpuk."""
    return dbc.Row([dbc.Col(c, xs=12, lg=w) for c, w in cells], className="g-3 mb-3")


def note(text):
    return html.P(text, className="note")
