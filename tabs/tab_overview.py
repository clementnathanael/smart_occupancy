"""Tab Gambaran Umum: KPI ringkas dan dua grafik pengantar."""
import plotly.graph_objects as go
from dash import html
import dash_bootstrap_components as dbc

from processing.translations import ROOM_ORDER
from utils.components import page_header, kpi_card, chart_card, chart_row, note
from utils.theme import BLUE, ORANGE, INK, style_fig


def layout(data):
    att, robod = data["att"], data["robod"]
    median_util = att["seat_util"].median()
    weighted_util = att["attendance"].sum() / att["NumSeats"].sum() * 100
    attendance = att["att_rate"].median()
    rooms = robod["room"].nunique()

    # Tren kehadiran rata-rata per minggu (minggu ke-13 2017 dikeluarkan, seperti V3).
    trend = att[~att["week13_flag"]].groupby(["year", "week"], as_index=False)["att_rate"].mean()
    f1 = go.Figure()
    for year, color in [(2017, BLUE), (2018, ORANGE)]:
        g = trend[trend["year"] == year].sort_values("week")
        f1.add_trace(go.Scatter(
            x=g["week"], y=g["att_rate"], mode="lines+markers", name=str(year),
            line=dict(color=color, width=2), marker=dict(size=7, color=color),
            hovertemplate=f"Tahun {year}<br>Minggu %{{x}}<br>Rata-rata kehadiran %{{y:.1f}}%<extra></extra>",
        ))
    style_fig(f1, margin=dict(t=40))
    f1.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom"))
    f1.update_xaxes(title="Minggu perkuliahan", tickmode="array", tickvals=list(range(1, 13)), range=[0.7, 12.3])
    f1.update_yaxes(title="Rata-rata kehadiran (%)", rangemode="tozero")

    # Median utilisasi per ruang; batang horizontal agar label ruang tidak berdesakan di kartu sempit.
    seats = att.groupby("RoomName")["NumSeats"].first().to_dict()
    order = [r for r in ROOM_ORDER if r in seats]
    med = att.groupby("RoomName")["seat_util"].median().reindex(order)
    f2 = go.Figure(go.Bar(
        y=[f"{r} · {int(seats[r])} kursi" for r in order], x=med.values, orientation="h",
        marker=dict(color=BLUE), width=0.6,
        text=[f"{v:.0f}%" for v in med.values], textposition="outside",
        textfont=dict(size=11, color=INK), cliponaxis=False,
        hovertemplate="%{y}<br>Median utilisasi: %{x:.1f}%<extra></extra>",
    ))
    style_fig(f2, margin=dict(l=10, r=40, t=40))
    f2.update_xaxes(title="Median utilisasi kursi (%)", range=[0, 75], dtick=15)
    f2.update_yaxes(autorange="reversed", showgrid=False, automargin=True)

    return html.Div([
        page_header(
            "Gambaran Umum",
            "Pemanfaatan ruang perkuliahan belum tentu sebanding dengan kapasitas ruang yang dialokasikan.",
            eyebrow="Ringkasan",
        ),
        dbc.Row([
            dbc.Col(kpi_card("Median utilisasi kursi", f"{median_util:.1f}%"), xs=6, lg=3),
            dbc.Col(kpi_card("Utilisasi berbobot kapasitas", f"{weighted_util:.1f}%"), xs=6, lg=3),
            dbc.Col(kpi_card("Median tingkat kehadiran", f"{attendance:.1f}%"), xs=6, lg=3),
            dbc.Col(kpi_card("Ruang ROBOD", f"{rooms}"), xs=6, lg=3),
        ], className="g-3 mb-3"),
        chart_row(
            (chart_card(f1, "Tren rata-rata tingkat kehadiran",
                        "Rata-rata kehadiran (% dari enrollment) per minggu perkuliahan"), 7),
            (chart_card(f2, "Median utilisasi kursi per ruang",
                        "Diurutkan dari ruang berkapasitas terkecil ke terbesar."), 5),
        ),
        note("Ringkasan dihitung dari data yang telah dibersihkan mengikuti langkah pada notebook."),
    ])
