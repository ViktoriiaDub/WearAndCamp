
from flask import Blueprint, render_template, abort, request
from flask_login import current_user

from services.recommendation_service import (
    get_similar_products,
    record_product_view,
    get_personal_recommendations
)

from services.catalog_service import (
    get_catalog_sections,
    product_image_exists,
    get_product,
    get_categories,
    get_subcategories,
    get_catalog_products
)


catalog_bp = Blueprint("catalog", __name__)


# Головна сторінка
@catalog_bp.route("/")
def index():

    personal_recommendations = []

    # Формування персоналізованих рекомендацій
    # лише для авторизованого покупця
    if current_user.is_authenticated:

        if current_user.role == "customer":

            personal_recommendations = (
                get_personal_recommendations(
                    current_user.id,
                    limit=4
                )
            )

    return render_template(
        "index.html",
        catalog_sections=get_catalog_sections(),
        personal_recommendations=personal_recommendations,
        product_image_exists=product_image_exists
    )


# Сторінка окремого товару
@catalog_bp.route("/product/<int:product_id>")
def product_detail(product_id):

    product = get_product(product_id)

    if product is None:
        abort(404)

    # Збереження перегляду авторизованого покупця
    if current_user.is_authenticated:

        if current_user.role == "customer":

            record_product_view(
                current_user.id,
                product.id
            )

    # Отримання схожих товарів за допомогою ML
    recommendations = get_similar_products(
        product_id,
        limit=4
    )

    return render_template(
        "product.html",
        product=product,
        recommendations=recommendations,
        product_image_exists=product_image_exists
    )


# Повний каталог товарів
@catalog_bp.route("/catalog")
def catalog_page():

    # Отримання параметрів HTTP-запиту
    category_id = request.args.get("category", type=int)
    subcategory_id = request.args.get("subcategory", type=int)

    search = request.args.get("search", "").strip()

    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)

    in_stock = request.args.get("in_stock") == "1"
    sort = request.args.get("sort", "")

    categories = get_categories()

    subcategories = (
        get_subcategories(category_id)
        if category_id else []
    )

    # Перевірка відповідності підкатегорії
    if subcategory_id not in [s.id for s in subcategories]:
        subcategory_id = None

    products = get_catalog_products(
        category_id=category_id,
        subcategory_id=subcategory_id,
        search=search,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        sort=sort
    )

    return render_template(
        "catalog.html",
        products=products,
        categories=categories,
        subcategories=subcategories,
        category_id=category_id,
        subcategory_id=subcategory_id,
        search=search,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        sort=sort,
        product_image_exists=product_image_exists
    )
