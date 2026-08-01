-- =====================================================================
-- E-Commerce Database System -- Schema Creation
-- CS4092 Database Design and Development, Summer 2026, Final Project
--
-- Target DBMS: PostgreSQL 16
-- Implements the six relations specified in the design document,
-- Section 3.2, with the constraints listed in Section 3.3.
--
-- MySQL note: replace SERIAL with INT AUTO_INCREMENT, and replace
-- TIMESTAMP DEFAULT CURRENT_TIMESTAMP with DATETIME DEFAULT
-- CURRENT_TIMESTAMP. CHECK constraints are enforced in MySQL 8.0.16+.
-- =====================================================================

-- Dropped in reverse dependency order so foreign keys never block a drop.
DROP TABLE IF EXISTS PurchaseItem;
DROP TABLE IF EXISTS Purchase;
DROP TABLE IF EXISTS CreditCard;
DROP TABLE IF EXISTS Product;
DROP TABLE IF EXISTS Customer;
DROP TABLE IF EXISTS Staff;


-- ---------------------------------------------------------------------
-- Staff -- strong entity
-- ---------------------------------------------------------------------
CREATE TABLE Staff (
    StaffID      SERIAL       PRIMARY KEY,
    FirstName    VARCHAR(50)  NOT NULL,
    LastName     VARCHAR(50)  NOT NULL,
    Email        VARCHAR(120) NOT NULL UNIQUE,          -- BR-6
    Role         VARCHAR(40)  NOT NULL,
    HireDate     DATE         NOT NULL
);


-- ---------------------------------------------------------------------
-- Customer -- strong entity
-- Composite ER attribute Name is flattened into FirstName / LastName.
-- ---------------------------------------------------------------------
CREATE TABLE Customer (
    CustomerID       SERIAL       PRIMARY KEY,
    FirstName        VARCHAR(50)  NOT NULL,
    LastName         VARCHAR(50)  NOT NULL,
    Email            VARCHAR(120) NOT NULL UNIQUE,      -- BR-6
    Phone            VARCHAR(20),
    Address          VARCHAR(200),
    RegistrationDate DATE         NOT NULL DEFAULT CURRENT_DATE
);


-- ---------------------------------------------------------------------
-- Product -- strong entity
-- ManagedByStaffID implements the 1:N "Manages" relationship. It is
-- nullable because participation is partial on both sides, and is set
-- to NULL rather than cascading so products survive staff departures.
-- ---------------------------------------------------------------------
CREATE TABLE Product (
    ProductID        SERIAL        PRIMARY KEY,
    Name             VARCHAR(120)  NOT NULL,
    Description      VARCHAR(500),
    Category         VARCHAR(50)   NOT NULL,
    Price            DECIMAL(10,2) NOT NULL,
    StockQuantity    INT           NOT NULL DEFAULT 0,
    ManagedByStaffID INT,

    CONSTRAINT chk_product_price CHECK (Price > 0),           -- BR-3
    CONSTRAINT chk_product_stock CHECK (StockQuantity >= 0),  -- BR-3
    CONSTRAINT fk_product_staff  FOREIGN KEY (ManagedByStaffID)
        REFERENCES Staff(StaffID) ON DELETE SET NULL
);


-- ---------------------------------------------------------------------
-- CreditCard -- WEAK ENTITY
-- CardID is only a partial key: it is unique within a customer, not
-- globally. The primary key is therefore the partial key combined with
-- the identifying owner's key, per the weak-entity conversion rule.
-- ON DELETE CASCADE implements BR-2: a card cannot outlive its account.
-- Only the last four digits of the card number are stored (BR-7).
-- ---------------------------------------------------------------------
CREATE TABLE CreditCard (
    CustomerID  INT         NOT NULL,
    CardID      INT         NOT NULL,
    CardType    VARCHAR(20) NOT NULL,
    Last4Digits CHAR(4)     NOT NULL,
    ExpiryDate  DATE        NOT NULL,
    NameOnCard  VARCHAR(100) NOT NULL,

    CONSTRAINT pk_creditcard PRIMARY KEY (CustomerID, CardID),
    CONSTRAINT fk_card_customer FOREIGN KEY (CustomerID)
        REFERENCES Customer(CustomerID) ON DELETE CASCADE,
    CONSTRAINT chk_card_type CHECK
        (CardType IN ('VISA','MASTERCARD','AMEX','DISCOVER')),
    CONSTRAINT chk_card_last4 CHECK (Last4Digits ~ '^[0-9]{4}$')
);


