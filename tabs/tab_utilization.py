"""Tab Utilisasi Ruang (RQ1): V1, V2, V4, V5 mengikuti sel visualisasi notebook."""
import numpy as np
import plotly.graph_objects as go
from dash import html

from processing.translations import DAY_ORDER, DAY_LABEL, ROOM_ORDER
from utils.components import num, chart_card, chart_row, kpi_card, kpi_row, empty_fig, empty_state
from utils.theme import MUTED, BLUE, RED, INK, INK2, SEQ_BLUE, style_fig

SIZE_ORDER = ["Kecil (35-110)", "Sedang (231-246)", "Besar (369-497)"]


def _v1(att):
    """Median utilisasi per ruang, urut kapasitas, dengan garis median semua sesi."""
    room_order = [r for r in ROOM_ORDER if r in set(att["RoomName"].dropna())]
    if not room_order:
        return empty_fig()
    seats = att.groupby("RoomName")["NumSeats"].first().to_dict()
    med = att.groupby("RoomName")["seat_util"].median().reindex(room_order)
    overall = att["seat_util"].median()
    fig = go.Figure(go.Bar(
        x=[f"{r}<br>{int(seats[r])} kursi" for r in room_order], y=med.values,
        marker=dict(color=[BLUE if seats[r] >= 369 else MUTED for r in room_order], line=dict(width=0)), width=0.6,
        text=[f"{v:.0f}%" for v in med.values], textposition="inside",
        # Label di dasar batang supaya tidak bertabrakan dengan garis median.
        insidetextanchor="start", textangle=0,
        textfont=dict(size=12, color=["white" if seats[r] >= 369 else INK for r in room_order]),
        hovertemplate="%{x}<br>Median utilisasi: %{y:.1f}%<extra></extra>",
    ))
    fig.add_hline(y=overall, line_color=INK2, line_dash="dash", line_width=1)
    fig.add_annotation(x=0.99, xref="paper", y=overall, yref="y", yanchor="bottom",
                       text=f"median semua sesi {num(overall, 1)}%", showarrow=False,
                       xanchor="right", font=dict(size=11, color=INK2))
    style_fig(fig, height=400, margin=dict(t=12, b=84))
    fig.update_layout(showlegend=False)
    fig.update_yaxes(title="Median utilisasi kursi", ticksuffix="%", range=[0, 75], dtick=15)
    # Nama ruang dipecah per baris supaya sembilan label tidak bertumpuk.
    fig.update_xaxes(
        title="Ruang dan jumlah kursi", tickangle=0, tickmode="array", tickvals=list(range(len(room_order))),
        ticktext=[f"{r.replace(' ', '<br>').replace('Th', '<br>Th')}<br>{int(seats[r])}" for r in room_order],
    )
    return fig


def _v2(att):
    """Heatmap rata-rata utilisasi hari x jam; sel dengan n < 5 dikosongkan."""
    mean = att.pivot_table(index="hour", columns="day", values="seat_util", aggfunc="mean").reindex(columns=DAY_ORDER)
    n = att.pivot_table(index="hour", columns="day", values="seat_util", aggfunc="size").reindex(columns=DAY_ORDER)
    masked = mean.where(n >= 5).dropna(how="all").dropna(axis=1, how="all")
    if masked.empty:
        return empty_fig("Tidak ada slot dengan minimal 5 sesi untuk filter ini.")
    xlabels = [DAY_LABEL[d] for d in masked.columns]
    ylabels = masked.index.astype(str).tolist()
    zmin, zmax = float(np.nanmin(masked.values)), float(np.nanmax(masked.values))
    fig = go.Figure(go.Heatmap(
        z=masked.values, x=xlabels, y=ylabels,
        colorscale=[[i / (len(SEQ_BLUE) - 1), c] for i, c in enumerate(SEQ_BLUE)],
        showscale=False,  # setiap sel sudah berlabel angka
        xgap=2, ygap=2, hoverongaps=False,
        hovertemplate="%{x}<br>Jam mulai %{y}<br>%{z:.0f}%<extra></extra>",
    ))
    for yi, row in enumerate(masked.values):
        for xi, value in enumerate(row):
            if np.isfinite(value):
                # Teks putih di sel gelap supaya tetap terbaca menurut posisinya di skala warna.
                fig.add_annotation(x=xlabels[xi], y=ylabels[yi], text=f"{value:.0f}", showarrow=False,
                                   font=dict(size=11, color="white" if value - zmin > 0.6 * (zmax - zmin) else INK))
    style_fig(fig, margin=dict(r=4, t=8, b=28))
    fig.update_xaxes(title="", showgrid=False, showline=False, side="bottom")
    fig.update_yaxes(title="Jam mulai", autorange="reversed", showgrid=False, showline=False, type="category")
    return fig


