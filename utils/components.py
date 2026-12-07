"""Komponen tampilan yang dipakai ulang di semua tab."""
import plotly.graph_objects as go
from dash import html, dcc
import dash_bootstrap_components as dbc

from utils.theme import GRAPH_CONFIG, CHART_H, INK2, style_fig


def num(x, d=1):
    """Format angka Indonesia, contoh 3.168 dan 31,7."""
    return f"{x:,.{d}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def page_header(title, subtitle, eyebrow=None):
    return html.Div(
        [
            html.Div(eyebrow, className="page-eyebrow") if eyebrow else None,
            html.H2(title, className="page-title"),
            html.P(subtitle, className="page-subtitle"),
        ],
        className="page-header",
    )


def kpi_card(label, value, sub=None):
    return html.Div(
        [
            html.Div(str(value), className="kpi-value"),
            html.Div(label, className="kpi-label"),
            html.Div(sub, className="kpi-sub") if sub else None,
        ],
        className="kpi-card",
    )


def kpi_row(cards):
    """Baris KPI. cards berisi hasil kpi_card; lebar kolom dibagi rata."""
    width = max(12 // max(len(cards), 1), 3)
    return dbc.Row([dbc.Col(c, xs=6, lg=width) for c in cards], className="g-3 mb-3")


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


def empty_fig(message="Tidak ada data untuk kombinasi filter ini."):
    fig = go.Figure()
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                       font=dict(size=13, color=INK2))
    style_fig(fig)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def empty_state(message="Tidak ada sesi yang cocok dengan filter. Longgarkan filter atau klik Reset filter."):
    return html.Div(message, className="empty-state")


def story_card(step, question, children):
    """Kartu narasi untuk alur what happened, why, what it means, what to do."""
    return html.Div(
        [
            html.Div(step, className="story-step"),
            html.H3(question, className="story-question"),
            html.Div(children, className="story-body"),
        ],
        className="story-card",
    )


def simple_table(header, rows, className="stat-table"):
    return html.Table(
        [
            html.Thead(html.Tr([html.Th(h) for h in header])),
            html.Tbody([html.Tr([html.Td(c) for c in r]) for r in rows]),
        ],
        className=className,
    )
