# Dashboard Kependudukan Jakarta Pusat 2024

Aplikasi Streamlit interaktif berdasarkan file Excel dan GeoJSON yang diberikan.

## Isi dashboard
- KPI jumlah penduduk, laki-laki, perempuan, dan kepadatan rata-rata tertimbang berdasarkan luas.
- Grafik jumlah penduduk per kecamatan.
- Diagram persentase penduduk per kecamatan.
- Peta choropleth kepadatan penduduk.
- Peta bubble jumlah penduduk.
- Piramida penduduk menurut kelompok umur dan jenis kelamin.

## Menjalankan di komputer
1. Instal Python 3.10 atau lebih baru.
2. Buka terminal pada folder proyek.
3. Jalankan:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```

## Publikasi melalui Streamlit Community Cloud
1. Buat repository GitHub.
2. Unggah seluruh isi folder proyek ke repository tersebut.
3. Buka https://share.streamlit.io/ dan hubungkan akun GitHub.
4. Pilih repository, branch, dan file `app.py`.
5. Deploy. Atur aplikasi agar dapat diakses publik.
6. Uji URL aplikasi melalui jendela Incognito tanpa login.

## Catatan penting
- Semua file pada folder `data/` harus ikut diunggah ke repository karena aplikasi membacanya secara lokal.
- Jika data tidak boleh dipublikasikan, jangan gunakan repository publik atau hosting publik.
- GeoJSON yang disertakan adalah file yang diberikan pengguna. Periksa metadata, sumber penerbit, sistem koordinat, dan status batas sebelum menyebutnya sebagai batas resmi.
- Titik bubble memakai titik representatif di dalam polygon, bukan centroid matematis yang mungkin jatuh di luar wilayah.
- Kelompok umur pada Excel adalah agregat Kota Jakarta Pusat, bukan per kecamatan.
