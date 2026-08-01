-- =====================================================================
-- E-Commerce Database System -- Sample Data
-- CS4092 Database Design and Development, Summer 2026, Final Project
--
-- Run schema.sql before this file.
--
-- The data is chosen to exercise the design, not just to fill space:
--   * Customer 8 has no saved card   -> partial participation in Owns
--   * Purchases 1, 3, 7 charged prices that differ from today's catalog
--     price -> demonstrates why UnitPriceAtPurchase exists
--   * Seven products sit below a stock of 10 -> low-stock report
--   * All four purchase statuses appear
-- =====================================================================

-- ---------------------------------------------------------------------
-- Staff
-- ---------------------------------------------------------------------
INSERT INTO Staff (StaffID, FirstName, LastName, Email, Role, HireDate) VALUES
 (1, 'Elena',  'Vasquez',  'elena.vasquez@shop.example',  'Store Manager',       '2021-03-15'),
 (2, 'Ryan',   'Patel',    'ryan.patel@shop.example',     'Inventory Associate', '2022-07-01'),
 (3, 'Nia',    'Thompson', 'nia.thompson@shop.example',   'Catalog Editor',      '2023-01-09'),
 (4, 'Owen',   'Brady',    'owen.brady@shop.example',     'Inventory Associate', '2023-06-20'),
 (5, 'Mei',    'Chen',     'mei.chen@shop.example',       'Store Manager',       '2020-11-02');

-- ---------------------------------------------------------------------
-- Customer
-- ---------------------------------------------------------------------
INSERT INTO Customer (CustomerID, FirstName, LastName, Email, Phone, Address, RegistrationDate) VALUES
 (1, 'Marcus', 'Webb',    'marcus.webb@example.com',    '513-555-0142', '418 Ludlow Ave, Cincinnati, OH 45220',   '2025-09-14'),
 (2, 'Priya',  'Raman',   'priya.raman@example.com',    '513-555-0198', '2210 Vine St, Cincinnati, OH 45219',     '2025-11-02'),
 (3, 'Daniel', 'Okoye',   'daniel.okoye@example.com',   '614-555-0177', '77 High St, Columbus, OH 43215',         '2026-01-20'),
 (4, 'Sofia',  'Herrera', 'sofia.herrera@example.com',  '859-555-0121', '905 Madison Ave, Covington, KY 41011',   '2026-02-11'),
 (5, 'James',  'Lin',     'james.lin@example.com',      '513-555-0160', '61 Erie Ave, Cincinnati, OH 45208',      '2026-03-05'),
 (6, 'Aisha',  'Bello',   'aisha.bello@example.com',    '937-555-0133', '340 Wayne Ave, Dayton, OH 45402',        '2026-04-18'),
 (7, 'Tomas',  'Novak',   'tomas.novak@example.com',    '513-555-0109', '1520 Race St, Cincinnati, OH 45202',     '2026-05-27'),
 (8, 'Grace',  'Kim',     'grace.kim@example.com',      '513-555-0186', '88 Oakley Sq, Cincinnati, OH 45209',     '2026-07-19');

