from flask import Flask, render_template, request, redirect, session, jsonify
import mysql.connector

app = Flask(__name__)
app.secret_key = "store_pos_secret"


# =========================
# DB CONNECTION
# =========================
def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="pos"
    )


# =========================
# LOGIN
# =========================
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (username, password)
        )

        user = cursor.fetchone()

        if user:
            session["user"] = user["username"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect("/dashboard")
            else:
                return redirect("/withdraw")

        return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")



def role_required(allowed_roles):
    if "user" not in session:
        return False

    return session.get("role") in allowed_roles




# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# =========================
# DASHBOARD
# =========================
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM items")
    total_items = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT COUNT(*) AS today
        FROM withdrawals
        WHERE DATE(created_at)=CURDATE()
    """)
    today_withdrawals = cursor.fetchone()["today"]

    cursor.execute("SELECT COUNT(*) AS low FROM items WHERE quantity < 5")
    low_stock = cursor.fetchone()["low"]

    cursor.execute("SELECT COUNT(*) AS ret FROM returns_group")
    returns = cursor.fetchone()["ret"]

    return render_template(
        "dashboard.html",
        total_items=total_items,
        today_withdrawals=today_withdrawals,
        low_stock=low_stock,
        returns=returns
    )


# =========================
# ITEMS
# =========================
@app.route("/items")
def items():
    if "user" not in session:
        return redirect("/")

    if session.get("role") != "admin":
        return "Access Denied", 403


    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # total items count
    cursor.execute("SELECT COUNT(*) AS total FROM items")
    total_items = cursor.fetchone()["total"]

    total_pages = (total_items + per_page - 1) // per_page

    # paginated items
    cursor.execute("""
        SELECT * FROM items
        ORDER BY id DESC
        LIMIT %s OFFSET %s
    """, (per_page, offset))

    items = cursor.fetchall()

    return render_template(
        "items.html",
        items=items,
        page=page,
        total_pages=total_pages
    )


# =========================
# ADD ITEM
# =========================
@app.route("/add_item", methods=["POST"])
def add_item():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO items (description, quantity, unit)
        VALUES (%s,%s,%s)
    """, (
        request.form["description"],
        request.form["quantity"],
        request.form["unit"]
    ))

    db.commit()
    flash
    return redirect("/items")


# =========================
# DELETE ITEM
# =========================
@app.route("/delete_item/<int:id>")
def delete_item(id):
    db = get_db()
    cursor = db.cursor()

    cursor.execute("DELETE FROM items WHERE id=%s", (id,))
    db.commit()

    return redirect("/items")


# =========================
# EDIT ITEM
# =========================
@app.route("/edit_item/<int:id>")
def edit_item(id):
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM items WHERE id=%s", (id,))
    item = cursor.fetchone()

    return render_template("edit_item.html", item=item)


@app.route("/update_item/<int:id>", methods=["POST"])
def update_item(id):
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE items
        SET description=%s, quantity=%s, unit=%s
        WHERE id=%s
    """, (
        request.form["description"],
        request.form["quantity"],
        request.form["unit"],
        id
    ))

    db.commit()
    return redirect("/items")


# =========================
# SEARCH
# =========================
@app.route("/search_items")
def search_items():
    q = request.args.get("q", "")

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM items
        WHERE description LIKE %s
        LIMIT 10
    """, ("%" + q + "%",))

    return jsonify(cursor.fetchall())


# =========================
# WITHDRAW PAGE
# =========================
@app.route("/withdraw")
def withdraw():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM items")
    items = cursor.fetchall()

    return render_template(
        "withdraw.html",
        items=items,
        cart=session.get("cart", [])
    )


# =========================
# CART
# =========================
@app.route("/add_to_cart", methods=["POST"])
def add_to_cart():
    data = request.get_json()
    cart = session.get("cart", [])

    cart.append({
        "item_id": int(data["item_id"]),
        "description": data["description"],
        "quantity": float(data["quantity"])
    })

    session["cart"] = cart
    return jsonify(cart)


