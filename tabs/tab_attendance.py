"""Tab Kehadiran (RQ2): V3, V6, V7 mengikuti sel visualisasi notebook."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats
from dash import html

from utils.components import num, chart_card, chart_row, kpi_card, kpi_row, empty_fig, empty_state
from utils.theme import BLUE, BLUE_BAND, ORANGE, ORANGE_BAND, LEGEND_TOP, INK, INK2, style_fig


def _v3(att):
    """Tren kehadiran mingguan per tahun + CI 95%; minggu ke-13 2017 ditampilkan terpisah."""
    trend = att.loc[~att["week13_flag"]].groupby(["year", "week"])["att_rate"].agg(["mean", "sem", "size"]).reset_index()
    if trend.empty and not att["week13_flag"].any():
        return empty_fig()
    fig = go.Figure()
    for year, color, band in [(2017, BLUE, BLUE_BAND), (2018, ORANGE, ORANGE_BAND)]:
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
            hovertemplate=f"Minggu 13 2017<br>Rata-rata kehadiran: %{{y:.1f}}%<br>n = {len(week13)} sesi<extra></extra>",
        ))
        fig.add_annotation(x=13, y=w13, text=f"Minggu 13 (n = {len(week13)} sesi)<br>tidak dipakai untuk tren",
                           showarrow=True, arrowhead=0, ax=-120, ay=-60,
                           font=dict(size=11, color=INK2), arrowcolor=INK2, arrowwidth=1)
    style_fig(fig, margin=dict(t=40))
    fig.update_layout(legend=LEGEND_TOP)
    fig.update_xaxes(title="Minggu perkuliahan", tickmode="array", tickvals=list(range(1, 14)), range=[0.7, 13.5])
    fig.update_yaxes(title="Kehadiran (% dari enrollment)", ticksuffix="%", range=[35, 85], dtick=10)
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
    style_fig(fig, height=390, margin=dict(t=40))
    fig.update_layout(legend=LEGEND_TOP)
    fig.update_xaxes(title="Enrollment (mahasiswa terdaftar)")
    fig.update_yaxes(title="Tingkat kehadiran", ticksuffix="%")
    return fig, rho


def _v7(att):
    """Median kehadiran per fakultas (n >= 30), urut naik menurut median."""
    fac = att.groupby("faculty_s")["att_rate"].agg(["median", "size"])
    fac = fac[fac["size"] >= 30].sort_values("median")
    if fac.empty:
        return empty_fig("Tidak ada fakultas dengan minimal 30 sesi untuk filter ini.")
    fig = go.Figure(go.Bar(
        y=fac.index.tolist(), x=fac["median"], orientation="h", marker=dict(color=BLUE), width=0.6,
        text=[f"{num(v, 0)}%  (n = {num(n, 0)})" for v, n in zip(fac["median"], fac["size"])],
        textposition="outside", textfont=dict(size=11, color=INK), cliponaxis=False,
        customdata=np.column_stack([fac["size"].values]),
        hovertemplate="%{y}<br>Median kehadiran: %{x:.1f}%<br>Jumlah sesi: %{customdata[0]}<extra></extra>",
    ))
    style_fig(fig, margin=dict(l=10, r=110, t=16, b=56))
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title="Median tingkat kehadiran", range=[0, 100], showticklabels=False)  # nilai ada di label batang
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


def _early_late_card(att):
    """Awal dan akhir dihitung per tahun karena data 2018 berhenti di minggu 6."""
    parts = []
    for year, g in att.groupby("year"):
        early, late = _early_late(g)
        if early is not None:
            parts.append(f"{year}: {num(early, 0)}% ke {num(late, 0)}%")
    basis = "2 minggu pertama dan terakhir"
    if not parts:
        return kpi_card("Awal vs akhir periode", "-", "butuh minimal 4 minggu data")
    return kpi_card("Awal vs akhir periode", parts[0], f"{parts[1]} ({basis})" if len(parts) > 1 else basis)


def _trend_direction(d):
    """Arah tren satu tahun dari korelasi Spearman minggu dan kehadiran per sesi; None jika minggunya kurang dari 4."""
    if d["week"].nunique() < 4 or d["att_rate"].nunique() < 2:
        return None
    rho, p = stats.spearmanr(d["week"], d["att_rate"])
    if p >= 0.05:
        return "tidak menunjukkan tren jelas"
    return "cenderung turun" if rho < 0 else "cenderung naik"


def _v3_title(att):
    """Arah dinilai per tahun karena data 2018 berhenti di minggu 6, sehingga tidak bisa digabung dengan 2017."""
    d = att.loc[~att["week13_flag"]]
    years = {int(y): _trend_direction(g) for y, g in d.groupby("year")}
    known = {y: t for y, t in years.items() if t}
    if not known:
        return "Kehadiran per minggu perkuliahan"
    if len(set(known.values())) > 1:
        return "Kehadiran " + ", ".join(f"{y} {t}" for y, t in known.items())
    trend = next(iter(known.values()))
    if len(known) < len(years):
        return f"Kehadiran {next(iter(known))} {trend}"
    first, last = int(d["week"].min()), int(d["week"].max())
    period = "sepanjang semester" if first == 1 and last == 12 else f"pada minggu {first} sampai {last}"
    return f"Kehadiran {trend} {period}"


def layout(data):
    att = data["att"].copy()
    if att.empty:
        return empty_state()
    f6, rho = _v6(att)
    lec = att.groupby("lecture")["att_rate"].median()
    return html.Div([
        kpi_row([
            kpi_card("Median tingkat kehadiran", f"{num(att['att_rate'].median(), 1)}%", f"{num(len(att), 0)} sesi"),
            _early_late_card(att),
            kpi_card("Spearman enrollment dan kehadiran", f"{num(rho, 2)}" if rho == rho else "-",
                     "negatif berarti kelas besar lebih jarang dihadiri"),
        ]),
        chart_row(
            (chart_card(_v3(att), _v3_title(att),
                        "Pita: selang kepercayaan 95%.",
                        tag="V3"), 7),
            (chart_card(f6, "Kelas besar memiliki kehadiran lebih rendah", tag="V6"), 5),
        ),
        chart_row(
            (chart_card(_v7(att), "Kehadiran berbeda antarfakultas",
                        "Hanya fakultas dengan minimal 30 sesi.",
                        tag="V7"), 12),
        ),
    ])
