"""Tab interaktif H3 untuk Smart Occupancy Dashboard Kelompok 7.

Cukup gantikan tabs/tab_optimization.py. Tidak perlu mengedit app.py.
Perhatian: skenario berbasis kehadiran adalah evaluasi retrospektif, bukan
penjadwalan operasional yang aman karena kehadiran aktual baru diketahui kemudian.
"""
from collections import defaultdict
from functools import lru_cache
import math

import pandas as pd
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, callback

from utils.components import page_header, note, kpi_card
from utils.theme import BLUE, ORANGE, style_fig

_DATA = None


def _prepare(att):
    d = att.copy().reset_index(drop=True)
    d["date"] = pd.to_datetime(d["date"], errors="coerce")
    d["start_min"] = pd.to_timedelta(d["start_time"].astype(str), errors="coerce").dt.total_seconds() / 60
    d["end_min"] = pd.to_timedelta(d["end_time"].astype(str), errors="coerce").dt.total_seconds() / 60
    numeric = ["enrollment", "attendance", "NumSeats", "duration_h"]
    for c in numeric:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    valid = (d["date"].notna() & d["start_min"].notna() & d["end_min"].notna()
             & (d["end_min"] > d["start_min"]) & d[numeric].notna().all(axis=1)
             & (d["enrollment"] >= 0) & (d["attendance"] >= 0)
             & (d["NumSeats"] > 0) & (d["duration_h"] > 0))
    return d.loc[valid].copy()


def optimize(att, mode="enrollment", buffer_pct=10):
    d = _prepare(att)
    if mode == "enrollment":
        d["required"] = d["enrollment"].apply(math.ceil).astype(int)
    else:
        d["required"] = (d["attendance"] * (1 + buffer_pct / 100)).apply(math.ceil).astype(int)
    d["required"] = d["required"].clip(lower=1)
    rooms = (d.groupby("RoomName", as_index=False)["NumSeats"].first()
             .sort_values(["NumSeats", "RoomName"]))
    candidates = [(r.RoomName, int(r.NumSeats)) for r in rooms.itertuples(index=False)]
    occupied = defaultdict(list)
    allocations = {}
    ordered = d.sort_values(["date", "required", "start_min"], ascending=[True, False, True])
    for idx, row in ordered.iterrows():
        day = row["date"].date()
        for room, capacity in candidates:
            if capacity < row["required"]:
                continue
            conflict = any(row["start_min"] < end and start < row["end_min"]
                           for start, end in occupied[(day, room)])
            if not conflict:
                allocations[idx] = (room, capacity)
                occupied[(day, room)].append((row["start_min"], row["end_min"]))
                break
    d["new_room"] = d.index.map(lambda i: allocations.get(i, (None, None))[0])
    d["new_capacity"] = d.index.map(lambda i: allocations.get(i, (None, None))[1])
    d["moved"] = d["new_room"].notna() & (d["new_room"] != d["RoomName"])
    d["seat_hours_delta"] = (d["NumSeats"] - d["new_capacity"]) * d["duration_h"]
    return d


def _num(x):
    return f"{x:,.0f}".replace(",", ".")


def _percentage(x):
    return f"{x:.1f}%".replace(".", ",")


def _stats(d):
    allocated = d.dropna(subset=["new_room"])
    if allocated.empty:
        return None
    people_h = (allocated["attendance"] * allocated["duration_h"]).sum()
    old = (allocated["NumSeats"] * allocated["duration_h"]).sum()
    new = (allocated["new_capacity"] * allocated["duration_h"]).sum()
    return dict(total=len(d), allocated=len(allocated), unallocated=len(d)-len(allocated),
                moved=int(allocated["moved"].sum()), old_util=100*people_h/old if old else 0,
                new_util=100*people_h/new if new else 0, saved=old-new,
                old_empty=old-people_h, new_empty=new-people_h)


def _explain(title, description):
    return html.Div([html.Strong(title), html.P(description, className="mb-0")],
                    className="border rounded p-3 bg-light h-100")


def _sample_comparison(d):
    moved = d[d["moved"]].copy()
    if moved.empty:
        return note("Belum ada contoh kelas yang berpindah pada pilihan ini.")
    moved["gain"] = moved["seat_hours_delta"]
    moved = moved.sort_values("gain", ascending=False)
    options = [{"label": f"{r.date:%d/%m/%Y} {r.start_time} | {r.RoomName} → {r.new_room}", "value": str(idx)}
               for idx, r in moved.head(80).iterrows()]
    first = moved.iloc[0]
    return html.Div([
        html.Label("Pilih contoh kelas yang dipindahkan", className="fw-semibold"),
        dcc.Dropdown(id="h3-example-choice", options=options, value=options[0]["value"], clearable=False),
        html.Div(id="h3-example-detail", className="mt-3"),
        dcc.Store(id="h3-example-data", data=[{"id": str(idx), "original": str(r.RoomName),
            "new": str(r.new_room), "capacity": int(r.NumSeats), "new_capacity": int(r.new_capacity),
            "attendance": int(r.attendance), "enrollment": int(r.enrollment),
            "required": int(r.required), "duration": float(r.duration_h)}
            for idx, r in moved.head(80).iterrows()]),
    ])


