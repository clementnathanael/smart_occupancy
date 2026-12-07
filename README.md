# Smart Occupancy & Space Management (Dash)

Dashboard interaktif Kelompok 7 KS5104 Analitik dan Visualisasi Data. Dashboard ini mengadaptasi notebook analisis untuk empat pertanyaan analisis, yaitu utilisasi ruang, pola kehadiran, simulasi realokasi ruang (dataset UNSW), serta hubungan sensor dengan okupansi dan energi ruang kosong (dataset ROBOD).

## Isi dashboard

| Tab | Isi | Interaksi |
|---|---|---|
| Gambaran Umum | KPI utama, alur cerita 4 langkah, tren kehadiran, utilisasi per ruang | Filter global |
| Utilisasi Ruang (RQ1) | V1, V2, V4, V5 beserta KPI per ukuran ruang | Filter global |
| Kehadiran (RQ2) | V3, V6, V7 beserta KPI awal dan akhir semester | Filter global |
| ROBOD & Energi (RQ4) | V8, V9 beserta KPI korelasi dan energi saat kosong | Pilih ruang dan cakupan waktu |
| Skenario Realokasi (RQ3) | V10, V11, dan KPI hasil simulasi yang dihitung ulang langsung | Pilih skenario A atau B dan cadangan kapasitas |
| Temuan & Rekomendasi | Narasi apa yang terjadi, mengapa, apa artinya, apa yang harus dilakukan, tabel uji statistik, regresi, dan 5 rekomendasi | Statis, dihitung dari seluruh data |

Filter global (tahun, ukuran ruang, hari, jenis kelas, rentang minggu) hanya tampil di tiga tab pertama. Tombol Reset filter mengembalikan semua pilihan ke kondisi awal.

## Struktur proyek

```text
app.py                     # layout utama dan semua callback
tabs/
  tab_overview.py
  tab_utilization.py
  tab_attendance.py
  tab_robod.py             # layout() dan body() untuk callback ROBOD
  tab_scenario.py          # layout() dan body() untuk callback simulasi
  tab_findings.py
utils/
  data_loader.py
  components.py            # page_header, kpi_card, chart_card, story_card, simple_table
  filters.py               # filter global dan fungsi apply()
  theme.py                 # palet warna dan gaya grafik
processing/
  process_data.py          # pembersihan data, sama dengan notebook
  simulation.py            # simulasi realokasi best-fit decreasing (Tahap 6)
  stats.py                 # uji statistik dan regresi (Tahap 5)
  translations.py
assets/style.css
data/unsw/, data/robod/
requirements.txt, Procfile, render.yaml
```

## Menjalankan secara lokal

1. Gunakan Python 3.10 atau lebih baru.
2. Buat virtual environment lalu aktifkan.
3. Install dependensi dengan `pip install -r requirements.txt`.
4. Pastikan 2 file attendance, 12 file mingguan, dan 5 file ROBOD ada di folder `data/`.
5. Jalankan `python app.py`, lalu buka `http://127.0.0.1:8050`.

Saat start, aplikasi memuat data, menjalankan uji statistik, dan menyiapkan slot simulasi (sekitar 4 detik). Setiap perubahan skenario hanya menjalankan ulang alokasi, sekitar 0,1 detik.

## Deploy ke Render

1. Push repo ini ke GitHub, termasuk folder `data/`.
2. Di Render, pilih New lalu Blueprint dan hubungkan repo. Render membaca `render.yaml` secara otomatis.
3. Alternatifnya, pilih New lalu Web Service dengan build command `pip install -r requirements.txt` dan start command `gunicorn app:server --bind 0.0.0.0:$PORT --workers 1 --timeout 120`.

Pemakaian memori sekitar 400 MB, jadi paket free (512 MB) cukup dengan satu worker. Paket free akan tidur setelah tidak diakses, sehingga akses pertama butuh waktu sekitar satu menit.