-- ---------------------------------------------------------------------
-- Product
-- ---------------------------------------------------------------------
INSERT INTO Product (ProductID, Name, Description, Category, Price, StockQuantity, ManagedByStaffID) VALUES
 (1,  'Wireless Noise-Cancelling Headphones', 'Over-ear headphones with 30-hour battery life',      'Electronics', 249.99, 42, 3),
 (2,  'Mechanical Keyboard TKL',              'Tenkeyless mechanical keyboard, brown switches',      'Electronics', 129.50, 18, 3),
 (3,  'USB-C Docking Station',                'Dual-monitor dock with 90W power delivery',           'Electronics', 189.00,  7, 3),
 (4,  '1080p Webcam',                         'Full HD webcam with dual noise-cancelling mics',      'Electronics',  74.99, 55, 3),
 (5,  'Portable SSD 1TB',                     'USB 3.2 external solid-state drive',                  'Electronics', 119.99, 23, 2),
 (6,  'Bluetooth Speaker',                    'Water-resistant portable speaker, 12-hour battery',   'Electronics',  89.95, 31, 2),
 (7,  'Standing Desk Converter',              'Adjustable sit-stand desktop riser',                  'Office',      219.00, 12, 1),
 (8,  'Ergonomic Office Chair',               'Mesh-back task chair with lumbar support',            'Office',      349.00,  5, 1),
 (9,  'Dual Monitor Arm',                     'Clamp-mount articulating arm for two displays',       'Office',      134.99,  9, 1),
 (10, 'LED Desk Lamp',                        'Dimmable desk lamp with USB charging port',           'Office',       44.50, 60, 4),
 (11, 'Whiteboard 4x3',                       'Magnetic dry-erase board with aluminium frame',       'Office',       79.00, 14, 4),
 (12, 'Espresso Machine',                     'Semi-automatic espresso maker with steam wand',       'Home',        429.00,  6, 5),
 (13, 'Air Purifier',                         'HEPA air purifier rated for 400 sq ft',               'Home',        199.99, 21, 5),
 (14, 'Cast Iron Skillet 12in',               'Pre-seasoned cast iron skillet',                      'Home',         54.95, 38, 5),
 (15, 'Robot Vacuum',                         'Self-charging robot vacuum with mapping',             'Home',        299.00,  8, 5),
 (16, 'Adjustable Dumbbell Set',              'Pair of 5-52.5 lb adjustable dumbbells',              'Fitness',     279.00, 11, 4),
 (17, 'Yoga Mat Premium',                     '6mm non-slip exercise mat with carry strap',          'Fitness',      39.99, 74, 4),
 (18, 'Resistance Band Kit',                  'Five-band set with door anchor and handles',          'Fitness',      24.99,  3, 4),
 (19, 'Insulated Backpack 30L',               'Weatherproof hiking pack with cooler compartment',    'Outdoors',     94.00, 27, 2),
 (20, 'Camping Lantern',                      'Rechargeable LED lantern, 1000 lumens',               'Outdoors',     32.50,  4, 2);

-- ---------------------------------------------------------------------
-- CreditCard  (weak entity: CardID restarts at 1 for each customer)
-- Customer 8 intentionally has no card on file.
-- ---------------------------------------------------------------------
INSERT INTO CreditCard (CustomerID, CardID, CardType, Last4Digits, ExpiryDate, NameOnCard) VALUES
 (1, 1, 'VISA',       '4412', '2028-04-30', 'MARCUS WEBB'),
 (1, 2, 'MASTERCARD', '8890', '2027-09-30', 'MARCUS WEBB'),
 (2, 1, 'VISA',       '2231', '2029-01-31', 'PRIYA RAMAN'),
 (3, 1, 'AMEX',       '7702', '2027-11-30', 'DANIEL OKOYE'),
 (3, 2, 'VISA',       '1156', '2028-06-30', 'DANIEL OKOYE'),
 (4, 1, 'MASTERCARD', '6673', '2028-02-29', 'SOFIA HERRERA'),
 (5, 1, 'VISA',       '3390', '2029-05-31', 'JAMES LIN'),
 (5, 2, 'DISCOVER',   '8814', '2027-12-31', 'JAMES LIN'),
 (6, 1, 'MASTERCARD', '5527', '2028-08-31', 'AISHA BELLO'),
 (7, 1, 'VISA',       '9041', '2029-03-31', 'TOMAS NOVAK');

