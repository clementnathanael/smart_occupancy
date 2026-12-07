# Smart Occupancy & Space Management — Dash

Aplikasi dashboard interaktif yang mengadaptasi notebook analisis KS5104 Kelompok 7.

## Struktur proyek

```text
smart-occupancy-dash/
├── app.py
├── tabs/
│   ├── tab_overview.py
│   ├── tab_utilization.py
│   ├── tab_attendance.py
│   └── tab_robod.py
├── utils/
│   ├── data_loader.py
│   ├── components.py   # page_header, kpi_card, chart_card, chart_row
│   └── theme.py        # palet warna + gaya grafik bersama
├── processing/
│   ├── process_data.py
│   └── translations.py
├── assets/style.css
├── data/
│   ├── unsw/
│   └── robod/
├── requirements.txt
├── Procfile
└── render.yaml
```

## Menjalankan secara lokal

1. Gunakan Python 3.10 atau lebih baru.
2. Buat virtual environment dan aktifkan.
3. Install dependensi: `pip install -r requirements.txt`.
4. Pastikan 2 file attendance, 12 file mingguan, dan 5 file ROBOD ada pada folder `data/` sesuai strukturnya.
5. Jalankan: `python app.py`.
6. Buka `http://127.0.0.1:8050`.