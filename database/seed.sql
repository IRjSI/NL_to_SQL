
-- Enable foreign key enforcement
PRAGMA foreign_keys = ON;

-- 1. CUSTOMERS
INSERT INTO customers (id, name, email, city, created_at)
VALUES
(1, 'Aarav Sharma', 'aarav@example.com', 'Mumbai', '2026-01-10'),
(2, 'Riya Mehta', 'riya@example.com', 'Jaipur', '2026-01-15'),
(3, 'Kabir Patel', 'kabir@example.com', 'Ahmedabad', '2026-02-01'),
(4, 'Ananya Singh', 'ananya@example.com', 'Delhi', '2026-02-12'),
(5, 'Vivaan Rao', 'vivaan@example.com', 'Bengaluru', '2026-03-05');


-- 2. PRODUCTS
INSERT INTO products (id, name, category, price, stock)
VALUES
(1, 'Wireless Mouse', 'Electronics', 799, 50),
(2, 'Mechanical Keyboard', 'Electronics', 2499, 20),
(3, 'Notebook Set', 'Stationery', 299, 100),
(4, 'Water Bottle', 'Accessories', 499, 35),
(5, 'Desk Lamp', 'Home Decor', 1299, 0);


-- 3. ORDERS
INSERT INTO orders (id, customer_id, order_date, status)
VALUES
(1, 1, '2026-03-10', 'delivered'),
(2, 2, '2026-03-12', 'delivered'),
(3, 1, '2026-04-02', 'delivered'),
(4, 3, '2026-04-15', 'pending'),
(5, 4, '2026-05-01', 'cancelled'),
(6, 5, '2026-05-10', 'delivered'),
(7, 2, '2026-06-05', 'delivered'),
(8, 3, '2026-06-20', 'cancelled'),
(9, 1, '2026-07-11', 'pending'),
(10, 4, '2026-07-25', 'delivered');


-- 4. ORDER ITEMS
INSERT INTO order_items (id, order_id, product_id, quantity, unit_price)
VALUES
(1, 1, 1, 2, 799),
(2, 1, 3, 1, 299),

(3, 2, 2, 1, 2499),
(4, 2, 4, 2, 499),

(5, 3, 1, 1, 799),
(6, 3, 2, 1, 2399),

(7, 4, 3, 3, 299),
(8, 4, 4, 1, 499),

(9, 5, 2, 1, 2499),

(10, 6, 1, 1, 799),
(11, 6, 3, 2, 299),

(12, 7, 4, 3, 499),
(13, 7, 1, 1, 749),

(14, 8, 2, 2, 2399),

(15, 9, 3, 5, 299),
(16, 9, 4, 2, 499),

(17, 10, 1, 2, 799),
(18, 10, 2, 1, 2499);
