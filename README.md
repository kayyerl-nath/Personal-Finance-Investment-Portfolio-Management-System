# Personal Finance & Investment Portfolio Management System

Capstone Project mata kuliah **Pemrograman Berorientasi Objek (CSP2171)**, Opsi E.

Aplikasi **CLI (Command Line Interface)** berbasis Python untuk mengelola portofolio investasi pribadi yang berisi aset **saham** dan **obligasi**. Aplikasi ini dibangun dengan menerapkan prinsip-prinsip PBO dan hanya menggunakan **library standar Python**, sehingga tidak perlu menginstal dependensi tambahan.

---

## Fitur

1. **Lihat Ringkasan Portofolio & Yield**: menampilkan saldo kas, daftar aset beserta *yield*-nya, komposisi alokasi, dan total nilai portofolio.
2. **Tambah Aset & Alokasi Baru**: menambah saham/obligasi baru beserta target alokasi (total maksimal 100%).
3. **Catat Transaksi Investasi (Buy/Sell)**: membeli/menjual aset dengan verifikasi PIN; data otomatis tersimpan.
4. **Impor Transaksi dari CSV**: mengimpor banyak transaksi sekaligus dari file CSV.
5. **Kalkulator Proyeksi Bunga Majemuk**: menghitung proyeksi nilai investasi dengan rumus bunga majemuk.
6. **Ubah Security PIN**: mengganti PIN portofolio dengan validasi PIN lama dan format 6 digit.
7. **Simulasi Error Handling**: memicu dan menangani custom exception tanpa membuat aplikasi *crash*.
8. **Simpan & Keluar**: menyimpan seluruh data ke `data/app_data.json`.

---

## Kebutuhan Sistem

- **Python 3.12** atau lebih baru
- Tidak ada library eksternal (hanya `abc`, `json`, `csv`, `pathlib`, `datetime`)

---

## Cara Menjalankan

```bash
cd capstone_project
python main.py
```

Saat pertama kali dijalankan, file `data/app_data.json` belum ada sehingga aplikasi otomatis membuat **data awal (seed data)**:

| Data | Nilai |
|---|---|
| User | Budi Santoso (budi.santoso@email.com) |
| Saldo kas | Rp50.000.000 |
| PIN portofolio | `123456` |
| Aset | BBCA (saham), TLKM (saham), FR0091 (obligasi) |
| Alokasi | BBCA 40%, TLKM 25%, FR0091 25% (total 90%) |

> Untuk mengembalikan aplikasi ke data awal, hapus file `data/app_data.json` lalu jalankan ulang program.

---

## Struktur Proyek

```text
capstone_project/
├── models/
│   ├── __init__.py
│   ├── base.py                 # Kelas abstrak InvestmentAsset (ABC)
│   ├── domain.py               # StockAsset, BondAsset, AssetAllocation, InvestmentPortfolio, User, TransactionRecord
│   └── services.py             # PortfolioService (logika bisnis & koordinasi transaksi)
├── exceptions/
│   ├── __init__.py
│   └── custom_exceptions.py    # Hirarki custom exception
├── storage/
│   ├── __init__.py
│   └── persistence.py          # Simpan/baca JSON & baca CSV
├── data/
│   ├── app_data.json           # Berkas data (otomatis dibuat)
│   └── sample_transactions.csv # Contoh file CSV untuk fitur impor
├── main.py                     # Entry point menu CLI
└── README.md
```

Alur kerja aplikasi:

```text
main.py (tampilan/input)  →  PortfolioService (logika bisnis)  →  Model domain (data & aturan)
                                        ↓
                              PersistenceManager (JSON/CSV)
```

---

## Penerapan Konsep PBO

