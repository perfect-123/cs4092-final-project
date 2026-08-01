#!/usr/bin/env python3
"""
E-Commerce Store -- command line interface.

CS4092 Database Design and Development, Summer 2026, Final Project.

Run:  python app.py
Requires schema.sql and data.sql to have been loaded first.
"""

import sys
from decimal import Decimal, InvalidOperation
import db
import operations as ops
from operations import OperationError


# =====================================================================
# Output helpers
# =====================================================================

def header(text):
    print()
    print("=" * 68)
    print(f"  {text}")
    print("=" * 68)


def table(rows, columns=None, money=()):
    """Print a list of dict rows as an aligned table."""
    if not rows:
        print("  (no results)")
        return
    columns = columns or list(rows[0].keys())

    def fmt(row, col):
        value = row.get(col)
        if value is None:
            return "-"
        if col in money:
            return f"${value:,.2f}"
        return str(value)

    widths = {c: max(len(c), max(len(fmt(r, c)) for r in rows)) for c in columns}
    line = "  ".join(c.upper().ljust(widths[c]) for c in columns)
    print("  " + line)
    print("  " + "-" * len(line))
    for row in rows:
        print("  " + "  ".join(fmt(row, c).ljust(widths[c]) for c in columns))
    print(f"\n  {len(rows)} row(s)")


def ask(prompt, allow_blank=False):
    while True:
        value = input(f"  {prompt}: ").strip()
        if value or allow_blank:
            return value
        print("  This field is required.")


def ask_int(prompt, allow_blank=False):
    while True:
        raw = input(f"  {prompt}: ").strip()
        if not raw and allow_blank:
            return None
        try:
            return int(raw)
        except ValueError:
            print("  Please enter a whole number.")


def ask_money(prompt, allow_blank=False):
    while True:
        raw = input(f"  {prompt}: ").strip()
        if not raw and allow_blank:
            return None
        try:
            return Decimal(raw).quantize(Decimal("0.01"))
        except InvalidOperation:
            print("  Please enter an amount such as 49.99.")


def menu(title, options):
    """Show a numbered menu and return the chosen key."""
    header(title)
    for key, (label, _) in options.items():
        print(f"  {key}. {label}")
    print()
    return input("  Choose an option: ").strip()


def run_menu(title, options):
    """Loop a menu until the user chooses to go back."""
    while True:
        choice = menu(title, options)
        if choice == "0":
            return
        entry = options.get(choice)
        if entry is None:
            print("\n  Not a valid option.")
            continue
        try:
            entry[1]()
        except OperationError as exc:
            print(f"\n  >> {exc}")
        except Exception as exc:                      # noqa: BLE001
            print(f"\n  >> Unexpected error: {exc}")
        input("\n  Press Enter to continue...")


# =====================================================================
# Customer workflows
# =====================================================================

