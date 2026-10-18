# Day 1 — mulai dari environment dan import

> Arsip latihan awal. Proyek sudah dilanjutkan menjadi aplikasi lengkap;
> gunakan README.md untuk status, setup, dataset, dan hasil evaluasi terbaru.

## 1. Virtual environment

Virtual environment adalah lingkungan paket khusus proyek agar dependensi proyek
tidak bercampur dengan proyek lain. Folder `.venv` tidak masuk Git.

Di terminal PowerShell VS Code, mulai dengan:

```powershell
Set-Location 'C:\Project Github\reviewsense'
```

Jika `.venv` belum dibuat:

```powershell
python -m venv .venv
```

Pasang dependensi menggunakan Python milik proyek:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Tidak perlu mengubah execution policy PowerShell. Perintah di atas langsung
memanggil Python dari virtual environment. Di VS Code, gunakan Python: Select
Interpreter lalu pilih `.venv\Scripts\python.exe`.

`pip` memasang paket. `-m pip` menjalankan pip milik interpreter Python yang
dipanggil. `-r requirements.txt` membaca daftar paket dari berkas.

## 2. Import, alias, dan from-import

Pandas digunakan untuk membaca dan mengolah tabel. Tiga contoh bentuk import:

```python
import pandas
# pemakaian: pandas.read_csv(...)

import pandas as pd
# pemakaian: pd.read_csv(...)

from pathlib import Path
# pemakaian: Path("data")
```

Dua baris import Pandas di atas adalah alternatif; di kode kita gunakan bentuk
`import pandas as pd`. `pd` adalah alias (nama pendek), bukan library berbeda.
`Path` mengatur lokasi berkas dan berasal dari standard library Python,
jadi tidak perlu dipasang menggunakan pip.

## 3. Ketik sendiri latihan pertama

Buat `src/day1_imports.py`, lalu ketik:

```python
from pathlib import Path
import pandas as pd

project_dir = Path(__file__).resolve().parents[1]
print("Folder data:", project_dir / "data" / "raw")
print("Versi Pandas:", pd.__version__)

# Data buatan untuk latihan, bukan dataset proyek atau bahan evaluasi.
df = pd.DataFrame({"review": ["mudah dipakai", "sering error"]})
print(df)
print("Ukuran tabel:", df.shape)
```

`DataFrame` adalah tabel Pandas. `df.shape` memberi pasangan (jumlah baris,
jumlah kolom). `__file__` menunjuk file Python yang sedang dijalankan;
lokasi data dihitung relatif terhadap repo agar tidak tergantung folder terminal.

Jalankan:

```powershell
.\.venv\Scripts\python.exe src/day1_imports.py
```

Mini-challenge:

1. Tambahkan satu ulasan buatan ke tabel. Prediksi nilai `df.shape` sebelum menjalankan.
2. Mengapa kita memakai `pd.DataFrame(...)` setelah `import pandas as pd`?
3. Jelaskan perbedaan tugas `pip install` dan `import` dengan satu kalimat.

Checkpoint: kirim output dan jawabanmu sebelum lanjut membaca dataset asli.

## 4. Pilihan dataset — belum final

Rekomendasi: A Weighted Sentiment Dataset for Indonesian Telemedicine Text
Classification, V2; 19.680 ulasan Alodokter, Halodoc, dan KlikDokter.
Menurut deskripsi penerbit, dua anotator manusia memberikan label sentimen.
Data mengandung bahasa Indonesia dan campuran bahasa.

- Sumber: https://data.mendeley.com/datasets/rmmmf2dp8d/2
- DOI: 10.17632/rmmmf2dp8d.2
- Kontributor: Fakhri Wahid Athallah, Ihya Choerul Ulumudin, Rhio Sutoyo,
  Esther Widhi Andangsari.
- Lisensi yang ditampilkan pada halaman dataset: CC BY 4.0.
- Tanggal pemeriksaan sumber: 18 Oktober 2026.

Sesudah kamu memilih, kita periksa berkas dan nilai label aktual, simpan checksum,
dan lengkapi atribusi serta catatan perubahan. Prediksi menggunakan teks review;
rating, sentiment, dan weight tidak dijadikan fitur input.

## 5. Checkpoint eksplorasi berikutnya

Setelah sumber dan schema diverifikasi, kamu akan mengetik langkah untuk membaca
CSV, melihat `head()`, `shape`, `info()`, menghitung nilai kosong, distribusi label,
duplikasi dan konflik label. Jangan menganggap hasilnya sudah diketahui.

Cleaning awal akan mempertahankan negasi seperti "tidak" dan "nggak".
Simpan data asli. Audit duplikasi dengan kunci teks yang konsisten sebelum split,
tetapkan kebijakan untuk teks dengan label konflik, dan hindari duplikat/kelompok
ulasan yang sama melintasi train/test. Aturan cleaning yang dipelajari dari data
harus dikembangkan hanya dari train. Evaluasi test tidak dipakai untuk tuning.
