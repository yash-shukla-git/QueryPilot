-- deterministic: all values derive from the series index, no random()
INSERT INTO suppliers (name, country)
SELECT 'Supplier ' || i, (ARRAY['China','Germany','USA','India','Vietnam','Italy'])[1 + i % 6]
FROM generate_series(1, 12) i;

INSERT INTO categories (name, parent_id) VALUES
 ('Electronics', NULL), ('Clothing', NULL), ('Home', NULL), ('Books', NULL), ('Sports', NULL),
 ('Phones', 1), ('Laptops', 1), ('Shoes', 2), ('Jackets', 2), ('Kitchen', 3), ('Furniture', 3), ('Fiction', 4);

INSERT INTO products (name, category_id, supplier_id, price, cost, active)
SELECT 'Product ' || i, 1 + i % 12, 1 + i % 12,
       round((10 + (i * 37) % 490)::numeric, 2),
       round((5 + (i * 37) % 490) * 0.6, 2),
       i % 15 <> 0
FROM generate_series(1, 60) i;

INSERT INTO inventory (product_id, quantity_on_hand, reorder_level, warehouse)
SELECT i, (i * 53) % 200, 40, (ARRAY['East','West','Central'])[1 + i % 3]
FROM generate_series(1, 60) i;

INSERT INTO coupons (code, discount_percent, valid_until)
SELECT 'SAVE' || (i * 5), i * 5, DATE '2025-12-31' + i * 30
FROM generate_series(1, 6) i;

INSERT INTO customers (first_name, last_name, email, signup_date, loyalty_tier)
SELECT (ARRAY['Aarav','Maya','Liam','Sofia','Noah','Priya','Ethan','Chen','Olivia','Omar'])[1 + i % 10],
       (ARRAY['Smith','Patel','Garcia','Kim','Nguyen','Brown','Rossi','Khan'])[1 + i % 8],
       'user' || i || '@example.com',
       DATE '2023-01-01' + (i * 7) % 900,
       (ARRAY['bronze','bronze','silver','gold'])[1 + i % 4]
FROM generate_series(1, 200) i;

INSERT INTO addresses (customer_id, city, state, country, is_default)
SELECT 1 + i % 200,
       (ARRAY['Austin','Berlin','Mumbai','Toronto','Lyon','Seattle','Pune','Denver'])[1 + i % 8],
       (ARRAY['TX','BE','MH','ON','ARA','WA','MH','CO'])[1 + i % 8],
       (ARRAY['USA','Germany','India','Canada','France','USA','India','USA'])[1 + i % 8],
       i <= 200
FROM generate_series(1, 260) i;

INSERT INTO orders (customer_id, address_id, coupon_id, order_date, status)
SELECT c, 1 + (c - 1) % 200, CASE WHEN i % 5 = 0 THEN 1 + i % 6 END,
       DATE '2024-01-01' + (i * 11) % 700,
       (ARRAY['delivered','delivered','delivered','shipped','paid','pending','cancelled','refunded'])[1 + i % 8]
FROM (SELECT i, 1 + (i * 17) % 200 AS c FROM generate_series(1, 800) i) t;

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 1 + (o.id + k) % 4, p.price
FROM orders o
CROSS JOIN generate_series(1, 3) k
JOIN products p ON p.id = 1 + (o.id * k * 7) % 60
WHERE k <= 1 + o.id % 3;

UPDATE orders o SET total_amount = s.t
FROM (SELECT order_id, sum(quantity * unit_price) t FROM order_items GROUP BY order_id) s
WHERE s.order_id = o.id;

INSERT INTO payments (order_id, method, amount, paid_at)
SELECT id, (ARRAY['card','card','paypal','bank_transfer','cash_on_delivery'])[1 + id % 5], total_amount, order_date + 1
FROM orders WHERE status IN ('paid','shipped','delivered','refunded');

INSERT INTO shipments (order_id, carrier, shipped_date, delivered_date)
SELECT id, (ARRAY['DHL','FedEx','UPS','BlueDart'])[1 + id % 4], order_date + 2,
       CASE WHEN status = 'delivered' THEN order_date + 4 + id % 6 END
FROM orders WHERE status IN ('shipped','delivered');

INSERT INTO reviews (product_id, customer_id, rating, created_at)
SELECT 1 + (i * 13) % 60, 1 + (i * 29) % 200, 1 + (i * i + i) % 5, DATE '2024-03-01' + (i * 3) % 600
FROM generate_series(1, 500) i;