@callback(Output("h3-example-detail", "children"), Input("h3-example-choice", "value"),
          Input("h3-example-data", "data"))
def _show_example(choice, rows):
    if not choice or not rows:
        return "Tidak ada contoh yang tersedia."
    x = next((r for r in rows if r["id"] == choice), None)
    if not x:
        return "Contoh tidak ditemukan."
    actual = x["attendance"]
    def col(name, capacity, title):
        p = min(100, actual/capacity*100) if capacity else 0
        return dbc.Col(html.Div([
            html.Div(title, className="text-muted small"),
            html.H5(name, className="mt-1"),
            html.Div(f"{_num(actual)} orang hadir dari {_num(capacity)} kursi", className="small"),
            dbc.Progress(value=p, max=100, striped=False, color="info", className="my-2"),
            html.H5(_percentage(actual/capacity*100) if capacity else "—"),
        ], className="border rounded p-3 h-100"), md=6)
    return html.Div([
        dbc.Row([col(x["original"], x["capacity"], "SEBELUM"),
                 col(x["new"], x["new_capacity"], "SESUDAH")], className="g-3"),
        html.P(f"Mahasiswa terdaftar: {_num(x['enrollment'])}; kebutuhan kursi menurut skenario: "
               f"{_num(x['required'])}; durasi: {x['duration']:g} jam.", className="small mt-2"),
        dbc.Alert("Persentase yang meningkat berarti penempatan kursi lebih sesuai; "
                  "bukan bukti penghematan listrik atau bahwa satu ruang dapat ditutup.",
                  color="light", className="mb-0"),
    ])


@callback(Output("h3-results", "children"),
          Input("h3-scenario", "value"), Input("h3-buffer", "value"),
          Input("h3-room-filter", "value"))
