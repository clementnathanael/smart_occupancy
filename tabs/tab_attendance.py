"""Tab Kehadiran (RQ2): V3, V6, V7 mengikuti sel visualisasi notebook."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats
from dash import html

from utils.components import num, page_header, chart_card, chart_row, kpi_card, kpi_row, empty_fig, empty_state
from utils.theme import BLUE, ORANGE, INK, INK2, style_fig

WEEK13_N = 37  # jumlah sesi minggu ke-13 2017 seperti tertulis di notebook


def _v3(att):
    """Tren kehadiran mingguan per tahun + CI 95%; minggu ke-13 2017 ditampilkan terpisah."""
    trend = att.loc[~att["week13_flag"]].groupby(["year", "week"])["att_rate"].agg(["mean", "sem", "size"]).reset_index()
    if trend.empty and not att["week13_flag"].any():
        return empty_fig()
    fig = go.Figure()
    for year, color, band in [(2017, BLUE, "rgba(37,125,224,0.15)"), (2018, ORANGE, "rgba(244,114,48,0.15)")]:
        g = trend[trend["year"] == year].sort_values("week")
        if g.empty:
            continue
        ci = 1.96 * g["sem"].fillna(0)
        fig.add_trace(go.Scatter(x=g["week"], y=g["mean"] + ci, mode="lines", line=dict(width=0),
                                 showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=g["week"], y=g["mean"] - ci, mode="lines", line=dict(width=0),
                                 fill="tonexty", fillcolor=band, showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(
            x=g["week"], y=g["mean"], mode="lines+markers", name=str(year),
            line=dict(color=color, width=2), marker=dict(size=7, color=color),
            hovertemplate=f"Tahun {year}<br>Minggu %{{x}}<br>Rata-rata kehadiran %{{y:.1f}}%<extra></extra>",
        ))
    week13 = att.loc[att["week13_flag"], "att_rate"]
    if not week13.empty:
        w13 = week13.mean()
        fig.add_trace(go.Scatter(
            x=[13], y=[w13], mode="markers", showlegend=False,
            marker=dict(size=9, color="white", line=dict(color=BLUE, width=2)),
            hovertemplate=f"Minggu 13 2017<br>Rata-rata kehadiran: %{{y:.1f}}%<br>n = {WEEK13_N} sesi<extra></extra>",
        ))
        fig.add_annotation(x=13, y=w13, text=f"Minggu 13 (n = {WEEK13_N} sesi)<br>tidak dipakai untuk tren",
                           showarrow=True, arrowhead=0, ax=-120, ay=-60,
                           font=dict(size=11, color=INK2), arrowcolor=INK2, arrowwidth=1)
    style_fig(fig, margin=dict(t=32))
    fig.update_layout(legend=dict(title=dict(text="Tahun"), x=0.02, xanchor="left", y=0.04, yanchor="bottom"))
    fig.update_xaxes(title="Minggu perkuliahan", tickmode="array", tickvals=list(range(1, 14)), range=[0.7, 13.5])
    fig.update_yaxes(title="Tingkat kehadiran (% dari enrollment)", range=[35, 85], dtick=10)
    return fig


def _v6(att):
    """Scatter enrollment vs kehadiran + median per kelompok 40 mahasiswa (tanpa regresi). Mengembalikan (fig, rho)."""
    if len(att) < 3 or att["enrollment"].nunique() < 2:
        return empty_fig(), float("nan")
    rho, _ = stats.spearmanr(att["enrollment"], att["att_rate"])
    fig = go.Figure(go.Scatter(
        x=att["enrollment"], y=att["att_rate"], mode="markers", name="Sesi kuliah",
        marker=dict(size=4, color=BLUE, opacity=0.3),
        hovertemplate="Enrollment: %{x}<br>Tingkat kehadiran: %{y:.1f}%<extra></extra>",
    ))
    bins = pd.cut(att["enrollment"], bins=np.arange(0, 520, 40))
    binned = att.groupby(bins, observed=True).agg(x=("enrollment", "median"), y=("att_rate", "median"))
    fig.add_trace(go.Scatter(
        x=binned["x"], y=binned["y"], mode="lines+markers", name="median per kelompok 40 mahasiswa",
        line=dict(color=ORANGE, width=2), marker=dict(size=7, color=ORANGE),
        hovertemplate="Median enrollment: %{x:.0f}<br>Median kehadiran: %{y:.1f}%<extra></extra>",
    ))
    style_fig(fig, margin=dict(t=44))
    fig.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom"))
    fig.update_xaxes(title="Enrollment (mahasiswa terdaftar)")
    fig.update_yaxes(title="Tingkat kehadiran (%)")
    return fig, rho


def _v7(att):
    """Median kehadiran per fakultas (n >= 30), urut naik menurut median."""
    fac = att.groupby("faculty_s")["att_rate"].agg(["median", "size"])
    fac = fac[fac["size"] >= 30].sort_values("median")
    if fac.empty:
        return empty_fig("Tidak ada fakultas dengan minimal 30 sesi untuk filter ini.")
    fig = go.Figure(go.Bar(
        y=fac.index.tolist(), x=fac["median"], orientation="h", marker=dict(color=BLUE), width=0.6,
        text=[f"{num(v, 0)}%  (n = {int(n)})" for v, n in zip(fac["median"], fac["size"])],
        textposition="outside", textfont=dict(size=11, color=INK), cliponaxis=False,
        customdata=np.column_stack([fac["size"].values]),
        hovertemplate="%{y}<br>Median kehadiran: %{x:.1f}%<br>Jumlah sesi: %{customdata[0]}<extra></extra>",
    ))
    style_fig(fig, margin=dict(l=10, r=110, t=16, b=56))
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title="Median tingkat kehadiran (%)", range=[0, 100], dtick=20)
    fig.update_yaxes(title="", showgrid=False, automargin=True)
    return fig


def _early_late(att):
    """Rata-rata kehadiran dua minggu pertama dan dua minggu terakhir yang ada di data terpilih."""
    d = att.loc[~att["week13_flag"]]
    weeks = sorted(d["week"].unique())
    if len(weeks) < 4:
        return None, None
    early = d.loc[d["week"].isin(weeks[:2]), "att_rate"].mean()
    late = d.loc[d["week"].isin(weeks[-2:]), "att_rate"].mean()
    return early, late


def layout(data):
    att = data["att"].copy()
    header = page_header(
        "Kehadiran",
        "Bagaimana tren tingkat kehadiran sepanjang semester dan karakteristik kelas apa yang berkaitan dengan perubahan kehadiran?",
        eyebrow="Pertanyaan analisis 2",
    )
    if att.empty:
        return html.Div([header, empty_state()])
    f6, rho = _v6(att)
    early, late = _early_late(att)
    lec = att.groupby("lecture")["att_rate"].median()
    return html.Div([
        header,
        kpi_row([
            kpi_card("Median tingkat kehadiran", f"{num(att['att_rate'].median(), 1)}%", f"{num(len(att), 0)} sesi"),
            kpi_card("Awal vs akhir periode", f"{num(early, 0)}% ke {num(late, 0)}%" if early is not None else "-",
                     "rata-rata 2 minggu pertama dan terakhir"),
            kpi_card("Median Lecture vs Non-lecture",
                     f"{num(lec.get('Lecture', float('nan')), 0)}% vs {num(lec.get('Non-lecture', float('nan')), 0)}%",
                     "kelas non-lecture umumnya kecil"),
            kpi_card("Spearman enrollment dan kehadiran", f"{num(rho, 2)}" if rho == rho else "-",
                     "negatif berarti kelas besar lebih jarang dihadiri"),
        ]),
        chart_row(
            (chart_card(_v3(att), "Kehadiran cenderung turun sepanjang semester",
                        "Rata-rata kehadiran per minggu dengan pita selang kepercayaan 95%.",
                        tag="V3", note="Minggu ke-13 tahun 2017 ditampilkan terpisah karena hanya berisi sedikit sesi."), 7),
            (chart_card(f6, "Kelas besar memiliki kehadiran lebih rendah",
                        "Hubungan enrollment dengan tingkat kehadiran per sesi.", tag="V6"), 5),
        ),
        chart_row(
            (chart_card(_v7(att), "Kehadiran berbeda antarfakultas",
                        "Median tingkat kehadiran per fakultas; hanya fakultas dengan minimal 30 sesi yang ditampilkan.",
                        tag="V7"), 12),
        ),
    ])