class CustomerSession:
    def __init__(self, customer):
        self.customer = customer

    @property
    def id(self):
        return self.customer["customerid"]

    # -- UC-2 ---------------------------------------------------------
    def browse(self):
        header("Product Catalog")
        rows = ops.list_products(in_stock_only=True)
        table(rows,
              ["productid", "name", "category", "price", "stockquantity"],
              money=("price",))

    def search(self):
        header("Search the Catalog")
        print("  Leave any filter blank to skip it.\n")
        print(f"  Categories: {', '.join(ops.list_categories())}\n")
        term = ask("Name contains", allow_blank=True)
        category = ask("Category", allow_blank=True)
        min_price = ask_money("Minimum price", allow_blank=True)
        max_price = ask_money("Maximum price", allow_blank=True)
        rows = ops.search_products(term or None, category or None,
                                   min_price, max_price)
        print()
        table(rows,
              ["productid", "name", "category", "price", "stockquantity"],
              money=("price",))

    # -- UC-3 ---------------------------------------------------------
    def view_cards(self):
        header("Saved Cards")
        table(ops.list_cards(self.id),
              ["cardid", "cardtype", "last4digits", "expirydate", "nameoncard"])

    def add_card(self):
        header("Add a Credit Card")
        print("  For security, only the last four digits are stored.\n")
        card_type = ask("Card type (VISA/MASTERCARD/AMEX/DISCOVER)")
        last4 = ask("Last four digits")
        expiry = ask("Expiry date (YYYY-MM-DD)")
        name = ask("Name on card")
        card_id = ops.add_card(self.id, card_type, last4, expiry, name)
        print(f"\n  Saved as card #{card_id} on your account.")

    # -- UC-4 ---------------------------------------------------------
    def place_order(self):
        header("Place an Order")

        cards = ops.list_cards(self.id)
        if not cards:
            raise OperationError(
                "You have no saved cards. Add one first (option 4).")

        rows = ops.list_products(in_stock_only=True)
        table(rows, ["productid", "name", "price", "stockquantity"],
              money=("price",))

        print("\n  Add items to your cart. Leave the product ID blank "
              "when finished.\n")
        cart = {}
        while True:
            product_id = ask_int("Product ID", allow_blank=True)
            if product_id is None:
                break
            product = ops.get_product(product_id)
            if product is None:
                print("  No product with that ID.")
                continue
            quantity = ask_int(f"Quantity of {product['name']}")
            if quantity is None or quantity < 1:
                print("  Quantity must be at least 1.")
                continue
            cart[product_id] = cart.get(product_id, 0) + quantity
            print(f"  Added {quantity} x {product['name']}.")

        if not cart:
            print("\n  Cart is empty; nothing ordered.")
            return

        print("\n  Pay with which card?")
        table(cards, ["cardid", "cardtype", "last4digits", "expirydate"])
        card_id = ask_int("Card ID")

        purchase_id, total = ops.place_order(self.id, card_id,
                                             list(cart.items()))
        print(f"\n  Order #{purchase_id} confirmed. Total: ${total:,.2f}")
        print("  Status: PENDING")

    # -- UC-5 ---------------------------------------------------------
    def history(self):
        header("Your Order History")
        rows = ops.order_history(self.id)
        if not rows:
            print("  You have not placed any orders yet.")
            return

        current = None
        for row in rows:
            if row["purchaseid"] != current:
                current = row["purchaseid"]
                print(f"\n  Order #{current} -- {row['purchasedate']} -- "
                      f"{row['status']} -- ${row['totalamount']:,.2f} "
                      f"({row['cardtype']} ****{row['last4digits']})")
                print("  " + "-" * 62)
            print(f"    {row['quantity']:>3} x {row['product']:<40} "
                  f"@ ${row['unitpriceatpurchase']:>8,.2f}")

    def run(self):
        name = f"{self.customer['firstname']} {self.customer['lastname']}"
        run_menu(f"Customer Menu -- {name}", {
            "1": ("Browse the catalog", self.browse),
            "2": ("Search for a product", self.search),
            "3": ("View my saved cards", self.view_cards),
            "4": ("Add a credit card", self.add_card),
            "5": ("Place an order", self.place_order),
            "6": ("View my order history", self.history),
            "0": ("Sign out", None),
        })


# =====================================================================
# Staff workflows
# =====================================================================

