# RevoShop — E-Commerce Backend & Database Architecture

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-316192?style=flat&logo=postgresql&logoColor=white)
![Status](https://img.shields.io/badge/Checkpoint-1%20(Database%20Design)-success?style=flat)

**RevoShop** adalah proyek *backend* e-commerce yang dirancang untuk mengelola data pengguna, kategori produk, katalog produk, pesanan, serta rincian item pesanan (*line items*) secara terstruktur. Pada **Checkpoint 1**, fokus pengembangan berada pada perancangan, pengisian data sampel, dan pengujian skema database relasional menggunakan **PostgreSQL** sebelum masuk ke pengembangan *layer* aplikasi dan *REST API*.

---

## 🔄 Software Development Life Cycle (SDLC) RevoShop

Pengembangan **RevoShop** disusun secara bertahap dan iteratif melalui siklus **SDLC** berikut:

| Tahap SDLC | Fokus Utama di RevoShop | Output / Artefak |
| :--- | :--- | :--- |
| **1. Planning & Requirement Analysis** | Menentukan kebutuhan inti sistem toko *online*: akun pengguna (tanpa kolom `role` pada tahap awal), kategori produk, produk & stok, pesanan, dan item pesanan. | Dokumen kebutuhan & ruang lingkup *Checkpoint 1* |
| **2. System & Database Design** | Merancang relasi antar-entitas (1-ke-N dan N-ke-N melalui *junction table*), menentukan tipe data (`UUID`, `TIMESTAMPTZ`, `NUMERIC`, `INTEGER`, `BOOLEAN`), *primary key*, *foreign key*, `CHECK` constraint, dan indeks. | Diagram ERD / *screenshot* pgAdmin & rancangan skema |
| **3. Implementation** | Membangun skrip pembuatan database dan tabel (`schema.sql`), mengisi data sampel realistis (`seed.sql`), dan menyusun query operasional/analitik (`query.sql`). | `schema.sql`, `seed.sql`, `query.sql` |
| **4. Testing & Validation** | Memverifikasi pembuatan database `revoshop_db`, menguji validitas *insert* dan penolakan pelanggaran constraint, serta menguji query filter, pengurutan, agregasi, dan *join*. | Hasil eksekusi di `psql` / pgAdmin & query verifikasi |
| **5. Deployment & Maintenance** | Mengelola perubahan skema dan kode secara inkremental di Git/GitHub, menjaga dokumentasi setup lokal tetap jelas, serta mempersiapkan migrasi skema (penambahan kolom `role` pada `users`) dan integrasi ORM/API di tahap berikutnya. | Riwayat *commit* GitHub, `.gitignore`, `README.md` |

### Alur Detail Tiap Fase SDLC

- **Planning & Requirement Analysis**
  - Memastikan setiap entitas mendukung alur transaksi e-commerce dasar tanpa *over-engineering* di awal.
  - Menjaga tabel `users` tetap tanpa kolom `role` karena migrasi kolom tersebut direncanakan pada tahap *checkpoint* lanjutan.
- **System & Database Design**
  - Menggunakan `UUID` (`gen_random_uuid()`) sebagai *primary key* di tabel utama dan *composite primary key* `(order_id, product_id)` pada `order_items`.
  - Menerapkan `ON DELETE RESTRICT` pada relasi yang perlu melindungi riwayat transaksi (`users` → `orders`, `products` → `order_items`), `ON DELETE CASCADE` pada `order_items` saat `orders` dihapus, serta indeks pada kolom *foreign key*.
- **Implementation**
  - Menyusun skrip DDL yang dapat dijalankan berulang secara terstruktur pada database `revoshop_db`.
  - Menyediakan data uji yang bervariasi untuk pengguna, kategori, produk, pesanan, dan item pesanan.
- **Testing & Validation**
  - Menguji kombinasi klausa `WHERE`, `ORDER BY`, dan `LIMIT` beserta `DISTINCT`, `INNER JOIN`, `LEFT JOIN`, `RIGHT JOIN`, `FULL OUTER JOIN`, `GROUP BY`, `HAVING`, dan subquery `NOT EXISTS`.
  - Memastikan data yang masuk mematuhi seluruh aturan `NOT NULL`, `UNIQUE`, dan `CHECK`.
- **Deployment & Maintenance**
  - Melakukan *commit* bertahap (inisialisasi repo → skema → *seed* → *queries* → dokumentasi & ERD).
  - Menyiapkan fondasi skema agar mudah dipetakan ke model ORM dan *endpoint* aplikasi pada fase pengembangan berikutnya.

---

## 📁 Struktur Repositori

```text
revoshop/
├── schema.sql          # Definisi database, tabel, constraint, relasi FK, dan indeks
├── seed.sql            # Data sampel realistis untuk mengisi seluruh tabel
├── query.sql           # Kumpulan query dasar hingga lanjutan untuk pengujian data
├── docs/
│   └── erd-diagram.png # Diagram ERD / screenshot struktur tabel dari pgAdmin
├── .gitignore          # Daftar file/folder yang diabaikan oleh Git
└── README.md           # Dokumentasi proyek, SDLC, dan panduan setup lokal