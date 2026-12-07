"""Palet warna dan gaya grafik bersama (mengikuti notebook), dipakai semua tab."""

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
RED = "#dc3c3d"
MUTED = "#c9ced6"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
SEQ_BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

FONT = "DM Sans, Arial, sans-serif"
CHART_H = 400  # tinggi standar semua grafik agar kartu dalam satu baris sejajar
GRAPH_CONFIG = {"displayModeBar": False, "responsive": True}


def style_fig(fig, height=CHART_H, margin=None):
    """Terapkan gaya notebook: latar putih, grid tipis, tanpa judul (judul ada di kartu HTML)."""
    m = dict(l=64, r=24, t=28, b=56)
    if margin:
        m.update(margin)
    fig.update_layout(
        template="plotly_white", height=height, autosize=True, margin=m,
        font=dict(family=FONT, size=12, color=INK2),
        paper_bgcolor="white", plot_bgcolor="white",
        legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0, font=dict(size=12, color=INK)),
        hoverlabel=dict(font=dict(size=12, family=FONT, color=INK), bgcolor="white", bordercolor="#b8c2d0", align="left"),
    )
    fig.update_xaxes(showline=True, linecolor=AXIS, linewidth=1, showgrid=False, zeroline=False,
                     tickfont=dict(color=INK2, size=11), title_font=dict(color=INK2, size=12),
                     title_standoff=10)
    fig.update_yaxes(showline=True, linecolor=AXIS, linewidth=1, showgrid=True, gridcolor=GRID,
                     gridwidth=1, zeroline=False, tickfont=dict(color=INK2, size=11),
                     title_font=dict(color=INK2, size=12), title_standoff=10)
    return fig