@app.route("/remove_cart_item", methods=["POST"])
def remove_cart_item():
    item_id = int(request.json.get("item_id"))

    cart = session.get("cart", [])
    cart = [i for i in cart if int(i["item_id"]) != item_id]

    session["cart"] = cart
    return jsonify(cart)


# =========================
# SAVE WITHDRAWAL (FIXED)
# =========================
@app.route("/save_withdraw", methods=["POST"])
def save_withdraw():

    cart = session.get("cart", [])
    if not cart:
        return redirect("/withdraw")

    project = request.form.get("project", "")
    remark = request.form.get("remark", "")

    db = get_db()
    cursor = db.cursor()

    # STOCK CHECK
    for item in cart:
        cursor.execute("SELECT quantity FROM items WHERE id=%s", (item["item_id"],))
        stock = cursor.fetchone()[0]

        if stock < item["quantity"]:
            return f"Not enough stock for {item['description']}"

    # CREATE INVOICE (SAFE AUTO)
    cursor.execute("SELECT COUNT(*) FROM withdrawals")
    count = cursor.fetchone()[0] or 0
    invoice = f"INV-{count+1:06d}"

    # HEADER
    cursor.execute("""
        INSERT INTO withdrawals (invoice, withdrawn_by, project, remark)
        VALUES (%s,%s,%s,%s)
    """, (invoice, session["user"], project, remark))

    withdrawal_id = cursor.lastrowid

    # ITEMS
    for item in cart:
        cursor.execute("""
            INSERT INTO withdrawal_items
            (withdrawal_id, item_id, quantity, project, remark)
            VALUES (%s,%s,%s,%s,%s)
        """, (withdrawal_id, item["item_id"], item["quantity"], project, remark))

        cursor.execute("""
            UPDATE items
            SET quantity = quantity - %s
            WHERE id=%s
        """, (item["quantity"], item["item_id"]))

    db.commit()
    session["cart"] = []

    return redirect(f"/print_invoice/{invoice}")


