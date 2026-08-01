# E-Commerce Database System


**CS4092 — Database Design and Development · Summer 2026 · Final Project**

A relational database backend for a small online retail store, with a
Python command-line application demonstrating application-level
interaction with the database.

Developed with AI assistance (Claude). I specified the requirements and domain, reviewed and tested all code, identified and fixed bugs during testing, and can explain every design decision and line of implementation.

---

## Repository Structure

```
.
├── docs/
│   ├── design-document.pdf     Phases 1–3: requirements, ER model, schema
│   ├── er-diagram.pdf          Full-resolution ER diagram (Chen notation)
│   └── er-diagram.png
├── sql/
│   ├── schema.sql              Phase 4: DDL for all six relations
│   ├── data.sql                Phase 4: sample data
│   └── queries.sql             Phase 5: five demonstration queries
├── app/
│   ├── app.py                  CLI menus and input handling
│   ├── operations.py           Business logic — every DB read and write
│   ├── db.py                   Connection management
│   ├── requirements.txt
│   └── .env.example
└── README.md
```

---

## The Database

Six relations, derived from the ER diagram in `docs/`:

| Relation | Purpose |
|---|---|
| `Customer` | Registered shoppers |
| `Staff` | Employees who maintain the catalog |
| `Product` | Catalog items with current price and stock |
| `CreditCard` | **Weak entity** — cards saved to a customer account |
| `Purchase` | Order header: customer, card, date, total, status |
| `PurchaseItem` | Resolves the M:N *Contains* relationship between Purchase and Product |

Three design decisions carry most of the weight:

**`CreditCard` is a weak entity.** A saved card has no meaning outside the
account that owns it, so its primary key is the composite
`(CustomerID, CardID)` — `CardID` is only unique within a customer.

**`Purchase` references `(CustomerID, CardID)` as one composite foreign
key.** Because `CreditCard`'s primary key already contains its owner,
this single constraint makes it structurally impossible to pay with
another customer's card. No application-level check is required.

**`PurchaseItem.UnitPriceAtPurchase` stores the price actually charged.**
Product prices change; completed orders must not. Without this column,
editing a product's price would silently rewrite the value of every
past order containing it.

---

## Setup

### 1. Create the database

```bash
createdb ecommerce
psql -d ecommerce -f sql/schema.sql
psql -d ecommerce -f sql/data.sql
```

Loads 5 staff, 8 customers, 20 products, 10 saved cards, 14 purchases,
and 31 line items.

### 2. Install dependencies

```bash
cd app
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure the connection

```bash
cp .env.example .env      # then edit with your credentials
```

Or export directly:

```bash
export DB_HOST=localhost DB_NAME=ecommerce DB_USER=postgres DB_PASSWORD=...
```

Credentials are read from the environment and never committed.

### 4. Run

```bash
python app.py
```

Sign in as a customer with `marcus.webb@example.com`, or as staff with
`elena.vasquez@shop.example`.

---

## Features

**Customer** — browse the catalog; search by name, category, and price
range; view and add saved cards; place a multi-item order; view full
order history with the prices actually paid.

**Staff** — add products; update prices; restock; low-stock report with
the responsible staff member; view and filter all purchases; advance
order status; sales and customer-spend reports.

### Transaction handling

`place_order()` in `operations.py` is the one operation that touches
several tables at once. It runs inside a single transaction: product
rows are locked with `SELECT ... FOR UPDATE`, stock is verified, the
purchase header and line items are written, stock is decremented, and
the stored total is recomputed from the line items. If any step fails,
the entire order rolls back — stock decremented with no purchase row is
never possible.

---

## Demonstration Queries

`sql/queries.sql` contains five queries covering joins, aggregation, and
subqueries:

1. **Four-table join** — customers and the products they bought above $100
2. **`GROUP BY` … `HAVING`** — lifetime spend per customer over a threshold
3. **`LEFT OUTER JOIN`** — low-stock report including unassigned products
4. **Correlated `NOT EXISTS`** — customers who have never ordered
5. **Aggregation across M:N** — best sellers by revenue collected

Run them all with:

```bash
psql -d ecommerce -f sql/queries.sql
```

---

## Verifying the Constraints

Business rules are enforced by the database, not just the application.
Each of these is rejected:

```sql
-- BR-1: paying with a card you do not own
INSERT INTO Purchase (CustomerID, CardID, TotalAmount, Status)
VALUES (2, 2, 50.00, 'PENDING');

-- BR-8: deleting a product that appears in a past order
DELETE FROM Product WHERE ProductID = 1;

-- BR-4: a line item with zero quantity
INSERT INTO PurchaseItem VALUES (1, 5, 0, 99.99);
```

---

## Demo Walkthrough

Suggested order for the video:

1. **Schema** — `\d+ creditcard` and `\d+ purchase` in psql; point out the
   composite primary key and the composite foreign key.
2. **Queries** — run `sql/queries.sql`. In query 5, note where
   `AvgPricePaid` differs from `CurrentPrice`: that gap is the historical
   pricing design working.
3. **Constraint enforcement** — paste the three failing statements above
   and show the database refusing each one.
4. **CLI as a customer** — search the catalog, add a card, place a
   multi-item order, view the order in history.
5. **CLI as staff** — run the low-stock report, restock an item, change a
   product's price, then show in order history that past orders kept the
   old price.
6. **Rollback** — attempt an order for more units than exist; show the
   error, then show stock is unchanged.

---

## Environment

PostgreSQL 16 and Python 3.10+. For MySQL, see the notes at the top of
`sql/schema.sql`: replace `SERIAL` with `INT AUTO_INCREMENT` and drop the
`setval` calls at the end of `data.sql`.