| Konsep | Implementasi |
|---|---|
| **Abstraksi** | `InvestmentAsset(ABC)` dengan metode abstrak `calculate_current_yield()` dan `to_dict()`, serta metode konkret `get_market_value()`. |
| **Inheritance** | `StockAsset` dan `BondAsset` mewarisi `InvestmentAsset` dan memanggil `super().__init__()`. |
| **Polimorfisme** | `calculate_current_yield()` di-override: saham `(dividen / harga) × 100`, obligasi `((kupon% × nilai nominal) / harga) × 100`. |
| **Composition** | `InvestmentPortfolio` membuat dan menyimpan objek `AssetAllocation` secara internal melalui `add_allocation()`. |
| **Aggregation** | `TransactionRecord` menerima objek `User`, `InvestmentPortfolio`, dan `InvestmentAsset` yang sudah ada melalui konstruktor. |
| **Enkapsulasi** | Atribut privat `__total_value`, `__security_pin` (di `InvestmentPortfolio`), dan `__cash_balance` (di `User`) dengan getter `@property` dan setter tervalidasi. |
| **`@classmethod`** | `TransactionRecord.from_csv_row()` sebagai *alternative constructor* dari baris CSV. |
| **`@staticmethod`** | `InvestmentPortfolio.calculate_compound_interest()` untuk menghitung bunga majemuk. |
| **Custom Exception** | `PortfolioError` beserta turunannya (lihat di bawah). |
| **try-except-else-finally** | Dipakai di `PortfolioService` pada `execute_transaction`, `change_pin`, `import_transactions_csv`, dan penambahan aset. |
| **Persistensi JSON** | `PersistenceManager` menyimpan dan memuat seluruh state ke/dari `data/app_data.json`. |

### Hirarki Custom Exception

```text
PortfolioError
├── InvalidPinError               # PIN salah / bukan 6 digit angka
├── InvalidAssetDataError         # Harga, kuantitas, dividen, kupon tidak valid
├── AllocationLimitExceededError  # Total alokasi melebihi 100%
├── InsufficientFundsError        # Saldo kas tidak cukup untuk membeli
└── DataPersistenceError          # Gagal baca/tulis JSON atau format CSV rusak
```

---

## Rumus yang Digunakan

| Perhitungan | Rumus |
|---|---|
| Nilai pasar aset | `harga per unit × kuantitas` |
| Yield saham | `(dividen per lembar / harga) × 100` |
| Yield obligasi | `((kupon / 100 × nilai nominal) / harga) × 100` |
| Bunga majemuk | `A = P × (1 + r/n)^(n × t)` (r dalam persen per tahun) |
| Kuantitas transaksi | `nominal transaksi / harga per unit` |

---

## Format File CSV

Setiap baris berisi 4 kolom tanpa header:

```text
id_transaksi,tipe,nominal,tanggal
```

Contoh (`data/sample_transactions.csv`):

```text
TRX101,BUY,1500000,2026-12-11
TRX102,SELL,500000,2026-12-12
TRX103,BUY,abc,2026-12-13
TRX104,BUY,2000000,2026-12-14
```

- `tipe` bernilai `BUY` atau `SELL`.
- Saat impor, user memilih **simbol aset** yang menjadi tujuan seluruh transaksi di file tersebut.
- Baris yang tidak valid (misalnya `TRX103` dengan nominal berupa huruf) akan **dilewati** dengan pesan error, sedangkan baris lain tetap diimpor.
- ID transaksi yang sudah pernah dicatat tidak akan diimpor ulang.

---

## Penanganan Input Tidak Valid

Aplikasi tidak akan *crash* saat menerima input yang salah:

- Huruf pada input angka → diminta mengulang input.
- Harga/kuantitas negatif atau nol → `InvalidAssetDataError`.
- PIN salah atau format PIN salah → `InvalidPinError`.
- Alokasi melebihi 100% → `AllocationLimitExceededError`.
- Saldo kas tidak cukup → `InsufficientFundsError`.
- File JSON rusak atau file CSV tidak ditemukan → `DataPersistenceError`.
- `Ctrl + C` saat program berjalan → data disimpan lalu program berhenti dengan rapi.