# =========================
# PRINT INVOICE (FIXED)
# =========================
@app.route("/print_invoice/<invoice>")
def print_invoice(invoice):

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT invoice, withdrawn_by, project, remark, created_at
        FROM withdrawals
        WHERE invoice=%s
    """, (invoice,))

    invoice_info = cursor.fetchone()

    cursor.execute("""
        SELECT i.description, wi.quantity, i.unit
        FROM withdrawal_items wi
        JOIN items i ON i.id = wi.item_id
        JOIN withdrawals w ON w.id = wi.withdrawal_id
        WHERE w.invoice=%s
    """, (invoice,))

    items = cursor.fetchall()

    return render_template(
        "print_invoice.html",
        invoice=invoice,
        invoice_info=invoice_info,
        items=items
    )


# =========================
# RETURN PAGE
# =========================
@app.route("/return")
def return_page():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM items")
    items = cursor.fetchall()

    return render_template("return.html", items=items)


# =========================
# RETURN ITEM  (ADD RETURN)
# =========================
@app.route("/add_to_return_cart", methods=["POST"])
def add_to_return_cart():
    if "user" not in session:
        return jsonify([])

    data = request.get_json()

    cart = session.get("return_cart", [])

    cart.append({
        "item_id": int(data["item_id"]),
        "description": data["description"],
        "quantity": float(data["quantity"]),
        "reason": data["reason"]
    })

    session["return_cart"] = cart

    return jsonify(cart)

# =========================
#  (REMOVE RETURN)
# =========================

@app.route("/remove_return_cart_item", methods=["POST"])
def remove_return_cart_item():
    if "user" not in session:
        return jsonify([])

    item_id = int(request.json.get("item_id"))

    cart = session.get("return_cart", [])
    cart = [i for i in cart if int(i["item_id"]) != item_id]

    session["return_cart"] = cart

    return jsonify(cart)



# =========================
#  (SAVE RETURN)
# =========================
@app.route("/save_return", methods=["POST"])
def save_return():
    if "user" not in session:
        return redirect("/")

    cart = session.get("return_cart", [])

    if not cart:
        return redirect("/return")

    project = request.form.get("project")
    remark = request.form.get("remark")

    db = get_db()
    cursor = db.cursor()

    # generate return invoice number
    cursor.execute("SELECT MAX(id) FROM returns_group")
    last = cursor.fetchone()[0]

    if last is None:
        last = 0

    return_no = f"RTN-{last + 1:06d}"

    # insert return header
    cursor.execute("""
        INSERT INTO returns_group (return_no, project, remark, created_by)
        VALUES (%s,%s,%s,%s)
    """, (
        return_no,
        project,
        remark,
        session["user"]
    ))

    return_id = cursor.lastrowid

    # insert items + restore stock
    for item in cart:

        cursor.execute("""
            INSERT INTO return_items
            (return_id, item_id, quantity, reason)
            VALUES (%s,%s,%s,%s)
        """, (
            return_id,
            item["item_id"],
            item["quantity"],
            item["reason"]
        ))

        cursor.execute("""
            UPDATE items
            SET quantity = quantity + %s
            WHERE id=%s
        """, (
            item["quantity"],
            item["item_id"]
        ))

    db.commit()

    session["return_cart"] = []

    return redirect("/print_return/" + return_no)






# =========================
# WITHDRAWALS HISTORY PAGE
# =========================
@app.route("/withdrawals")
def withdrawals():
    if "user" not in session:
        return redirect("/")

    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # total count
    cursor.execute("SELECT COUNT(*) AS total FROM withdrawals")
    total = cursor.fetchone()["total"]

    total_pages = (total + per_page - 1) // per_page

    # paginated data
    cursor.execute("""
        SELECT *
        FROM withdrawals
        ORDER BY id DESC
        LIMIT %s OFFSET %s
    """, (per_page, offset))

    withdrawals = cursor.fetchall()

    return render_template(
        "withdrawals.html",
        withdrawals=withdrawals,
        page=page,
        total_pages=total_pages
    )


# =========================
# RETURNS HISTORY PAGE
# =========================
@app.route("/returns")
def returns():
    if "user" not in session:
        return redirect("/")

    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # total count
    cursor.execute("SELECT COUNT(*) AS total FROM returns_group")
    total = cursor.fetchone()["total"]

    total_pages = (total + per_page - 1) // per_page

    # paginated results
    cursor.execute("""
        SELECT *
        FROM returns_group
        ORDER BY id DESC
        LIMIT %s OFFSET %s
    """, (per_page, offset))

    returns = cursor.fetchall()

    return render_template(
        "returns.html",
        returns=returns,
        page=page,
        total_pages=total_pages
    )



# =========================
# PRINT RETURN ROUTE
# =========================
@app.route("/print_return/<return_no>")
def print_return(return_no):

    if "user" not in session:
        return redirect("/")

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # HEADER
    cursor.execute("""
        SELECT *
        FROM returns_group
        WHERE return_no = %s
    """, (return_no,))

    header = cursor.fetchone()

    if not header:
        return "Return not found", 404

    # ITEMS
    cursor.execute("""
        SELECT 
            i.description,
            ri.quantity,
            ri.reason,
            i.unit
        FROM return_items ri
        JOIN items i ON i.id = ri.item_id
        JOIN returns_group rg ON rg.id = ri.return_id
        WHERE rg.return_no = %s
    """, (return_no,))

    items = cursor.fetchall()

    return render_template(
        "print_return.html",
        header=header,
        items=items,
        return_no=return_no
    )

if __name__ == "__main__":
    app.run(debug=True)