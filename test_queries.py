#!/usr/bin/env python3
"""
Test script to verify database queries work correctly.
"""

import sqlite3
import json

DB_FILE = "bakery_data.db"

def dict_factory(cursor, row):
    """Convert database rows to dictionaries."""
    fields = [column[0] for column in cursor.description]
    return {key: value for key, value in zip(fields, row)}

def test_queries():
    """Run sample queries to test the database."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = dict_factory
    cursor = conn.cursor()

    print("Testing Bakery Database Queries")
    print("=" * 60)

    # Test 1: Get all departments
    print("\n1. All Departments:")
    cursor.execute("SELECT * FROM departments ORDER BY department_id")
    departments = cursor.fetchall()
    for dept in departments:
        print(f"   {dept['department_id']}: {dept['department_name']}")

    # Test 2: Sample products with tags
    print("\n2. Sample Products with Tags:")
    cursor.execute("""
        SELECT plu_code, product_name, price, tags
        FROM products_extended
        LIMIT 5
    """)
    products = cursor.fetchall()
    for prod in products:
        print(f"   {prod['plu_code']}: {prod['product_name']} - ¥{prod['price']}")
        print(f"      Tags: {prod['tags']}")

    # Test 3: Top 5 products by revenue
    print("\n3. Top 5 Products by Revenue:")
    cursor.execute("""
        SELECT product_code, product_name,
               SUM(quantity) as total_quantity,
               SUM(amount) as total_revenue
        FROM transactions
        GROUP BY product_code, product_name
        ORDER BY total_revenue DESC
        LIMIT 5
    """)
    top_products = cursor.fetchall()
    for i, prod in enumerate(top_products, 1):
        print(f"   {i}. {prod['product_name']}")
        print(f"      Quantity: {prod['total_quantity']:,} | Revenue: ¥{prod['total_revenue']:,}")

    # Test 4: Sales by month
    print("\n4. Monthly Sales Summary:")
    cursor.execute("""
        SELECT strftime('%Y-%m', datetime) as month,
               COUNT(DISTINCT transaction_number) as transactions,
               SUM(quantity) as items_sold,
               SUM(amount) as revenue
        FROM transactions
        GROUP BY strftime('%Y-%m', datetime)
        ORDER BY month
        LIMIT 12
    """)
    monthly = cursor.fetchall()
    for month_data in monthly:
        print(f"   {month_data['month']}: {month_data['transactions']:,} transactions, "
              f"¥{month_data['revenue']:,} revenue")

    # Test 5: Sales by department
    print("\n5. Sales by Department:")
    cursor.execute("""
        SELECT d.department_name,
               COUNT(*) as transaction_count,
               SUM(t.amount) as total_revenue
        FROM transactions t
        JOIN products p ON t.product_code = p.plu_code
        JOIN departments d ON p.department_id = d.department_id
        GROUP BY d.department_id, d.department_name
        ORDER BY total_revenue DESC
    """)
    dept_sales = cursor.fetchall()
    for dept in dept_sales:
        print(f"   {dept['department_name']}: ¥{dept['total_revenue']:,} "
              f"({dept['transaction_count']:,} items)")

    # Test 6: Payment methods
    print("\n6. Sales by Payment Method:")
    cursor.execute("""
        SELECT payment_method,
               COUNT(DISTINCT transaction_number) as transactions,
               SUM(amount) as total_revenue
        FROM transactions
        GROUP BY payment_method
        ORDER BY total_revenue DESC
    """)
    payments = cursor.fetchall()
    for payment in payments:
        print(f"   {payment['payment_method']}: {payment['transactions']:,} transactions, "
              f"¥{payment['total_revenue']:,}")

    print("\n" + "=" * 60)
    print("✓ All test queries completed successfully!")

    conn.close()

if __name__ == "__main__":
    test_queries()
