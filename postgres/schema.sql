-- =====================================================================
-- schema-revoshop.sql  -  database for RevoShop
-- Tables: users, categories, products, orders, order_items
-- =====================================================================


-- =====================================================================
-- PART 1: create the database  (run on "postgres")
-- =====================================================================
CREATE DATABASE revoshop_db;


-- =====================================================================
-- PART 2: create tables and data  (run on "revoshop_db")
-- =====================================================================

-- ---------- users ----------
CREATE TABLE users (
    id          	UUID 		PRIMARY KEY DEFAULT gen_random_uuid(),
    username        VARCHAR(50) 	NOT NULL UNIQUE,
    name        	VARCHAR(100) 	NOT NULL,
    email       	VARCHAR(150) 	NOT NULL UNIQUE,
    password_hash	VARCHAR(255)	NOT NULL,
    role            VARCHAR(20) 	NOT NULL DEFAULT 'customer',
    created_at  	TIMESTAMPTZ 	NOT NULL DEFAULT NOW()
);

-- ---------- categories ----------
CREATE TABLE categories (
    id          UUID 		PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(120) 	NOT NULL UNIQUE,
    slug	VARCHAR(120), 			--teks ramah url untuk SEO
    is_active	BOOLEAN 	DEFAULT TRUE
);

-- ---------- products ----------
CREATE TABLE products (
    id          UUID 		PRIMARY KEY DEFAULT gen_random_uuid(),
    category_id UUID 		    NOT NULL,
    name        VARCHAR(120) 	NOT NULL UNIQUE,
    price       NUMERIC(10,2) 	NOT NULL CONSTRAINT price_non_negative CHECK (price >= 0),
    stock       INTEGER 	NOT NULL DEFAULT 0 CONSTRAINT stock_must_positive CHECK (stock >= 0),
    CONSTRAINT fk_products_category 
	FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
);

-- ---------- orders ----------
CREATE TABLE orders (
    id          	UUID 		PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     	UUID 		NOT NULL,
    total_amount	NUMERIC(14,2)	NOT NULL CONSTRAINT total_positive CHECK (total_amount >= 0),	
    order_date  	TIMESTAMPTZ 	NOT NULL DEFAULT NOW(),
    status      	VARCHAR(20) 	NOT NULL DEFAULT 'pending' CONSTRAINT status_in_list CHECK (status IN ('pending','processing','shipped','delivered','cancelled')),
    CONSTRAINT fk_orders_user 
	FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT
);

-- ---------- order_items ----------
CREATE TABLE order_items (
    order_id    UUID 		NOT NULL ,
    product_id  UUID 		NOT NULL ,
    quantity    INTEGER 	NOT NULL CONSTRAINT quantity_non_negative CHECK (quantity > 0),
    unit_price	NUMERIC(14,2)	NOT NULL CONSTRAINT unit_price_non_negative CHECK (unit_price >= 0), --lock price
    created_at 	TIMESTAMPTZ	NOT NULL DEFAULT NOW(),
    PRIMARY KEY (order_id, product_id),
    CONSTRAINT fk_items_order 
	FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_items_product 
	FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
);

-- Indexes on FK columns
CREATE INDEX idx_products_category  ON products(category_id);
CREATE INDEX idx_orders_user        ON orders(user_id);
CREATE INDEX idx_order_items_order  ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
