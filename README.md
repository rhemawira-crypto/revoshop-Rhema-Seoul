# RevoShop — E-commerce Backend

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-316192?style=flat&logo=postgresql&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-REST%20API-000000?style=flat&logo=flask&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-137A7F?style=flat)
![Status](<https://img.shields.io/badge/Checkpoint-3%20(Final)-success?style=flat>)
![pytest](https://img.shields.io/badge/pytest-test%20suite-0A9EDC?style=flat&logo=pytest&logoColor=white)
![Locust](https://img.shields.io/badge/Locust-load%20testing-00A98F?style=flat)

RevoShop adalah backend e-commerce berbasis Flask untuk mengelola users, categories, products, dan orders. Relasi many-to-many antara orders dan products direpresentasikan oleh `order_items`, yang juga menyimpan kuantitas dan harga saat transaksi. Checkpoint 3 menyelesaikan full CRUD untuk modul products, categories, dan orders, beserta validasi dan QA menggunakan pytest serta Locust.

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

## Endpoint API

Saat ini endpoint tidak mewajibkan bearer token atau autentikasi sesi. `POST /auth/login` memverifikasi kredensial dan mengembalikan data user, tetapi belum menerbitkan token.

| Method & Path                | Auth note | Keterangan                                                                         |
| ---------------------------- | --------- | ---------------------------------------------------------------------------------- |
| `POST /users`                | Publik    | Registrasi user baru; role ditetapkan server sebagai `customer`.                   |
| `POST /auth/login`           | Publik    | Login menggunakan email dan password.                                              |
| `GET /users`                 | Publik    | Daftar user dengan jumlah order.                                                   |
| `GET /users/<id>`            | Publik    | Detail user dan jumlah order; ID harus berupa UUID.                                |
| `GET /products`              | Publik    | Daftar products dari database.                                                     |
| `GET /products/<id>`         | Publik    | Detail product, termasuk category.                                                 |
| `POST /products`             | Publik    | Membuat product dengan payload tervalidasi.                                        |
| `PUT /products/<id>`         | Publik    | Memperbarui data product.                                                          |
| `DELETE /products/<id>`      | Publik    | Menghapus product jika tidak direferensikan order aktif.                           |
| `GET /categories`            | Publik    | Daftar categories beserta jumlah product.                                          |
| `GET /categories/<id>`       | Publik    | Detail category beserta products terkait.                                          |
| `POST /categories`           | Publik    | Membuat category.                                                                  |
| `PUT /categories/<id>`       | Publik    | Memperbarui category.                                                              |
| `DELETE /categories/<id>`    | Publik    | Menghapus category jika tidak memiliki product terkait.                            |
| `GET /orders?user_id=<uuid>` | Publik    | Daftar order milik user yang ditentukan, termasuk item dan detail ringkas product. |
| `GET /orders/<id>`           | Publik    | Detail order beserta items, user, dan detail product.                              |
| `POST /orders`               | Publik    | Membuat order; memvalidasi item, stok, dan harga lalu mengurangi stok.             |
| `PUT /orders/<id>`           | Publik    | Memperbarui status order saja.                                                     |
| `DELETE /orders/<id>`        | Publik    | Menghapus order.                                                                   |

## Setup Lokal

Prasyarat: Python, PostgreSQL, dan database RevoShop yang dapat diakses dari lingkungan lokal. pgAdmin dapat digunakan untuk membuat database dan memeriksa skema.

1. Buat dan aktifkan virtual environment (contoh PowerShell di Windows):

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. Pasang dependensi aplikasi, QA, dan Waitress:

   ```bash
   pip install -r requirements.txt waitress
   ```

3. Salin `.env.example` menjadi `.env`, kemudian atur konfigurasi:

   ```dotenv
   DATABASE_URL=postgresql+psycopg2://postgres:<password>@localhost:5432/revoshop
   SECRET_KEY=<secret-key>
   FLASK_DEBUG=False
   ```

   Buat nilai `SECRET_KEY` acak dengan:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   `DATABASE_URL` dan `SECRET_KEY` wajib tersedia. `FLASK_DEBUG` mengatur mode debug dan secara default bernilai `False`. Jangan commit file `.env` atau kredensial database.

   Untuk menjalankan pytest, tambahkan URL database test yang **terpisah** dari database development:

   ```dotenv
   TEST_DATABASE_URL=postgresql+psycopg2://postgres:<password>@localhost:5432/revoshop_test
   ```

4. Terapkan migrasi:

   ```bash
   flask db upgrade
   ```

5. Untuk menjalankan API dalam pengembangan, gunakan Flask:

   ```bash
   flask --app app run --debug
   ```

   Untuk load test, jalankan server dengan Waitress seperti dijelaskan pada bagian Quality Assurance.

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

**GET** `/products` — mengambil daftar produk

![Postman GET](docs/screenshots/postman-get.png)

**POST** `/products` — membuat produk baru

![Postman POST](docs/screenshots/postman-post.png)

**PUT** `/products/<id>` — memperbarui produk

![Postman PUT](docs/screenshots/postman-put.png)

**DELETE** `/products/<id>` — menghapus produk

![Postman DELETE](docs/screenshots/postman-delete.png)

### pgAdmin — Local Database Tables

Tabel `users`, `categories`, `products`, `orders`, dan `order_items` setelah seed data dijalankan:

![pgAdmin Tables](docs/screenshots/pgadmin-tables.png)

### Locust — Load Test Dashboard (Optional)

Dashboard Locust saat simulasi sequential user journey (register → browse products → create order → fetch order) dijalankan dengan beban 50–200 concurrent users:

![Locust Dashboard](docs/screenshots/locust-dashboard.png)
