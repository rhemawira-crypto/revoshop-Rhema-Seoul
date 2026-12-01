-- =====================================================================
-- queries.sql  -  Analytical & operational queries for RevoShop
-- Run on "revoshop_db" after schema.sql and seed.sql
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1A. SELECT dasar & DISTINCT
-- Mengambil daftar status pesanan unik yang ada di tabel orders.
-- ---------------------------------------------------------------------
SELECT DISTINCT status
FROM orders
ORDER BY status ASC;


-- ---------------------------------------------------------------------
-- 1B. Kombinasi WHERE + ORDER BY + LIMIT (wajib sesuai brief)
-- Mencari produk aktif/tersedia dengan stok >= 50 dan harga >= 100.000,
-- diurutkan dari harga tertinggi, lalu diambil 3 teratas.
-- ---------------------------------------------------------------------
SELECT name, price, stock
FROM products
WHERE stock >= 50
  AND price >= 100000.00
ORDER BY price DESC, name ASC
LIMIT 3;


-- ---------------------------------------------------------------------
-- 1C. Filtering teks (ILIKE) & rentang nilai (BETWEEN / IN)
-- Mencari pesanan dengan status tertentu dan total di atas 400.000.
-- ---------------------------------------------------------------------
SELECT id, user_id, total_amount, status, order_date
FROM orders
WHERE status IN ('delivered', 'shipped')
  AND total_amount >= 400000.00
ORDER BY order_date DESC;

-- ---------------------------------------------------------------------
-- 2A. INNER JOIN antar banyak tabel
-- Menampilkan detail item pesanan lengkap: nama pembeli, status order,
-- nama kategori, nama produk, jumlah, harga terkunci, dan subtotal baris.
-- Hanya menampilkan baris yang memiliki kecocokan di semua tabel terkait.
-- ---------------------------------------------------------------------
SELECT
    u.name AS customer_name,
    o.status AS order_status,
    c.name AS category_name,
    p.name AS product_name,
    oi.quantity,
    oi.unit_price,
    (oi.quantity * oi.unit_price) AS line_subtotal
FROM order_items oi
INNER JOIN orders o     ON o.id = oi.order_id
INNER JOIN users u      ON u.id = o.user_id
INNER JOIN products p   ON p.id = oi.product_id
INNER JOIN categories c ON c.id = p.category_id
ORDER BY u.name ASC, p.name ASC;


-- ---------------------------------------------------------------------
-- 2B. LEFT JOIN
-- Menampilkan seluruh pengguna beserta jumlah order mereka.
-- Pengguna yang belum pernah berbelanja (seperti Farid Hassan) tetap
-- muncul dengan total_orders = 0 dan total_spent = 0.00.
-- ---------------------------------------------------------------------
SELECT
    u.id,
    u.name,
    u.email,
    COUNT(o.id) AS total_orders,
    COALESCE(SUM(o.total_amount), 0.00) AS total_spent
FROM users u
LEFT JOIN orders o ON o.user_id = u.id
GROUP BY u.id, u.name, u.email
ORDER BY total_spent DESC, u.name ASC;


-- ---------------------------------------------------------------------
-- 2C. RIGHT JOIN
-- Menampilkan seluruh kategori produk beserta produk di dalamnya.
-- Dengan meletakkan categories di sisi kanan RIGHT JOIN, kategori yang
-- belum punya produk (jika ada) tetap ikut tampil.
-- ---------------------------------------------------------------------
SELECT
    p.name AS product_name,
    p.price,
    c.name AS category_name,
    c.is_active
FROM products p
RIGHT JOIN categories c ON c.id = p.category_id
ORDER BY c.name ASC, p.name ASC NULLS LAST;


-- ---------------------------------------------------------------------
-- 2D. FULL OUTER JOIN (cek data tidak berpasangan di kedua sisi)
-- Berguna untuk audit relasi antara users dan orders.
-- ---------------------------------------------------------------------
SELECT
    u.name AS customer_name,
    o.id AS order_id,
    o.status,
    o.total_amount
FROM users u
FULL OUTER JOIN orders o ON o.user_id = u.id
ORDER BY u.name ASC NULLS LAST;


-- ---------------------------------------------------------------------
-- 3A. GROUP BY + HAVING
-- Menghitung total unit terjual dan omzet item per produk, lalu menyaring
-- hanya produk yang total kuantitas terjualnya >= 2.
-- ---------------------------------------------------------------------
SELECT
    p.name AS product_name,
    SUM(oi.quantity) AS total_units_sold,
    SUM(oi.quantity * oi.unit_price) AS gross_item_revenue
FROM order_items oi
JOIN products p ON p.id = oi.product_id
GROUP BY p.id, p.name
HAVING SUM(oi.quantity) >= 2
ORDER BY gross_item_revenue DESC;


-- ---------------------------------------------------------------------
-- 3B. Kategori dengan nilai transaksi item tertinggi (terbatas 2 teratas)
-- ---------------------------------------------------------------------
SELECT
    c.name AS category_name,
    COUNT(DISTINCT oi.order_id) AS orders_count,
    SUM(oi.quantity) AS units_sold,
    SUM(oi.quantity * oi.unit_price) AS total_sales
FROM categories c
JOIN products p    ON p.category_id = c.id
JOIN order_items oi ON oi.product_id = p.id
GROUP BY c.id, c.name
HAVING SUM(oi.quantity * oi.unit_price) > 300000.00
ORDER BY total_sales DESC
LIMIT 2;

-- ---------------------------------------------------------------------
-- 4A. Subquery (NOT EXISTS)
-- Mencari pengguna yang belum pernah membuat pesanan sama sekali.
-- ---------------------------------------------------------------------
SELECT
    u.id,
    u.name,
    u.email,
    u.created_at
FROM users u
WHERE NOT EXISTS (
    SELECT 1
    FROM orders o
    WHERE o.user_id = u.id
)
ORDER BY u.name ASC;