def _v4(att):
    """Box plot utilisasi menurut ukuran ruang, dengan n per kelompok dan garis kapasitas 100%."""
    fig = go.Figure()
    for i, (cat, color) in enumerate(zip(SIZE_ORDER, [MUTED, MUTED, BLUE])):
        vals = att.loc[att["room_size"].astype(str) == cat, "seat_util"].dropna()
        if vals.empty:
            continue
        fig.add_trace(go.Box(
            y=vals, x=[cat] * len(vals), name=cat, marker_color=color, line=dict(color=color),
            fillcolor=color, opacity=0.82, width=0.5, boxpoints="outliers", whiskerwidth=0.5,
            hoverinfo="skip",
        ))
        m = float(vals.median())
        q1, q3 = vals.quantile([0.25, 0.75])
        tip = (f"<b>Ruang {cat.lower()} kursi</b><br>"
               f"Median utilisasi {num(m, 1)}%<br>"
               f"Separuh sesi terisi {num(q1, 0)}% sampai {num(q3, 0)}%<br>"
               f"{num((vals < 30).mean() * 100, 0)}% sesi terisi kurang dari 30%<br>"
               f"{num(len(vals), 0)} sesi")
        fig.add_trace(go.Scatter(
            x=[cat], y=[m], mode="markers", marker=dict(size=60, color="rgba(0,0,0,0)"),
            hovertemplate=tip + "<extra></extra>", showlegend=False,
        ))
        fig.add_shape(type="line", xref="x", yref="y", x0=i - 0.20, x1=i + 0.20, y0=m, y1=m,
                      line=dict(color="white", width=2))
        fig.add_annotation(x=cat, y=-9, yref="y", text=f"n = {num(len(vals), 0)}", showarrow=False,
                           font=dict(size=11, color=INK2))
    fig.add_hline(y=100, line_color=RED, line_dash="dash", line_width=1)
    fig.add_annotation(x=0.98, xref="paper", y=104, yref="y", text="kapasitas penuh", showarrow=False,
                       xanchor="right", font=dict(size=11, color=RED))
    style_fig(fig, margin=dict(t=32, b=48))
    fig.update_layout(showlegend=False, boxmode="group")
    fig.update_yaxes(title="Utilisasi kursi", ticksuffix="%", range=[-14, 122], dtick=20)
    fig.update_xaxes(title="", categoryorder="array", categoryarray=SIZE_ORDER, tickangle=0,
                     tickmode="array", tickvals=SIZE_ORDER, ticktext=[s.replace(" ", "<br>") for s in SIZE_ORDER])
    return fig


def _v4_insight(att):
    med = att.groupby(att["room_size"].astype(str))["seat_util"].median()
    small, big = med.get(SIZE_ORDER[0]), med.get(SIZE_ORDER[2])
    if small is None or big is None or small != small or big != big:
        return "Arahkan kursor ke kotak untuk melihat ringkasan tiap ukuran ruang."
    return (f"Median utilisasi ruang kecil {num(small, 0)}%, sedangkan ruang besar hanya {num(big, 0)}%. "
            "Kelas di ruang besar jarang memenuhi kapasitasnya, sehingga ruang ini paling berpotensi direalokasi.")


def _v5(att):
    """Histogram dengan bin tetap 5 poin persentase, garis median dan garis kapasitas 100%."""
    median = att["seat_util"].median()
    fig = go.Figure(go.Histogram(
        x=att["seat_util"], xbins=dict(start=0, end=120, size=5),
        marker=dict(color=BLUE, line=dict(color="white", width=1.5)),
        hovertemplate="Rentang utilisasi: %{x}<br>Jumlah sesi: %{y}<extra></extra>",
    ))
    fig.add_vline(x=median, line_color=INK, line_width=1.2)
    fig.add_annotation(x=median + 1.5, xref="x", y=0.92, yref="paper", text=f"median {num(median, 1)}%",
                       showarrow=False, xanchor="left", font=dict(size=11, color=INK))
    fig.add_vline(x=100, line_color=RED, line_dash="dash", line_width=1)
    fig.add_annotation(x=99, xref="x", y=0.80, yref="paper", text="kapasitas penuh",
                       showarrow=False, xanchor="right", font=dict(size=11, color=RED))
    style_fig(fig, height=420)
    fig.update_layout(bargap=0, showlegend=False)
    fig.update_xaxes(title="Utilisasi kursi per sesi", ticksuffix="%", range=[0, 120], dtick=20)
    fig.update_yaxes(title="Jumlah sesi")
    return fig


def layout(data):
    att = data["att"].copy()
    if att.empty:
        return empty_state()
    sizes = att.groupby(att["room_size"].astype(str))["seat_util"].median()
    big = sizes.get("Besar (369-497)")
    small = sizes.get("Kecil (35-110)")
    over = int((att["seat_util"] > 100).sum())
    return html.Div([
        kpi_row([
            kpi_card("Median utilisasi kursi", f"{num(att['seat_util'].median(), 1)}%", f"{num(len(att), 0)} sesi"),
            kpi_card("Median ruang kecil vs besar",
                     f"{num(small, 0) if small == small and small is not None else '-'}% vs {num(big, 0) if big == big and big is not None else '-'}%",
                     "35 sampai 110 kursi dan 369 sampai 497 kursi"),
            kpi_card("Sesi melebihi kapasitas", f"{over}", "kehadiran di atas jumlah kursi"),
        ]),
        chart_row(
            (chart_card(_v1(att), "Ruang besar paling jarang terisi",
                        "Median utilisasi kursi per ruang. Median dipakai karena distribusi utilisasi menceng ke kanan.",
                        tag="V1", wide=True), 7),
            (chart_card(_v2(att), "Slot 17.00 dan 18.00 paling padat, siang hari cenderung sepi",
                        "Rata-rata utilisasi kursi (%) per hari dan jam mulai.",
                        tag="V2", note="Sel dengan kurang dari 5 sesi dikosongkan agar tidak menyesatkan."), 5),
        ),
        chart_row(
            (chart_card(_v4(att), "Semakin besar ruang, semakin rendah keterisiannya",
                        "Garis putih adalah median. Kotak berisi separuh sesi yang berada di tengah, jadi makin rendah kotaknya makin banyak kursi kosong.",
                        tag="V4", note=_v4_insight(att)), 6),
            (chart_card(_v5(att), "Sebagian besar sesi mengisi kurang dari separuh kursi",
                        "Distribusi utilisasi kursi seluruh sesi, bin 5 poin persentase.",
                        tag="V5"), 6),
        ),
    ])
