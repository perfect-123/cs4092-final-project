"""
Business logic layer.

Every database read and write lives here; app.py handles only menus and
input. Each function maps to one of the use cases in Section 1.6 of the
design document.
"""

from datetime import date
from decimal import Decimal

import psycopg2

from db import cursor

VALID_STATUSES = ("PENDING", "SHIPPED", "DELIVERED", "CANCELLED")


class OperationError(Exception):
    """Raised for business-rule failures the user should see explained."""


# =====================================================================
# Account lookup and registration
# =====================================================================

def register_customer(first, last, email, phone, address):
    """UC-1: create a customer account and return the new CustomerID."""
    try:
        with cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO Customer
                    (FirstName, LastName, Email, Phone, Address)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING CustomerID
                """,
                (first, last, email, phone, address),
            )
            return cur.fetchone()["customerid"]
    except psycopg2.errors.UniqueViolation:
        raise OperationError(f"An account already exists for {email}.")


def find_customer(email):
    """Look up a customer by email address."""
    with cursor() as cur:
        cur.execute("SELECT * FROM Customer WHERE LOWER(Email) = LOWER(%s)",
                    (email,))
        return cur.fetchone()


def find_staff(email):
    """Look up a staff member by work email address."""
    with cursor() as cur:
        cur.execute("SELECT * FROM Staff WHERE LOWER(Email) = LOWER(%s)",
                    (email,))
        return cur.fetchone()


# =====================================================================
# Catalog browsing and search  (UC-2)
# =====================================================================

def list_products(in_stock_only=False):
    """Return the full catalog, optionally hiding sold-out products."""
    sql = """
        SELECT p.ProductID, p.Name, p.Category, p.Price, p.StockQuantity
        FROM Product p
        {where}
        ORDER BY p.Category, p.Name
    """.format(where="WHERE p.StockQuantity > 0" if in_stock_only else "")
    with cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def search_products(term=None, category=None, min_price=None, max_price=None):
    """
    UC-2: search the catalog by any combination of name fragment,
    category, and price range.

    Conditions are appended only for the filters the user actually
    supplied, and all values are passed as bound parameters rather than
    string-formatted, which is what keeps this safe from SQL injection.
    """
    clauses, params = [], []

    if term:
        clauses.append("(p.Name ILIKE %s OR p.Description ILIKE %s)")
        params.extend([f"%{term}%", f"%{term}%"])
    if category:
        clauses.append("p.Category ILIKE %s")
        params.append(category)
    if min_price is not None:
        clauses.append("p.Price >= %s")
        params.append(min_price)
    if max_price is not None:
        clauses.append("p.Price <= %s")
        params.append(max_price)

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    sql = f"""
        SELECT p.ProductID, p.Name, p.Category, p.Price, p.StockQuantity
        FROM Product p
        {where}
        ORDER BY p.Price
    """
    with cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def list_categories():
    """Distinct categories currently present in the catalog."""
    with cursor() as cur:
        cur.execute("SELECT DISTINCT Category FROM Product ORDER BY Category")
        return [row["category"] for row in cur.fetchall()]


def get_product(product_id):
    with cursor() as cur:
        cur.execute("SELECT * FROM Product WHERE ProductID = %s", (product_id,))
        return cur.fetchone()


# =====================================================================
# Saved credit cards  (UC-3)
# =====================================================================

def list_cards(customer_id):
    with cursor() as cur:
        cur.execute(
            """
            SELECT CardID, CardType, Last4Digits, ExpiryDate, NameOnCard
            FROM CreditCard
            WHERE CustomerID = %s
            ORDER BY CardID
            """,
            (customer_id,),
        )
        return cur.fetchall()


def add_card(customer_id, card_type, last4, expiry, name_on_card):
    """
    UC-3: save a card against a customer account.

    CreditCard is a weak entity, so CardID is only a partial key: it must
    be unique within this customer, not globally. The next value is
    therefore derived per customer rather than from a sequence.

    Only the last four digits are stored -- the full card number is
    never accepted or persisted (BR-7).
    """
    if not (last4.isdigit() and len(last4) == 4):
        raise OperationError("Last four digits must be exactly 4 numbers.")
    if card_type.upper() not in ("VISA", "MASTERCARD", "AMEX", "DISCOVER"):
        raise OperationError(
            "Card type must be VISA, MASTERCARD, AMEX, or DISCOVER.")

    # Validate the expiry date here rather than letting a malformed value
    # reach the database. Postgres would either raise a raw error the user
    # cannot act on, or quietly accept a loose format such as 20260616.
    try:
        expiry_date = date.fromisoformat(expiry)
    except ValueError:
        raise OperationError(
            "Expiry date must be a real date in YYYY-MM-DD format "
            "(for example 2028-04-30).")
    if expiry_date <= date.today():
        raise OperationError(
            f"That card expired on {expiry_date}. Please add a current card.")

    with cursor(commit=True) as cur:
        cur.execute(
            "SELECT COALESCE(MAX(CardID), 0) + 1 AS next_id "
            "FROM CreditCard WHERE CustomerID = %s",
            (customer_id,),
        )
        next_id = cur.fetchone()["next_id"]
        cur.execute(
            """
            INSERT INTO CreditCard
                (CustomerID, CardID, CardType, Last4Digits,
                 ExpiryDate, NameOnCard)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (customer_id, next_id, card_type.upper(), last4, expiry_date,
             name_on_card.upper()),
        )
        return next_id


