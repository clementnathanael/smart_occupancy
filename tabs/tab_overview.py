"""Tab Gambaran Umum: KPI ringkas, dua grafik pengantar, dan alur cerita dashboard."""
import plotly.graph_objects as go
from dash import html

from processing.translations import ROOM_ORDER
from utils.components import (num, page_header, kpi_card, kpi_row, chart_card, chart_row, note,
                              empty_fig, empty_state, story_card)
from utils.theme import BLUE, ORANGE, INK, style_fig


def _trend(att):
    trend = att[~att["week13_flag"]].groupby(["year", "week"], as_index=False)["att_rate"].mean()
    if trend.empty:
        return empty_fig()
    fig = go.Figure()
    for year, color in [(2017, BLUE), (2018, ORANGE)]:
        g = trend[trend["year"] == year].sort_values("week")
        if g.empty:
            continue
        fig.add_trace(go.Scatter(
            x=g["week"], y=g["att_rate"], mode="lines+markers", name=str(year),
            line=dict(color=color, width=2), marker=dict(size=7, color=color),
            hovertemplate=f"Tahun {year}<br>Minggu %{{x}}<br>Rata-rata kehadiran %{{y:.1f}}%<extra></extra>",
        ))
    style_fig(fig, margin=dict(t=40))
    fig.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom"))
    fig.update_xaxes(title="Minggu perkuliahan", tickmode="array", tickvals=list(range(1, 13)), range=[0.7, 12.3])
    fig.update_yaxes(title="Rata-rata kehadiran (%)", rangemode="tozero")
    return fig


def _rooms(att):
    seats = att.groupby("RoomName")["NumSeats"].first().to_dict()
    order = [r for r in ROOM_ORDER if r in seats]
    if not order:
        return empty_fig()
    med = att.groupby("RoomName")["seat_util"].median().reindex(order)
    fig = go.Figure(go.Bar(
        y=[f"{r} ({int(seats[r])} kursi)" for r in order], x=med.values, orientation="h",
        marker=dict(color=BLUE), width=0.6,
        text=[f"{v:.0f}%" for v in med.values], textposition="outside",
        textfont=dict(size=11, color=INK), cliponaxis=False,
        hovertemplate="%{y}<br>Median utilisasi: %{x:.1f}%<extra></extra>",
    ))
    style_fig(fig, margin=dict(l=10, r=40, t=40))
    fig.update_xaxes(title="Median utilisasi kursi (%)", range=[0, 75], dtick=15)
    fig.update_yaxes(autorange="reversed", showgrid=False, automargin=True)
    return fig


def _story():
    return chart_row(
        (story_card("1. Apa yang terjadi?", "Kursi ruang kuliah lebih sering kosong daripada terisi",
                    "Lihat tab Utilisasi Ruang dan Kehadiran."), 3),
        (story_card("2. Mengapa terjadi?", "Kelas besar ditempatkan di ruang besar, tetapi kehadirannya rendah",
                    "Lihat hasil uji statistik di tab Temuan & Rekomendasi."), 3),
        (story_card("3. Apa artinya?", "Kapasitas bisa dibebaskan tanpa membangun ruang baru",
                    "Coba sendiri di tab Skenario Realokasi."), 3),
        (story_card("4. Apa yang harus dilakukan?", "Alokasi ruang berbasis kehadiran dan pemantauan okupansi",
                    "Rincian rekomendasi ada di tab Temuan & Rekomendasi."), 3),
    )


def layout(data):
    att = data["att"]
    header = page_header(
        "Gambaran Umum",
        "Pemanfaatan ruang perkuliahan belum tentu sebanding dengan kapasitas ruang yang dialokasikan. "
        "Gunakan filter di atas untuk melihat kelompok ruang, hari, atau minggu tertentu.",
        eyebrow="Ringkasan",
    )
    if att.empty:
        return html.Div([header, empty_state()])

    median_util = att["seat_util"].median()
    weighted_util = att["attendance"].sum() / att["NumSeats"].sum() * 100
    low_share = (att["seat_util"] < 30).mean() * 100
    attendance = att["att_rate"].median()

    return html.Div([
        header,
        kpi_row([
            kpi_card("Median utilisasi kursi", f"{num(median_util, 1)}%", f"dari {num(len(att), 0)} sesi"),
            kpi_card("Utilisasi berbobot kapasitas", f"{num(weighted_util, 1)}%", "total hadir dibagi total kursi"),
            kpi_card("Sesi terisi kurang dari 30%", f"{num(low_share, 1)}%", "porsi dari seluruh sesi terpilih"),
            kpi_card("Median tingkat kehadiran", f"{num(attendance, 1)}%", "hadir dibagi enrollment"),
        ]),
        _story(),
        chart_row(
            (chart_card(_trend(att), "Tren rata-rata tingkat kehadiran",
                        "Rata-rata kehadiran (% dari enrollment) per minggu perkuliahan."), 7),
            (chart_card(_rooms(att), "Median utilisasi kursi per ruang",
                        "Diurutkan dari ruang berkapasitas terkecil ke terbesar."), 5),
        ),
        note("Ringkasan dihitung dari data yang telah dibersihkan mengikuti langkah pada notebook."),
    ])
