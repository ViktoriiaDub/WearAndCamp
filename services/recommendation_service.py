
from models import db, Product, Category, ViewHistory
from datetime import datetime, timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
import numpy as np


# ПІДГОТОВКА ДАНИХ

# Отримання товарів для рекомендаційної системи
def get_recommendation_products():

    return Product.query.filter_by(
        is_active=True
    ).order_by(Product.id).all()


# Формування текстового опису товару
def build_product_text(product):

    category = Category.query.get(
        product.category_id
    )

    category_name = ""
    parent_name = ""

    # Отримання назви категорії та підкатегорії
    if category:

        category_name = category.name

        if category.parent_id:

            parent = Category.query.get(
                category.parent_id
            )

            if parent:
                parent_name = parent.name

    # Перетворення характеристик на текст
    attributes_text = []

    for key, value in (product.attributes or {}).items():

        if isinstance(value, list):
            value = " ".join(map(str, value))

        attributes_text.append(
            f"{key} {value}"
        )

    # Формування тексту з урахуванням важливості ознак
    text_parts = [
        product.name,
        (parent_name + " ") * 3,
        (category_name + " ") * 3,
        product.description,
        ((product.features or "") + " ") * 2,
        (" ".join(attributes_text) + " ") * 3
    ]

    return " ".join(text_parts).lower()


# Формування набору даних
def prepare_product_data():

    products = get_recommendation_products()

    product_texts = [
        build_product_text(product)
        for product in products
    ]

    return products, product_texts

# ВЕКТОРИЗАЦІЯ TF-IDF

# Перетворення текстових описів на числові вектори
def build_tfidf_matrix():

    products, product_texts = prepare_product_data()

    # Перевірка наявності товарів
    if not products:
        return products, None, None

    # Створення TF-IDF векторизатора
    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        token_pattern=r"(?u)\b\w+\b"
    )

    # Формування словника та числової матриці
    tfidf_matrix = vectorizer.fit_transform(
        product_texts
    )

    return products, vectorizer, tfidf_matrix


# ПОШУК СХОЖИХ ТОВАРІВ 

def get_similar_products(product_id, limit=4):

    # Отримання товарів та матриці TF-IDF
    products, vectorizer, matrix = build_tfidf_matrix()

    if len(products) < 2 or limit <= 0:
        return []

    # Пошук індексу вибраного товару
    product_index = next(
        (
            index
            for index, product in enumerate(products)
            if product.id == product_id
        ),
        None
    )

    if product_index is None:
        return []

    # Створення моделі найближчих сусідів
    model = NearestNeighbors(
        metric="cosine",
        algorithm="brute"
    )

    # Підготовка моделі
    model.fit(matrix)

    # Визначення кількості сусідів
    neighbors_count = min(
        limit + 1,
        len(products)
    )

    # Пошук найближчих товарів
    distances, indices = model.kneighbors(
        matrix[product_index],
        n_neighbors=neighbors_count
    )

    recommendations = []

    for distance, index in zip(
        distances[0],
        indices[0]
    ):

        # Виключення самого вибраного товару
        if index == product_index:
            continue

        # Обчислення коефіцієнта схожості
        similarity = max(
            0.0,
            min(1.0, 1 - float(distance))
        )

        recommendations.append({
            "product": products[index],
            "similarity": similarity
        })

    return recommendations[:limit]


# ІСТОРІЯ ПЕРЕГЛЯДІВ КОРСТУВАЧА

# Збереження перегляду товару
def record_product_view(user_id, product_id):

    # Перевірка, чи користувач уже переглядав товар
    existing_view = ViewHistory.query.filter_by(
        user_id=user_id,
        product_id=product_id
    ).first()

    if existing_view:

        # Оновлення часу останнього перегляду
        existing_view.viewed_at = datetime.now(timezone.utc)

    else:

        # Створення нового запису
        new_view = ViewHistory(
            user_id=user_id,
            product_id=product_id,
            viewed_at=datetime.now(timezone.utc)
        )

        db.session.add(new_view)

    # Збереження змін у базі даних
    db.session.commit()


# Отримання останніх переглянутих товарів
def get_user_view_history(user_id, limit=10):

    return ViewHistory.query.filter_by(
        user_id=user_id
    ).order_by(
        ViewHistory.viewed_at.desc()
    ).limit(limit).all()


# ПЕРСОНАЛІЗОВАНІ РЕКОМЕНДАЦІЇ

def get_personal_recommendations(user_id, limit=4):

    if limit <= 0:
        return []

    # Отримання останніх переглядів покупця
    history = get_user_view_history(
        user_id,
        limit=10
    )

    # Якщо історія порожня, рекомендації не формуються
    if not history:
        return []

    # Отримання товарів та матриці TF-IDF
    products, vectorizer, matrix = build_tfidf_matrix()

    if not products:
        return []

    # Ідентифікатори останніх переглянутих товарів
    recent_ids = {
        item.product_id
        for item in history
    }

    # Ідентифікатори всіх переглянутих товарів
    viewed_ids = {
        item.product_id
        for item in ViewHistory.query.filter_by(
            user_id=user_id
        ).all()
    }

    # Пошук індексів останніх переглянутих товарів
    viewed_indices = [
        index
        for index, product in enumerate(products)
        if product.id in recent_ids
    ]

    # Перевірка наявності активних переглянутих товарів
    if not viewed_indices:
        return []

    # Формування числового профілю інтересів покупця
    user_profile = matrix[viewed_indices].mean(axis=0)

    # Перетворення профілю на двовимірний масив
    user_profile = np.asarray(user_profile).reshape(1, -1)

    # Створення моделі найближчих сусідів
    model = NearestNeighbors(
        metric="cosine",
        algorithm="brute"
    )

    model.fit(matrix)

    # Пошук товарів, найближчих до профілю покупця
    distances, indices = model.kneighbors(
        user_profile,
        n_neighbors=len(products)
    )

    recommendations = []

    for distance, index in zip(
        distances[0],
        indices[0]
    ):

        product = products[index]

        # Виключення вже переглянутих товарів
        if product.id in viewed_ids:
            continue

        # Виключення товарів, яких немає в наявності
        if product.stock <= 0:
            continue

        # Обчислення коефіцієнта схожості
        similarity = max(
            0.0,
            min(1.0, 1 - float(distance))
        )

        # Виключення товарів без спільних ознак
        if similarity <= 0:
            continue

        recommendations.append({
            "product": product,
            "similarity": similarity
        })

        # Обмеження кількості рекомендацій
        if len(recommendations) >= limit:
            break

    return recommendations
