# RevoShop — E-Commerce Backend & Database Architecture

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-316192?style=flat&logo=postgresql&logoColor=white)
![Status](<https://img.shields.io/badge/Checkpoint-1%20(Database%20Design)-success?style=flat>)

**RevoShop** adalah proyek _backend_ e-commerce yang dirancang untuk mengelola data pengguna, kategori produk, katalog produk, pesanan, serta rincian item pesanan (_line items_) secara terstruktur. Pada **Checkpoint 1**, fokus pengembangan berada pada perancangan, pengisian data sampel, dan pengujian skema database relasional menggunakan **PostgreSQL** sebelum masuk ke pengembangan _layer_ aplikasi dan _REST API_.

---

## 🔄 Software Development Life Cycle (SDLC) RevoShop

Pengembangan **RevoShop** disusun secara bertahap dan iteratif melalui siklus **SDLC** berikut:

| Tahap SDLC                             | Fokus Utama di RevoShop                                                                                                                                                                                                               | Output / Artefak                                      |
| :------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :---------------------------------------------------- |
| **1. Planning & Requirement Analysis** | Menentukan kebutuhan inti sistem toko _online_: akun pengguna (tanpa kolom `role` pada tahap awal), kategori produk, produk & stok, pesanan, dan item pesanan.                                                                        | Dokumen kebutuhan & ruang lingkup _Checkpoint 1_      |
| **2. System & Database Design**        | Merancang relasi antar-entitas (1-ke-N dan N-ke-N melalui _junction table_), menentukan tipe data (`UUID`, `TIMESTAMPTZ`, `NUMERIC`, `INTEGER`, `BOOLEAN`), _primary key_, _foreign key_, `CHECK` constraint, dan indeks.             | Diagram ERD / _screenshot_ pgAdmin & rancangan skema  |
| **3. Implementation**                  | Membangun skrip pembuatan database dan tabel (`schema.sql`), mengisi data sampel realistis (`seed.sql`), dan menyusun query operasional/analitik (`query.sql`).                                                                       | `schema.sql`, `seed.sql`, `query.sql`                 |
| **4. Testing & Validation**            | Memverifikasi pembuatan database `revoshop_db`, menguji validitas _insert_ dan penolakan pelanggaran constraint, serta menguji query filter, pengurutan, agregasi, dan _join_.                                                        | Hasil eksekusi di `psql` / pgAdmin & query verifikasi |
| **5. Deployment & Maintenance**        | Mengelola perubahan skema dan kode secara inkremental di Git/GitHub, menjaga dokumentasi setup lokal tetap jelas, serta mempersiapkan migrasi skema (penambahan kolom `role` pada `users`) dan integrasi ORM/API di tahap berikutnya. | Riwayat _commit_ GitHub, `.gitignore`, `README.md`    |

### Alur Detail Tiap Fase SDLC

- **Planning & Requirement Analysis**
  - Memastikan setiap entitas mendukung alur transaksi e-commerce dasar tanpa _over-engineering_ di awal.
  - Menjaga tabel `users` tetap tanpa kolom `role` karena migrasi kolom tersebut direncanakan pada tahap _checkpoint_ lanjutan.
- **System & Database Design**
  - Menggunakan `UUID` (`gen_random_uuid()`) sebagai _primary key_ di tabel utama dan _composite primary key_ `(order_id, product_id)` pada `order_items`.
  - Menerapkan `ON DELETE RESTRICT` pada relasi yang perlu melindungi riwayat transaksi (`users` → `orders`, `products` → `order_items`), `ON DELETE CASCADE` pada `order_items` saat `orders` dihapus, serta indeks pada kolom _foreign key_.
- **Implementation**
  - Menyusun skrip DDL yang dapat dijalankan berulang secara terstruktur pada database `revoshop_db`.
  - Menyediakan data uji yang bervariasi untuk pengguna, kategori, produk, pesanan, dan item pesanan.
- **Testing & Validation**
  - Menguji kombinasi klausa `WHERE`, `ORDER BY`, dan `LIMIT` beserta `DISTINCT`, `INNER JOIN`, `LEFT JOIN`, `RIGHT JOIN`, `FULL OUTER JOIN`, `GROUP BY`, `HAVING`, dan subquery `NOT EXISTS`.
  - Memastikan data yang masuk mematuhi seluruh aturan `NOT NULL`, `UNIQUE`, dan `CHECK`.
- **Deployment & Maintenance**
  - Melakukan _commit_ bertahap (inisialisasi repo → skema → _seed_ → _queries_ → dokumentasi & ERD).
  - Menyiapkan fondasi skema agar mudah dipetakan ke model ORM dan _endpoint_ aplikasi pada fase pengembangan berikutnya.

---

## 📁 Struktur Repositori

```text
revoshop-Rhema-Seoul/
├── postgres/
    └── schema.sql          # Definisi database, tabel, constraint, relasi FK, dan indeks
    └── seed.sql            # Data sampel realistis untuk mengisi seluruh tabel
    └── query.sql           # Kumpulan query dasar hingga lanjutan untuk pengujian data
├── .gitignore          # Daftar file/folder yang diabaikan oleh Git
├── README.md           # Dokumentasi proyek, SDLC, dan panduan setup lokal
└── commit-history.txt  # riwayat commit lewat git bash
```

## 🚀 Cara Setup & Load Database Lokal

### 1. Prasyarat (_Prerequisites_)

- **PostgreSQL** (versi 13 ke atas) sudah terinstal dan berjalan di perangkat lokal, dengan _password_ superuser `postgres` yang telah dikonfigurasi.
- **pgAdmin 4** atau CLI **`psql`** tersedia dan dapat diakses melalui terminal.
- **Git** terinstal untuk mengelola dan menyinkronkan repositori lokal.

### 2. Clone Repositori

````bash
git clone [https://github.com/rhemawira-crypto/revoshop-Rhema-Seoul.git](https://github.com/rhemawira-crypto/revoshop-Rhema-Seoul.git)
cd revoshop-Rhema-Seoul

### 3. Membuat Database Lokal (`revoshop_db`)

Pilih salah satu metode berikut untuk membuat database kosong:

**Metode A — Melalui pgAdmin 4 (GUI):**

1. Buka **pgAdmin 4** dan hubungkan ke *server* PostgreSQL lokal menggunakan akun `postgres`.
2. Klik kanan pada bagian **Databases** → pilih **Create** → **Database...**
3. Isi kolom **Database** dengan `revoshop_db`, lalu klik **Save**.
4. Pastikan `revoshop_db` muncul pada daftar *server tree* di panel kiri.

**Metode B — Melalui Terminal (`psql`):**

```bash
psql -U postgres -c "CREATE DATABASE revoshop_db;"
````

---

## 📥 Langkah Load Skema, Data Sampel, & Query ke `revoshop_db`

Setelah database `revoshop_db` siap, jalankan file SQL secara berurutan agar relasi _foreign key_ dan data sampel termuat tanpa _error_.

### Opsi 1 — Menggunakan Terminal (`psql`)

> **Catatan:** Jika di dalam `schema.sql` masih terdapat baris `CREATE DATABASE revoshop_db;`, hapus atau jadikan komentar (`-- CREATE DATABASE revoshop_db;`) terlebih dahulu sebelum menjalankan perintah di bawah agar tidak terjadi _error_ karena database sudah ada.

**1. Load struktur tabel, primary key, foreign key, constraint, dan indeks.**

```bash
psql -U postgres -d revoshop_db -f schema.sql
```

**2. Load data sampel ke seluruh tabel (`users`, `categories`, `products`, `orders`, `order_items`).**

```bash
psql -U postgres -d revoshop_db -f seed.sql
```

**3. Jalankan skrip query pengujian dan analitik.**

```bash
psql -U postgres -d revoshop_db -f query.sql
```

### Opsi 2 — Menggunakan pgAdmin 4 (Query Tool)

1. Pada panel kiri **pgAdmin 4**, klik kanan database **`revoshop_db`** → pilih **Query Tool**.
2. Klik ikon **Open File** (atau tempel langsung isinya), buka `schema.sql` (bagian `CREATE TABLE` dan `CREATE INDEX`), lalu klik **Execute / Refresh (`F5`)**.
3. Ulangi langkah yang sama untuk memuat dan mengeksekusi `seed.sql`.
4. Buka dan jalankan `query.sql` untuk menguji hasil query filter, pengurutan, agregasi, serta relasi antar-tabel.

---

## ✅ Verifikasi Hasil Load Database

Jalankan perintah berikut di dalam `revoshop_db` untuk memastikan kelima tabel sudah terbentuk dan terisi data dengan benar.

**1. Cek daftar tabel yang berhasil dibuat.**

```sql
\dt
```

**2. Cek jumlah baris data pada setiap tabel.**

```sql
SELECT 'users' AS tabel, COUNT(*) AS jumlah_baris FROM users
UNION ALL SELECT 'categories', COUNT(*) FROM categories
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'orders', COUNT(*) FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items;
```
