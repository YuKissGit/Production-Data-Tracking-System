import sqlite3
from pathlib import Path


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.init_db()

    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self):
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    note TEXT DEFAULT '',
                    is_active INTEGER NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    note TEXT DEFAULT '',
                    is_active INTEGER NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS packaging_methods (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    unit_qty INTEGER NOT NULL CHECK(unit_qty > 0),
                    note TEXT DEFAULT '',
                    is_active INTEGER NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS production_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_no TEXT NOT NULL UNIQUE,
                    production_date TEXT NOT NULL,
                    employee_id INTEGER NOT NULL,
                    employee_code TEXT NOT NULL,
                    employee_name TEXT NOT NULL,
                    product_id INTEGER NOT NULL,
                    product_code TEXT NOT NULL,
                    product_name TEXT NOT NULL,
                    qty1 INTEGER,
                    qty2 INTEGER,
                    qty3 INTEGER,
                    note TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(employee_id) REFERENCES employees(id),
                    FOREIGN KEY(product_id) REFERENCES products(id)
                );

                CREATE TABLE IF NOT EXISTS production_details (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    detail_no TEXT NOT NULL UNIQUE,
                    production_record_id INTEGER NOT NULL,
                    detail_index INTEGER NOT NULL,
                    qty INTEGER NOT NULL CHECK(qty > 0),
                    is_packaged INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(production_record_id) REFERENCES production_records(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS packaging_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_no TEXT NOT NULL UNIQUE,
                    packaging_date TEXT NOT NULL,
                    packaging_employee_id INTEGER NOT NULL,
                    packaging_employee_code TEXT NOT NULL,
                    packaging_employee_name TEXT NOT NULL,
                    production_detail_id INTEGER NOT NULL UNIQUE,
                    production_detail_no TEXT NOT NULL,
                    production_date TEXT NOT NULL,
                    production_employee_code TEXT NOT NULL,
                    production_employee_name TEXT NOT NULL,
                    product_code TEXT NOT NULL,
                    product_name TEXT NOT NULL,
                    production_qty INTEGER NOT NULL,
                    packed_qty INTEGER NOT NULL,
                    defective_qty INTEGER NOT NULL,
                    leftover_qty INTEGER NOT NULL,
                    note TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(packaging_employee_id) REFERENCES employees(id),
                    FOREIGN KEY(production_detail_id) REFERENCES production_details(id)
                );

                CREATE TABLE IF NOT EXISTS packaging_record_details (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    packaging_record_id INTEGER NOT NULL,
                    method_name TEXT NOT NULL,
                    unit_qty INTEGER NOT NULL,
                    package_count INTEGER NOT NULL,
                    amount INTEGER NOT NULL,
                    FOREIGN KEY(packaging_record_id) REFERENCES packaging_records(id) ON DELETE CASCADE
                );
                """
            )

    def rows(self, sql, params=()):
        with self.connect() as conn:
            return conn.execute(sql, params).fetchall()

    def row(self, sql, params=()):
        with self.connect() as conn:
            return conn.execute(sql, params).fetchone()

    def execute(self, sql, params=()):
        with self.connect() as conn:
            cur = conn.execute(sql, params)
            return cur.lastrowid

    def next_no(self, conn, prefix, table, field, date_value):
        compact = date_value.replace("-", "")
        base = f"{prefix}{compact}"
        current = conn.execute(
            f"SELECT {field} FROM {table} WHERE {field} LIKE ? ORDER BY {field} DESC LIMIT 1",
            (f"{base}%",),
        ).fetchone()
        seq = int(current[0][-4:]) + 1 if current else 1
        return f"{base}{seq:04d}"