# =====================================================================
# Placing an order  (UC-4)
# =====================================================================

def place_order(customer_id, card_id, items):
    """
    UC-4: record a purchase.

    `items` is a list of (product_id, quantity) pairs.

    This is the one operation that touches several tables at once, and
    all of it runs inside a single transaction. If any step fails --
    insufficient stock, a card that is not the customer's own, a
    constraint violation -- the whole order is rolled back and the
    database is left exactly as it was. A partially recorded order, with
    stock decremented but no purchase row, is never possible.

    Rows are locked with SELECT ... FOR UPDATE before their stock is
    checked, so two customers buying the last unit at the same moment
    cannot both succeed.
    """
    if not items:
        raise OperationError("An order must contain at least one item (BR-4).")

    try:
        with cursor(commit=True) as cur:
            # --- Step 1: lock each product row and verify stock ---
            priced_items = []
            for product_id, quantity in items:
                cur.execute(
                    "SELECT ProductID, Name, Price, StockQuantity "
                    "FROM Product WHERE ProductID = %s FOR UPDATE",
                    (product_id,),
                )
                product = cur.fetchone()
                if product is None:
                    raise OperationError(f"No product with ID {product_id}.")
                if product["stockquantity"] < quantity:
                    raise OperationError(
                        f"Only {product['stockquantity']} left of "
                        f"{product['name']} (you asked for {quantity})."
                    )
                priced_items.append((product_id, quantity, product["price"]))

            # --- Step 2: create the purchase header ---
            # The composite foreign key (CustomerID, CardID) is what
            # enforces BR-1 here: a card belonging to another customer
            # will fail this insert.
            cur.execute(
                """
                INSERT INTO Purchase (CustomerID, CardID, TotalAmount, Status)
                VALUES (%s, %s, 0, 'PENDING')
                RETURNING PurchaseID
                """,
                (customer_id, card_id),
            )
            purchase_id = cur.fetchone()["purchaseid"]

            # --- Step 3: write line items at today's price ---
            # The price is copied into the line item rather than
            # referenced, so later catalog changes cannot rewrite it.
            for product_id, quantity, unit_price in priced_items:
                cur.execute(
                    """
                    INSERT INTO PurchaseItem
                        (PurchaseID, ProductID, Quantity, UnitPriceAtPurchase)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (purchase_id, product_id, quantity, unit_price),
                )
                cur.execute(
                    "UPDATE Product SET StockQuantity = StockQuantity - %s "
                    "WHERE ProductID = %s",
                    (quantity, product_id),
                )

            # --- Step 4: recompute the stored derived total ---
            cur.execute(
                """
                UPDATE Purchase p
                SET TotalAmount = (
                    SELECT SUM(i.Quantity * i.UnitPriceAtPurchase)
                    FROM PurchaseItem i
                    WHERE i.PurchaseID = p.PurchaseID
                )
                WHERE p.PurchaseID = %s
                RETURNING TotalAmount
                """,
                (purchase_id,),
            )
            total = cur.fetchone()["totalamount"]
            return purchase_id, total

    except psycopg2.errors.ForeignKeyViolation:
        raise OperationError(
            "That card is not on your account. A purchase may only be paid "
            "for with a card you own (BR-1)."
        )
    except psycopg2.errors.CheckViolation as exc:
        raise OperationError(f"The database rejected this order: {exc}")


def order_history(customer_id):
    """UC-5: every purchase this customer has made, with its line items."""
    with cursor() as cur:
        cur.execute(
            """
            SELECT pu.PurchaseID,
                   pu.PurchaseDate::DATE AS purchasedate,
                   pu.TotalAmount,
                   pu.Status,
                   cc.CardType,
                   cc.Last4Digits,
                   p.Name AS product,
                   pi.Quantity,
                   pi.UnitPriceAtPurchase
            FROM Purchase pu
            JOIN CreditCard   cc ON pu.CustomerID = cc.CustomerID
                                AND pu.CardID     = cc.CardID
            JOIN PurchaseItem pi ON pu.PurchaseID = pi.PurchaseID
            JOIN Product      p  ON pi.ProductID  = p.ProductID
            WHERE pu.CustomerID = %s
            ORDER BY pu.PurchaseDate DESC, p.Name
            """,
            (customer_id,),
        )
        return cur.fetchall()


# =====================================================================
# Staff operations  (UC-6 through UC-9)
# =====================================================================

def add_product(name, description, category, price, stock, staff_id):
    """UC-6: add a product, recording the staff member responsible."""
    try:
        with cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO Product
                    (Name, Description, Category, Price,
                     StockQuantity, ManagedByStaffID)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING ProductID
                """,
                (name, description, category, price, stock, staff_id),
            )
            return cur.fetchone()["productid"]
    except psycopg2.errors.CheckViolation:
        raise OperationError(
            "Price must be greater than zero and stock cannot be "
            "negative (BR-3).")


