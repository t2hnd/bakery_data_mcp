-- Database schema for bakery POS data

-- Department master table
CREATE TABLE IF NOT EXISTS departments (
    department_id INTEGER PRIMARY KEY,
    department_name TEXT NOT NULL
);

-- Product master table
CREATE TABLE IF NOT EXISTS products (
    plu_code TEXT PRIMARY KEY,
    department_id INTEGER,
    product_name TEXT NOT NULL,
    price INTEGER NOT NULL,
    cost INTEGER NOT NULL,
    cost_rate TEXT,
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

-- Product master extended with tags
CREATE TABLE IF NOT EXISTS products_extended (
    plu_code TEXT PRIMARY KEY,
    department_id INTEGER,
    product_name TEXT NOT NULL,
    price INTEGER NOT NULL,
    cost INTEGER NOT NULL,
    cost_rate TEXT,
    tags TEXT,  -- JSON array stored as text
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

-- POS transaction journal
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_number INTEGER NOT NULL,
    datetime TEXT NOT NULL,
    product_code TEXT NOT NULL,
    product_name TEXT NOT NULL,
    unit_price INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    amount INTEGER NOT NULL,
    payment_method TEXT NOT NULL
);

-- Indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_transactions_datetime ON transactions(datetime);
CREATE INDEX IF NOT EXISTS idx_transactions_product_code ON transactions(product_code);
CREATE INDEX IF NOT EXISTS idx_transactions_transaction_number ON transactions(transaction_number);
CREATE INDEX IF NOT EXISTS idx_transactions_payment_method ON transactions(payment_method);
CREATE INDEX IF NOT EXISTS idx_products_department_id ON products(department_id);
CREATE INDEX IF NOT EXISTS idx_products_extended_department_id ON products_extended(department_id);
