#!/usr/bin/env python3
"""
Import CSV data from Data directory into SQLite database.
"""

import sqlite3
import csv
import os
from pathlib import Path

# Database file path
DB_FILE = "bakery_data.db"
DATA_DIR = "Data"

def create_database():
    """Create database and tables from schema."""
    print("Creating database...")

    # Read schema file
    with open("schema.sql", "r", encoding="utf-8") as f:
        schema = f.read()

    # Create database and execute schema
    conn = sqlite3.connect(DB_FILE)
    conn.executescript(schema)
    conn.commit()
    print(f"✓ Database created: {DB_FILE}")

    return conn

def import_departments(conn):
    """Import department master data."""
    print("\nImporting departments...")

    csv_file = os.path.join(DATA_DIR, "部門マスタ.csv")

    with open(csv_file, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        departments = []

        for row in reader:
            dept_id = row.get("部門ＩＤ") or row.get("部門ID")
            dept_name = row.get("部門名")

            # Skip empty rows
            if dept_id and dept_name:
                departments.append((int(dept_id), dept_name))

        conn.executemany(
            "INSERT OR REPLACE INTO departments (department_id, department_name) VALUES (?, ?)",
            departments
        )
        conn.commit()
        print(f"✓ Imported {len(departments)} departments")

def import_products(conn):
    """Import product master data."""
    print("\nImporting products...")

    csv_file = os.path.join(DATA_DIR, "商品マスタ.csv")

    with open(csv_file, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        products = []

        for row in reader:
            products.append((
                row["PLUコード"],
                int(row["部門ID"]),
                row["商品名"],
                int(row["定価"]),
                int(row["原価"]),
                row["原価率"]
            ))

        conn.executemany(
            """INSERT OR REPLACE INTO products
               (plu_code, department_id, product_name, price, cost, cost_rate)
               VALUES (?, ?, ?, ?, ?, ?)""",
            products
        )
        conn.commit()
        print(f"✓ Imported {len(products)} products")

def import_products_extended(conn):
    """Import product master data with tags."""
    print("\nImporting products (extended with tags)...")

    csv_file = os.path.join(DATA_DIR, "商品マスタ_タグ拡張版.csv")

    with open(csv_file, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        products = []

        for row in reader:
            products.append((
                row["PLUコード"],
                int(row["部門ID"]),
                row["商品名"],
                int(row["定価"]),
                int(row["原価"]),
                row["原価率"],
                row["タグ"]  # Store as-is (JSON string)
            ))

        conn.executemany(
            """INSERT OR REPLACE INTO products_extended
               (plu_code, department_id, product_name, price, cost, cost_rate, tags)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            products
        )
        conn.commit()
        print(f"✓ Imported {len(products)} products with tags")

def import_transactions(conn):
    """Import POS transaction journal."""
    print("\nImporting transactions (this may take a while)...")

    csv_file = os.path.join(DATA_DIR, "pos_journal_2023_2024.csv")

    with open(csv_file, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        transactions = []
        count = 0

        for row in reader:
            transactions.append((
                int(row["取引番号"]),
                row["日時"],
                row["商品コード"],
                row["商品名"],
                int(row["単価"]),
                int(row["数量"]),
                int(row["金額"]),
                row["決済方法"]
            ))

            # Batch insert every 10000 rows for better performance
            if len(transactions) >= 10000:
                conn.executemany(
                    """INSERT INTO transactions
                       (transaction_number, datetime, product_code, product_name,
                        unit_price, quantity, amount, payment_method)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    transactions
                )
                count += len(transactions)
                transactions = []
                print(f"  Progress: {count:,} transactions imported...")

        # Insert remaining transactions
        if transactions:
            conn.executemany(
                """INSERT INTO transactions
                   (transaction_number, datetime, product_code, product_name,
                    unit_price, quantity, amount, payment_method)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                transactions
            )
            count += len(transactions)

        conn.commit()
        print(f"✓ Imported {count:,} transactions")

def display_stats(conn):
    """Display database statistics."""
    print("\n" + "="*50)
    print("Database Statistics")
    print("="*50)

    cursor = conn.cursor()

    # Department count
    cursor.execute("SELECT COUNT(*) FROM departments")
    print(f"Departments: {cursor.fetchone()[0]:,}")

    # Product count
    cursor.execute("SELECT COUNT(*) FROM products")
    print(f"Products: {cursor.fetchone()[0]:,}")

    # Product extended count
    cursor.execute("SELECT COUNT(*) FROM products_extended")
    print(f"Products (with tags): {cursor.fetchone()[0]:,}")

    # Transaction count
    cursor.execute("SELECT COUNT(*) FROM transactions")
    print(f"Transactions: {cursor.fetchone()[0]:,}")

    # Date range
    cursor.execute("SELECT MIN(datetime), MAX(datetime) FROM transactions")
    min_date, max_date = cursor.fetchone()
    print(f"Transaction date range: {min_date} to {max_date}")

    # Total sales
    cursor.execute("SELECT SUM(amount) FROM transactions")
    total = cursor.fetchone()[0]
    print(f"Total sales amount: ¥{total:,}")

    print("="*50)

def main():
    """Main import process."""
    print("Bakery Data Import Script")
    print("="*50)

    # Check if database already exists
    if os.path.exists(DB_FILE):
        response = input(f"\n⚠️  Database '{DB_FILE}' already exists. Overwrite? (yes/no): ")
        if response.lower() != "yes":
            print("Import cancelled.")
            return
        os.remove(DB_FILE)

    # Create database and import data
    conn = create_database()

    try:
        import_departments(conn)
        import_products(conn)
        import_products_extended(conn)
        import_transactions(conn)

        display_stats(conn)

        print("\n✓ Data import completed successfully!")

    except Exception as e:
        print(f"\n✗ Error during import: {e}")
        raise

    finally:
        conn.close()

if __name__ == "__main__":
    main()
