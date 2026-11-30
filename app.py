```python
from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session
)

from flask_socketio import SocketIO
from database import create_tables, connect_db

from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash

from functools import wraps

import os
import uuid


# =====================================
# ASOSIY SOZLAMALAR
# =====================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "LOCAL-ONLY-CHANGE-THIS-SECRET-KEY"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
)

UPLOAD_FOLDER = os.path.join(
    app.root_path,
    "static",
    "uploads"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "webp"
}


# =====================================
# SOCKET.IO
# =====================================

socketio = SocketIO(
    app,
    async_mode="eventlet"
)


# =====================================
# DATABASE
# =====================================

# Gunicorn orqali ishga tushganda ham
# jadvallar tayyor bo'lishi kerak.

create_tables()


# =====================================
# YORDAMCHI FUNKSIYALAR
# =====================================

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def role_required(*roles):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            if not session.get("user_id"):

                if request.path.startswith("/api/"):
                    return jsonify({
                        "error": "Tizimga kiring"
                    }), 401

                return redirect(url_for("login"))

            if session.get("role") not in roles:

                if request.path.startswith("/api/"):
                    return jsonify({
                        "error": "Ruxsat yo'q"
                    }), 403

                return "Bu sahifaga kirish uchun ruxsatingiz yo'q.", 403

            return function(*args, **kwargs)

        return wrapper

    return decorator


# =====================================
# SAHIFALAR
# =====================================

@app.route("/")
def home():
    return render_template("menu.html")


@app.route("/admin")
@role_required("admin")
def admin():
    return render_template("admin.html")


@app.route("/kitchen")
@role_required("kitchen")
def kitchen():
    return render_template("kitchen.html")


@app.route("/cashier")
@role_required("cashier")
def cashier():
    return render_template("cashier.html")


# =====================================
# LOGIN
# =====================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET":

        if session.get("user_id"):

            role = session.get("role")

            if role == "admin":
                return redirect("/admin")

            elif role == "kitchen":
                return redirect("/kitchen")

            elif role == "cashier":
                return redirect("/cashier")

        return render_template("login.html")

    username = request.form.get(
        "username", ""
    ).strip()

    password = request.form.get(
        "password", ""
    )

    selected_role = request.form.get(
        "role", ""
    )

    conn = connect_db()

    user = conn.execute("""
        SELECT *
        FROM users
        WHERE username=?
    """, (username,)).fetchone()

    conn.close()

    if not user:

        return render_template(
            "login.html",
            error="Login yoki parol noto'g'ri!"
        )

    if user["role"] != selected_role:

        return render_template(
            "login.html",
            error="Tanlangan lavozim noto'g'ri!"
        )

    if not check_password_hash(
        user["password"],
        password
    ):

        return render_template(
            "login.html",
            error="Login yoki parol noto'g'ri!"
        )

    session.clear()

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]

    if user["role"] == "admin":
        return redirect("/admin")

    elif user["role"] == "kitchen":
        return redirect("/kitchen")

    elif user["role"] == "cashier":
        return redirect("/cashier")

    session.clear()

    return redirect("/login")


# =====================================
# LOGOUT
# =====================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# =====================================
# MENYU
# =====================================

@app.route("/api/foods")
def get_foods():

    conn = connect_db()

    foods = conn.execute("""
        SELECT *
        FROM foods
        WHERE available=1
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return jsonify([
        dict(food)
        for food in foods
    ])


# =====================================
# BUYURTMA YARATISH
# =====================================

@app.route("/api/orders", methods=["POST"])
def create_order():

    data = request.get_json(silent=True)

    if not data or not isinstance(
        data.get("items"), list
    ):

        return jsonify({
            "error": "Buyurtma ma'lumotlari noto'g'ri"
        }), 400

    if not data["items"]:

        return jsonify({
            "error": "Savat bo'sh"
        }), 400

    try:

        table_number = int(
            data.get("table_number", 1)
        )

        if table_number < 1 or table_number > 25:
            raise ValueError

    except (TypeError, ValueError):

        return jsonify({
            "error": "Stol raqami noto'g'ri"
        }), 400

    conn = connect_db()

    cursor = conn.cursor()

    total = 0
    valid_items = []

    try:

        for item in data["items"]:

            if not isinstance(item, dict):

                raise ValueError(
                    "Buyurtma tarkibi noto'g'ri"
                )

            try:

                food_id = int(
                    item.get("id")
                )

            except (TypeError, ValueError):

                raise ValueError(
                    "Taom raqami noto'g'ri"
                )

            quantity = item.get("quantity")

            if (
                type(quantity) is not int
                or quantity < 1
                or quantity > 100
            ):

                raise ValueError(
                    "Taom soni noto'g'ri"
                )

            food = cursor.execute("""
                SELECT *
                FROM foods
                WHERE id=? AND available=1
            """, (food_id,)).fetchone()

            if not food:

                raise ValueError(
                    "Taom topilmadi yoki mavjud emas"
                )

            total += food["price"] * quantity

            valid_items.append(
                (food, quantity)
            )

        created_at = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        cursor.execute("""
            INSERT INTO orders
            (
                table_number,
                total,
                status,
                payment_status,
                created_at
            )
            VALUES (?, ?, 'new', 'unpaid', ?)
        """, (
            table_number,
            total,
            created_at
        ))

        order_id = cursor.lastrowid

        for food, quantity in valid_items:

            cursor.execute("""
                INSERT INTO order_items
                (
                    order_id,
                    food_id,
                    food_name,
                    quantity,
                    price
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                order_id,
                food["id"],
                food["name"],
                quantity,
                food["price"]
            ))

        conn.commit()

    except ValueError as error:

        conn.rollback()
        conn.close()

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        conn.rollback()
        conn.close()

        app.logger.exception(
            "Buyurtma saqlashda xatolik"
        )

        return jsonify({
            "error": "Buyurtmani saqlashda xatolik"
        }), 500

    conn.close()

    socketio.emit(
        "new_order",
        {"order_id": order_id}
    )

    return jsonify({
        "success": True,
        "order_id": order_id,
        "total": total
    })


# =====================================
# BUYURTMALAR RO'YXATI
# =====================================

@app.route("/api/orders")
@role_required(
    "admin",
    "kitchen",
    "cashier"
)
def get_orders():

    conn = connect_db()

    orders = conn.execute("""
        SELECT *
        FROM orders
        ORDER BY id DESC
    """).fetchall()

    result = []

    for order in orders:

        items = conn.execute("""
            SELECT *
            FROM order_items
            WHERE order_id=?
        """, (order["id"],)).fetchall()

        result.append({

            "id": order["id"],

            "table_number": order["table_number"],

            "total": order["total"],

            "status": order["status"],

            "payment_status": order["payment_status"],

            "created_at": order["created_at"],

            "items": [
                dict(item)
                for item in items
            ]

        })

    conn.close()

    return jsonify(result)


# =====================================
# OSHXONA: BUYURTMA HOLATI
# =====================================

@app.route(
    "/api/kitchen/orders/<int:order_id>/status",
    methods=["POST"]
)
@role_required("kitchen")
def kitchen_update_status(order_id):

    data = request.get_json(
        silent=True
    ) or {}

    status = data.get("status")

    if status not in (
        "preparing",
        "ready"
    ):

        return jsonify({
            "error": "Buyurtma holati noto'g'ri"
        }), 400

    conn = connect_db()

    order = conn.execute("""
        SELECT id
        FROM orders
        WHERE id=?
    """, (order_id,)).fetchone()

    if not order:

        conn.close()

        return jsonify({
            "error": "Buyurtma topilmadi"
        }), 404

    conn.execute("""
        UPDATE orders
        SET status=?
        WHERE id=?
    """, (
        status,
        order_id
    ))

    conn.commit()

    conn.close()

    socketio.emit(
        "order_updated",
        {
            "order_id": order_id,
            "status": status
        }
    )

    return jsonify({
        "success": True,
        "status": status
    })


# =====================================
# ADMIN: TAOM QO'SHISH
# =====================================

@app.route(
    "/api/admin/foods",
    methods=["POST"]
)
@role_required("admin")
def admin_add_food():

    name = request.form.get(
        "name", ""
    ).strip()

    category = request.form.get(
        "category", ""
    ).strip()

    try:

        price = int(
            request.form.get("price", 0)
        )

    except (TypeError, ValueError):

        return jsonify({
            "error": "Narx noto'g'ri"
        }), 400

    if not name or price <= 0:

        return jsonify({
            "error": "Taom nomi va narxini kiriting"
        }), 400

    image_path = ""

    image = request.files.get("image")

    if image and image.filename:

        if not allowed_file(image.filename):

            return jsonify({
                "error": "PNG, JPG, JPEG yoki WEBP rasm yuklang"
            }), 400

        original_name = secure_filename(
            image.filename
        )

        extension = original_name.rsplit(
            ".", 1
        )[1].lower()

        filename = (
            str(uuid.uuid4())
            + "."
            + extension
        )

        save_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        image.save(save_path)

        image_path = (
            "/static/uploads/"
            + filename
        )

    conn = connect_db()

    conn.execute("""
        INSERT INTO foods
        (
            name,
            price,
            category,
            image,
            available
        )
        VALUES (?, ?, ?, ?, 1)
    """, (
        name,
        price,
        category,
        image_path
    ))

    conn.commit()

    conn.close()

    socketio.emit("foods_updated")

    return jsonify({
        "success": True
    })


# =====================================
# ADMIN: TAOMNI O'CHIRISH
# =====================================

@app.route(
    "/api/admin/foods/<int:food_id>",
    methods=["DELETE"]
)
@role_required("admin")
def admin_delete_food(food_id):

    conn = connect_db()

    food = conn.execute("""
        SELECT id
        FROM foods
        WHERE id=?
    """, (food_id,)).fetchone()

    if not food:

        conn.close()

        return jsonify({
            "error": "Taom topilmadi"
        }), 404

    conn.execute("""
        UPDATE foods
        SET available=0
        WHERE id=?
    """, (food_id,))

    conn.commit()

    conn.close()

    socketio.emit("foods_updated")

    return jsonify({
        "success": True
    })


# =====================================
# ADMIN: STATISTIKA
# =====================================

@app.route("/api/admin/stats")
@role_required("admin")
def admin_stats():

    today = datetime.now().date()

    week_start = today - timedelta(
        days=today.weekday()
    )

    month_start = today.replace(day=1)

    today_text = today.strftime(
        "%Y-%m-%d"
    )

    week_text = week_start.strftime(
        "%Y-%m-%d"
    )

    month_text = month_start.strftime(
        "%Y-%m-%d"
    )

    conn = connect_db()

    today_income = conn.execute("""
        SELECT COALESCE(SUM(total), 0)
        FROM orders
        WHERE payment_status='paid'
        AND DATE(created_at)=?
    """, (
        today_text,
    )).fetchone()[0]

    week_income = conn.execute("""
        SELECT COALESCE(SUM(total), 0)
        FROM orders
        WHERE payment_status='paid'
        AND DATE(created_at) BETWEEN ? AND ?
    """, (
        week_text,
        today_text
    )).fetchone()[0]

    month_income = conn.execute("""
        SELECT COALESCE(SUM(total), 0)
        FROM orders
        WHERE payment_status='paid'
        AND DATE(created_at) BETWEEN ? AND ?
    """, (
        month_text,
        today_text
    )).fetchone()[0]

    order_count = conn.execute("""
        SELECT COUNT(*)
        FROM orders
        WHERE DATE(created_at)=?
    """, (
        today_text,
    )).fetchone()[0]

    food_count = conn.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE available=1
    """).fetchone()[0]

    top_foods = conn.execute("""
        SELECT
            oi.food_name,
            SUM(oi.quantity) AS sold_count
        FROM order_items oi
        JOIN orders o
            ON o.id = oi.order_id
        WHERE o.payment_status='paid'
        AND DATE(o.created_at) BETWEEN ? AND ?
        GROUP BY oi.food_name
        ORDER BY sold_count DESC
        LIMIT 10
    """, (
        month_text,
        today_text
    )).fetchall()

    conn.close()

    return jsonify({

        "today_income": today_income,

        "week_income": week_income,

        "month_income": month_income,

        "order_count": order_count,

        "food_count": food_count,

        "top_foods": [
            dict(food)
            for food in top_foods
        ]

    })


# =====================================
# ADMIN: HISOBOTLAR
# =====================================

@app.route("/api/admin/reports")
@role_required("admin")
def admin_reports():

    period = request.args.get(
        "period",
        "day"
    )

    today = datetime.now().date()

    if period == "day":

        start_date = today

    elif period == "week":

        start_date = today - timedelta(
            days=today.weekday()
        )

    elif period == "month":

        start_date = today.replace(day=1)

    else:

        return jsonify({
            "error": "Hisobot turi noto'g'ri"
        }), 400

    start = start_date.strftime(
        "%Y-%m-%d"
    )

    end = today.strftime(
        "%Y-%m-%d"
    )

    conn = connect_db()

    income = conn.execute("""
        SELECT COALESCE(SUM(total), 0)
        FROM orders
        WHERE payment_status='paid'
        AND DATE(created_at) BETWEEN ? AND ?
    """, (
        start,
        end
    )).fetchone()[0]

    paid_orders = conn.execute("""
        SELECT COUNT(*)
        FROM orders
        WHERE payment_status='paid'
        AND DATE(created_at) BETWEEN ? AND ?
    """, (
        start,
        end
    )).fetchone()[0]

    total_orders = conn.execute("""
        SELECT COUNT(*)
        FROM orders
        WHERE DATE(created_at) BETWEEN ? AND ?
    """, (
        start,
        end
    )).fetchone()[0]

    top_foods = conn.execute("""
        SELECT
            oi.food_name,
            SUM(oi.quantity) AS sold_count
        FROM order_items oi
        JOIN orders o
            ON o.id = oi.order_id
        WHERE o.payment_status='paid'
        AND DATE(o.created_at) BETWEEN ? AND ?
        GROUP BY oi.food_name
        ORDER BY sold_count DESC
        LIMIT 10
    """, (
        start,
        end
    )).fetchall()

    conn.close()

    return jsonify({

        "period": period,

        "start_date": start,

        "end_date": end,

        "income": income,

        "paid_orders": paid_orders,

        "total_orders": total_orders,

        "top_foods": [
            dict(food)
            for food in top_foods
        ]

    })


# =====================================
# XATOLIKLAR
# =====================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error": "Rasm hajmi 5 MB dan oshmasligi kerak"
    }), 413


# =====================================
# SERVER
# =====================================

if __name__ == "__main__":

    print("==============================")
    print(" KABOBCHI KAMOL ISHGA TUSHDI!")
    print("==============================")

    socketio.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
```