def _update_results(mode, buffer_pct, room_filter):
    if _DATA is None:
        return dbc.Alert("Data UNSW belum dimuat.", color="warning")
    buffer_pct = int(buffer_pct or 0)
    # Optimasi tetap dilakukan atas SEMUA kelas untuk menjaga bentrok jadwal.
    # Filter ruang hanya mengubah kelompok sesi yang ditampilkan/dievaluasi.
    d = optimize(_DATA, mode, buffer_pct)
    if room_filter and room_filter != "all":
        d = d.loc[d["RoomName"] == room_filter].copy()
    s = _stats(d)
    if not s:
        return dbc.Alert("Tidak ada sesi yang dapat dialokasikan pada pilihan ini.", color="warning")
    graph = go.Figure()
    graph.add_trace(go.Bar(x=["Alokasi awal", "Setelah simulasi"],
                           y=[s["old_util"], s["new_util"]],
                           marker_color=[ORANGE, BLUE],
                           text=[_percentage(s["old_util"]), _percentage(s["new_util"])],
                           textposition="outside"))
    style_fig(graph)
    graph.update_layout(height=350, margin=dict(l=25, r=25, t=35, b=35), showlegend=False)
    graph.update_yaxes(range=[0, max(100, s["new_util"]+12)], title="Kursi terpakai (%)")
    selected = d[d["new_room"].notna() & d["moved"]].copy()
    selected = selected.sort_values("seat_hours_delta", ascending=False)
    table = html.Div([
        html.H5("Rekomendasi pemindahan kelas"),
        html.P("Contoh 20 perpindahan terbesar menurut pengurangan kapasitas terjadwal. "
               "Perpindahan yang memperbesar kapasitas juga mungkin terjadi karena kendala jadwal.",
               className="text-muted small"),
        dbc.Table([html.Thead(html.Tr([html.Th(t) for t in
           ["Tanggal", "Jam", "Ruang awal", "Ruang baru", "Terdaftar", "Hadir", "Kursi awal → baru"]])),
           html.Tbody([html.Tr([html.Td(f"{r.date:%d/%m/%Y}"), html.Td(str(r.start_time)),
                       html.Td(r.RoomName), html.Td(r.new_room),
                       html.Td(_num(r.enrollment)), html.Td(_num(r.attendance)),
                       html.Td(f"{int(r.NumSeats)} → {int(r.new_capacity)}")])
                       for r in selected.head(20).itertuples()])], bordered=True, hover=True,
                  striped=True, size="sm", responsive=True),
    ]) if not selected.empty else note("Tidak ada kelas yang berpindah ruang pada filter ini.")
    mode_desc = ("Seluruh mahasiswa terdaftar dijadikan kebutuhan kapasitas (lebih aman untuk penjadwalan)."
                 if mode == "enrollment" else
                 f"Menggunakan kehadiran aktual tiap sesi + {buffer_pct}% kursi cadangan. "
                 "HANYA evaluasi retrospektif, tidak aman untuk jadwal mendatang.")
    return html.Div([
        dbc.Alert(mode_desc, color="info" if mode == "enrollment" else "warning"),
        dbc.Row([
            dbc.Col(kpi_card("Kelas mendapat ruangan", f"{_num(s['allocated'])} / {_num(s['total'])}"), xs=6, lg=3),
            dbc.Col(kpi_card("Kelas belum mendapat ruangan", _num(s["unallocated"])), xs=6, lg=3),
            dbc.Col(kpi_card("Kelas direkomendasikan pindah", _num(s["moved"])), xs=6, lg=3),
            dbc.Col(kpi_card("Pengurangan kapasitas terjadwal (kursi-jam)", _num(s["saved"])), xs=6, lg=3),
        ], className="g-3 mb-3"),
        dbc.Row([
            dbc.Col(html.Div([
                html.H5("Apakah keterisian kursi membaik?"),
                dcc.Graph(figure=graph, config={"displayModeBar":False}),
                note("Persentase dihitung pada himpunan sesi yang berhasil dialokasikan, "
                     "baik sebelum maupun sesudah. Ini mencegah perbandingan kelompok yang berbeda."),
            ], className="border rounded p-3 h-100"), lg=6),
            dbc.Col(html.Div([
                html.H5("Apa arti pengurangan kapasitas?"),
                html.P(f"Pada sesi yang berhasil dialokasikan, kapasitas terjadwal berubah sebesar "
                       f"{_num(s['saved'])} kursi-jam. Ini adalah perubahan jumlah kursi yang "
                       "dialokasikan dikalikan durasi kelas, bukan kursi fisik yang dihapus."),
                html.P(f"Kursi-jam tidak terpakai: {_num(s['old_empty'])} sebelum → "
                       f"{_num(s['new_empty'])} sesudah simulasi."),
                html.P(f"{_num(s['unallocated'])} kelas masih belum mendapat alokasi; "
                       "hasil ini belum menjadi rancangan jadwal final."),
                dbc.Alert("Belum bisa disimpulkan berapa listrik, biaya, atau gedung yang dihemat.",
                          color="light"),
            ], className="border rounded p-3 h-100"), lg=6),
        ], className="g-3 mb-3"),
        html.Div([html.H5("Lihat contoh perpindahan secara langsung"),
                  _sample_comparison(d)], className="border rounded p-3 mb-3"),
        html.Div(table, className="border rounded p-3 mb-3"),
        dbc.Alert("Keterbatasan: heuristik best-fit, hanya 9 ruangan; kebutuhan fasilitas khusus, "
                  "aksesibilitas dan preferensi lokasi belum dimodelkan. "
                  "Filter ruang asal TIDAK menjalankan ulang penjadwalan sebagian ruangan.", color="secondary"),
    ])


def layout(data):
    global _DATA
    _DATA = data["att"]
    room_options = [{"label": "Semua ruangan", "value": "all"}]
    room_options += [{"label": x, "value": x} for x in sorted(_DATA["RoomName"].dropna().unique())]
    return html.Div([
        page_header("Simulasi Redistribusi Ruang (H3)",
                    "Ubah asumsi, lihat kelas yang berpindah, dan bandingkan pemanfaatan kursi sebelum–sesudah.",
                    eyebrow="Dukungan Pengambilan Keputusan"),
        dbc.Row([
            dbc.Col([html.Label("Dasar kebutuhan kursi", className="fw-semibold"),
                     dcc.RadioItems(id="h3-scenario", value="enrollment",
                         options=[{"label":" Mahasiswa terdaftar (konservatif)","value":"enrollment"},
                                  {"label":" Kehadiran aktual (retrospektif)","value":"attendance"}],
                         labelStyle={"display":"block", "marginBottom":"7px"})], lg=5),
            dbc.Col([html.Label("Cadangan kursi untuk skenario kehadiran", className="fw-semibold"),
                     dcc.Slider(id="h3-buffer", min=0, max=30, step=5, value=10,
                                marks={v:f"{v}%" for v in [0,10,20,30]},
                                tooltip={"placement":"bottom", "always_visible":False}),
                     html.Div("Slider hanya memengaruhi skenario kehadiran aktual.",
                              className="small text-muted mt-2")], lg=4),
            dbc.Col([html.Label("Filter ruang asal", className="fw-semibold"),
                     dcc.Dropdown(id="h3-room-filter", options=room_options,
                                  value="all", clearable=False)], lg=3),
        ], className="g-3 border rounded p-3 mb-3"),
        dcc.Loading(html.Div(id="h3-results"), type="circle"),
        note("Simulasi ini menggunakan data historis UNSW. Hasilnya bukan bukti bahwa "
             "universitas tidak membutuhkan pembangunan gedung baru."),
    ])
