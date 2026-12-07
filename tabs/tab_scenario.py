"""Tab Skenario Realokasi (RQ3, Tahap 6): simulasi redistribusi kelas yang bisa diatur pengguna."""
import plotly.graph_objects as go
from dash import html, dcc
import pandas as pd
import dash_bootstrap_components as dbc

from processing import simulation
from processing.translations import ROOM_ORDER
from utils.filters import control_bar, field
from utils.components import num, page_header, chart_card, chart_row, note, kpi_card, kpi_row, simple_table
from utils.theme import BLUE, ORANGE, INK2, style_fig

SCENARIO_OPTIONS = [
    {"label": "A. Enrollment maksimum", "value": "A"},
    {"label": "B. Kehadiran puncak", "value": "B"},
]


def _fmt(x, d=0):
    return f"{x:,.{d}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def controls():
    return control_bar([
        field("Dasar kebutuhan kursi", dcc.RadioItems(
            id="s-scenario", options=SCENARIO_OPTIONS, value="B", inline=True, className="filter-check",
            inputClassName="filter-check-input", labelClassName="filter-check-label"), 6, md=12),
        field("Cadangan kapasitas di atas kebutuhan (10% berarti 100 orang butuh ruang minimal 110 kursi)", dcc.Slider(
            id="s-buffer", min=0, max=50, step=5, value=10,
            marks={v: f"{v}%" for v in range(0, 55, 10)}), 6, md=12),
    ], "scenario-filters")


def layout(sim_base, scenario, buffer_pct):
    return html.Div([
        page_header(
            "Skenario Realokasi",
            "Seberapa besar kapasitas yang dapat dibebaskan jika setiap kelas dipindah ke ruang terkecil yang muat, "
            "tanpa bentrok jadwal dan tanpa melebihi kapasitas?",
            eyebrow="Pertanyaan analisis 3",
        ),
        body(sim_base, scenario, buffer_pct),
    ])


DAY_ID = {"mon": "Senin", "tue": "Selasa", "wed": "Rabu", "thu": "Kamis", "fri": "Jumat"}


def _moves(sessions):
    """Ringkas perpindahan per kelas mingguan (satu kelas memakai satu ruang untuk seluruh minggunya)."""
    m = sessions[sessions["final_room"] != sessions["RoomName"]].copy()
    if m.empty:
        return m
    m["freed"] = (m["NumSeats"] - m["final_seats"]) * m["duration_h"]
    g = m.groupby(["year", "day", "start_time", "end_time", "RoomName", "final_room"], as_index=False).agg(
        school=("school", "first"), seats=("NumSeats", "first"), new_seats=("final_seats", "first"),
        enrollment=("enrollment", "max"), peak=("attendance", "max"), sessions=("attendance", "size"),
        util=("seat_util", "mean"), new_util=("new_util", "mean"), freed=("freed", "sum"),
    )
    g["label"] = (g["year"].astype(str) + " " + g["day"].map(DAY_ID) + " " + g["start_time"].str[:5] + " | "
                  + g["RoomName"] + " ke " + g["final_room"])
    return g.sort_values("freed", ascending=False).reset_index(drop=True)


def _moves_table(moves):
    rows = [
        [f"{r.year} {DAY_ID[r.day]} {r.start_time[:5]} sampai {r.end_time[:5]}", r.school,
         f"{r.RoomName} ({r.seats}) ke {r.final_room} ({r.new_seats})", num(r.enrollment, 0), num(r.peak, 0),
         f"{num(r.util, 0)}% ke {num(r.new_util, 0)}%", num(r.freed, 0)]
        for r in moves.head(15).itertuples()
    ]
    return simple_table(["Kelas mingguan", "School", "Ruang awal ke baru (kursi)", "Enrollment", "Hadir puncak",
                         "Utilisasi rata-rata", "Kursi × jam dilepas"], rows)


