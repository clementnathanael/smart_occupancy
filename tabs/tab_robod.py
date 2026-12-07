"""Tab ROBOD & Energi (RQ4): V8 dan V9 mengikuti sel visualisasi notebook."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats
from dash import html, dcc
import dash_bootstrap_components as dbc

from utils.components import num, page_header, chart_card, chart_row, note, kpi_card, kpi_row, empty_fig, empty_state
from utils.theme import BLUE, ORANGE, INK, GRID, style_fig

ROOM_FUNCTION = {"Room 1": "Lecture room", "Room 2": "Lecture room", "Room 3": "Office", "Room 4": "Office", "Room 5": "Library"}


def _v8(wh):
    """Dua scatter berdampingan (Wi-Fi dan CO2 vs jumlah orang), dengan jitter ±0,3."""
    wh = wh.dropna(subset=["indoor_co2"]).copy()
    if len(wh) < 3:
        return empty_fig()
    rng = np.random.default_rng(42)
    y = wh["occupant_count"].to_numpy(dtype=float) + rng.uniform(-0.3, 0.3, len(wh))
    rho_wifi = stats.spearmanr(wh["wifi_connected_devices"], wh["occupant_count"], nan_policy="omit")[0]
    rho_co2 = stats.spearmanr(wh["indoor_co2"], wh["occupant_count"], nan_policy="omit")[0]

    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.06,
                        subplot_titles=(f"Spearman ρ = {rho_wifi:.2f}", f"Spearman ρ = {rho_co2:.2f}"))
    # Scattergl (WebGL): puluhan ribu titik tetap lancar dibanding scatter SVG biasa.
    fig.add_trace(go.Scattergl(x=wh["wifi_connected_devices"], y=y, mode="markers", name="Wi-Fi",
        marker=dict(size=4, color=BLUE, opacity=0.15),
        hovertemplate="Perangkat Wi-Fi: %{x}<br>Jumlah orang (dengan jitter): %{y:.1f}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scattergl(x=wh["indoor_co2"], y=y, mode="markers", name="CO₂",
        marker=dict(size=4, color=ORANGE, opacity=0.15),
        hovertemplate="CO₂: %{x:.0f} ppm<br>Jumlah orang (dengan jitter): %{y:.1f}<extra></extra>"), row=1, col=2)
    style_fig(fig, margin=dict(t=40))
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title_text="Jumlah perangkat Wi-Fi", row=1, col=1)
    fig.update_xaxes(title_text="CO₂ dalam ruang (ppm)", row=1, col=2)
    fig.update_yaxes(title_text="Jumlah orang aktual", row=1, col=1)
    fig.update_yaxes(showticklabels=False, row=1, col=2)
    # Subjudul panel rata kiri di atas tiap panel, seperti notebook.
    for ann, dom in zip(fig.layout.annotations, [fig.layout.xaxis.domain, fig.layout.xaxis2.domain]):
        ann.update(x=dom[0], xanchor="left", font=dict(size=12, color=INK))
    return fig


def _v9(robod):
    """Rata-rata daya ruang saat kosong vs terisi, urut Room 1-5 dengan fungsi ruang."""
    if robod.empty:
        return empty_fig()
    pw = robod.groupby(["room", "occupied"])["room_power_kw"].mean().unstack()
    pw = pw.reindex([r for r in [f"Room {i}" for i in range(1, 6)] if r in pw.index])
    labels = [f"{room}<br>{ROOM_FUNCTION[room]}" for room in pw.index]
    fig = go.Figure()
    for occupied, name, color in [(False, "Kosong", ORANGE), (True, "Terisi", BLUE)]:
        if occupied in pw.columns:
            fig.add_trace(go.Bar(x=labels, y=pw[occupied].values, name=name, marker=dict(color=color),
                                 width=0.36, hovertemplate="%{x}<br>" + name + ": %{y:.3f} kW<extra></extra>"))
    style_fig(fig, margin=dict(t=44, b=64))
    fig.update_layout(barmode="group", bargap=0.18, bargroupgap=0.02,
                      legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom"))
    fig.update_yaxes(title="Rata-rata daya ruang (kW)", rangemode="tozero",
                     range=[0, float(np.nanmax(pw.values)) * 1.15])
    fig.update_xaxes(title="", showgrid=False)
    return fig


ROOM_OPTIONS = [{"label": f"Room {i} ({ROOM_FUNCTION[f'Room {i}']})", "value": f"Room {i}"} for i in range(1, 6)]
SCOPE_OPTIONS = [
    {"label": "Jam kerja hari kerja (08.00 sampai 18.00)", "value": "work"},
    {"label": "Semua jam", "value": "all"},
]


def layout(data):
    """Kerangka tab beserta kontrolnya. Isinya diisi callback body() sesuai pilihan filter."""
    return html.Div([
        page_header(
            "ROBOD & Energi",
            "Bagaimana hubungan jumlah perangkat Wi-Fi dan kadar CO₂ dengan jumlah orang aktual, dan berapa energi yang digunakan saat ruang kosong?",
            eyebrow="Pertanyaan analisis 4",
        ),
        html.Div(
            dbc.Row([
                dbc.Col(html.Div([
                    html.Div("Ruang", className="filter-label"),
                    dcc.Dropdown(id="r-room", options=ROOM_OPTIONS, value=[o["value"] for o in ROOM_OPTIONS],
                                 multi=True, clearable=False),
                ]), xs=12, lg=7),
                dbc.Col(html.Div([
                    html.Div("Cakupan waktu", className="filter-label"),
                    dcc.RadioItems(id="r-scope", options=SCOPE_OPTIONS, value="work", inline=True,
                                   className="filter-check", inputClassName="filter-check-input",
                                   labelClassName="filter-check-label"),
                ]), xs=12, lg=5),
            ], className="g-3"),
            className="filter-bar",
        ),
        html.Div(id="robod-body"),
    ])


def body(robod, rooms, scope):
    sel = robod[robod["room"].isin(rooms or [])]
    if sel.empty:
        return empty_state("Pilih minimal satu ruang.")
    scoped = sel[sel["working_hours"]] if scope == "work" else sel
    valid = scoped.dropna(subset=["indoor_co2"])
    rho_wifi = stats.spearmanr(valid["wifi_connected_devices"], valid["occupant_count"])[0] if len(valid) > 2 else float("nan")
    rho_co2 = stats.spearmanr(valid["indoor_co2"], valid["occupant_count"])[0] if len(valid) > 2 else float("nan")
    empty_share = scoped.loc[~scoped["occupied"], "room_energy_kwh"].sum() / scoped["room_energy_kwh"].sum() * 100
    empty_time = (~scoped["occupied"]).mean() * 100
    scope_text = "jam kerja hari kerja" if scope == "work" else "semua jam"
    return html.Div([
        kpi_row([
            kpi_card("Spearman Wi-Fi dan jumlah orang", f"{num(rho_wifi, 2)}", f"gabungan ruang terpilih, {scope_text}"),
            kpi_card("Spearman CO₂ dan jumlah orang", f"{num(rho_co2, 2)}", "CO₂ dipengaruhi ventilasi dan volume ruang"),
            kpi_card("Porsi waktu ruang kosong", f"{num(empty_time, 1)}%", f"interval 5 menit, {scope_text}"),
            kpi_card("Porsi energi saat kosong", f"{num(empty_share, 1)}%", "lighting, plug load, ceiling fan"),
        ]),
        chart_row(
            (chart_card(_v8(scoped), "Wi-Fi lebih erat dengan jumlah orang dibanding CO₂",
                        f"Data {scope_text}, dengan sedikit jitter agar titik bertumpuk terlihat.",
                        tag="V8"), 7),
            (chart_card(_v9(scoped), "Ruang tetap memakai listrik saat kosong",
                        f"Rata-rata daya listrik tingkat ruang saat kosong dan terisi, {scope_text}.",
                        tag="V9"), 5),
        ),
        note("Daya dihitung dari lighting, plug load, dan ceiling fan. Energi HVAC tidak dijumlahkan karena Room 4 dan Room 5 berbagi sistem AHU. "
             "ROBOD direkam pada masa hybrid learning 2021, sehingga okupansinya belum tentu mewakili kondisi normal."),
    ])
