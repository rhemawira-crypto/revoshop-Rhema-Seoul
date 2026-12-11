# RevoShop — E-Commerce Backend & Database Architecture

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-316192?style=flat&logo=postgresql&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-REST%20API-000000?style=flat&logo=flask&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-137A7F?style=flat)
![Status](<https://img.shields.io/badge/Checkpoint-2%20(Flask%20API%20%26%20QC)-success?style=flat>)

**RevoShop** adalah proyek _backend_ e-commerce yang dirancang untuk mengelola data pengguna, kategori produk, katalog produk, pesanan, serta rincian item pesanan (_line items_) secara terstruktur. Setelah membangun fondasi database relasional pada **Checkpoint 1**, pengembangan berlanjut ke **Checkpoint 2** dengan membangun _backend_ **Flask**, model **SQLAlchemy**, migrasi skema menggunakan **Flask-Migrate / Alembic**, serta pengujian _endpoint_ API secara manual menggunakan **Postman** sebagai QC awal sebelum integrasi _frontend_.

---

## 🔄 Software Development Life Cycle (SDLC) RevoShop

Pengembangan **RevoShop** disusun secara bertahap dan iteratif melalui siklus **SDLC** berikut:

| Tahap SDLC                             | Fokus Utama di RevoShop                                                                                                                                                                                                                                                              | Output / Artefak                                                           |
| :------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------- |
| **1. Planning & Requirement Analysis** | Menentukan kebutuhan inti sistem toko _online_: akun pengguna, kategori produk, produk & stok, pesanan, dan item pesanan beserta alur _checkout_ dan validasi stok/kategori aktif.                                                                                                   | Dokumen kebutuhan, alur _endpoint_, & ruang lingkup _Checkpoint 1 & 2_     |
| **2. System & Database Design**        | Merancang relasi antar-entitas (1-ke-N dan N-ke-N melalui _junction table_), tipe data (`UUID`, `TIMESTAMPTZ`, `NUMERIC`, `INTEGER`, `BOOLEAN`), _primary key_, _foreign key_, `CHECK` constraint, _default_ di level Python & DB, serta indeks.                                     | Diagram ERD, skema PostgreSQL, & model SQLAlchemy                          |
| **3. Implementation**                  | Menyusun skrip DDL/data (`schema.sql`, `seed.sql`, `query.sql`), mengimplementasikan model ORM (`User`, `Category`, `Product`, `Order`, `OrderItem`), migrasi database, serta _route_ Flask (`POST /register`, `POST /categories`, `POST /products`, `POST /orders`, `GET /orders`). | `models/`, `routes/`, `migrations/`, `schema.sql`, `seed.sql`, `query.sql` |
| **4. Testing & Validation**            | Memverifikasi pembuatan database `revoshop_db`, menguji validitas _insert_ dan penolakan pelanggaran constraint, menyelaraskan _default_ kolom _timestamp_ (`created_at`, `order_date`) & perubahan kolom `OrderItem` (`created_at`), serta menguji _endpoint_ di Postman.           | Hasil eksekusi `psql`/pgAdmin, migrasi Alembic, & _collection_ Postman     |
| **5. Deployment & Maintenance**        | Mengelola perubahan skema dan kode secara inkremental di Git/GitHub, menjaga dokumentasi setup lokal tetap jelas, serta mempersiapkan integrasi _frontend_ dan pengembangan fitur lanjutan.                                                                                          | Riwayat _commit_ GitHub, `.gitignore`, `README.md`                         |

### Alur Detail Tiap Fase SDLC

- **Planning & Requirement Analysis**
  - Memastikan setiap entitas mendukung alur transaksi e-commerce dasar mulai dari registrasi pengguna, pembuatan kategori, penambahan produk, hingga pembuatan dan pembacaan pesanan.
  - Memvalidasi aturan bisnis dasar seperti format UUID, jumlah item (`quantity > 0`), ketersediaan stok produk, serta status aktif kategori sebelum transaksi disimpan.
- **System & Database Design**
  - Menggunakan `UUID` (`uuid.uuid4` & `gen_random_uuid()`) sebagai _primary key_ di tabel utama dan _composite primary key_ `(order_id, product_id)` pada `order_items`.
  - Menerapkan `ON DELETE RESTRICT` pada relasi yang melindungi riwayat transaksi (`users` -> `orders`, `products` -> `order_items`), `ON DELETE CASCADE` pada `order_items` saat `orders` dihapus, serta indeks pada kolom _foreign key_.
  - Menyelaraskan kolom waktu pembuatan (`created_at` pada `User` & `OrderItem`, serta `order_date` pada `Order`) agar memiliki `default` di Python (`datetime.now(timezone.utc)`), `server_default` di SQLAlchemy, dan `DEFAULT CURRENT_TIMESTAMP` di PostgreSQL untuk mencegah `NotNullViolation`.
- **Implementation**
  - Memetakan tabel PostgreSQL ke model SQLAlchemy dengan relasi `back_populates`, _check constraint_ (`quantity > 0`, `unit_price >= 0`, `total_amount >= 0`, serta daftar `status` yang valid), dan _method_ serialisasi `to_dict()`.
  - Menyediakan _endpoint_ REST API Flask untuk alur _end-to-end_ dasar (`POST /register`, `POST /categories`, `POST /products`, `POST /orders`, `GET /orders`).
- **Testing & Validation**
  - Menguji skema dan query SQL di `psql`/pgAdmin serta melakukan _quality control_ awal seluruh _endpoint_ di Postman sebelum dihubungkan ke _frontend_.
  - Memastikan perubahan nama kolom dari `updated_at` ke `created_at` pada `OrderItem` konsisten antara model Python, serialisasi, migrasi, dan skema PostgreSQL.
- **Deployment & Maintenance**
  - Melakukan _commit_ bertahap ke repositori GitHub dan menjaga dokumentasi tetap mutakhir mengikuti perubahan skema maupun _endpoint_.

---

## 📁 Struktur Repositori

```text
revoshop/
├── app.py              # Inisialisasi aplikasi Flask, SQLAlchemy, dan registrasi route
├── models/             # Definisi model ORM SQLAlchemy (User, Category, Product, Order, OrderItem)
├── routes/             # Endpoint API & helper validasi (user/auth, category, product, order)
├── migrations/         # Riwayat migrasi skema database (Flask-Migrate / Alembic)
├── schema.sql          # Definisi database, tabel, constraint, relasi FK, dan indeks
├── seed.sql            # Data sampel realistis untuk mengisi seluruh tabel
├── query.sql           # Kumpulan query dasar hingga lanjutan untuk pengujian data
├── docs/
│   └── erd-diagram.png # Diagram ERD / screenshot struktur tabel dari pgAdmin
├── .gitignore          # Daftar file/folder yang diabaikan oleh Git
└── README.md           # Dokumentasi proyek, SDLC, API QC, dan panduan setup lokal
```

---

## 🛠️ Setup Lokal, Migrasi & Menjalankan Server Flask

1. **Aktifkan _virtual environment_ dan pasang dependensi**

   ```bash
   python -m venv venv
   # Windows (Git Bash / PowerShell)
   source venv/Scripts/activate
   pip install -r requirements.txt
   ```

2. **Konfigurasi koneksi PostgreSQL**
   Pastikan database `revoshop_db` sudah tersedia di PostgreSQL dan `SQLALCHEMY_DATABASE_URI` mengarah ke database tersebut. Jika kolom _timestamp_ pada tabel yang sudah ada belum memiliki _default_ di level database, pastikan `DEFAULT CURRENT_TIMESTAMP` terpasang:

   ```sql
   ALTER TABLE orders
   ALTER COLUMN order_date SET DEFAULT CURRENT_TIMESTAMP;

   ALTER TABLE order_items
   ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP;
   ```

3. **Sinkronkan migrasi database & jalankan server Flask**
   ```bash
   flask db migrate
   flask db upgrade
   flask --app app run --debug
   ```

---

## 🧪 Pengujian API Manual dengan Postman (Checkpoint 2 QC)

### Susunan Request di Collection `RevoShop API`

Simpan _request_ berurutan di dalam _collection_ **`RevoShop API`** (semua `POST` menggunakan **Body -> raw -> JSON** ke `http://127.0.0.1:5000`):

1. **`POST Register`** -> `POST /register`
2. **`POST Categories`** -> `POST /categories`
3. **`POST Products`** -> `POST /products`
4. **`POST Orders`** -> `POST /orders`
5. **`GET Orders`** -> `GET /orders`

### Payload Raw JSON Siap Pakai

1. **User (`POST /register`)**

   ```json
   {
     "name": "Budi Santoso",
     "email": "budi.santoso@example.com",
     "password": "Password123!"
   }
   ```

   *(Simpan `"id"` UUID pengguna dari *response* untuk digunakan sebagai `"user_id"` saat membuat order).*

2. **Category (`POST /categories`)**

   ```json
   {
     "name": "Kopi & Minuman",
     "description": "Berbagai pilihan biji kopi, kopi bubuk, dan minuman siap seduh."
   }
   ```

   *(Simpan `"id"` UUID kategori dari *response* untuk digunakan sebagai `"category_id"` saat membuat produk).*

3. **Product (`POST /products`)**

   ```json
   {
     "name": "Kopi Arabika Gayo 250g",
     "description": "Biji kopi sangrai medium asal Aceh dengan aroma floral dan cokelat.",
     "price": 85000.0,
     "stock": 25,
     "category_id": "df13c155-d126-464a-ac31-220d79fb3b1c"
   }
   ```

   *(Ganti `"category_id"` sesuai UUID kategori aktif bila perlu, lalu simpan `"id"` UUID produk dari *response* untuk `"product_id"` pada order).*

4. **Orders (`POST /orders`)**
   ```json
   {
     "user_id": "<UUID_USER_DARI_RESPONSE_REGISTER>",
     "items": [
       {
         "product_id": "<UUID_PRODUCT_DARI_RESPONSE_PRODUCTS>",
         "quantity": 2
       }
     ]
   }
   ```
   _(Pastikan status respons `201` dengan pesan `"order berhasil dibuat"`, lalu verifikasi stok produk berkurang dan data tersimpan di `GET /orders`)._
