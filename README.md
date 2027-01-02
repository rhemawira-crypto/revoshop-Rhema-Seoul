# RevoShop — E-commerce Backend

RevoShop adalah aplikasi backend REST API e-commerce berbasis Flask untuk mengelola pengguna, kategori, produk, dan pesanan. Aplikasi ini dibangun dengan Flask + SQLAlchemy untuk model dan ORM, PostgreSQL sebagai database, serta JWT untuk autentikasi dan pembatasan akses berbasis role admin dan customer. API ini menyelesaikan kebutuhan operasi e-commerce yang aman dan terstruktur melalui registrasi/login, CRUD, pengelolaan stok, pemrosesan pesanan, serta kontrol akses.

## Prerequisites

- Python 3.10 atau lebih baru, sesuai dengan lingkungan dependensi pada `requirements.txt`.
- PostgreSQL untuk database development dan database test terpisah.
- pip untuk memasang dependency Python.
- Git untuk clone repository.

## Local Setup

1. Clone repository dan masuk ke folder proyek:

   ```bash
   git clone https://github.com/rhemawira-crypto/revoshop-Rhema-Seoul.git
   cd revoshop-Rhema-Seoul
   ```

2. Buat dan aktifkan virtual environment.

   Windows (PowerShell):

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   Linux/macOS:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Pasang seluruh dependency:

   ```bash
   pip install -r requirements.txt
   ```

4. Buat PostgreSQL database development dan test, misalnya `revoshop` dan `revoshop_test`.

5. Salin contoh environment:

   ```bash
   cp .env.example .env
   ```

   Di Windows PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

   Isi `.env` dengan `DATABASE_URL`, `TEST_DATABASE_URL`, `SECRET_KEY`, dan `FLASK_DEBUG` sebagaimana dijelaskan pada bagian Environment Variables.

6. Generate `SECRET_KEY` dengan perintah berikut:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Tempel hasilnya sebagai nilai `SECRET_KEY` pada file `.env`.

7. Terapkan seluruh migration ke database development:

   ```bash
   flask db upgrade
   ```

8. Jalankan server Flask dalam mode debug:

   ```bash
   flask --app app run --debug
   ```

   API tersedia secara default di `http://127.0.0.1:5000`.

## Running Tests

Jalankan suite test dengan perintah persis berikut:

```bash
pytest tests/ -v
```

Pastikan `TEST_DATABASE_URL` sudah diisi pada `.env` dan menunjuk ke database test yang terpisah dari `DATABASE_URL`. Database test dapat membuat dan menghapus tabel saat pengujian, jadi jangan gunakan database development atau database produksi sebagai target test.

## API Endpoints

| Method | Path               | Auth/Role                                                                                                             | Description                                                         |
| ------ | ------------------ | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| POST   | `/users`           | Publik (tanpa token)                                                                                                  | Registrasi user baru sebagai customer.                              |
| POST   | `/register`        | Publik (tanpa token)                                                                                                  | Alias registrasi user baru sebagai customer.                        |
| POST   | `/auth/register`   | Publik (tanpa token)                                                                                                  | Registrasi user baru sebagai customer.                              |
| POST   | `/auth/login`      | Publik (tanpa token)                                                                                                  | Login menggunakan email dan password, lalu mengembalikan JWT token. |
| GET    | `/products`        | Bearer token (JWT)                                                                                                    | Melihat daftar produk untuk semua role.                             |
| GET    | `/products/<id>`   | Bearer token (JWT)                                                                                                    | Melihat detail produk untuk semua role.                             |
| POST   | `/products`        | Bearer token (JWT) + role admin                                                                                       | Membuat produk baru.                                                |
| PUT    | `/products/<id>`   | Bearer token (JWT) + role admin                                                                                       | Memperbarui produk.                                                 |
| DELETE | `/products/<id>`   | Bearer token (JWT) + role admin                                                                                       | Menghapus produk.                                                   |
| GET    | `/categories`      | Bearer token (JWT)                                                                                                    | Melihat daftar kategori untuk semua role.                           |
| GET    | `/categories/<id>` | Bearer token (JWT)                                                                                                    | Melihat detail kategori untuk semua role.                           |
| POST   | `/categories`      | Bearer token (JWT) + role admin                                                                                       | Membuat kategori baru.                                              |
| PUT    | `/categories/<id>` | Bearer token (JWT) + role admin                                                                                       | Memperbarui kategori.                                               |
| DELETE | `/categories/<id>` | Bearer token (JWT) + role admin                                                                                       | Menghapus kategori.                                                 |
| GET    | `/users`           | Bearer token (JWT) + role admin                                                                                       | Melihat daftar seluruh user.                                        |
| GET    | `/users/<id>`      | Bearer token (JWT); admin atau diri sendiri                                                                           | Melihat detail user yang bersangkutan.                              |
| GET    | `/orders`          | Bearer token (JWT); admin melihat semua atau customer melihat pesanan sendiri                                         | Melihat daftar pesanan.                                             |
| GET    | `/orders/<id>`     | Bearer token (JWT); admin atau pemilik order                                                                          | Melihat detail pesanan.                                             |
| POST   | `/orders`          | Bearer token (JWT); role apapun, hanya untuk diri sendiri kecuali admin                                               | Membuat pesanan dan memvalidasi stok.                               |
| PUT    | `/orders/<id>`     | Bearer token (JWT); customer hanya dapat mengubah pending menjadi cancelled milik sendiri, transisi lain khusus admin | Memperbarui status pesanan.                                         |
| DELETE | `/orders/<id>`     | Bearer token (JWT); pemilik pesanan berstatus pending/cancelled, atau admin dengan batasan yang sama                  | Menghapus pesanan.                                                  |

