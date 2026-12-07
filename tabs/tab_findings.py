"""Tab Temuan & Rekomendasi: narasi apa yang terjadi, mengapa, apa artinya, dan apa yang harus dilakukan."""
from dash import html

from processing import simulation
from utils.components import num, page_header, kpi_card, kpi_row, story_card, simple_table, note

TERM_LABEL = {
    "week": "Minggu perkuliahan (per minggu)",
    "log_enrollment": "log(enrollment)",
    "C(lecture)[T.Non-lecture]": "Non-lecture dibanding Lecture",
    "C(degree_s)[T.Postgraduate]": "Postgraduate dibanding Gabungan",
    "C(degree_s)[T.Undergraduate]": "Undergraduate dibanding Gabungan",
    "duration_h": "Durasi kelas (per jam)",
    "C(year)[T.2018]": "Tahun 2018 dibanding 2017",
}

RECOMMENDATIONS = [
    ("Alokasikan ruang berdasarkan perkiraan kehadiran ditambah cadangan kapasitas, bukan enrollment",
     "Simulasi skenario B (cadangan 10%) menurunkan kursi kosong × jam lebih besar daripada skenario A, tanpa bentrok jadwal.",
     "Median utilisasi kursi naik dan jam ruang besar yang terpakai turun pada semester berikutnya."),
    ("Tinjau ulang alokasi di pertengahan semester",
     "Kehadiran turun sekitar 2 poin persen per minggu, sehingga ruang yang pas di minggu 1 menjadi terlalu besar di minggu 8.",
     "Jumlah kelas yang dipindah ke ruang lebih kecil setelah minggu 6 dan selisih utilisasi minggu awal dan akhir."),
    ("Prioritaskan ruang kecil dan sedang sebelum membangun ruang besar baru",
     "Ruang besar memiliki median utilisasi terendah dan beban jamnya bisa dipindah ke ruang yang lebih kecil.",
     "Rasio jam ruang besar terhadap total jam pemakaian dan daftar tunggu ruang kecil."),
    ("Uji coba pemantauan okupansi berbasis Wi-Fi",
     "Jumlah perangkat Wi-Fi berkorelasi lebih kuat dengan jumlah orang dibanding CO₂ dan infrastrukturnya sudah tersedia.",
     "MAE estimasi jumlah orang terhadap hitungan manual pada ruang pilot."),
    ("Kontrol otomatis lighting dan plug load saat ruang kosong",
     "Ruang ROBOD tetap memakai daya saat kosong, dengan porsi energi saat kosong sampai lebih dari separuh total di beberapa ruang.",
     "Penurunan kWh saat ruang kosong dibanding baseline sebelum kontrol dipasang."),
]


def _p(p):
    return "< 0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")


def _n(x, d=2):
    return f"{x:,.{d}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def _paragraphs(*texts):
    return [html.P(t) for t in texts]