-- ---------------------------------------------------------------------
-- Purchase -- strong entity
--
-- The composite foreign key (CustomerID, CardID) -> CreditCard is the
-- key constraint in this schema. Because CreditCard's own primary key
-- already contains the owning customer, this single constraint makes it
-- structurally impossible to pay with a card belonging to a different
-- customer, enforcing BR-1 without any application-level check.
--
-- The redundant FK on CustomerID alone is retained because that column
-- is also what implements the 1:N "Places" relationship.
--
-- TotalAmount is derived in the ER model but stored here; see design
-- document Section 3.4 for the rationale.
-- ---------------------------------------------------------------------
CREATE TABLE Purchase (
    PurchaseID   SERIAL        PRIMARY KEY,
    CustomerID   INT           NOT NULL,   -- total participation
    CardID       INT           NOT NULL,   -- total participation
    PurchaseDate TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    TotalAmount  DECIMAL(10,2) NOT NULL DEFAULT 0,
    Status       VARCHAR(15)   NOT NULL DEFAULT 'PENDING',

    CONSTRAINT fk_purchase_customer FOREIGN KEY (CustomerID)
        REFERENCES Customer(CustomerID) ON DELETE RESTRICT,
    CONSTRAINT fk_purchase_card FOREIGN KEY (CustomerID, CardID)
        REFERENCES CreditCard(CustomerID, CardID) ON DELETE RESTRICT,
    CONSTRAINT chk_purchase_total  CHECK (TotalAmount >= 0),
    CONSTRAINT chk_purchase_status CHECK                       -- BR-5
        (Status IN ('PENDING','SHIPPED','DELIVERED','CANCELLED'))
);


-- ---------------------------------------------------------------------
-- PurchaseItem -- resolves the M:N "Contains" relationship
--
-- UnitPriceAtPurchase is an attribute OF THE RELATIONSHIP, not of
-- Product. It records the price actually charged, so that later changes
-- to Product.Price never rewrite the value of a completed order.
--
-- ON DELETE RESTRICT against Product implements BR-8: a product that
-- has been sold cannot be deleted, preserving the historical record.
-- ---------------------------------------------------------------------
CREATE TABLE PurchaseItem (
    PurchaseID          INT           NOT NULL,
    ProductID           INT           NOT NULL,
    Quantity            INT           NOT NULL,
    UnitPriceAtPurchase DECIMAL(10,2) NOT NULL,

    CONSTRAINT pk_purchaseitem PRIMARY KEY (PurchaseID, ProductID),
    CONSTRAINT fk_item_purchase FOREIGN KEY (PurchaseID)
        REFERENCES Purchase(PurchaseID) ON DELETE CASCADE,
    CONSTRAINT fk_item_product FOREIGN KEY (ProductID)
        REFERENCES Product(ProductID) ON DELETE RESTRICT,
    CONSTRAINT chk_item_qty   CHECK (Quantity >= 1),               -- BR-4
    CONSTRAINT chk_item_price CHECK (UnitPriceAtPurchase > 0)
);


-- ---------------------------------------------------------------------
-- Supporting indexes for the access paths the application uses most.
-- ---------------------------------------------------------------------
CREATE INDEX idx_product_category ON Product(Category);
CREATE INDEX idx_product_name     ON Product(Name);
CREATE INDEX idx_purchase_customer ON Purchase(CustomerID);
CREATE INDEX idx_item_product      ON PurchaseItem(ProductID);