class StaffSession:
    def __init__(self, staff):
        self.staff = staff

    @property
    def id(self):
        return self.staff["staffid"]

    # -- UC-6 ---------------------------------------------------------
    def add_product(self):
        header("Add a Product")
        name = ask("Product name")
        description = ask("Description", allow_blank=True)
        category = ask("Category")
        price = ask_money("Price")
        stock = ask_int("Initial stock quantity")
        product_id = ops.add_product(name, description or None, category,
                                     price, stock, self.id)
        print(f"\n  Added product #{product_id}, managed by you.")

    # -- UC-7 ---------------------------------------------------------
    def change_price(self):
        header("Update a Price")
        product_id = ask_int("Product ID")
        product = ops.get_product(product_id)
        if product is None:
            raise OperationError(f"No product with ID {product_id}.")
        print(f"  {product['name']} is currently ${product['price']:,.2f}")
        new_price = ask_money("New price")
        row = ops.update_price(product_id, new_price)
        print(f"\n  {row['name']} is now ${row['price']:,.2f}")
        print("  Past orders are unchanged -- each line item keeps the "
              "price that was charged.")

    def restock(self):
        header("Restock a Product")
        product_id = ask_int("Product ID")
        quantity = ask_int("Units to add")
        row = ops.restock(product_id, quantity)
        print(f"\n  {row['name']} now has {row['stockquantity']} in stock.")

    # -- UC-8 ---------------------------------------------------------
    def low_stock(self):
        header("Low Stock Report")
        threshold = ask_int("Stock threshold (blank for 10)", allow_blank=True)
        rows = ops.low_stock_report(threshold or 10)
        print()
        table(rows, ["productid", "name", "category", "stockquantity",
                     "managedby"])

    # -- UC-9 ---------------------------------------------------------
    def view_purchases(self):
        header("All Purchases")
        status = ask("Filter by status (blank for all)", allow_blank=True)
        rows = ops.all_purchases(status.upper() if status else None)
        print()
        table(rows, ["purchaseid", "purchasedate", "customer", "items",
                     "totalamount", "status"], money=("totalamount",))

    def change_status(self):
        header("Update Order Status")
        purchase_id = ask_int("Purchase ID")
        print(f"  Valid statuses: {', '.join(ops.VALID_STATUSES)}")
        new_status = ask("New status")
        row = ops.update_status(purchase_id, new_status)
        print(f"\n  Order #{row['purchaseid']} is now {row['status']}.")

    def reports(self):
        header("Top Products by Revenue")
        table(ops.sales_report(),
              ["productid", "name", "category", "unitssold", "revenue",
               "avgpricepaid", "currentprice"],
              money=("revenue", "avgpricepaid", "currentprice"))

        header("Customers by Lifetime Spend (over $400)")
        table(ops.customer_spend_report(),
              ["customerid", "customer", "orders", "lifetimespend"],
              money=("lifetimespend",))

    def run(self):
        name = f"{self.staff['firstname']} {self.staff['lastname']}"
        run_menu(f"Staff Menu -- {name} ({self.staff['role']})", {
            "1": ("Add a product", self.add_product),
            "2": ("Update a product price", self.change_price),
            "3": ("Restock a product", self.restock),
            "4": ("Low stock report", self.low_stock),
            "5": ("View all purchases", self.view_purchases),
            "6": ("Update an order status", self.change_status),
            "7": ("Sales reports", self.reports),
            "0": ("Sign out", None),
        })


# =====================================================================
# Entry point
# =====================================================================

def customer_login():
    header("Customer Sign In")
    email = ask("Email address")
    customer = ops.find_customer(email)
    if customer is None:
        print("\n  No account found for that email.")
        return
    CustomerSession(customer).run()


def customer_register():
    header("Create an Account")
    first = ask("First name")
    last = ask("Last name")
    email = ask("Email address")
    phone = ask("Phone", allow_blank=True)
    address = ask("Shipping address", allow_blank=True)
    customer_id = ops.register_customer(first, last, email,
                                        phone or None, address or None)
    print(f"\n  Welcome, {first}. Your customer ID is {customer_id}.")
    CustomerSession(ops.find_customer(email)).run()


def staff_login():
    header("Staff Sign In")
    email = ask("Work email address")
    staff = ops.find_staff(email)
    if staff is None:
        print("\n  No staff account found for that email.")
        return
    StaffSession(staff).run()


def main():
    print("\n  E-COMMERCE STORE")
    print("  CS4092 Final Project -- database-backed CLI")
    try:
        while True:
            choice = menu("Main Menu", {
                "1": ("Sign in as a customer", None),
                "2": ("Create a customer account", None),
                "3": ("Sign in as staff", None),
                "0": ("Exit", None),
            })
            if choice == "0":
                break
            actions = {"1": customer_login,
                       "2": customer_register,
                       "3": staff_login}
            action = actions.get(choice)
            if action is None:
                print("\n  Not a valid option.")
                continue
            try:
                action()
            except OperationError as exc:
                print(f"\n  >> {exc}")
                input("\n  Press Enter to continue...")
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        db.close_connection()
        print("\n  Goodbye.\n")


if __name__ == "__main__":
    sys.exit(main())
