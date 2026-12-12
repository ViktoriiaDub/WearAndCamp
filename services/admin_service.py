
from models import db, User, Product, Category
from decimal import Decimal, InvalidOperation
import json


# Отримання списку користувачів
def get_all_users():
    return User.query.order_by(User.id).all()


# Зміна ролі користувача
def change_user_role(user_id, new_role, admin_id):

    user = db.session.get(User, user_id)

    if user is None:
        return False, "Користувача не знайдено."

    if user.id == admin_id:
        return False, "Ви не можете змінити власну роль."

    if new_role not in ("customer", "admin"):
        return False, "Некоректна роль користувача."

    user.role = new_role
    db.session.commit()

    return True, "Роль користувача успішно змінено."


# Блокування та розблокування користувача
def change_user_status(user_id, action, admin_id):

    user = db.session.get(User, user_id)

    if user is None:
        return False, "Користувача не знайдено."

    # Адміністратор не може заблокувати себе
    if user.id == admin_id:
        return False, "Ви не можете заблокувати власний обліковий запис."

    if action not in ("block", "unblock"):
        return False, "Некоректна операція."

    user.is_blocked = action == "block"

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        return False, "Не вдалося змінити статус користувача."

    if user.is_blocked:
        return True, "Користувача успішно заблоковано."

    return True, "Користувача успішно розблоковано."


# Отримання всіх товарів
def get_all_products():
    return Product.query.order_by(Product.id).all()


# Отримання категорій для форми
def get_product_categories():
    return Category.query.filter(
        Category.parent_id.isnot(None)
    ).order_by(Category.parent_id, Category.name).all()


# Створення або редагування товару
def save_product(form, product=None):

    name = form.get("name", "").strip()
    description = form.get("description", "").strip()
    features = form.get("features", "").strip()
    image = form.get("image", "").strip()

    if not name or not description:
        return False, "Заповніть назву та опис товару."

    if len(name) > 150 or len(image) > 255:
        return False, "Перевищено допустиму довжину поля."

    try:
        price = Decimal(form.get("price", "0"))
        stock = int(form.get("stock", "0"))
        category_id = int(form.get("category_id", "0"))

    except (ValueError, InvalidOperation):
        return False, "Некоректні числові значення."

    if not price.is_finite():
        return False, "Некоректна ціна."

    if price <= 0 or price > Decimal("99999999.99") or stock < 0:
        return False, "Перевірте ціну та кількість товару."

    category = db.session.get(Category, category_id)

    if category is None or category.parent_id is None:
        return False, "Оберіть підкатегорію товару."

    try:
        attributes = json.loads(
            form.get("attributes", "").strip() or "{}"
        )

        if not isinstance(attributes, dict):
            raise ValueError

    except ValueError:
        return False, "Некоректний формат характеристик JSON."

    if image and (
        not image.startswith("images/products/")
        or ".." in image
        or "\\" in image
    ):
        return False, "Некоректний шлях до зображення."

    if product is None:
        product = Product()
        db.session.add(product)

    product.name = name
    product.description = description
    product.features = features
    product.category_id = category_id
    product.price = price
    product.stock = stock
    product.image = image or None
    product.attributes = attributes
    product.is_active = form.get("is_active") == "1"

    db.session.commit()

    return True, "Товар успішно збережено."


# Зміна видимості товару
def toggle_product_status(product):

    product.is_active = not product.is_active

    db.session.commit()

    if product.is_active:
        return "Товар повернуто до каталогу."

    return "Товар приховано з каталогу."