def example_detail(rows, choice):
    x = next((r for r in rows or [] if r["label"] == choice), None)
    if x is None:
        return html.Div("Pilih salah satu kelas.", className="filter-hint")

    def side(title, room, seats, util):
        return dbc.Col(html.Div([
            html.Div(title, className="filter-label"),
            html.Div(f"{room}, {seats} kursi", className="example-room"),
            dbc.Progress(value=min(util, 100), className="example-bar"),
            html.Div(f"Utilisasi rata-rata {num(util, 1)}%", className="kpi-sub"),
        ], className="example-side"), xs=12, md=6)

    return html.Div([
        dbc.Row([side("Sebelum", x["RoomName"], x["seats"], x["util"]),
                 side("Sesudah", x["final_room"], x["new_seats"], x["new_util"])], className="g-3"),
        html.P(f"{x['school']}. Enrollment {num(x['enrollment'], 0)} mahasiswa, kehadiran puncak {num(x['peak'], 0)} orang "
               f"dari {x['sessions']} sesi tercatat. Perpindahan ini melepas {num(x['freed'], 0)} kursi × jam.",
               className="filter-hint mt-2"),
    ])


def _hours_fig(hours, rooms):
    order = [r for r in ROOM_ORDER if r in hours.index]
    labels = [f"{r} ({int(rooms[r])} kursi)" for r in order]
    fig = go.Figure()
    for col, name, color in [("sebelum", "Aktual", "#9c9c9c"), ("sesudah", "Skenario", BLUE)]:
        fig.add_trace(go.Bar(
            y=labels, x=hours.loc[order, col], name=name, orientation="h", marker=dict(color=color),
            hovertemplate="%{y}<br>" + name + ": %{x:.1f} jam<extra></extra>",
        ))
    style_fig(fig, height=420, margin=dict(l=10, t=44))
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.05,
                      legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom"))
    fig.update_xaxes(title="Total jam pemakaian dalam periode data", rangemode="tozero")
    fig.update_yaxes(autorange="reversed", showgrid=False, automargin=True)
    return fig


def _util_fig(sessions):
    fig = go.Figure()
    for col, name, color in [("seat_util", "Aktual", "#9c9c9c"), ("new_util", "Skenario", BLUE)]:
        vals = sessions[col].dropna()
        fig.add_trace(go.Box(
            x=vals, name=name, marker_color=color, line=dict(color=color), boxpoints=False, hoverinfo="skip",
        ))
        q1, m, q3 = vals.quantile([0.25, 0.5, 0.75])
        tip = (f"<b>{name}</b><br>Median utilisasi {num(m, 1)}%<br>"
               f"Separuh sesi terisi {num(q1, 0)}% sampai {num(q3, 0)}%<br>"
               f"{num((vals < 30).mean() * 100, 0)}% sesi terisi kurang dari 30%")
        fig.add_trace(go.Scatter(
            x=[m], y=[name], mode="markers", marker=dict(size=60, color="rgba(0,0,0,0)"),
            hovertemplate=tip + "<extra></extra>", showlegend=False,
        ))
    fig.add_vline(x=100, line_color="#dc3c3d", line_dash="dash", line_width=1)
    style_fig(fig, height=420, margin=dict(t=28))
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title="Utilisasi kursi per sesi (%)", range=[0, 125], showgrid=True)
    fig.update_yaxes(showgrid=False, autorange="reversed")
    return fig


