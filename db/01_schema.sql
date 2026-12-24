CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE customers (
  id serial PRIMARY KEY,
  first_name text NOT NULL,
  last_name text NOT NULL,
  email text NOT NULL UNIQUE,
  signup_date date NOT NULL,
  loyalty_tier text NOT NULL CHECK (loyalty_tier IN ('bronze','silver','gold'))
);
COMMENT ON TABLE customers IS 'People who buy from the store, with signup date and loyalty tier';

CREATE TABLE addresses (
  id serial PRIMARY KEY,
  customer_id int NOT NULL REFERENCES customers(id),
  city text NOT NULL,
  state text NOT NULL,
  country text NOT NULL,
  is_default boolean NOT NULL
);
COMMENT ON TABLE addresses IS 'Shipping addresses of customers (city, state, country)';

CREATE TABLE suppliers (
  id serial PRIMARY KEY,
  name text NOT NULL,
  country text NOT NULL
);
COMMENT ON TABLE suppliers IS 'Companies that supply the products';

CREATE TABLE categories (
  id serial PRIMARY KEY,
  name text NOT NULL,
  parent_id int REFERENCES categories(id)
);
COMMENT ON TABLE categories IS 'Product categories, optionally nested through parent_id';

CREATE TABLE products (
  id serial PRIMARY KEY,
  name text NOT NULL,
  category_id int NOT NULL REFERENCES categories(id),
  supplier_id int NOT NULL REFERENCES suppliers(id),
  price numeric(10,2) NOT NULL,
  cost numeric(10,2) NOT NULL,
  active boolean NOT NULL
);
COMMENT ON TABLE products IS 'Catalog of products with selling price, cost, category and supplier';

CREATE TABLE inventory (
  product_id int PRIMARY KEY REFERENCES products(id),
  quantity_on_hand int NOT NULL,
  reorder_level int NOT NULL,
  warehouse text NOT NULL
);
COMMENT ON TABLE inventory IS 'Current stock level per product and warehouse';

CREATE TABLE coupons (
  id serial PRIMARY KEY,
  code text NOT NULL UNIQUE,
  discount_percent int NOT NULL,
  valid_until date NOT NULL
);
COMMENT ON TABLE coupons IS 'Discount codes that can be applied to orders';

CREATE TABLE orders (
  id serial PRIMARY KEY,
  customer_id int NOT NULL REFERENCES customers(id),
  address_id int NOT NULL REFERENCES addresses(id),
  coupon_id int REFERENCES coupons(id),
  order_date date NOT NULL,
  status text NOT NULL CHECK (status IN ('pending','paid','shipped','delivered','cancelled','refunded')),
  total_amount numeric(12,2) NOT NULL DEFAULT 0
);
COMMENT ON TABLE orders IS 'Customer orders with date, status and total amount';

CREATE TABLE order_items (
  id serial PRIMARY KEY,
  order_id int NOT NULL REFERENCES orders(id),
  product_id int NOT NULL REFERENCES products(id),
  quantity int NOT NULL,
  unit_price numeric(10,2) NOT NULL
);
COMMENT ON TABLE order_items IS 'Line items of an order: product, quantity and unit price (revenue = quantity * unit_price)';

CREATE TABLE payments (
  id serial PRIMARY KEY,
  order_id int NOT NULL REFERENCES orders(id),
  method text NOT NULL CHECK (method IN ('card','paypal','bank_transfer','cash_on_delivery')),
  amount numeric(12,2) NOT NULL,
  paid_at date NOT NULL
);
COMMENT ON TABLE payments IS 'Payments made for orders, with payment method and amount';

CREATE TABLE shipments (
  id serial PRIMARY KEY,
  order_id int NOT NULL REFERENCES orders(id),
  carrier text NOT NULL,
  shipped_date date NOT NULL,
  delivered_date date
);
COMMENT ON TABLE shipments IS 'Shipments of orders with carrier and shipped and delivered dates';

CREATE TABLE reviews (
  id serial PRIMARY KEY,
  product_id int NOT NULL REFERENCES products(id),
  customer_id int NOT NULL REFERENCES customers(id),
  rating int NOT NULL CHECK (rating BETWEEN 1 AND 5),
  created_at date NOT NULL
);
COMMENT ON TABLE reviews IS 'Product ratings from 1 to 5 written by customers';

CREATE TABLE schema_embeddings (
  table_name text PRIMARY KEY,
  description text NOT NULL,
  embedding vector(768) NOT NULL
);
