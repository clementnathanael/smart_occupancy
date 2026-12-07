"""Simulasi redistribusi ruang (Tahap 6), diporting dari bagian 5 notebook.

Setiap kelas mingguan (tahun, hari, jam, ruang asal) dialokasikan ulang ke ruang terkecil
yang muat tanpa bentrok. Dua kelas bentrok jika berada di tahun dan hari yang sama, jamnya
beririsan, dan memiliki minimal satu minggu yang sama.
"""
import numpy as np
import pandas as pd

SLOT_COLS = ["year", "day", "start_time", "end_time", "start_min", "end_min", "RoomName", "NumSeats"]
BIG_ROOM_MIN_SEATS = 369


def _to_min(t):
    h, m = str(t).split(":")[:2]
    return int(h) * 60 + int(m)


def prepare(att):
    """Tambahkan menit mulai dan selesai, lalu bentuk tabel kelas mingguan."""
    att = att.copy()
    att["start_min"] = att["start_time"].map(_to_min)
    att["end_min"] = att["end_time"].map(_to_min)
    slots = (
        att.groupby(SLOT_COLS, as_index=False)
        .agg(
            max_enrollment=("enrollment", "max"),
            peak_attendance=("attendance", "max"),
            weeks=("week", lambda s: frozenset(s)),
            sessions=("week", "size"),
        )
    )
    return att, slots


def _conflicts(booked, year, day, start, end, weeks):
    return any(
        y == year and d == day and start < be and end > bs and (weeks & bw)
        for y, d, bs, be, bw in booked
    )


def allocate(slots, need, rooms):
    """Best-fit decreasing dengan pengecekan bentrok per minggu."""
    slots = slots.assign(need=need).sort_values(["need", "sessions"], ascending=[False, False]).reset_index(drop=True)
    booked = {r: [] for r in rooms.index}
    assigned, status = [], []
    for row in slots.itertuples(index=False):
        placed = None
        for room, cap in rooms.items():
            if cap >= row.need and not _conflicts(booked[room], row.year, row.day, row.start_min, row.end_min, row.weeks):
                placed = room
                break
        if placed is None and not _conflicts(booked[row.RoomName], row.year, row.day, row.start_min, row.end_min, row.weeks):
            placed = row.RoomName
            status.append("tetap_ruang_asal")
        elif placed is None:
            status.append("tidak_teralokasi")
        else:
            status.append("dipindah" if placed != row.RoomName else "tidak_berubah")
        if placed is not None:
            booked[placed].append((row.year, row.day, row.start_min, row.end_min, row.weeks))
        assigned.append(placed)
    slots["new_room"] = assigned
    slots["status"] = status
    return slots


def count_overlaps(slots, room_col):
    n = 0
    for _, g in slots.dropna(subset=[room_col]).groupby(["year", room_col]):
        rows = g[["day", "start_min", "end_min", "weeks"]].to_dict("records")
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i], rows[j]
                if a["day"] == b["day"] and a["start_min"] < b["end_min"] and b["start_min"] < a["end_min"] and (a["weeks"] & b["weeks"]):
                    n += 1
    return n


def run(att_prepared, slots, rooms, scenario="B", buffer_pct=10):
    """Jalankan satu skenario. scenario A memakai enrollment maksimum, B memakai kehadiran puncak."""
    if scenario == "A":
        need = slots["max_enrollment"] * (1 + buffer_pct / 100)
    else:
        need = slots["peak_attendance"] * (1 + buffer_pct / 100)
    need = np.ceil(need)
    alloc = allocate(slots, need.values, rooms)

    m = att_prepared.merge(alloc[SLOT_COLS + ["new_room", "status"]], on=SLOT_COLS, how="left")
    ok = m["new_room"].notna()
    m["final_room"] = np.where(ok, m["new_room"], m["RoomName"])
    m["final_seats"] = m["final_room"].map(rooms)
    m["new_util"] = m["attendance"] / m["final_seats"] * 100

    empty_before = float(((m["NumSeats"] - m["attendance"]).clip(lower=0) * m["duration_h"]).sum())
    empty_after = float(((m["final_seats"] - m["attendance"]).clip(lower=0) * m["duration_h"]).sum())
    big_rooms = rooms[rooms >= BIG_ROOM_MIN_SEATS].index
    big_before = float(m.loc[m["RoomName"].isin(big_rooms), "duration_h"].sum())
    big_after = float(m.loc[m["final_room"].isin(big_rooms), "duration_h"].sum())

    hours = pd.DataFrame({
        "sebelum": m.groupby("RoomName")["duration_h"].sum(),
        "sesudah": m.groupby("final_room")["duration_h"].sum(),
    }).reindex(rooms.index).fillna(0)

    return {
        "kelas_mingguan": int(len(alloc)),
        "dipindah": int((alloc["status"] == "dipindah").sum()),
        "tidak_teralokasi": int((alloc["status"] == "tidak_teralokasi").sum()),
        "bentrok_sebelum": int(count_overlaps(alloc.assign(orig=alloc["RoomName"]), "orig")),
        "bentrok_sesudah": int(count_overlaps(alloc, "new_room")),
        "melebihi_kapasitas_sebelum": int((m["attendance"] > m["NumSeats"]).sum()),
        "melebihi_kapasitas_sesudah": int((m["attendance"] > m["final_seats"]).sum()),
        "median_util_sebelum": float(m["seat_util"].median()),
        "median_util_sesudah": float(m["new_util"].median()),
        "mean_util_sebelum": float(m["seat_util"].mean()),
        "mean_util_sesudah": float(m["new_util"].mean()),
        "kursi_kosong_jam_sebelum": empty_before,
        "kursi_kosong_jam_sesudah": empty_after,
        "penurunan_kursi_kosong_pct": (1 - empty_after / empty_before) * 100 if empty_before else 0.0,
        "jam_ruang_besar_sebelum": big_before,
        "jam_ruang_besar_sesudah": big_after,
        "sesi_naik_ruang": int((m["final_seats"] > m["NumSeats"]).sum()),
        "sesi_turun_ruang": int((m["final_seats"] < m["NumSeats"]).sum()),
        "hours_by_room": hours,
        "sessions": m,
    }
