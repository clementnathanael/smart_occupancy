"""Palet warna dan gaya grafik bersama, dipakai semua tab.

Aturan warna: BLUE untuk data utama atau yang disorot, MUTED untuk pembanding,
ORANGE hanya untuk seri kedua, RED hanya untuk batas kapasitas.
Nilai hex di sini sama dengan variabel di assets/style.css.
"""
import plotly.graph_objects as go

BLUE, ORANGE = "#1f6f9f", "#c96f2e"
BLUE_BAND, ORANGE_BAND = "rgba(31,111,159,0.13)", "rgba(201,111,46,0.13)"
RED = "#b4443c"
MUTED = "#b4bec8"
INK, INK2, GRID, AXIS = "#1b2733", "#566372", "#e9edf0", "#c5cdd5"
SEQ_BLUE = ["#e6f0f5", "#c4dce8", "#97c0d6", "#649fbf", "#377fa8", "#1d6289", "#12455f"]

FONT = "Subscript, Inter, -apple-system, Segoe UI, Arial, sans-serif"
CHART_H = 360  # tinggi standar semua grafik agar kartu dalam satu baris sejajar
GRAPH_CONFIG = {"displayModeBar": False, "responsive": True}
LEGEND_TOP = dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom", traceorder="normal")

# Font judul sumbu ditaruh di template supaya tidak hilang saat tab memanggil update_xaxes(title=...).
_AXIS = dict(
    ticks="", showline=True, linecolor=AXIS, linewidth=1, zeroline=False, gridcolor=GRID, gridwidth=1,
    tickfont=dict(color=INK2, size=11), title=dict(font=dict(color=INK2, size=11.5), standoff=10),
)
TEMPLATE = go.layout.Template(layout=dict(
    font=dict(family=FONT, size=12, color=INK2),
    paper_bgcolor="white", plot_bgcolor="white",
    xaxis={**_AXIS, "showgrid": False},
    yaxis={**_AXIS, "showgrid": True, "showline": False},
    legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0, font=dict(size=12, color=INK)),
    hoverlabel=dict(font=dict(size=12, family=FONT, color=INK), bgcolor="white", bordercolor=AXIS, align="left"),
))


def style_fig(fig, height=CHART_H, margin=None):
    """Terapkan gaya bersama: latar putih, grid tipis, tanpa judul (judul ada di kartu HTML)."""
    m = dict(l=56, r=16, t=20, b=48)
    if margin:
        m.update(margin)
    # separators: koma untuk desimal dan titik untuk ribuan, sama dengan angka di KPI.
    fig.update_layout(template=TEMPLATE, height=height, autosize=True, margin=m, separators=",.")
    return fig
