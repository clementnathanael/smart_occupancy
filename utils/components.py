"""Komponen tampilan yang dipakai ulang di semua tab."""
import plotly.graph_objects as go
from dash import html, dcc
import dash_bootstrap_components as dbc

from utils.theme import GRAPH_CONFIG, CHART_H, INK2, style_fig


def num(x, d=1):
    """Format angka Indonesia, contoh 3.168 dan 31,7."""
    return f"{x:,.{d}f}".replace(",", "#").replace(".", ",").replace("#", ".")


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
    """Satu panel KPI dengan garis pemisah tipis. KPI pertama adalah angka utama halaman."""
    return html.Div(cards, className="kpi-strip")


def graph(fig):
    """dcc.Graph dengan tinggi mengikuti figure, sehingga kartu sejajar rapi."""
    height = fig.layout.height or CHART_H
    return dcc.Graph(figure=fig, config=GRAPH_CONFIG, style={"height": f"{height}px", "width": "100%"})


def chart_card(fig, title, subtitle=None, tag=None, note=None, wide=False):
    """Kartu grafik: label (V1..V9), judul temuan, subjudul penjelasan, grafik, catatan opsional.
    wide: di ponsel grafik bisa digeser ke samping, untuk grafik dengan banyak kategori."""
    head = html.Div(
        [
            html.H3(title, className="chart-card-title"),
            html.P(subtitle, className="chart-card-subtitle") if subtitle else None,
        ],
        className="chart-card-head",
    )
    return html.Div(
        [head, html.Div(graph(fig), className="graph-wide") if wide else graph(fig),
         html.P(note, className="chart-card-note") if note else None],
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


def empty_state(message="Longgarkan filter atau klik Reset untuk menampilkan semua sesi.",
                title="Tidak ada sesi yang cocok dengan filter"):
    return html.Div([html.Div(title, className="state-title"), html.Div(message)], className="state-box")


def error_state():
    return html.Div(
        [
            html.Div("Halaman ini gagal dimuat", className="state-title"),
            html.Div("Ubah filter atau muat ulang halaman. Jika masih terjadi, periksa log server."),
        ],
        className="state-box state-error", role="alert",
    )


def story_card(step, question, children):
    """Satu bagian narasi: pertanyaan dan jawabannya di kiri, bukti angka di kanan."""
    return html.Section(
        [
            html.Div([html.Div(step, className="story-step"), html.H2(question, className="story-question")]),
            html.Div(children, className="story-body"),
        ],
        className="story-card",
    )


def simple_table(header, rows, className="stat-table", numeric=()):
    """Tabel HTML. numeric berisi indeks kolom angka yang dirata-kanankan."""
    cls = ["num" if i in numeric else None for i in range(len(header))]
    return html.Table(
        [
            html.Thead(html.Tr([html.Th(h, className=c) for h, c in zip(header, cls)])),
            html.Tbody([html.Tr([html.Td(v, className=c) for v, c in zip(r, cls)]) for r in rows]),
        ],
        className=className,
    )
