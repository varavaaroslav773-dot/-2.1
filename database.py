import sqlite3
import csv
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "mir_velosipedov.db")
IMPORT_DIR = os.path.join(BASE_DIR, "data", "import")


def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def read_csv(filename):
    path = os.path.join(IMPORT_DIR, filename)
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def initialize():
    connection = connect()
    cursor = connection.cursor()

    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        surname TEXT NOT NULL,
        name TEXT NOT NULL,
        patronymic TEXT,
        login TEXT UNIQUE NOT NULL,
        role TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        subcategory TEXT,
        image TEXT,
        title TEXT NOT NULL,
        manufacturer TEXT NOT NULL,
        description TEXT,
        composition TEXT,
        base_price REAL NOT NULL,
        UNIQUE(title, manufacturer)
    );

    CREATE TABLE IF NOT EXISTS variants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT UNIQUE NOT NULL
    );

    CREATE TABLE IF NOT EXISTS stock_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        variant_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 0,
        price REAL NOT NULL,
        UNIQUE(product_id, variant_id),
        FOREIGN KEY(product_id) REFERENCES products(id),
        FOREIGN KEY(variant_id) REFERENCES variants(id)
    );

    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_date TEXT NOT NULL,
        user_id INTEGER NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        stock_item_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
        FOREIGN KEY(stock_item_id) REFERENCES stock_items(id)
    );
    """)

    count = cursor.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        for row in read_csv("Users_import.csv"):
            cursor.execute(
                "INSERT INTO users(surname,name,patronymic,login,role) VALUES(?,?,?,?,?)",
                (row["Фамилия"], row["Имя"], row["Отчество"], row["Логин"], row["Роль"])
            )

        variants = read_csv("Variants_import.csv")
        for row in variants:
            cursor.execute("INSERT OR IGNORE INTO variants(title) VALUES(?)",
                           (row["Вариант исполнения"],))

        for row in read_csv("Products_import.csv"):
            cursor.execute("""
                INSERT INTO products(category,subcategory,image,title,manufacturer,description,composition,base_price)
                VALUES(?,?,?,?,?,?,?,?)
            """, (
                row["Категория"], row["Подкатегория"], row["Изображение"],
                row["Наименование товара"], row["Производство"], row["Описание"],
                row["Состав"], float(row["Цена"])
            ))

        for row in read_csv("Stock_Items_import.csv"):
            product = cursor.execute(
                "SELECT id FROM products WHERE title=? AND manufacturer=?",
                (row["Наименование товара"], row["Производство"])
            ).fetchone()
            variant = cursor.execute(
                "SELECT id FROM variants WHERE title=?",
                (row["Вариант исполнения"],)
            ).fetchone()
            cursor.execute("""
                INSERT INTO stock_items(product_id,variant_id,quantity,price)
                VALUES(?,?,?,?)
            """, (
                product["id"], variant["id"],
                int(row["Количество доступное для заказа"]),
                float(row["Цена варианта"])
            ))

        order_rows = read_csv("Orders_import.csv")
        grouped = {}
        for row in order_rows:
            grouped.setdefault(row["Номер заказа"], []).append(row)

        for number, rows in grouped.items():
            first = rows[0]
            full_name = first["ФИО"].strip().split()
            user = cursor.execute(
                "SELECT id FROM users WHERE surname=? AND name=? AND patronymic=?",
                (full_name[0], full_name[1], " ".join(full_name[2:]))
            ).fetchone()
            if user is None:
                continue
            order_date = datetime.strptime(first["Дата заказа"], "%Y-%m-%d").strftime("%Y-%m-%d")
            cursor.execute("INSERT INTO orders(order_date,user_id) VALUES(?,?)",
                           (order_date, user["id"]))
            order_id = cursor.lastrowid

            for row in rows:
                stock = cursor.execute("""
                    SELECT si.id FROM stock_items si
                    JOIN products p ON p.id=si.product_id
                    JOIN variants v ON v.id=si.variant_id
                    WHERE p.title=? AND p.manufacturer=? AND v.title=?
                """, (row["Наименование товара"], row["Производство"],
                      row["Вариант исполнения"])).fetchone()
                if stock:
                    cursor.execute("""
                        INSERT INTO order_items(order_id,stock_item_id,quantity,price)
                        VALUES(?,?,?,?)
                    """, (order_id, stock["id"], int(row["Количество"]),
                          float(row["Цена за единицу"])))

    connection.commit()
    connection.close()


def get_products(search="", category="Все категории", sort="По возрастанию"):
    connection = connect()
    query = """
        SELECT p.*, COALESCE(SUM(si.quantity),0) AS total_stock
        FROM products p
        LEFT JOIN stock_items si ON si.product_id=p.id
        WHERE (p.title LIKE ? OR p.manufacturer LIKE ?)
    """
    params = [f"%{search}%", f"%{search}%"]
    if category != "Все категории":
        query += " AND p.category=?"
        params.append(category)
    query += " GROUP BY p.id"
    query += " ORDER BY p.base_price DESC" if sort == "По убыванию" else " ORDER BY p.base_price ASC"
    result = connection.execute(query, params).fetchall()
    connection.close()
    return result


def get_categories():
    connection = connect()
    result = [row["category"] for row in connection.execute(
        "SELECT DISTINCT category FROM products ORDER BY category")]
    connection.close()
    return result


def get_variants(product_id):
    connection = connect()
    result = connection.execute("""
        SELECT si.id, v.title AS variant, si.quantity, si.price
        FROM stock_items si
        JOIN variants v ON v.id=si.variant_id
        WHERE si.product_id=?
        ORDER BY v.id
    """, (product_id,)).fetchall()
    connection.close()
    return result


def get_user(login):
    connection = connect()
    user = connection.execute("SELECT * FROM users WHERE login=?", (login,)).fetchone()
    connection.close()
    return user


def get_orders(user=None, show_all=False):
    connection = connect()
    query = """
        SELECT o.id, o.order_date, u.surname || ' ' || u.name || ' ' || u.patronymic AS customer,
               u.login, COALESCE(SUM(oi.quantity * oi.price),0) AS total
        FROM orders o
        JOIN users u ON u.id=o.user_id
        LEFT JOIN order_items oi ON oi.order_id=o.id
    """
    params = []
    if not show_all and user:
        query += " WHERE o.user_id=?"
        params.append(user["id"])
    query += " GROUP BY o.id ORDER BY o.id DESC"
    result = connection.execute(query, params).fetchall()
    connection.close()
    return result


def get_order_items(order_id):
    connection = connect()
    result = connection.execute("""
        SELECT oi.id, p.title, p.manufacturer, v.title AS variant,
               oi.quantity, oi.price, oi.quantity*oi.price AS total
        FROM order_items oi
        JOIN stock_items si ON si.id=oi.stock_item_id
        JOIN products p ON p.id=si.product_id
        JOIN variants v ON v.id=si.variant_id
        WHERE oi.order_id=?
    """, (order_id,)).fetchall()
    connection.close()
    return result


def create_order(user_id, cart):
    connection = connect()
    try:
        cursor = connection.cursor()
        for item in cart.values():
            stock = cursor.execute(
                "SELECT quantity,price FROM stock_items WHERE id=?",
                (item["stock_id"],)
            ).fetchone()
            if stock is None or item["quantity"] <= 0 or item["quantity"] > stock["quantity"]:
                raise ValueError("Недостаточно товара на складе. Обновите корзину.")
        cursor.execute("INSERT INTO orders(order_date,user_id) VALUES(?,?)",
                       (datetime.now().strftime("%Y-%m-%d"), user_id))
        order_id = cursor.lastrowid
        for item in cart.values():
            stock = cursor.execute(
                "SELECT price FROM stock_items WHERE id=?", (item["stock_id"],)
            ).fetchone()
            cursor.execute("""
                INSERT INTO order_items(order_id,stock_item_id,quantity,price)
                VALUES(?,?,?,?)
            """, (order_id, item["stock_id"], item["quantity"], stock["price"]))
            cursor.execute(
                "UPDATE stock_items SET quantity=quantity-? WHERE id=?",
                (item["quantity"], item["stock_id"])
            )
        connection.commit()
        return order_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def delete_order(order_id):
    connection = connect()
    try:
        cursor = connection.cursor()
        items = cursor.execute(
            "SELECT stock_item_id,quantity FROM order_items WHERE order_id=?",
            (order_id,)
        ).fetchall()
        for item in items:
            cursor.execute("UPDATE stock_items SET quantity=quantity+? WHERE id=?",
                           (item["quantity"], item["stock_item_id"]))
        cursor.execute("DELETE FROM orders WHERE id=?", (order_id,))
        connection.commit()
    finally:
        connection.close()


def update_order_date(order_id, new_date):
    datetime.strptime(new_date, "%d.%m.%Y")
    connection = connect()
    connection.execute("UPDATE orders SET order_date=? WHERE id=?",
                       (datetime.strptime(new_date, "%d.%m.%Y").strftime("%Y-%m-%d"), order_id))
    connection.commit()
    connection.close()


def delete_order_item(item_id):
    connection = connect()
    try:
        cursor = connection.cursor()
        item = cursor.execute(
            "SELECT order_id,stock_item_id,quantity FROM order_items WHERE id=?",
            (item_id,)
        ).fetchone()
        if item is None:
            return
        cursor.execute("UPDATE stock_items SET quantity=quantity+? WHERE id=?",
                       (item["quantity"], item["stock_item_id"]))
        cursor.execute("DELETE FROM order_items WHERE id=?", (item_id,))
        left = cursor.execute(
            "SELECT COUNT(*) FROM order_items WHERE order_id=?", (item["order_id"],)
        ).fetchone()[0]
        if left == 0:
            cursor.execute("DELETE FROM orders WHERE id=?", (item["order_id"],))
        connection.commit()
    finally:
        connection.close()
