# Smart Occupancy & Space Management (Dash)

Dashboard interaktif Kelompok 7 KS5104 Analitik dan Visualisasi Data. Dashboard ini mengadaptasi notebook analisis untuk empat pertanyaan analisis, yaitu utilisasi ruang, pola kehadiran, simulasi realokasi ruang (dataset UNSW), serta hubungan sensor dengan okupansi dan energi ruang kosong (dataset ROBOD).

**Dashboard:** https://smart-occupancy-dashboard.onrender.com

Layanan Render paket gratis tidur jika lama tidak diakses, jadi pembukaan pertama bisa memakan waktu 2 sampai 3 menit.

## Anggota Kelompok 7

| Nama | NIM |
|---|---|
| Hikmatyar Ahmad Rayyan | 11423019 |
| Clarissa Halim | 13623004 |
| Clement Nathanael Lim | 23526039 |
| Erdianti Wiga Putri Andini | 23526040 |

## Isi dashboard

| Tab | Isi | Interaksi |
|---|---|---|
| Gambaran Umum | KPI utama, tren kehadiran, utilisasi per ruang | Filter global |
| Utilisasi Ruang (RQ1) | V1, V2, V4, V5 beserta KPI per ukuran ruang | Filter global |
| Kehadiran (RQ2) | V3, V6, V7 beserta KPI awal dan akhir periode per tahun | Filter global |
| ROBOD & Energi (RQ4) | V8, V9 beserta KPI korelasi dan energi saat kosong | Pilih ruang dan cakupan waktu |
| Skenario Realokasi (RQ3) | V10, V11, contoh dan daftar perpindahan kelas, serta KPI simulasi yang dihitung ulang langsung | Pilih skenario A atau B dan cadangan kapasitas |
| Temuan & Rekomendasi | Narasi apa yang terjadi, mengapa, apa artinya, dan apa yang harus dilakukan, dengan angka uji statistik dan 5 rekomendasi | Statis, dihitung dari seluruh data |

Filter global (tahun, ukuran ruang, hari, jenis kelas, rentang minggu) hanya tampil di tiga tab pertama. Tombol Reset mengembalikan semua pilihan ke kondisi awal. Judul grafik di tab Utilisasi Ruang, judul tren di tab Kehadiran, dan judul grafik di tab Skenario Realokasi menyesuaikan hasil pilihan pengguna.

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
  components.py            # kpi_card, chart_card, story_card, simple_table
  filters.py               # filter global dan fungsi apply()
  theme.py                 # palet warna dan gaya grafik
processing/
  process_data.py          # data cleaning
  simulation.py            # simulasi realokasi best-fit decreasing (Tahap 6)
  stats.py                 # uji statistik dan regresi (Tahap 5)
  translations.py
assets/style.css
data/unsw/, data/robod/
requirements.txt, Procfile, render.yaml
Kelompok_7_Smart_Occupancy_&_Space_Management.ipynb   # notebook analisis
```

## Menjalankan secara lokal

1. Gunakan Python 3.10 atau lebih baru.
2. Buat virtual environment lalu aktifkan.
3. Install dependensi dengan `pip install -r requirements.txt`.
4. Pastikan 2 file attendance, 12 file mingguan, dan 5 file ROBOD ada di folder `data/`.
5. Jalankan `python app.py`, lalu buka `http://127.0.0.1:8050`.

Saat start, aplikasi memuat data, menjalankan uji statistik, dan menyiapkan slot simulasi (sekitar 4 detik). Setiap perubahan skenario hanya menjalankan ulang alokasi, sekitar 0,1 detik.

## Deployment di Render

Dashboard berjalan sebagai Web Service di Render dengan konfigurasi di `render.yaml`:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:server --bind 0.0.0.0:$PORT --workers 1 --timeout 120`
- Python 3.11.9, paket Free

Untuk memperbarui dashboard, push perubahan ke branch `main`. Jika versi baru belum muncul setelah deploy selesai, buka layanan di Render lalu pilih **Manual Deploy > Deploy latest commit**.
