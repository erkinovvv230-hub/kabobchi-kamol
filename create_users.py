from database import connect_db
from werkzeug.security import generate_password_hash

conn = connect_db()

conn.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL
)
""")

accounts = [
    ("admin", "Administrator"),
    ("kitchen", "Oshpaz"),
    ("cashier", "Kassir")
]

for role, title in accounts:
    print("\n" + title + " uchun hisob yaratish")

    username = input("Login: ").strip()
    password = input("Parol: ").strip()

    if len(username) < 3 or len(password) < 8:
        print("Login kamida 3, parol kamida 8 belgidan iborat bo'lsin.")
        conn.close()
        raise SystemExit

    try:
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, generate_password_hash(password), role)
        )
        conn.commit()
        print("Hisob yaratildi!")

    except Exception:
        print("Bu login band yoki hisob yaratishda xatolik yuz berdi.")
        conn.close()
        raise SystemExit

conn.close()
print("\nBarcha hisoblar yaratildi!")