
from models import Category, Product
from pathlib import Path
from flask import current_app


# Отримання секцій каталогу для головної сторінки
def get_catalog_sections():

    categories = Category.query.filter_by(
        parent_id=None
    ).order_by(Category.id).all()

    catalog_sections = []

    for category in categories:

        subcategories = Category.query.filter_by(
            parent_id=category.id
        ).all()

        category_ids = [category.id]

        for subcategory in subcategories:
            category_ids.append(subcategory.id)

        products = Product.query.filter(
            Product.category_id.in_(category_ids),
            Product.is_active == True
        ).order_by(Product.id).limit(4).all()

        catalog_sections.append({
            "category": category,
            "subcategories": subcategories,
            "products": products
        })

    return catalog_sections


# Перевірка наявності фотографії товару
def product_image_exists(image):

    if not image:
        return False

    path = Path(current_app.static_folder) / image

    return path.is_file()


# Отримання окремого активного товару за його ID
def get_product(product_id):

    return Product.query.filter_by(
        id=product_id,
        is_active=True
    ).first()


# Отримання основних категорій
def get_categories():

    return Category.query.filter_by(
        parent_id=None
    ).order_by(Category.id).all()


# Отримання підкатегорій
def get_subcategories(category_id):

    return Category.query.filter_by(
        parent_id=category_id
    ).order_by(Category.name).all()


# Пошук, фільтрація та сортування товарів
def get_catalog_products(
    category_id=None,
    subcategory_id=None,
    search="",
    min_price=None,
    max_price=None,
    in_stock=False,
    sort=""
):

    query = Product.query.filter_by(is_active=True)

    # Фільтрація за категорією
    if category_id:

        subcategories = get_subcategories(category_id)

        category_ids = [category_id]

        for subcategory in subcategories:
            category_ids.append(subcategory.id)

        query = query.filter(
            Product.category_id.in_(category_ids)
        )

    # Фільтрація за підкатегорією
    if subcategory_id:
        query = query.filter(
            Product.category_id == subcategory_id
        )

    # Фільтрація за ціною
    if min_price is not None:
        query = query.filter(
            Product.price >= min_price
        )

    if max_price is not None:
        query = query.filter(
            Product.price <= max_price
        )

    # Тільки товари в наявності
    if in_stock:
        query = query.filter(Product.stock > 0)

    # Сортування
    if sort == "price_asc":
        query = query.order_by(Product.price.asc())

    elif sort == "price_desc":
        query = query.order_by(Product.price.desc())

    elif sort == "name_asc":
        query = query.order_by(Product.name.asc())

    else:
        query = query.order_by(Product.id)

    products = query.all()

    # Пошук за назвою, описом та характеристиками
    # Без урахування регістру українських та англійських літер
    if search and search.strip():

        search_words = search.strip().casefold().split()

        filtered_products = []

        for product in products:

            searchable_text = " ".join([
                product.name or "",
                product.description or "",
                product.features or "",
                str(product.attributes or {})
            ]).casefold()

            if all(
                word in searchable_text
                for word in search_words
            ):
                filtered_products.append(product)

        products = filtered_products

    return products
