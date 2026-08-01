-- =====================================================================
-- E-Commerce Database System -- Demonstration Queries
-- CS4092 Database Design and Development, Summer 2026, Final Project
--
-- Five queries, each exercising a different part of the schema.
-- Run schema.sql and data.sql first.
-- =====================================================================


-- ---------------------------------------------------------------------
-- QUERY 1 (multi-table)
-- Customers together with the products they purchased, restricted to
-- products whose price at the time of sale exceeded $100.
--
-- Joins four relations: Customer -> Purchase -> PurchaseItem -> Product.
-- Note the filter is on UnitPriceAtPurchase, not Product.Price: the
-- question is what the customer actually paid, not what the item costs
-- today.
-- ---------------------------------------------------------------------
SELECT c.FirstName || ' ' || c.LastName AS Customer,
       p.Name                            AS Product,
       pi.Quantity,
       pi.UnitPriceAtPurchase            AS PricePaid,
       pu.PurchaseDate::DATE             AS PurchaseDate
FROM Customer c
JOIN Purchase     pu ON c.CustomerID  = pu.CustomerID
JOIN PurchaseItem pi ON pu.PurchaseID = pi.PurchaseID
JOIN Product      p  ON pi.ProductID  = p.ProductID
WHERE pi.UnitPriceAtPurchase > 100.00
ORDER BY c.LastName, pu.PurchaseDate;


-- ---------------------------------------------------------------------
-- QUERY 2 (aggregation with GROUP BY and HAVING)
-- Total lifetime spend per customer, counting only completed orders,
-- and listing only customers who have spent more than $400.
--
-- HAVING filters on the aggregate; WHERE filters the rows that feed it.
-- ---------------------------------------------------------------------
SELECT c.CustomerID,
       c.FirstName || ' ' || c.LastName AS Customer,
       COUNT(DISTINCT pu.PurchaseID)    AS Orders,
       SUM(pu.TotalAmount)              AS LifetimeSpend
FROM Customer c
JOIN Purchase pu ON c.CustomerID = pu.CustomerID
WHERE pu.Status <> 'CANCELLED'
GROUP BY c.CustomerID, c.FirstName, c.LastName
HAVING SUM(pu.TotalAmount) > 400.00
ORDER BY LifetimeSpend DESC;


-- ---------------------------------------------------------------------
-- QUERY 3 (multi-table, operational report)
-- Low-stock report: every product with fewer than 10 units remaining,
-- along with the staff member responsible for restocking it.
--
-- LEFT JOIN because Manages has partial participation -- a product with
-- no assigned staff member must still appear in the report.
-- ---------------------------------------------------------------------
SELECT p.ProductID,
       p.Name          AS Product,
       p.Category,
       p.StockQuantity,
       COALESCE(s.FirstName || ' ' || s.LastName, 'UNASSIGNED') AS ManagedBy,
       s.Email         AS ContactEmail
FROM Product p
LEFT JOIN Staff s ON p.ManagedByStaffID = s.StaffID
WHERE p.StockQuantity < 10
ORDER BY p.StockQuantity ASC;


-- ---------------------------------------------------------------------
-- QUERY 4 (correlated subquery with NOT EXISTS)
-- Customers who have registered but never placed a purchase -- the
-- natural target list for a re-engagement campaign.
--
-- The subquery is correlated: it references c.CustomerID from the outer
-- query and is therefore re-evaluated for each candidate customer.
-- ---------------------------------------------------------------------
SELECT c.CustomerID,
       c.FirstName || ' ' || c.LastName AS Customer,
       c.Email,
       c.RegistrationDate
FROM Customer c
WHERE NOT EXISTS (
        SELECT 1
        FROM Purchase pu
        WHERE pu.CustomerID = c.CustomerID
      )
ORDER BY c.RegistrationDate;


-- ---------------------------------------------------------------------
-- QUERY 5 (aggregation across the M:N relationship)
-- Best-selling products by revenue actually collected, with each
-- product's share of units sold. Cancelled orders are excluded.
--
-- Revenue is computed from UnitPriceAtPurchase rather than
-- Product.Price, so historical price changes do not distort the report.
-- ---------------------------------------------------------------------
SELECT p.ProductID,
       p.Name     AS Product,
       p.Category,
       SUM(pi.Quantity)                          AS UnitsSold,
       SUM(pi.Quantity * pi.UnitPriceAtPurchase) AS Revenue,
       ROUND(AVG(pi.UnitPriceAtPurchase), 2)     AS AvgPricePaid,
       p.Price                                   AS CurrentPrice
FROM Product p
JOIN PurchaseItem pi ON p.ProductID  = pi.ProductID
JOIN Purchase     pu ON pi.PurchaseID = pu.PurchaseID
WHERE pu.Status <> 'CANCELLED'
GROUP BY p.ProductID, p.Name, p.Category, p.Price
ORDER BY Revenue DESC
LIMIT 10;
