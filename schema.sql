PRAGMA foreign_keys = ON;

CREATE TABLE categories (
    category_id   INTEGER PRIMARY KEY,
    category_name TEXT UNIQUE NOT NULL
);

CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    industry    TEXT,
    city        TEXT,
    email       TEXT UNIQUE NOT NULL,
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE products (
    product_id   INTEGER PRIMARY KEY,
    product_code TEXT UNIQUE NOT NULL,
    name         TEXT NOT NULL,
    category_id  INTEGER REFERENCES categories(category_id),
    unit_price   REAL CHECK (unit_price > 0),
    stock_qty    INTEGER DEFAULT 0 CHECK (stock_qty >= 0)
);

CREATE TABLE orders (
    order_id         INTEGER PRIMARY KEY,
    customer_id      INTEGER NOT NULL REFERENCES customers(customer_id),
    order_date       TEXT NOT NULL,
    status           TEXT DEFAULT 'Draft'
                     CHECK (status IN ('Draft','Submitted','Approved','Shipped','Cancelled')),
    discount_percent REAL DEFAULT 0 CHECK (discount_percent BETWEEN 0 AND 30),
    cancel_reason    TEXT
);

CREATE TABLE order_items (
    item_id    INTEGER PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(order_id),
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    quantity   INTEGER CHECK (quantity > 0),
    unit_price REAL NOT NULL,
    UNIQUE (order_id, product_id)
);

CREATE TABLE users (
    user_id       INTEGER PRIMARY KEY,
    username      TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role          TEXT CHECK (role IN ('CLERK','MANAGER'))
);