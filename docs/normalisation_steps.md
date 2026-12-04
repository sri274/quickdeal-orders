# Normalisation of the flat sheet

## Flat sheet (unnormalised)
| order | date | customer | city | items (product:qty) | product names | category | price | disc |
|-------|------|----------|------|---------------------|---------------|----------|-------|------|
| 1001 | 2026-11-03 | Apex Solutions | Chennai | P001:2, P002:5 | Laptop Pro 14, Wireless Mouse | Computers, Accessories | 65000, 800 | 5 |
| 1002 | 2026-11-05 | BrightEdge Retail | Bengaluru | P003:10, P002:10 | Mechanical Keyboard, Wireless Mouse | Accessories, Accessories | 3500, 800 | 0 |

Problem: cells hold several values (items, names, categories, prices).

## Step 1: 1NF (one row per order line, every cell a single value)
Key: (order_id, product_code)

| order_id | date | customer | city | product_code | product_name | category | price | qty | disc |
|----------|------|----------|------|--------------|--------------|----------|-------|-----|------|
| 1001 | 2026-11-03 | Apex Solutions | Chennai | P001 | Laptop Pro 14 | Computers | 65000 | 2 | 5 |
| 1001 | 2026-11-03 | Apex Solutions | Chennai | P002 | Wireless Mouse | Accessories | 800 | 5 | 5 |
| 1002 | 2026-11-05 | BrightEdge Retail | Bengaluru | P003 | Mechanical Keyboard | Accessories | 3500 | 10 | 0 |
| 1002 | 2026-11-05 | BrightEdge Retail | Bengaluru | P002 | Wireless Mouse | Accessories | 800 | 10 | 0 |

Problem: order details (date, customer, city, disc) depend only on order_id,
and product details (name, category, price) depend only on product_code.
These are partial dependencies on the composite key.

## Step 2: 2NF (remove partial dependencies)
- orders(order_id PK, date, customer, city, disc)
- products(product_code PK, product_name, category, price)
- order_items(order_id, product_code, qty), PK = (order_id, product_code)

Problem: city depends on customer, and category depends on the product,
not directly on the key (transitive dependencies).

## Step 3: 3NF (remove transitive dependencies)
Final tables:
- customers(customer_id PK, name, industry, city, email)
- categories(category_id PK, category_name)
- products(product_id PK, product_code, name, category_id FK, unit_price, stock_qty)
- orders(order_id PK, customer_id FK, order_date, status, discount_percent, cancel_reason)
- order_items(item_id PK, order_id FK, product_id FK, quantity, unit_price)

Every non-key column now depends on the key, the whole key, and nothing but the key.