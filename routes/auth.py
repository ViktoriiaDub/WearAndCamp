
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
    authenticate_user,
    update_user_profile,
    change_user_password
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

        user, error = authenticate_user(email, password)

        if user and login_user(user):

            flash("Ви успішно увійшли.", "success")

            if user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            return redirect(url_for("auth.profile"))

        flash(
            error or "Вхід до облікового запису недоступний.",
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

        orders = Order.query.filter_by(
            user_id=current_user.id
        ).order_by(
            Order.created_at.desc(),
            Order.id.desc()
        ).all()

        for order in orders:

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


# Редагування особистих даних
@auth_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():

    username = current_user.username
    email = current_user.email

    if request.method == "POST":

        username = request.form.get("username", "")
        email = request.form.get("email", "")
        current_password = request.form.get(
            "current_password", ""
        )

        success, message = update_user_profile(
            current_user,
            username,
            email,
            current_password
        )

        flash(message, "success" if success else "danger")

        if success:
            return redirect(url_for("auth.profile"))

    return render_template(
        "edit_profile.html",
        username=username,
        email=email
    )


# Зміна пароля
@auth_bp.route("/profile/password", methods=["GET", "POST"])
@login_required
def change_password():

    if request.method == "POST":

        current_password = request.form.get(
            "current_password", ""
        )

        new_password = request.form.get(
            "new_password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        success, message = change_user_password(
            current_user,
            current_password,
            new_password,
            confirm_password
        )

        if success:

            # Повторна авторизація після зміни пароля
            logout_user()

            flash(
                "Пароль успішно змінено. Увійдіть повторно.",
                "success"
            )

            return redirect(url_for("auth.login"))

        flash(message, "danger")

    return render_template("change_password.html")


# Вихід з облікового запису
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("Ви вийшли з облікового запису.", "success")

    return redirect(url_for("catalog.index"))
