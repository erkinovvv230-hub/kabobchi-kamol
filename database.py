import sqlite3
import os

from werkzeug.security import generate_password_hash


# =====================================
# DATABASE SOZLAMALARI
# =====================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_FOLDER = os.path.join(BASE_DIR, "database")
os.makedirs(DB_FOLDER, exist_ok=True)

DB_PATH = os.path.join(DB_FOLDER, "kamol.db")


# =====================================
# DATABASE ULANISH
# =====================================

def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# =====================================
# JADVALLARNI YARATISH
# =====================================

def create_tables():

    conn = connect_db()
    cursor = conn.cursor()

    try:

        # TAOMLAR
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS foods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price INTEGER NOT NULL,
                category TEXT,
                image TEXT,
                available INTEGER DEFAULT 1
            )
        """)

        # BUYURTMALAR
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_number INTEGER,
                total INTEGER DEFAULT 0,
                status TEXT DEFAULT 'new',
                payment_status TEXT DEFAULT 'unpaid',
                created_at TEXT
            )
        """)

        # BUYURTMA TARKIBI
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                food_id INTEGER,
                food_name TEXT,
                quantity INTEGER,
                price INTEGER
            )
        """)

        # FOYDALANUVCHILAR
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)

        # TO'LOV TURINI TEKSHIRISH
        columns = [
            row["name"]
            for row in cursor.execute(
                "PRAGMA table_info(orders)"
            ).fetchall()
        ]

        if "payment_method" not in columns:

            cursor.execute("""
                ALTER TABLE orders
                ADD COLUMN payment_method TEXT DEFAULT ''
            """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# =====================================
# RENDER UCHUN HISOBLAR YARATISH
# =====================================

def create_default_users():

    conn = connect_db()

    accounts = [
        ("admin", "ADMIN_USERNAME", "ADMIN_PASSWORD"),
        ("kitchen", "KITCHEN_USERNAME", "KITCHEN_PASSWORD"),
        ("cashier", "CASHIER_USERNAME", "CASHIER_PASSWORD")
    ]

    try:

        for role, username_key, password_key in accounts:

            username = os.environ.get(username_key)
            password = os.environ.get(password_key)

            if not username or not password:
                continue

            if len(username) < 3 or len(password) < 8:
                continue

            conn.execute("""
                INSERT OR IGNORE INTO users
                (username, password, role)
                VALUES (?, ?, ?)
            """, (
                username,
                generate_password_hash(password),
                role
            ))

        conn.commit()

    finally:
        conn.close()


# =====================================
# NAMUNAVIY TAOMLAR
# =====================================

def create_sample_foods():

    foods = [
        ("Mol go‘shtli kabob", 25000, "Kabob"),
        ("Tovuq kabob", 20000, "Kabob"),
        ("Jigar kabob", 22000, "Kabob"),
        ("Qiyma kabob", 18000, "Kabob"),
        ("Qo‘y go‘shtli kabob", 30000, "Kabob"),
        ("Osh", 30000, "Milliy taomlar"),
        ("Sho‘rva", 25000, "Milliy taomlar"),
        ("Manti", 28000, "Milliy taomlar"),
        ("Chuchvara", 25000, "Milliy taomlar"),
        ("Norin", 30000, "Milliy taomlar")
    ]

    conn = connect_db()

    try:

        count = conn.execute("""
            SELECT COUNT(*)
            FROM foods
        """).fetchone()[0]

        if count == 0:

            conn.executemany("""
                INSERT INTO foods
                (name, price, category, image, available)
                VALUES (?, ?, ?, '', 1)
            """, foods)

            conn.commit()

            print("10 ta namunaviy taom qo‘shildi!")

        else:
            print("Menyuda taomlar mavjud. Namunalar qayta qo‘shilmadi.")

    finally:
        conn.close()