### Contoh Register

Request:

```http
POST /users
Content-Type: application/json

{
  "username": "rhema",
  "name": "Rhema",
  "email": "rhema@example.com",
  "password": "Password123"
}
```

Response:

```http
HTTP/1.1 201 Created

{
  "message": "Registration completed successfully.",
  "user": {
    "id": "<uuid>",
    "username": "rhema",
    "name": "Rhema",
    "email": "rhema@example.com",
    "role": "customer"
  }
}
```

### Contoh Login

Request:

```http
POST /auth/login
Content-Type: application/json

{
  "email": "rhema@example.com",
  "password": "Password123"
}
```

Response:

```http
HTTP/1.1 200 OK

{
  "message": "Login successful.",
  "token": "<jwt-token>",
  "user": {
    "id": "<uuid>",
    "username": "rhema",
    "role": "customer"
  }
}
```

Gunakan token pada header request berikutnya:

```http
Authorization: Bearer <jwt-token>
```

### Contoh Create Order

Request:

```http
POST /orders
Authorization: Bearer <jwt-token>
Content-Type: application/json

{
  "items": [
    {
      "product_id": "<uuid-product>",
      "quantity": 1
    }
  ]
}
```

Response:

```http
HTTP/1.1 201 Created

{
  "message": "Order created successfully.",
  "order": {
    "id": "<uuid-order>",
    "status": "pending",
    "total_amount": "100000",
    "items": [
      {
        "product_id": "<uuid-product>",
        "quantity": 1,
        "unit_price": "100000"
      }
    ]
  }
}
```

## Environment Variables

Variable environment dibaca dari file `.env`; contoh lengkap tersedia di `.env.example`.

- `DATABASE_URL`: URL koneksi PostgreSQL untuk database development/aplikasi, misalnya `postgresql://username:password@localhost:5432/revoshop`.
- `TEST_DATABASE_URL`: URL database PostgreSQL test yang terpisah dari `DATABASE_URL`. Suite test dapat membuat dan menghapus tabel, sehingga database test tidak boleh dipakai sebagai database development atau produksi.
- `SECRET_KEY`: Secret key untuk menandatangani dan memverifikasi JWT. Gunakan nilai acak yang panjang dan rahasia.
- `FLASK_DEBUG`: Mengaktifkan mode debug Flask bila bernilai `True`, `1`, atau `yes`; gunakan `False` di luar development.

## Fitur yang Diimplementasikan

1. **Full CRUD products, categories, dan orders** melalui endpoint berbasis database.
2. **Relasi many-to-many order–product** melalui association object `order_items`, termasuk `quantity` dan `unit_price`.
3. **Validasi input berlapis** untuk presence, tipe, serta range/nilai; validasi product dan category menggunakan helper reusable `validate_product_payload` dan `validate_category_payload`.
4. **Error handling konsisten**: kegagalan database ditangani dengan rollback, dicatat di log server, dan menghasilkan status HTTP yang sesuai (400, 404, 409, 422, atau 500).
5. **Product delete guard**: product tidak dapat dihapus jika masih direferensikan oleh order aktif berstatus `pending`, `processing`, atau `shipped`.
6. **Category delete guard**: category tidak dapat dihapus selama masih memiliki product terkait.

## Teknologi

- Python, Flask, SQLAlchemy, Flask-Migrate / Alembic
- PostgreSQL dan pgAdmin
- pytest untuk pengujian
- Locust dan Waitress untuk load testing
- python-dotenv untuk konfigurasi environment

## Struktur Repositori

```text
backend-project/
├── app.py
├── locustfile.py
├── models/
│   ├── category.py
│   ├── order.py
│   ├── order_item.py
│   ├── product.py
│   └── user.py
├── routes/
│   ├── category_routes.py
│   ├── helpers.py
│   ├── order_routes.py
│   ├── product_routes.py
│   ├── session_routes.py
│   └── user_routes.py
├── migrations/
│   └── versions/
│       ├── 01e13f0f3d6e_create_initials_table.py
│       ├── a45a29598eb5_add_role_column_to_users.py
│       ├── fabe6b13ad6d_fix_products_category_id_fk_ondelete_to_.py
│       └── add_server_default_uuid_to_categories_and_products_id.py
├── postgres/
│   ├── query.sql
│   ├── schema.sql
│   └── seed.sql
├── tests/
│   ├── conftest.py
│   └── test_categories.py
├── .env.example
├── requirements.txt
└── README.md
```