def body(sim_base, scenario, buffer_pct):
    att_prepared, slots, rooms = sim_base
    r = simulation.run(att_prepared, slots, rooms, scenario, buffer_pct or 0)
    freed_big = r["jam_ruang_besar_sebelum"] - r["jam_ruang_besar_sesudah"]
    basis = "enrollment maksimum" if scenario == "A" else "kehadiran puncak"
    return html.Div([
        kpi_row([
            kpi_card("Penurunan kursi kosong × jam", f"{num(r['penurunan_kursi_kosong_pct'], 1)}%",
                     f"{_fmt(r['kursi_kosong_jam_sebelum'])} menjadi {_fmt(r['kursi_kosong_jam_sesudah'])}"),
            kpi_card("Jam ruang besar dibebaskan", f"{_fmt(freed_big)} jam",
                     f"dari {_fmt(r['jam_ruang_besar_sebelum'])} jam di 3 ruang 369 sampai 497 kursi"),
            kpi_card("Median utilisasi kursi", f"{num(r['median_util_sebelum'], 1)}% ke {num(r['median_util_sesudah'], 1)}%",
                     "sebelum dan sesudah realokasi"),
            kpi_card("Kelas dipindah", f"{r['dipindah']} dari {r['kelas_mingguan']}",
                     f"{r['tidak_teralokasi']} kelas perlu penanganan manual"),
        ]),
        kpi_row([
            kpi_card("Bentrok jadwal setelah realokasi", f"{r['bentrok_sesudah']}", "dicek per tahun, hari, jam, dan minggu"),
            kpi_card("Sesi melebihi kapasitas", f"{r['melebihi_kapasitas_sebelum']} ke {r['melebihi_kapasitas_sesudah']}",
                     "kehadiran aktual di atas jumlah kursi"),
            kpi_card("Sesi pindah ke ruang lebih kecil", _fmt(r["sesi_turun_ruang"]), "ruang besar dilepas"),
            kpi_card("Sesi pindah ke ruang lebih besar", _fmt(r["sesi_naik_ruang"]), "karena ruang kecil sudah terisi"),
        ]),
        chart_row(
            (chart_card(_hours_fig(r["hours_by_room"], rooms), "Beban jam pindah dari ruang besar ke ruang kecil dan sedang",
                        f"Total jam pemakaian tiap ruang sebelum dan sesudah realokasi berbasis {basis} + {buffer_pct}%.",
                        tag="V10"), 7),
            (chart_card(_util_fig(r["sessions"]), "Utilisasi per sesi naik setelah realokasi",
                        "Sebaran utilisasi kursi per sesi. Garis merah menandai kapasitas penuh.",
                        tag="V11"), 5),
        ),
        _moves_section(r["sessions"]),
        note("Asumsi simulasi. Setiap kelas mingguan memakai satu ruang untuk seluruh minggunya, kelas diproses dari kebutuhan kursi terbesar "
             "(best-fit decreasing), dan kebutuhan fasilitas khusus serta jarak antargedung belum diperhitungkan. Skenario B memakai kehadiran "
             "puncak yang baru diketahui setelah semester selesai, sehingga penerapannya membutuhkan prediksi kehadiran dan cadangan kapasitas. Kursi × jam yang dilepas adalah kapasitas terjadwal, "
             "bukan bukti langsung penghematan listrik, biaya, atau gedung yang bisa ditutup."),
    ])


def _moves_section(sessions):
    moves = _moves(sessions)
    if moves.empty:
        return html.Div()
    top = moves.head(80)
    store = top[["label", "year", "day", "school", "RoomName", "final_room", "seats", "new_seats",
                 "enrollment", "peak", "sessions", "util", "new_util", "freed"]].to_dict("records")
    for rec in store:
        for k, v in rec.items():
            if hasattr(v, "item"):
                rec[k] = v.item()
    return dbc.Row([
        dbc.Col(html.Div([
            html.H3("Contoh perpindahan kelas", className="chart-card-title"),
            html.P("Pilih satu kelas mingguan untuk membandingkan ruang dan utilisasinya sebelum dan sesudah realokasi.",
                   className="chart-card-subtitle mb-2"),
            dcc.Dropdown(id="s-example", options=[r["label"] for r in store], value=store[0]["label"], clearable=False),
            dcc.Store(id="s-example-data", data=store),
            html.Div(id="s-example-detail", className="mt-3"),
        ], className="chart-card"), xs=12, lg=5),
        dbc.Col(html.Div([
            html.H3("15 perpindahan dengan kursi × jam terbesar", className="chart-card-title"),
            html.P(f"Dari {len(moves)} kelas mingguan yang dipindah. Setiap kelas tetap di satu ruang untuk seluruh minggunya.",
                   className="chart-card-subtitle mb-2"),
            html.Div(_moves_table(moves), className="table-scroll"),
        ], className="chart-card"), xs=12, lg=7),
    ], className="g-3 mb-3")
