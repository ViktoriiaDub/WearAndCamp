
from flask import (
    Blueprint, render_template, abort,
    request, redirect, url_for, flash
)

from flask_login import current_user, login_required
from functools import wraps

from models import db, User, Product, Category, Order

from services.admin_service import (
    get_all_users,
    change_user_role,
    change_user_status,
    get_all_products,
    get_product_categories,
    save_product,
    toggle_product_status
)


admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin"
)


# Перевірка прав адміністратора
def admin_required(func):

    @wraps(func)
    @login_required
    def wrapper(*args, **kwargs):

        if current_user.role != "admin":
            abort(403)

        return func(*args, **kwargs)

    return wrapper


# Головна сторінка адміністративної панелі
@admin_bp.route("/")
@admin_required
def dashboard():

    return render_template(
        "admin/dashboard.html",
        users_count=User.query.count(),
        products_count=Product.query.count(),
        categories_count=Category.query.count(),
        orders_count=Order.query.count()
    )


# Перегляд користувачів
@admin_bp.route("/users")
@admin_required
def users():

    return render_template(
        "admin/users.html",
        users=get_all_users()
    )


# Зміна ролі користувача
@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def update_role(user_id):

    new_role = request.form.get("role", "")

    success, message = change_user_role(
        user_id,
        new_role,
        current_user.id
    )

    flash(message, "success" if success else "danger")

    return redirect(url_for("admin.users"))


# Блокування та розблокування користувача
@admin_bp.route("/users/<int:user_id>/status", methods=["POST"])
@admin_required
def update_status(user_id):

    action = request.form.get("action", "")

    success, message = change_user_status(
        user_id,
        action,
        current_user.id
    )

    flash(message, "success" if success else "danger")

    return redirect(url_for("admin.users"))


# Перегляд товарів
@admin_bp.route("/products")
@admin_required
def products():

    categories = {
        category.id: category.name
        for category in Category.query.all()
    }

    return render_template(
        "admin/products.html",
        products=get_all_products(),
        categories=categories
    )


# Додавання нового товару
@admin_bp.route("/products/add", methods=["GET", "POST"])
@admin_required
def add_product():

    if request.method == "POST":

        success, message = save_product(request.form)

        flash(message, "success" if success else "danger")

        if success:
            return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html",
        product=None,
        categories=get_product_categories()
    )


# Редагування товару
@admin_bp.route(
    "/products/<int:product_id>/edit",
    methods=["GET", "POST"]
)
@admin_required
def edit_product(product_id):

    product = db.get_or_404(Product, product_id)

    if request.method == "POST":

        success, message = save_product(
            request.form,
            product
        )

        flash(message, "success" if success else "danger")

        if success:
            return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html",
        product=product,
        categories=get_product_categories()
    )


# Приховування або відновлення товару
@admin_bp.route(
    "/products/<int:product_id>/toggle",
    methods=["POST"]
)
@admin_required
def toggle_product(product_id):

    product = db.get_or_404(Product, product_id)

    message = toggle_product_status(product)

    flash(message, "success")

    return redirect(url_for("admin.products"))