def update_price(product_id, new_price):
    """
    UC-7: change a product's catalog price.

    Past orders are unaffected: PurchaseItem holds its own copy of the
    price that was charged at the time of each sale.
    """
    try:
        with cursor(commit=True) as cur:
            cur.execute(
                "UPDATE Product SET Price = %s WHERE ProductID = %s "
                "RETURNING Name, Price",
                (new_price, product_id),
            )
            row = cur.fetchone()
            if row is None:
                raise OperationError(f"No product with ID {product_id}.")
            return row
    except psycopg2.errors.CheckViolation:
        raise OperationError("Price must be greater than zero (BR-3).")


def restock(product_id, quantity):
    """UC-7: add units to a product's stock."""
    if quantity <= 0:
        raise OperationError("Restock quantity must be positive.")
    with cursor(commit=True) as cur:
        cur.execute(
            "UPDATE Product SET StockQuantity = StockQuantity + %s "
            "WHERE ProductID = %s RETURNING Name, StockQuantity",
            (quantity, product_id),
        )
        row = cur.fetchone()
        if row is None:
            raise OperationError(f"No product with ID {product_id}.")
        return row


def low_stock_report(threshold=10):
    """
    UC-8: products below a stock threshold, with the responsible staff
    member. LEFT JOIN so that unassigned products still appear.
    """
    with cursor() as cur:
        cur.execute(
            """
            SELECT p.ProductID, p.Name, p.Category, p.StockQuantity,
                   COALESCE(s.FirstName || ' ' || s.LastName, 'UNASSIGNED')
                       AS managedby
            FROM Product p
            LEFT JOIN Staff s ON p.ManagedByStaffID = s.StaffID
            WHERE p.StockQuantity < %s
            ORDER BY p.StockQuantity ASC
            """,
            (threshold,),
        )
        return cur.fetchall()


def all_purchases(status=None):
    """UC-9: every purchase in the system, newest first."""
    sql = """
        SELECT pu.PurchaseID,
               pu.PurchaseDate::DATE AS purchasedate,
               c.FirstName || ' ' || c.LastName AS customer,
               pu.TotalAmount,
               pu.Status,
               COUNT(pi.ProductID) AS items
        FROM Purchase pu
        JOIN Customer     c  ON pu.CustomerID = c.CustomerID
        JOIN PurchaseItem pi ON pu.PurchaseID = pi.PurchaseID
        {where}
        GROUP BY pu.PurchaseID, pu.PurchaseDate, c.FirstName,
                 c.LastName, pu.TotalAmount, pu.Status
        ORDER BY pu.PurchaseDate DESC
    """.format(where="WHERE pu.Status = %s" if status else "")
    with cursor() as cur:
        cur.execute(sql, (status,) if status else None)
        return cur.fetchall()


def update_status(purchase_id, new_status):
    """UC-9: advance a purchase's fulfillment status."""
    if new_status.upper() not in VALID_STATUSES:
        raise OperationError(
            f"Status must be one of {', '.join(VALID_STATUSES)} (BR-5).")
    with cursor(commit=True) as cur:
        cur.execute(
            "UPDATE Purchase SET Status = %s WHERE PurchaseID = %s "
            "RETURNING PurchaseID, Status",
            (new_status.upper(), purchase_id),
        )
        row = cur.fetchone()
        if row is None:
            raise OperationError(f"No purchase with ID {purchase_id}.")
        return row


def sales_report():
    """Best-selling products by revenue actually collected."""
    with cursor() as cur:
        cur.execute(
            """
            SELECT p.ProductID, p.Name, p.Category,
                   SUM(pi.Quantity) AS unitssold,
                   SUM(pi.Quantity * pi.UnitPriceAtPurchase) AS revenue,
                   ROUND(AVG(pi.UnitPriceAtPurchase), 2) AS avgpricepaid,
                   p.Price AS currentprice
            FROM Product p
            JOIN PurchaseItem pi ON p.ProductID   = pi.ProductID
            JOIN Purchase     pu ON pi.PurchaseID = pu.PurchaseID
            WHERE pu.Status <> 'CANCELLED'
            GROUP BY p.ProductID, p.Name, p.Category, p.Price
            ORDER BY revenue DESC
            LIMIT 10
            """
        )
        return cur.fetchall()


def customer_spend_report(minimum=Decimal("400.00")):
    """Customers whose lifetime spend exceeds a threshold."""
    with cursor() as cur:
        cur.execute(
            """
            SELECT c.CustomerID,
                   c.FirstName || ' ' || c.LastName AS customer,
                   COUNT(DISTINCT pu.PurchaseID) AS orders,
                   SUM(pu.TotalAmount) AS lifetimespend
            FROM Customer c
            JOIN Purchase pu ON c.CustomerID = pu.CustomerID
            WHERE pu.Status <> 'CANCELLED'
            GROUP BY c.CustomerID, c.FirstName, c.LastName
            HAVING SUM(pu.TotalAmount) > %s
            ORDER BY lifetimespend DESC
            """,
            (minimum,),
        )
        return cur.fetchall()
    