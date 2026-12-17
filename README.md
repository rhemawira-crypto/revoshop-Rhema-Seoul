# RevoShop — E-Commerce Backend & Database Architecture

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-316192?style=flat&logo=postgresql&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-REST%20API-000000?style=flat&logo=flask&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-137A7F?style=flat)
![Status](<https://img.shields.io/badge/Checkpoint-2%20(Flask%20API%2C%20Migrations%20%26%20Security%20QC)-success?style=flat>)

**RevoShop** adalah proyek _backend_ e-commerce yang dirancang untuk mengelola data pengguna, kategori produk, katalog produk, pesanan, serta rincian item pesanan (_line items_) secara terstruktur. Setelah membangun fondasi database relasional pada **Checkpoint 1**, pengembangan berlanjut ke **Checkpoint 2** dengan membangun _backend_ **Flask**, model **SQLAlchemy**, migrasi skema menggunakan **Flask-Migrate / Alembic**, pengujian _endpoint_ secara manual menggunakan **Postman**, serta perbaikan keamanan & validasi berdasarkan hasil review mentor.

---

## 🔄 Software Development Life Cycle (SDLC) RevoShop — Checkpoint 2

| Tahap SDLC                             | Fokus Utama di RevoShop                                                                                                                                                                                                                                   | Output / Artefak                                           |
| :------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------- |
| **1. Planning & Requirement Analysis** | Menentukan kebutuhan `User` (`id`, `username`, `email` unik, `password_hash`, `created_at`), lalu `role` ditambahkan belakangan via migrasi terpisah — mengikuti urutan resmi Brief Checkpoint 2.                                                         | Dokumen kebutuhan, ruang lingkup Checkpoint 2              |
| **2. System & Database Design**        | Merancang relasi 1-ke-N (`users`→`orders`, `categories`→`products`) dan N-ke-N (`orders`↔`products` lewat `order_items`), tipe data `UUID`/`TIMESTAMPTZ`/`NUMERIC`, `CHECK` constraint, serta aturan `ON DELETE` yang konsisten dengan nullability kolom. | Model SQLAlchemy, skema PostgreSQL                         |
| **3. Implementation**                  | Model ORM (`User`, `Category`, `Product`, `Order`, `OrderItem`), migrasi Alembic bertahap, route Flask (`GET /products` hardcoded, `POST /register`, `GET /users/<id>`, dan modul tambahan `categories`/`products`/`orders` berbasis DB).                 | `models/`, `routes/`, `migrations/`, `app.py`              |
| **4. Testing & Validation**            | QC Postman untuk seluruh endpoint + kasus gagal (400/404/409), verifikasi pgAdmin untuk kolom `role` & relasi many-to-many `order_items`, serta `flask db check` untuk sinkronisasi model↔DB.                                                             | Hasil Postman, screenshot pgAdmin, output `flask db check` |
| **5. Deployment & Maintenance**        | Kredensial database dipindah ke `.env` (tidak lagi hardcode), commit bertahap per fitur, dokumentasi diperbarui mengikuti setiap revisi.                                                                                                                  | `.env.example`, riwayat commit GitHub, `README.md`         |

### Revisi Keamanan & Bug (hasil review mentor — Pak Sam)

- **Role dikunci di server** — `POST /register` mengabaikan `role` dari payload client; `role` selalu di-set `"customer"` di kode, tidak pernah dibaca dari input user. Mencegah privilege escalation ke `admin`.
- **Kredensial DB di `.env`** — `app.py` membaca `DATABASE_URL` murni dari environment variable (`os.environ.get`), tanpa fallback password hardcode. Password PostgreSQL yang sempat ter-commit ke git history sudah dirotasi.
- **Database error details stay server-side** — API errors use JSON with actionable English messages. A single validation error is returned as `{"error": "..."}`; multiple validation errors use `{"errors": ["...", "..."]}`. Database exception details are logged on the server and never returned to clients.
- **Migrasi `role` terpisah dari tabel awal** — migrasi pertama (`create_initials_table`) membuat seluruh tabel (termasuk `username` di `users`) **tanpa** kolom `role`; migrasi kedua (`add_role_column_to_users`) menambahkan `role` dengan `server_default='customer'`, dibuktikan tidak mengganggu baris lama.
- **FK `products.category_id` diperbaiki jadi `ON DELETE RESTRICT`** (sebelumnya `SET NULL`, padahal kolomnya `NOT NULL` — kontradiktif dan berisiko error saat kategori dihapus).
- **Validasi input diperketat** agar tidak memicu HTTP 500:
  - `name` produk ditolak (400) jika > 120 karakter.
  - `price` ditolak (400) jika `NaN` / `Infinity` / tidak valid — dicek dengan `Decimal.is_finite()`.
  - `quantity` pada order ditolak (400) jika bukan integer murni (menolak float seperti `1.9`/`2.0` dan boolean), tidak lagi diam-diam dibulatkan oleh `int()`.
  - `product_id` duplikat dalam satu array `items` pada `POST /orders` ditolak (400) sebelum stok diproses, mencegah `IntegrityError` pada primary key komposit `order_items`.

---

## 📁 Struktur Repositori

```text
revoshop/
├── app.py                      # Inisialisasi Flask + SQLAlchemy, load DATABASE_URL dari .env
├── models/                     # User, Category, Product, Order, OrderItem (association object)
├── routes/                     # user_routes, category_routes, product_routes, order_routes, helpers
├── migrations/
│   └── versions/
│       ├── 01e13f0f3d6e_create_initials_table.py   # Buat semua tabel (users TANPA role)
│       └── a45a29598eb5_add_role_column_to_users.py # Tambah kolom role (server_default customer)
├── postgres/
│   ├── schema.sql
│   ├── seed.sql
│   └── query.sql
├── .env.example                 # Template DATABASE_URL (tanpa kredensial asli)
├── .gitignore                   # venv/, __pycache__/, *.pyc, .env
├── requirements.txt
└── README.md
```

> File `routes.py` duplikat di root (versi lama yang masih membaca `role` dari client) **sudah dihapus** — hanya folder `routes/` yang dipakai.

---

## 🧩 Model & Relasi

| Model       | Tabel         | Catatan Penting                                                                                                                                                                                                                                  |
| :---------- | :------------ | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `User`      | `users`       | `id` (UUID), `username` (unik), `name`, `email` (unik), `password_hash`, `role` (`server_default='customer'`, ditambahkan via migrasi terpisah), `created_at`                                                                                    |
| `Category`  | `categories`  | `id`, `name` (unik), `slug`, `is_active`                                                                                                                                                                                                         |
| `Product`   | `products`    | `category_id` → FK ke `categories.id` **`ON DELETE RESTRICT`**, `price`/`stock` dengan `CHECK >= 0`                                                                                                                                              |
| `Order`     | `orders`      | `user_id` → FK `ON DELETE RESTRICT` (melindungi riwayat transaksi), `status` dibatasi `CHECK` ke 5 nilai valid                                                                                                                                   |
| `OrderItem` | `order_items` | **Association object** untuk relasi many-to-many `Order`↔`Product`, PK komposit `(order_id, product_id)`, menyimpan `quantity` & `unit_price` (harga terkunci saat transaksi) — dipilih dibanding `db.Table()` polos karena butuh kolom tambahan |

---

## 🌐 Endpoint API

| Method & Path            | Sumber Data              | Keterangan                                                                                                          |
| :----------------------- | :----------------------- | :------------------------------------------------------------------------------------------------------------------ |
| `GET /products`          | Hardcoded (list of dict) | Sesuai scope warm-up Checkpoint 2, `jsonify()`                                                                      |
| `GET /products/<int:id>` | Hardcoded                | 404 jika id tidak ada di list                                                                                       |
| `POST /register`         | DB                       | `role` dikunci `"customer"` di server                                                                               |
| `POST /login`            | DB                       | Memverifikasi password dengan hash tersimpan; kredensial salah mendapat 401                                         |
| `GET /users`             | DB                       | List semua user + `orders_count`                                                                                    |
| `GET /users/<uuid:id>`   | DB                       | 200 / 404 (tidak ditemukan) / 400 (format UUID salah)                                                               |
| `POST /categories`       | DB                       | Validasi nama unik, `is_active` boolean                                                                             |
| `POST /products`         | DB                       | Validasi `name` ≤120 char, `price` finite ≥0, kategori harus aktif                                                  |
| `POST /orders`           | DB                       | Validasi `quantity` integer >0, tolak duplikat `product_id`, cek stok & kategori aktif, kunci harga ke `unit_price` |
| `GET /orders`            | DB                       | List order lengkap dengan `items` & info produk/user                                                                |

---

## 🛠️ Setup Lokal, Migrasi & Menjalankan Server Flask

1. **Aktifkan virtual environment dan pasang dependensi**

   ```bash
   python -m venv venv
   source venv/Scripts/activate   # Windows Git Bash/PowerShell
   pip install -r requirements.txt
   ```

2. **Konfigurasi kredensial database (.env)**
   Salin `.env.example` menjadi `.env`, lalu isi:

   ```
   DATABASE_URL=postgresql+psycopg2://postgres:<password_baru>@localhost:5432/revoshop_db
   ```

   `.env` **tidak** ikut di-commit (lihat `.gitignore`). Jangan pernah hardcode password di `app.py`.

3. **Jalankan migrasi secara berurutan**

   ```bash
   flask db upgrade
   flask db check   # pastikan model & DB sinkron (abaikan false-negative pada perubahan ondelete FK, cek manual di pgAdmin)
   ```

4. **Jalankan server Flask**
   ```bash
   flask --app app run --debug
   ```

---

## 🧪 Pengujian API Manual dengan Postman & pgAdmin (QC Checkpoint 2)

### Checklist Postman

- `GET /products` → 200, 5 item hardcoded
- `GET /products/2` → 200 · `GET /products/999` → 404
- `POST /register` dengan `role: "admin"` di body → tetap tersimpan sebagai `"customer"`
- `POST /login` dengan email dan password valid → 200 · password salah atau email tidak terdaftar → 401
- `GET /users/<id>` valid → 200 · id tidak ada → 404 · format salah → 400
- `POST /products` dengan `name` >120 karakter → 400 · `price: "NaN"` / `"Infinity"` → 400
- `POST /orders` dengan `quantity: 1.9` atau `2.0` → 400 · dua `product_id` sama dalam satu order → 400
- `POST /orders` dengan ≥2 produk berbeda → 201 (bukti many-to-many)

### Checklist pgAdmin

- Tabel `users`: kolom `role` ada, baris lama otomatis `role = 'customer'` tanpa `UPDATE` manual
- Tabel `products`: constraint FK `category_id` berstatus `ON DELETE RESTRICT`
- Tabel `order_items`: satu `order_id` terhubung ke ≥2 `product_id` berbeda

---

## 📌 Catatan Scope

Sesuai Brief, **full CRUD untuk setiap modul (products, categories, orders, auth) belum menjadi fokus Checkpoint 2** — endpoint `POST /categories`, `POST /products`, dan `POST /orders` dibangun lebih awal sebagai persiapan Checkpoint 3, di luar kewajiban minimum checkpoint ini.