def layout(data):
    att, robod, st = data["att"], data["robod"], data["stats"]
    base = simulation.run(*data["sim_base"], scenario="B", buffer_pct=10)
    base_a = simulation.run(*data["sim_base"], scenario="A", buffer_pct=0)

    h1, h2 = st["h1"], st["h2"]
    size_med = st["size_median"]
    under30 = (att["seat_util"] < 30).mean() * 100
    week_med = att[~att["week13_flag"]].groupby("week")["att_rate"].median()
    energy = st["energy"].set_index("room")
    corr = st["h4_corr"].set_index("room")
    freed = base["jam_ruang_besar_sebelum"] - base["jam_ruang_besar_sesudah"]

    happened = html.Div([
        kpi_row([
            kpi_card("Median utilisasi kursi", f"{_n(att['seat_util'].median(), 1)}%", f"{_n(len(att), 0)} sesi di {att['RoomName'].nunique()} ruang"),
            kpi_card("Sesi dengan utilisasi di bawah 30%", f"{_n(under30, 1)}%", "hampir separuh sesi"),
            kpi_card("Median kehadiran minggu 1 ke minggu 12", f"{_n(week_med.loc[1], 0)}% ke {_n(week_med.loc[12], 0)}%", "minggu 13 dikecualikan"),
            kpi_card("Energi ROBOD saat ruang kosong", f"{_n(energy['porsi_energi_kosong'].min(), 0)} sampai {_n(energy['porsi_energi_kosong'].max(), 0)}%", "dari total energi tingkat ruang"),
        ]),
        *_paragraphs(
            f"Sebagian besar kursi ruang kuliah UNSW tidak terisi. Median utilisasi kursi hanya {_n(att['seat_util'].median(), 1)}% "
            f"dan {_n(under30, 1)}% sesi memakai kurang dari 30% kursi. Ruang besar paling boros, dengan median {_n(size_med['Besar (369-497)'], 1)}% "
            f"dibanding {_n(size_med['Kecil (35-110)'], 1)}% di ruang kecil.",
            f"Kehadiran juga menurun sepanjang semester, dari median {_n(week_med.loc[1], 0)}% di minggu 1 menjadi sekitar "
            f"{_n(week_med.loc[10:12].median(), 0)}% di minggu 10 sampai 12. Di ROBOD, ruang kosong {_n(energy['porsi_waktu_kosong'].min(), 0)} sampai "
            f"{_n(energy['porsi_waktu_kosong'].max(), 0)}% dari waktu rekaman tetapi tetap memakai listrik.",
        ),
    ])

    h1_rows = [
        ["Ukuran ruang (3 kelompok)", "Kruskal-Wallis", f"H = {_n(h1['ukuran_ruang']['H'])}", _p(h1["ukuran_ruang"]["p"]), f"ε² = {_n(h1['ukuran_ruang']['epsilon2'], 3)} (besar)"],
        ["Kapasitas kursi", "Spearman", f"ρ = {_n(h1['spearman_kapasitas']['rho'])}", _p(h1["spearman_kapasitas"]["p"]), "sedang"],
        ["Hari", "Kruskal-Wallis", f"H = {_n(h1['hari']['H'])}", _p(h1["hari"]["p"]), f"ε² = {_n(h1['hari']['epsilon2'], 3)} (sangat kecil)"],
        ["Waktu dalam sehari", "Kruskal-Wallis", f"H = {_n(h1['waktu']['H'])}", _p(h1["waktu"]["p"]), f"ε² = {_n(h1['waktu']['epsilon2'], 3)} (sangat kecil)"],
    ]
    h2_rows = [
        ["Minggu perkuliahan", "Spearman", f"ρ = {_n(h2['spearman_minggu']['rho'])}", _p(h2["spearman_minggu"]["p"]), "kecil"],
        [f"{h2['mw_lecture']['grup_1']} dan {h2['mw_lecture']['grup_2']}", "Mann-Whitney U",
         f"median {_n(h2['mw_lecture']['median_1'], 1)}% dan {_n(h2['mw_lecture']['median_2'], 1)}%", "< 0,001", f"r = {_n(h2['mw_lecture']['r'])} (besar)"],
        [f"{h2['mw_degree_s']['grup_1']} dan {h2['mw_degree_s']['grup_2']}", "Mann-Whitney U",
         f"median {_n(h2['mw_degree_s']['median_1'], 1)}% dan {_n(h2['mw_degree_s']['median_2'], 1)}%", "< 0,001", f"r = {_n(h2['mw_degree_s']['r'])} (besar)"],
        ["Enrollment", "Spearman", f"ρ = {_n(st['rho_enrollment'])}", "< 0,001", "besar"],
    ]
    reg_rows = [
        [TERM_LABEL[t], _n(c["coef"]), f"{_n(c['ci_low'])} sampai {_n(c['ci_high'])}", _p(c["p"])]
        for t, c in h2["coef"].items() if t in TERM_LABEL
    ]
    h4_rows = [
        [room, _n(corr.loc[room, "wifi"]), _n(corr.loc[room, "co2"]), f"{_n(energy.loc[room, 'porsi_waktu_kosong'], 1)}%",
         f"{_n(energy.loc[room, 'porsi_energi_kosong'], 1)}%"]
        for room in energy.index
    ]

    why = html.Div([
        html.H4("Utilisasi ruang (pertanyaan 1)", className="story-subtitle"),
        simple_table(["Faktor", "Uji", "Statistik", "p", "Effect size"], h1_rows),
        html.P("Ukuran ruang adalah faktor dominan. Hari dan waktu signifikan secara statistik karena jumlah sesi besar, "
               "tetapi effect size-nya sangat kecil sehingga tidak relevan untuk keputusan alokasi."),
        html.H4("Kehadiran (pertanyaan 2)", className="story-subtitle"),
        simple_table(["Faktor", "Uji", "Statistik", "p", "Effect size"], h2_rows),
        html.P(f"Regresi OLS dengan cluster-robust standard error per kelas (n = {_n(h2['n'], 0)} sesi, R² = {_n(h2['r2'])}) "
               "mengontrol faktor lain secara bersamaan. Koefisien dalam poin persen kehadiran."),
        simple_table(["Variabel", "Koefisien", "95% CI", "p"], reg_rows),
        html.P(f"Model fixed effects per kelas memberi penurunan {_n(abs(h2['fe_week']['coef']))} poin persen per minggu "
               f"(95% CI {_n(h2['fe_week']['ci_low'])} sampai {_n(h2['fe_week']['ci_high'])}), sehingga penurunan ini terjadi di dalam kelas yang sama "
               "dan bukan efek komposisi kelas."),
        html.H4("Sensor dan energi ROBOD (pertanyaan 4)", className="story-subtitle"),
        simple_table(["Ruang", "Spearman Wi-Fi", "Spearman CO₂", "Waktu kosong", "Energi saat kosong"], h4_rows),
        html.P(f"Regresi jumlah orang terhadap Wi-Fi, CO₂, dan ruang menghasilkan R² = {_n(st['h4_reg']['r2'])} dengan MAE "
               f"{_n(st['h4_reg']['mae'])} orang. Setiap tambahan satu perangkat Wi-Fi berasosiasi dengan {_n(st['h4_reg']['coef_wifi'])} orang."),
    ])

    meaning = html.Div(_paragraphs(
        f"Masalah utamanya adalah ketidaksesuaian ukuran, bukan kekurangan ruang. Kelas ditempatkan berdasarkan enrollment, padahal kehadiran "
        f"aktual jauh lebih rendah dan terus turun. Simulasi skenario B dengan cadangan 10% menurunkan kursi kosong × jam sebesar "
        f"{_n(base['penurunan_kursi_kosong_pct'], 1)}% dan membebaskan {_n(freed, 0)} jam ruang besar tanpa bentrok jadwal, sementara skenario A "
        f"berbasis enrollment hanya menurunkan {_n(base_a['penurunan_kursi_kosong_pct'], 1)}%.",
        "Untuk ROBOD, Wi-Fi cukup layak sebagai proksi okupansi murah karena korelasinya konsisten lebih tinggi daripada CO₂ di semua ruang. "
        "Energi saat ruang kosong menunjukkan peluang penghematan dari kontrol otomatis yang tidak membutuhkan perubahan jadwal.",
        f"Ada ketidakpastian yang perlu dicatat. Data UNSW hanya mencakup {att['RoomName'].nunique()} ruang dan dua semester, kehadiran dicatat dari "
        f"sampel sesi, dan skenario B memakai kehadiran puncak yang baru diketahui setelah semester selesai. Sebanyak {base['tidak_teralokasi']} kelas "
        "tidak mendapat ruang dalam simulasi dan perlu ditangani manual. ROBOD direkam saat hybrid learning 2021 di lima ruang, sehingga besaran "
        "angkanya belum tentu berlaku umum.",
    ))

    todo = html.Div([
        simple_table(
            ["No", "Rekomendasi", "Dasar temuan", "Indikator keberhasilan"],
            [[str(i), r, b, k] for i, (r, b, k) in enumerate(RECOMMENDATIONS, 1)],
            className="stat-table rec-table",
        ),
    ])

    return html.Div([
        page_header(
            "Temuan & Rekomendasi",
            "Ringkasan hasil analisis statistik dan simulasi dalam empat langkah, dari apa yang terjadi sampai apa yang perlu dilakukan pengelola ruang.",
            eyebrow="Kesimpulan",
        ),
        story_card("1. Apa yang terjadi", "Kursi banyak kosong dan kehadiran terus turun", happened),
        story_card("2. Mengapa terjadi", "Ukuran ruang dan pola kehadiran menjelaskan sebagian besar variasi", why),
        story_card("3. Apa artinya", "Kapasitas bisa dibebaskan lewat realokasi, bukan pembangunan", meaning),
        story_card("4. Apa yang harus dilakukan", "Lima rekomendasi untuk pengelola ruang", todo),
        note("Angka di halaman ini dihitung dari seluruh data dan tidak terpengaruh filter. Simulasi memakai skenario B dengan cadangan 10% "
             "sebagai acuan. Coba skenario lain di tab Skenario Realokasi."),
    ])
