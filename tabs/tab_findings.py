"""Tab Temuan & Rekomendasi: alur what happened, why, what it means, what to do dalam bentuk ringkas."""
from dash import html

from processing import simulation
from utils.components import num, page_header, kpi_card, kpi_row, story_card, simple_table, note

RECOMMENDATIONS = [
    ("Alokasikan ruang berdasarkan perkiraan kehadiran plus cadangan, bukan enrollment",
     "Median utilisasi kursi naik semester berikutnya"),
    ("Tinjau ulang alokasi di pertengahan semester",
     "Kelas yang pindah ke ruang lebih kecil setelah minggu 6"),
    ("Prioritaskan ruang kecil dan sedang sebelum membangun ruang besar",
     "Porsi jam ruang besar terhadap total jam pemakaian"),
    ("Uji coba pemantauan okupansi berbasis Wi-Fi",
     "MAE estimasi terhadap hitungan manual di ruang pilot"),
    ("Kontrol otomatis lighting dan plug load saat ruang kosong",
     "Penurunan kWh saat ruang kosong dibanding baseline"),
]


def layout(data):
    att, st = data["att"], data["stats"]
    base = simulation.run(*data["sim_base"], scenario="B", buffer_pct=10)
    base_a = simulation.run(*data["sim_base"], scenario="A", buffer_pct=0)

    h1, h2 = st["h1"], st["h2"]
    size_med = st["size_median"]
    under30 = (att["seat_util"] < 30).mean() * 100
    week_med = att[~att["week13_flag"]].groupby("week")["att_rate"].median()
    energy = st["energy"]
    corr = st["h4_corr"]
    freed = base["jam_ruang_besar_sebelum"] - base["jam_ruang_besar_sesudah"]

    happened = html.Div([
        kpi_row([
            kpi_card("Median utilisasi kursi", f"{num(att['seat_util'].median(), 1)}%", f"{num(len(att), 0)} sesi, 9 ruang"),
            kpi_card("Sesi terisi kurang dari 30%", f"{num(under30, 0)}%", "hampir separuh sesi"),
            kpi_card("Kehadiran minggu 1 ke 12", f"{num(week_med.loc[1], 0)}% ke {num(week_med.loc[12], 0)}%", "median per minggu"),
            kpi_card("Energi ROBOD saat ruang kosong", f"{num(energy['porsi_energi_kosong'].min(), 0)} sampai {num(energy['porsi_energi_kosong'].max(), 0)}%",
                     "dari total energi ruang"),
        ]),
    ])

    why = kpi_row([
        kpi_card("Ukuran ruang faktor dominan", f"ε² = {num(h1['ukuran_ruang']['epsilon2'], 2)}",
                 f"median ruang besar {num(size_med['Besar (369-497)'], 0)}% vs kecil {num(size_med['Kecil (35-110)'], 0)}%"),
        kpi_card("Kehadiran turun tiap minggu", f"{num(h2['fe_week']['coef'], 1)} poin",
                 "per minggu di kelas yang sama (fixed effects)"),
        kpi_card("Kelas besar jarang dihadiri", f"ρ = {num(st['rho_enrollment'], 2)}",
                 f"Non-lecture {num(h2['mw_lecture']['median_2'], 0)}% vs Lecture {num(h2['mw_lecture']['median_1'], 0)}%"),
        kpi_card("Wi-Fi lebih andal dari CO₂", f"ρ {num(corr['wifi'].mean(), 2)} vs {num(corr['co2'].mean(), 2)}",
                 "rata-rata korelasi dengan jumlah orang di 5 ruang"),
    ])

    meaning = kpi_row([
        kpi_card("Kursi kosong × jam berkurang", f"{num(base['penurunan_kursi_kosong_pct'], 1)}%",
                 f"skenario B + 10%, dibanding {num(base_a['penurunan_kursi_kosong_pct'], 1)}% berbasis enrollment"),
        kpi_card("Jam ruang besar dibebaskan", f"{num(freed, 0)} jam", "tanpa bentrok jadwal"),
        kpi_card("Median utilisasi setelah realokasi", f"{num(base['median_util_sesudah'], 1)}%",
                 f"dari {num(base['median_util_sebelum'], 1)}%"),
        kpi_card("Perlu penanganan manual", f"{base['tidak_teralokasi']} kelas", "tidak mendapat ruang dalam simulasi"),
    ])

    todo = simple_table(
        ["No", "Rekomendasi", "Indikator keberhasilan"],
        [[str(i), r, k] for i, (r, k) in enumerate(RECOMMENDATIONS, 1)],
        className="stat-table rec-table",
    )

    return html.Div([
        page_header(
            "Temuan & Rekomendasi",
            "Ringkasan hasil analisis dalam empat langkah. Angka dihitung dari seluruh data dan tidak terpengaruh filter.",
            eyebrow="Kesimpulan",
        ),
        story_card("1. Apa yang terjadi", "Kursi banyak kosong dan kehadiran terus turun", happened),
        story_card("2. Mengapa terjadi", "Ruang terlalu besar untuk kehadiran yang sebenarnya", why),
        story_card("3. Apa artinya", "Kapasitas bisa dibebaskan lewat realokasi, bukan pembangunan", meaning),
        story_card("4. Apa yang harus dilakukan", "Lima rekomendasi untuk pengelola ruang", todo),
        note("Rincian uji statistik dan regresi ada di laporan akhir. Hasil skenario B memakai kehadiran puncak yang baru diketahui "
             "setelah semester selesai, dan ROBOD direkam saat hybrid learning 2021."),
    ])
