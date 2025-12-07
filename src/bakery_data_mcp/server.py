#!/usr/bin/env python3
"""
Bakery Data MCP Server

An MCP server that provides access to bakery POS data stored in SQLite.
Supports querying transactions, products, and departments.
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import Any
from pathlib import Path

from mcp.server import Server
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
import mcp.server.stdio

# Database file path (relative to project root)
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "bakery_data.db")

# Create server instance
app = Server("bakery-data-mcp")

def get_db_connection():
    """Get a connection to the SQLite database."""
    db_path = os.path.abspath(DB_PATH)
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Database not found at {db_path}. "
            "Please run import_data.py first to create the database."
        )
    return sqlite3.connect(db_path)

def dict_factory(cursor, row):
    """Convert database rows to dictionaries."""
    fields = [column[0] for column in cursor.description]
    return {key: value for key, value in zip(fields, row)}

@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="query_transactions",
            description="Query POS transaction data. Supports filtering by date range, product code/name, payment method, and amount range. Returns transaction details.",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Start date (YYYY-MM-DD format). Optional."
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date (YYYY-MM-DD format). Optional."
                    },
                    "product_code": {
                        "type": "string",
                        "description": "Product code to filter by. Optional."
                    },
                    "product_name": {
                        "type": "string",
                        "description": "Product name to search (partial match). Optional."
                    },
                    "payment_method": {
                        "type": "string",
                        "description": "Payment method (e.g., '現金', 'クレジット'). Optional."
                    },
                    "min_amount": {
                        "type": "number",
                        "description": "Minimum transaction amount. Optional."
                    },
                    "max_amount": {
                        "type": "number",
                        "description": "Maximum transaction amount. Optional."
                    },
                    "limit": {
                        "type": "number",
                        "description": "Maximum number of results to return. Default: 100."
                    }
                }
            }
        ),
        Tool(
            name="query_products",
            description="Query product master data. Search by product code, name, department, price range, or tags.",
            inputSchema={
                "type": "object",
                "properties": {
                    "plu_code": {
                        "type": "string",
                        "description": "Product PLU code. Optional."
                    },
                    "product_name": {
                        "type": "string",
                        "description": "Product name to search (partial match). Optional."
                    },
                    "department_id": {
                        "type": "number",
                        "description": "Department ID. Optional."
                    },
                    "min_price": {
                        "type": "number",
                        "description": "Minimum price. Optional."
                    },
                    "max_price": {
                        "type": "number",
                        "description": "Maximum price. Optional."
                    },
                    "tag": {
                        "type": "string",
                        "description": "Search products by tag (uses extended product table). Optional."
                    },
                    "include_tags": {
                        "type": "boolean",
                        "description": "Include tag information in results. Default: false."
                    },
                    "limit": {
                        "type": "number",
                        "description": "Maximum number of results. Default: 100."
                    }
                }
            }
        ),
        Tool(
            name="query_departments",
            description="Query department master data. Returns all departments or filter by ID/name.",
            inputSchema={
                "type": "object",
                "properties": {
                    "department_id": {
                        "type": "number",
                        "description": "Department ID. Optional."
                    },
                    "department_name": {
                        "type": "string",
                        "description": "Department name to search (partial match). Optional."
                    }
                }
            }
        ),
        Tool(
            name="sales_summary",
            description="Get sales summary statistics. Aggregate sales data by date range, product, department, or payment method.",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Start date (YYYY-MM-DD format). Optional."
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date (YYYY-MM-DD format). Optional."
                    },
                    "group_by": {
                        "type": "string",
                        "enum": ["product", "department", "payment_method", "date", "month"],
                        "description": "How to group the results. Optional."
                    },
                    "department_id": {
                        "type": "number",
                        "description": "Filter by department ID. Optional."
                    },
                    "limit": {
                        "type": "number",
                        "description": "Maximum number of results. Default: 100."
                    }
                }
            }
        ),
        Tool(
            name="top_products",
            description="Get top selling products by quantity or revenue. Supports filtering by date range and department.",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Start date (YYYY-MM-DD format). Optional."
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date (YYYY-MM-DD format). Optional."
                    },
                    "department_id": {
                        "type": "number",
                        "description": "Filter by department ID. Optional."
                    },
                    "metric": {
                        "type": "string",
                        "enum": ["quantity", "revenue"],
                        "description": "Rank by quantity sold or total revenue. Default: revenue."
                    },
                    "limit": {
                        "type": "number",
                        "description": "Number of top products to return. Default: 10."
                    }
                }
            }
        ),
        Tool(
            name="execute_sql",
            description="Execute a custom SQL query on the database. Use with caution. Read-only queries recommended.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "SQL query to execute."
                    },
                    "params": {
                        "type": "array",
                        "description": "Parameters for the SQL query (for parameterized queries). Optional.",
                        "items": {
                            "type": ["string", "number", "null"]
                        }
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_schema",
            description="Get the database schema information including table structures and column definitions.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""

    try:
        conn = get_db_connection()
        conn.row_factory = dict_factory
        cursor = conn.cursor()

        if name == "query_transactions":
            # Build query with filters
            query = "SELECT * FROM transactions WHERE 1=1"
            params = []

            if "start_date" in arguments:
                query += " AND datetime >= ?"
                params.append(arguments["start_date"])

            if "end_date" in arguments:
                query += " AND datetime <= ?"
                params.append(arguments["end_date"] + " 23:59:59")

            if "product_code" in arguments:
                query += " AND product_code = ?"
                params.append(arguments["product_code"])

            if "product_name" in arguments:
                query += " AND product_name LIKE ?"
                params.append(f"%{arguments['product_name']}%")

            if "payment_method" in arguments:
                query += " AND payment_method = ?"
                params.append(arguments["payment_method"])

            if "min_amount" in arguments:
                query += " AND amount >= ?"
                params.append(arguments["min_amount"])

            if "max_amount" in arguments:
                query += " AND amount <= ?"
                params.append(arguments["max_amount"])

            query += " ORDER BY datetime DESC LIMIT ?"
            params.append(arguments.get("limit", 100))

            cursor.execute(query, params)
            results = cursor.fetchall()

            return [TextContent(
                type="text",
                text=json.dumps(results, ensure_ascii=False, indent=2)
            )]

        elif name == "query_products":
            # Determine which table to use
            include_tags = arguments.get("include_tags", False)
            has_tag_filter = "tag" in arguments

            table = "products_extended" if (include_tags or has_tag_filter) else "products"

            query = f"SELECT * FROM {table} WHERE 1=1"
            params = []

            if "plu_code" in arguments:
                query += " AND plu_code = ?"
                params.append(arguments["plu_code"])

            if "product_name" in arguments:
                query += " AND product_name LIKE ?"
                params.append(f"%{arguments['product_name']}%")

            if "department_id" in arguments:
                query += " AND department_id = ?"
                params.append(arguments["department_id"])

            if "min_price" in arguments:
                query += " AND price >= ?"
                params.append(arguments["min_price"])

            if "max_price" in arguments:
                query += " AND price <= ?"
                params.append(arguments["max_price"])

            if has_tag_filter:
                query += " AND tags LIKE ?"
                params.append(f"%{arguments['tag']}%")

            query += " LIMIT ?"
            params.append(arguments.get("limit", 100))

            cursor.execute(query, params)
            results = cursor.fetchall()

            return [TextContent(
                type="text",
                text=json.dumps(results, ensure_ascii=False, indent=2)
            )]

        elif name == "query_departments":
            query = "SELECT * FROM departments WHERE 1=1"
            params = []

            if "department_id" in arguments:
                query += " AND department_id = ?"
                params.append(arguments["department_id"])

            if "department_name" in arguments:
                query += " AND department_name LIKE ?"
                params.append(f"%{arguments['department_name']}%")

            cursor.execute(query, params)
            results = cursor.fetchall()

            return [TextContent(
                type="text",
                text=json.dumps(results, ensure_ascii=False, indent=2)
            )]

        elif name == "sales_summary":
            group_by = arguments.get("group_by")

            # Base query
            if group_by == "product":
                query = """
                    SELECT product_code, product_name,
                           COUNT(*) as transaction_count,
                           SUM(quantity) as total_quantity,
                           SUM(amount) as total_revenue
                    FROM transactions
                    WHERE 1=1
                """
                group_clause = " GROUP BY product_code, product_name ORDER BY total_revenue DESC"

            elif group_by == "department":
                query = """
                    SELECT d.department_id, d.department_name,
                           COUNT(*) as transaction_count,
                           SUM(t.quantity) as total_quantity,
                           SUM(t.amount) as total_revenue
                    FROM transactions t
                    JOIN products p ON t.product_code = p.plu_code
                    JOIN departments d ON p.department_id = d.department_id
                    WHERE 1=1
                """
                group_clause = " GROUP BY d.department_id, d.department_name ORDER BY total_revenue DESC"

            elif group_by == "payment_method":
                query = """
                    SELECT payment_method,
                           COUNT(*) as transaction_count,
                           SUM(quantity) as total_quantity,
                           SUM(amount) as total_revenue
                    FROM transactions
                    WHERE 1=1
                """
                group_clause = " GROUP BY payment_method ORDER BY total_revenue DESC"

            elif group_by == "date":
                query = """
                    SELECT DATE(datetime) as date,
                           COUNT(*) as transaction_count,
                           SUM(quantity) as total_quantity,
                           SUM(amount) as total_revenue
                    FROM transactions
                    WHERE 1=1
                """
                group_clause = " GROUP BY DATE(datetime) ORDER BY date"

            elif group_by == "month":
                query = """
                    SELECT strftime('%Y-%m', datetime) as month,
                           COUNT(*) as transaction_count,
                           SUM(quantity) as total_quantity,
                           SUM(amount) as total_revenue
                    FROM transactions
                    WHERE 1=1
                """
                group_clause = " GROUP BY strftime('%Y-%m', datetime) ORDER BY month"

            else:
                # Overall summary
                query = """
                    SELECT COUNT(*) as transaction_count,
                           COUNT(DISTINCT transaction_number) as unique_transactions,
                           SUM(quantity) as total_quantity,
                           SUM(amount) as total_revenue,
                           AVG(amount) as avg_transaction_amount,
                           MIN(datetime) as first_transaction,
                           MAX(datetime) as last_transaction
                    FROM transactions
                    WHERE 1=1
                """
                group_clause = ""

            params = []

            if "start_date" in arguments:
                query += " AND datetime >= ?"
                params.append(arguments["start_date"])

            if "end_date" in arguments:
                query += " AND datetime <= ?"
                params.append(arguments["end_date"] + " 23:59:59")

            if "department_id" in arguments and group_by != "department":
                if "JOIN products" not in query:
                    query = query.replace("FROM transactions",
                                         "FROM transactions t JOIN products p ON t.product_code = p.plu_code")
                    query = query.replace("WHERE 1=1", "WHERE 1=1")
                query += " AND p.department_id = ?"
                params.append(arguments["department_id"])

            query += group_clause

            if group_by:
                query += " LIMIT ?"
                params.append(arguments.get("limit", 100))

            cursor.execute(query, params)
            results = cursor.fetchall()

            return [TextContent(
                type="text",
                text=json.dumps(results, ensure_ascii=False, indent=2)
            )]

        elif name == "top_products":
            metric = arguments.get("metric", "revenue")

            if metric == "quantity":
                order_by = "total_quantity DESC"
            else:
                order_by = "total_revenue DESC"

            query = f"""
                SELECT product_code, product_name,
                       COUNT(*) as transaction_count,
                       SUM(quantity) as total_quantity,
                       SUM(amount) as total_revenue,
                       AVG(unit_price) as avg_price
                FROM transactions
                WHERE 1=1
            """
            params = []

            if "start_date" in arguments:
                query += " AND datetime >= ?"
                params.append(arguments["start_date"])

            if "end_date" in arguments:
                query += " AND datetime <= ?"
                params.append(arguments["end_date"] + " 23:59:59")

            if "department_id" in arguments:
                query = """
                    SELECT t.product_code, t.product_name,
                           COUNT(*) as transaction_count,
                           SUM(t.quantity) as total_quantity,
                           SUM(t.amount) as total_revenue,
                           AVG(t.unit_price) as avg_price
                    FROM transactions t
                    JOIN products p ON t.product_code = p.plu_code
                    WHERE p.department_id = ?
                """
                params.insert(0, arguments["department_id"])

                if "start_date" in arguments:
                    query += " AND t.datetime >= ?"
                if "end_date" in arguments:
                    query += " AND t.datetime <= ?"

            query += f" GROUP BY product_code, product_name ORDER BY {order_by} LIMIT ?"
            params.append(arguments.get("limit", 10))

            cursor.execute(query, params)
            results = cursor.fetchall()

            return [TextContent(
                type="text",
                text=json.dumps(results, ensure_ascii=False, indent=2)
            )]

        elif name == "execute_sql":
            query = arguments["query"]
            params = arguments.get("params", [])

            cursor.execute(query, params)

            # Check if this is a SELECT query
            if query.strip().upper().startswith("SELECT"):
                results = cursor.fetchall()
                return [TextContent(
                    type="text",
                    text=json.dumps(results, ensure_ascii=False, indent=2)
                )]
            else:
                conn.commit()
                return [TextContent(
                    type="text",
                    text=f"Query executed successfully. Rows affected: {cursor.rowcount}"
                )]

        elif name == "get_schema":
            # Get all table information
            cursor.execute("""
                SELECT name, sql FROM sqlite_master
                WHERE type='table'
                ORDER BY name
            """)
            tables = cursor.fetchall()

            schema_info = {
                "tables": {}
            }

            for table in tables:
                table_name = table["name"]
                schema_info["tables"][table_name] = {
                    "create_sql": table["sql"]
                }

                # Get column info
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = cursor.fetchall()
                schema_info["tables"][table_name]["columns"] = columns

                # Get row count
                cursor.execute(f"SELECT COUNT(*) as count FROM {table_name}")
                row_count = cursor.fetchone()["count"]
                schema_info["tables"][table_name]["row_count"] = row_count

            return [TextContent(
                type="text",
                text=json.dumps(schema_info, ensure_ascii=False, indent=2)
            )]

        else:
            raise ValueError(f"Unknown tool: {name}")

    except Exception as e:
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]

    finally:
        if conn:
            conn.close()

def main():
    """Run the MCP server."""
    import asyncio

    async def run():
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await app.run(
                read_stream,
                write_stream,
                app.create_initialization_options()
            )

    asyncio.run(run())

if __name__ == "__main__":
    main()