## Quality Assurance

### pytest

Jalankan suite test:

```bash
pytest tests/ -v
```

`TEST_DATABASE_URL` harus menunjuk ke database test yang terpisah. Fixture test membuat dan membersihkan tabel selama test berjalan agar data development tidak digunakan atau terhapus.

### Locust

Load test harus menggunakan Waitress, **bukan `flask run`**. Development server Flask single-threaded dan tidak merepresentasikan perilaku server yang sesuai untuk simulasi user konkuren.

Di terminal pertama, jalankan API dengan Waitress:

```bash
waitress-serve --host=127.0.0.1 --port=5000 app:app
```

Di terminal kedua, jalankan validasi headless kecil:

```bash
locust -f locustfile.py --host=http://127.0.0.1:5000 --headless --users 5 --spawn-rate 1 --run-time 1m
```

Untuk memakai Web UI Locust di `http://127.0.0.1:8089`:

```bash
locust -f locustfile.py --host=http://127.0.0.1:5000 --web-host=127.0.0.1 --web-port=8089
```

Di UI, mulai dari 50 user dan naikkan bertahap hingga 200 sesuai kapasitas lingkungan. Journey Locust menjalankan registrasi user, mengambil daftar products, mengambil satu product secara acak, membuat order, lalu mengambil detail order secara berurutan. Pastikan database memiliki user dan product/category aktif yang cukup untuk menjalankan journey tersebut.

## 📸 Screenshots

### Postman — Full CRUD Testing

**GET** `/users` — mengambil daftar pengguna

![Postman GET Users](docs/screenshots/1.png)

**POST** `/auth/login` — login pengguna

![Postman POST Login](docs/screenshots/2.png)

**GET** `/categories` — mengambil daftar kategori

![Postman GET Categories](docs/screenshots/3.png)

**POST** `/categories` — membuat kategori baru

![Postman POST Category](docs/screenshots/4.png)

**GET** `/products` — mengambil daftar produk

![Postman GET Products](docs/screenshots/5.png)

**POST** `/products` — membuat produk baru

![Postman POST Products](docs/screenshots/6.png)

**GET** `/orders` — mengambil daftar pesanan

![Postman GET Orders](docs/screenshots/7.png)

**POST** `/orders` — membuat pesanan baru

![Postman POST Order](docs/screenshots/8.png)

**PUT** `/orders/<id>` — memperbarui status pesanan

![Postman PUT Order](docs/screenshots/9.png)

**GET** `/products` — verifikasi stok setelah pesanan dibuat

![Postman GET Products After Order](docs/screenshots/10.png)

**DELETE** `/orders/<id>` — gagal menghapus pesanan sebelum dibatalkan (409 Conflict)

![Postman DELETE Order Conflict](docs/screenshots/11.png)

**DELETE** `/orders/<id>` — menghapus pesanan berhasil (200 OK)

![Postman DELETE Order Success](docs/screenshots/12.png)

**DELETE** `/categories/<id>` — gagal menghapus kategori yang masih memiliki produk (400 Bad Request)

![Postman DELETE Category Conflict](docs/screenshots/13.png)

**DELETE** `/products/<id>` — menghapus produk berhasil (200 OK)

![Postman DELETE Product Success](docs/screenshots/14.png)

**DELETE** `/categories/<id>` — menghapus kategori berhasil setelah produk dihapus (200 OK)

![Postman DELETE Category Success](docs/screenshots/15.png)

### pgAdmin — Local Database Tables

Tabel `users`, `categories`, `products`, `orders`, dan `order_items` setelah seed data dijalankan:

![pgAdmin Tables](docs/screenshots/pgadmin-tables.png)

### Render — Hosted Database Instance (Production)

Verifikasi bahwa database PostgreSQL production di Render sudah ter-deploy dengan benar melalui pgAdmin (External Connection) — tabel `users`, `categories`, `products`, `orders`, dan `order_items` beserta struktur relasinya terkonfirmasi live di production:

![Render Production DB — Tables](docs/screenshots/16.png)

![Render Production DB — Table Structure & Relationships](docs/screenshots/17.png)

![Render Production DB — Seed Data Live in Production](docs/screenshots/18.png)

### Locust — Load Test Dashboard (Optional)

Dashboard Locust saat simulasi sequential user journey (register → browse products → create order → fetch order) dijalankan dengan beban 50–200 concurrent users:

![Locust Dashboard](docs/screenshots/locust-dashboard.png)
