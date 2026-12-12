
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from services.auth_service import (
    register_user,
    authenticate_user
)

from models import db, Order, OrderItem, Product


auth_bp = Blueprint("auth", __name__)


# Реєстрація
@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("auth.profile"))

    if request.method == "POST":

        username = request.form.get("username", "")
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if password != confirm_password:
            flash("Паролі не збігаються.", "danger")
            return render_template("register.html")

        user, error = register_user(
            username,
            email,
            password
        )

        if error:
            flash(error, "danger")
        else:
            flash("Реєстрація успішна!", "success")
            return redirect(url_for("auth.login"))

    return render_template("register.html")


# Вхід до облікового запису
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:

        if current_user.role == "admin":
            return redirect(url_for("admin.dashboard"))

        return redirect(url_for("auth.profile"))

    if request.method == "POST":

        email = request.form.get("email", "")
        password = request.form.get("password", "")

        user = authenticate_user(email, password)

        if user:
            login_user(user)

            flash("Ви успішно увійшли.", "success")

            # Перенаправлення відповідно до ролі
            if user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            return redirect(url_for("auth.profile"))

        flash(
            "Неправильна електронна адреса або пароль.",
            "danger"
        )

    return render_template("login.html")


# Особистий кабінет
@auth_bp.route("/profile")
@login_required
def profile():

    orders_data = []

    # Історія замовлень доступна покупцям
    if current_user.role == "customer":

        # Отримання замовлень поточного користувача
        orders = Order.query.filter_by(
            user_id=current_user.id
        ).order_by(
            Order.created_at.desc(),
            Order.id.desc()
        ).all()

        for order in orders:

            # Отримання позицій замовлення
            rows = db.session.query(
                OrderItem, Product
            ).join(
                Product,
                OrderItem.product_id == Product.id
            ).filter(
                OrderItem.order_id == order.id
            ).all()

            items = []

            for order_item, product in rows:

                items.append({
                    "product": product,
                    "quantity": order_item.quantity,
                    "unit_price": order_item.unit_price,
                    "subtotal": (
                        order_item.unit_price
                        * order_item.quantity
                    )
                })

            orders_data.append({
                "order": order,
                "items": items
            })

    return render_template(
        "profile.html",
        orders_data=orders_data
    )


# Вихід з облікового запису
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("Ви вийшли з облікового запису.", "success")

    return redirect(url_for("catalog.index"))