-- ---------------------------------------------------------------------
-- Purchase
-- TotalAmount is inserted as 0 and recomputed from the line items by the
-- UPDATE at the bottom of this file, so the stored total can never drift
-- out of step with PurchaseItem.
-- ---------------------------------------------------------------------
INSERT INTO Purchase (PurchaseID, CustomerID, CardID, PurchaseDate, TotalAmount, Status) VALUES
 (1,  1, 1, '2026-05-02 10:14:00', 0, 'DELIVERED'),
 (2,  1, 2, '2026-05-18 16:42:00', 0, 'DELIVERED'),
 (3,  2, 1, '2026-05-21 09:05:00', 0, 'DELIVERED'),
 (4,  3, 1, '2026-06-03 13:27:00', 0, 'SHIPPED'),
 (5,  3, 2, '2026-06-09 19:50:00', 0, 'DELIVERED'),
 (6,  4, 1, '2026-06-14 11:33:00', 0, 'CANCELLED'),
 (7,  5, 1, '2026-06-20 08:19:00', 0, 'DELIVERED'),
 (8,  5, 2, '2026-06-28 15:02:00', 0, 'SHIPPED'),
 (9,  6, 1, '2026-07-02 12:48:00', 0, 'DELIVERED'),
 (10, 1, 1, '2026-07-08 17:11:00', 0, 'SHIPPED'),
 (11, 7, 1, '2026-07-12 10:26:00', 0, 'PENDING'),
 (12, 2, 1, '2026-07-16 14:55:00', 0, 'PENDING'),
 (13, 3, 1, '2026-07-20 20:07:00', 0, 'PENDING'),
 (14, 4, 1, '2026-07-25 09:40:00', 0, 'PENDING');

-- ---------------------------------------------------------------------
-- PurchaseItem
-- Note purchases 1, 3, 7 and 13: the unit price charged differs from the
-- product's current catalog price, which is exactly the historical
-- accuracy the separate UnitPriceAtPurchase column exists to protect.
-- ---------------------------------------------------------------------
INSERT INTO PurchaseItem (PurchaseID, ProductID, Quantity, UnitPriceAtPurchase) VALUES
 (1,  1,  1, 239.99),   -- catalog price has since risen to 249.99
 (1,  10, 2,  44.50),
 (2,  4,  1,  74.99),
 (2,  17, 2,  39.99),
 (3,  8,  1, 329.00),   -- catalog price has since risen to 349.00
 (3,  9,  1, 134.99),
 (4,  12, 1, 429.00),
 (4,  14, 1,  54.95),
 (5,  2,  1, 129.50),
 (5,  5,  1, 119.99),
 (5,  18, 2,  24.99),
 (6,  16, 1, 279.00),
 (7,  13, 1, 189.99),   -- catalog price has since risen to 199.99
 (7,  15, 1, 299.00),
 (8,  6,  2,  89.95),
 (8,  19, 1,  94.00),
 (9,  3,  1, 189.00),
 (9,  7,  1, 219.00),
 (10, 11, 1,  79.00),
 (10, 20, 3,  32.50),
 (10, 17, 1,  39.99),
 (11, 1,  1, 249.99),
 (11, 4,  1,  74.99),
 (12, 14, 2,  54.95),
 (12, 10, 1,  44.50),
 (13, 5,  2, 109.99),   -- catalog price has since risen to 119.99
 (13, 6,  1,  89.95),
 (13, 18, 1,  24.99),
 (14, 16, 1, 279.00),
 (14, 17, 1,  39.99),
 (14, 10, 2,  44.50);

-- ---------------------------------------------------------------------
-- Recompute the stored derived total from the line items.
-- ---------------------------------------------------------------------
UPDATE Purchase p
SET TotalAmount = (
    SELECT SUM(pi.Quantity * pi.UnitPriceAtPurchase)
    FROM PurchaseItem pi
    WHERE pi.PurchaseID = p.PurchaseID
);

-- ---------------------------------------------------------------------
-- Advance the SERIAL sequences past the explicitly inserted IDs, so that
-- later inserts from the application do not collide with this data.
-- (PostgreSQL only -- MySQL AUTO_INCREMENT adjusts on its own.)
-- ---------------------------------------------------------------------
SELECT setval('staff_staffid_seq',       (SELECT MAX(StaffID)    FROM Staff));
SELECT setval('customer_customerid_seq', (SELECT MAX(CustomerID) FROM Customer));
SELECT setval('product_productid_seq',   (SELECT MAX(ProductID)  FROM Product));
SELECT setval('purchase_purchaseid_seq', (SELECT MAX(PurchaseID) FROM Purchase));
