-- =====================================================================
-- seed.sql  -  Sample data for RevoShop (run on "revoshop_db")
-- Matches schema_4.sql (UUID PK, DEFAULT NOW(), composite PK order_items)
-- =====================================================================


-- ---------------------------------------------------------------------
-- PART 1: Seed users
-- id (UUID) dan created_at (TIMESTAMPTZ) terisi otomatis
-- ---------------------------------------------------------------------
INSERT INTO users (username, name, email, password_hash) VALUES
('alice',  'Alice Johnson',  'alice@example.com',  '$2b$12$examplehashalice00000000000000000000000000000000001'),
('bob',    'Bob Smith',      'bob@example.com',    '$2b$12$examplehashbob000000000000000000000000000000000002'),
('carla',  'Carla Gomez',    'carla@example.com',  '$2b$12$examplehashcarla0000000000000000000000000000000003'),
('david',  'David Lee',      'david@example.com',  '$2b$12$examplehashdavid0000000000000000000000000000000004'),
('emma',   'Emma Wilson',    'emma@example.com',   '$2b$12$examplehashemma00000000000000000000000000000000005'),
('farid',  'Farid Hassan',   'farid@example.com',  '$2b$12$examplehashfarid0000000000000000000000000000000006');


-- ---------------------------------------------------------------------
-- PART 2: Seed categories
-- ---------------------------------------------------------------------
INSERT INTO categories (name, slug, is_active) VALUES
('Electronics', 'electronics', TRUE),
('Stationery',  'stationery',  TRUE),
('Home Office', 'home-office', TRUE),
('Lifestyle',   'lifestyle',   TRUE);


-- ---------------------------------------------------------------------
-- PART 3: Seed products
-- Mengambil category_id dari tabel categories berdasarkan nama
-- ---------------------------------------------------------------------
INSERT INTO products (category_id, name, price, stock) VALUES
((SELECT id FROM categories WHERE name = 'Electronics'), 'Wireless Mouse',       249000.00, 150),
((SELECT id FROM categories WHERE name = 'Electronics'), 'Mechanical Keyboard',  895000.00,  75),
((SELECT id FROM categories WHERE name = 'Electronics'), 'USB-C Hub',            390000.00, 120),
((SELECT id FROM categories WHERE name = 'Stationery'),  'Notebook (A5)',         47500.00, 500),
((SELECT id FROM categories WHERE name = 'Stationery'),  'Gel Pen Pack (10)',     72000.00, 400),
((SELECT id FROM categories WHERE name = 'Home Office'), 'Desk Lamp',            324000.00,  90),
((SELECT id FROM categories WHERE name = 'Home Office'), 'Ergonomic Chair',     1890000.00,  25),
((SELECT id FROM categories WHERE name = 'Lifestyle'),   'Water Bottle',         149500.00, 200),
((SELECT id FROM categories WHERE name = 'Lifestyle'),   'Backpack',             540000.00,  80);


-- ---------------------------------------------------------------------
-- PART 4: Seed orders & order_items
-- order_date tidak ditulis agar otomatis memakai DEFAULT NOW()
-- ---------------------------------------------------------------------
INSERT INTO orders (user_id, total_amount, status) VALUES
((SELECT id FROM users WHERE email = 'alice@example.com'),  391500.00, 'delivered'),
((SELECT id FROM users WHERE email = 'bob@example.com'),   1285000.00, 'shipped'),
((SELECT id FROM users WHERE email = 'carla@example.com'),  648000.00, 'pending'),
((SELECT id FROM users WHERE email = 'david@example.com'), 2189000.00, 'delivered'),
((SELECT id FROM users WHERE email = 'emma@example.com'),   360000.00, 'cancelled');

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
-- Order Alice
((SELECT o.id FROM orders o JOIN users u ON u.id = o.user_id WHERE u.email = 'alice@example.com'),
 (SELECT id FROM products WHERE name = 'Wireless Mouse'), 1, 249000.00),
((SELECT o.id FROM orders o JOIN users u ON u.id = o.user_id WHERE u.email = 'alice@example.com'),
 (SELECT id FROM products WHERE name = 'Notebook (A5)'), 3, 47500.00),

-- Order Bob
((SELECT o.id FROM orders o JOIN users u ON u.id = o.user_id WHERE u.email = 'bob@example.com'),
 (SELECT id FROM products WHERE name = 'Mechanical Keyboard'), 1, 895000.00),
((SELECT o.id FROM orders o JOIN users u ON u.id = o.user_id WHERE u.email = 'bob@example.com'),
 (SELECT id FROM products WHERE name = 'USB-C Hub'), 1, 390000.00),

-- Order Carla
((SELECT o.id FROM orders o JOIN users u ON u.id = o.user_id WHERE u.email = 'carla@example.com'),
 (SELECT id FROM products WHERE name = 'Desk Lamp'), 2, 324000.00),

-- Order David
((SELECT o.id FROM orders o JOIN users u ON u.id = o.user_id WHERE u.email = 'david@example.com'),
 (SELECT id FROM products WHERE name = 'Ergonomic Chair'), 1, 1890000.00),
((SELECT o.id FROM orders o JOIN users u ON u.id = o.user_id WHERE u.email = 'david@example.com'),
 (SELECT id FROM products WHERE name = 'Water Bottle'), 2, 149500.00),

-- Order Emma
((SELECT o.id FROM orders o JOIN users u ON u.id = o.user_id WHERE u.email = 'emma@example.com'),
 (SELECT id FROM products WHERE name = 'Gel Pen Pack (10)'), 5, 72000.00);