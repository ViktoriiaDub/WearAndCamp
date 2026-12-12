
from flask import (
    Blueprint, render_template, redirect,
    url_for, request, flash, abort, jsonify
)
from flask_login import current_user, login_required
from sqlalchemy import func
from models import db, CartItem, Product, Order, OrderItem


cart_bp = Blueprint(
    "cart",
    __name__,
    url_prefix="/cart"
)


# Перевірка ролі покупця
def check_customer():
    if current_user.role != "customer":
        abort(403)


# Загальна кількість товарів у кошику
def get_cart_count():

    if (
        not current_user.is_authenticated
        or current_user.role != "customer"
    ):
        return 0

    count = db.session.query(
        func.coalesce(func.sum(CartItem.quantity), 0)
    ).filter(
        CartItem.user_id == current_user.id
    ).scalar()

    return int(count)


# Передавання кількості товарів у всі HTML-шаблони
@cart_bp.app_context_processor
def inject_cart_count():

    return {
        "cart_count": get_cart_count()
    }


# Відображення кошика
@cart_bp.route("/")
@login_required
def index():

    check_customer()

    rows = db.session.query(CartItem, Product).join(
        Product,
        CartItem.product_id == Product.id
    ).filter(
        CartItem.user_id == current_user.id
    ).all()

    items = []
    total = 0
    can_checkout = bool(rows)

    for cart_item, product in rows:

        subtotal = product.price * cart_item.quantity

        available = (
            product.is_active
            and product.stock >= cart_item.quantity
        )

        if not available:
            can_checkout = False

        total += subtotal

        items.append({
            "cart_item": cart_item,
            "product": product,
            "subtotal": subtotal,
            "available": available
        })

    return render_template(
        "cart.html",
        items=items,
        total=total,
        can_checkout=can_checkout
    )


# Додавання товару
@cart_bp.route("/add/<int:product_id>", methods=["POST"])
@login_required
def add(product_id):

    check_customer()

    # Перевірка типу запиту
    is_ajax = (
        request.headers.get("X-Requested-With")
        == "XMLHttpRequest"
    )

    product = Product.query.filter_by(
        id=product_id,
        is_active=True
    ).first_or_404()

    item = CartItem.query.filter_by(
        user_id=current_user.id,
        product_id=product.id
    ).first()

    quantity = item.quantity if item else 0

    # Перевірка залишку на складі
    if quantity + 1 > product.stock:

        message = "Недостатня кількість товару на складі."
        category = "warning"
        success = False

    else:

        if item:

            item.quantity += 1

        else:

            item = CartItem(
                user_id=current_user.id,
                product_id=product.id,
                quantity=1
            )

            db.session.add(item)

        db.session.commit()

        message = "Товар додано до кошика."
        category = "success"
        success = True

    # Відповідь для асинхронного запиту
    if is_ajax:

        return jsonify({
            "success": success,
            "message": message,
            "category": category,
            "cart_count": get_cart_count()
        }), 200 if success else 409

    # Звичайне надсилання форми
    flash(message, category)

    return redirect(url_for("cart.index"))


# Зміна кількості товару
@cart_bp.route("/update/<int:item_id>", methods=["POST"])
@login_required
def update(item_id):

    check_customer()

    item = CartItem.query.filter_by(
        id=item_id,
        user_id=current_user.id
    ).first_or_404()

    product = db.session.get(Product, item.product_id)

    quantity = request.form.get(
        "quantity",
        type=int
    )

    if (
        quantity is None
        or quantity < 1
        or not product
        or not product.is_active
        or quantity > product.stock
    ):

        flash(
            "Вказана кількість товару недоступна.",
            "warning"
        )

    else:

        item.quantity = quantity

        db.session.commit()

        flash("Кількість товару оновлено.", "success")

    return redirect(url_for("cart.index"))


# Видалення товару з кошика
@cart_bp.route("/remove/<int:item_id>", methods=["POST"])
@login_required
def remove(item_id):

    check_customer()

    item = CartItem.query.filter_by(
        id=item_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(item)
    db.session.commit()

    flash("Товар видалено з кошика.", "success")

    return redirect(url_for("cart.index"))

# Оформлення замовлення
@cart_bp.route("/checkout", methods=["POST"])
@login_required
def checkout():

    check_customer()

    # Отримання товарів із кошика покупця
    rows = db.session.query(CartItem, Product).join(
        Product,
        CartItem.product_id == Product.id
    ).filter(
        CartItem.user_id == current_user.id
    ).all()

    # Перевірка, чи кошик не порожній
    if not rows:

        flash("Ваш кошик порожній.", "warning")

        return redirect(url_for("cart.index"))

    total = 0

    # Перевірка наявності та розрахунок вартості
    for cart_item, product in rows:

        if (
            not product.is_active
            or cart_item.quantity < 1
            or product.stock < cart_item.quantity
        ):

            flash(
                "Деякі товари недоступні у вибраній кількості.",
                "warning"
            )

            return redirect(url_for("cart.index"))

        total += product.price * cart_item.quantity

    try:

        # Створення замовлення
        order = Order(
            user_id=current_user.id,
            total_price=total,
            status="new"
        )

        db.session.add(order)

        # Отримання ідентифікатора нового замовлення
        db.session.flush()

        for cart_item, product in rows:

            # Зменшення залишку з повторною перевіркою
            updated = Product.query.filter(
                Product.id == product.id,
                Product.is_active.is_(True),
                Product.stock >= cart_item.quantity
            ).update({
                Product.stock:
                    Product.stock - cart_item.quantity
            }, synchronize_session=False)

            if updated != 1:

                db.session.rollback()

                flash(
                    "Кількість товарів на складі змінилася.",
                    "warning"
                )

                return redirect(url_for("cart.index"))

            # Збереження позиції замовлення
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=cart_item.quantity,
                unit_price=product.price
            )

            db.session.add(order_item)

            # Видалення товару з кошика
            db.session.delete(cart_item)

        order_id = order.id

        # Збереження всіх змін у базі даних
        db.session.commit()

        flash(
            f"Замовлення №{order_id} успішно оформлено!",
            "success"
        )

    except Exception:

        # Скасування змін у разі помилки
        db.session.rollback()

        flash(
            "Не вдалося оформити замовлення.",
            "danger"
        )

        return redirect(url_for("cart.index"))

    return redirect(url_for("auth.profile"))

