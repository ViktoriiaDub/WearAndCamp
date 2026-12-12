from models import db, Product, CartItem


# Отримання товарів кошика користувача
def get_cart(user_id):

    items = db.session.query(CartItem, Product).join(
        Product,
        CartItem.product_id == Product.id
    ).filter(
        CartItem.user_id == user_id
    ).all()

    return items


# Додавання товару до кошика
def add_to_cart(user_id, product_id):

    product = db.session.get(Product, product_id)

    if not product or not product.is_active:
        return False, "Товар недоступний."

    if product.stock <= 0:
        return False, "Товару немає в наявності."

    item = CartItem.query.filter_by(
        user_id=user_id,
        product_id=product_id
    ).first()

    if item:

        if item.quantity >= product.stock:
            return False, "Недостатня кількість товару на складі."

        item.quantity += 1

    else:

        item = CartItem(
            user_id=user_id,
            product_id=product_id,
            quantity=1
        )

        db.session.add(item)

    db.session.commit()

    return True, "Товар додано до кошика."


# Зміна кількості товару
def update_quantity(user_id, item_id, quantity):

    item = CartItem.query.filter_by(
        id=item_id,
        user_id=user_id
    ).first()

    if not item:
        return False, "Товар не знайдено."

    product = db.session.get(Product, item.product_id)

    if not product or not product.is_active:
        return False, "Товар недоступний."

    if quantity < 1 or quantity > product.stock:
        return False, "Некоректна кількість товару."

    item.quantity = quantity

    db.session.commit()

    return True, "Кількість оновлено."


# Видалення товару з кошика
def remove_from_cart(user_id, item_id):

    item = CartItem.query.filter_by(
        id=item_id,
        user_id=user_id
    ).first()

    if not item:
        return False, "Товар не знайдено."

    db.session.delete(item)
    db.session.commit()

    return True, "Товар видалено з кошика."


# Розрахунок загальної вартості
def get_cart_total(items):

    return sum(
        product.price * item.quantity
        for item, product in items
    )


# Кількість одиниць товарів у кошику
def get_cart_count(user_id):

    items = CartItem.query.filter_by(
        user_id=user_id
    ).all()

    return sum(item.quantity for item in items)