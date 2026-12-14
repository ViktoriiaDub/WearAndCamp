
from models import db, Product, Category, ViewHistory
from datetime import datetime, timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
import numpy as np


# Ваги критеріїв
TEXT_WEIGHT = 0.50
ATTRIBUTE_WEIGHT = 0.35
CATEGORY_WEIGHT = 0.15


# ПІДГОТОВКА ДАНИХ

def get_recommendation_products():

    return Product.query.filter_by(
        is_active=True
    ).order_by(Product.id).all()


# Отримання основної категорії
def get_root_category_id(product):

    category = db.session.get(
        Category, product.category_id
    )

    if category is None:
        return None

    return category.parent_id or category.id


# Формування текстового представлення
def build_product_text(product):

    category = db.session.get(
        Category, product.category_id
    )

    category_name = ""
    parent_name = ""

    if category:

        category_name = category.name

        if category.parent_id:

            parent = db.session.get(
                Category, category.parent_id
            )

            if parent:
                parent_name = parent.name

    attributes_text = []

    for key, value in (product.attributes or {}).items():

        values = value if isinstance(value, list) else [value]

        for item in values:

            normalized = str(item).lower().strip()
            normalized = normalized.replace(" ", "_")
            normalized = normalized.replace("-", "minus_")
            normalized = normalized.replace(".", "_")

            attributes_text.append(
                f"{key}_{normalized}"
            )

    root_id = get_root_category_id(product)

    text_parts = [
        (f"category_{root_id} ") * 3,
        (f"subcategory_{product.category_id} ") * 3,
        parent_name,
        category_name,
        product.description,
        ((product.features or "") + " ") * 2,
        (" ".join(attributes_text) + " ") * 3
    ]

    return " ".join(text_parts).lower()


def prepare_product_data():

    products = get_recommendation_products()

    product_texts = [
        build_product_text(product)
        for product in products
    ]

    return products, product_texts


# ВЕКТОРИЗАЦІЯ TF-IDF

def build_tfidf_matrix():

    products, product_texts = prepare_product_data()

    if not products:
        return products, None, None

    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        token_pattern=r"(?u)\b\w+\b"
    )

    matrix = vectorizer.fit_transform(product_texts)

    return products, vectorizer, matrix


# ПОРІВНЯННЯ ХАРАКТЕРИСТИК

def compare_attribute_values(first, second):

    # Логічні значення
    if isinstance(first, bool) or isinstance(second, bool):

        return float(
            type(first) == type(second)
            and first == second
        )

    # Числові значення
    if (
        isinstance(first, (int, float))
        and isinstance(second, (int, float))
    ):

        difference = abs(first - second)

        maximum = max(
            abs(first),
            abs(second),
            1
        )

        return max(
            0.0,
            1 - difference / maximum
        )

    # Списки значень
    if isinstance(first, list) and isinstance(second, list):

        first_set = set(map(str, first))
        second_set = set(map(str, second))

        union = first_set | second_set

        if not union:
            return 0.0

        intersection = first_set & second_set

        return len(intersection) / len(union)

    # Текстові значення
    return float(
        str(first).strip().lower()
        == str(second).strip().lower()
    )


# Подібність характеристик двох товарів
def calculate_attribute_similarity(first, second):

    first_attributes = first.attributes or {}
    second_attributes = second.attributes or {}

    common_keys = (
        first_attributes.keys()
        & second_attributes.keys()
    )

    # Розміри не визначають тип товару
    common_keys = common_keys - {"sizes", "size"}

    if not common_keys:
        return 0.0

    scores = []

    for key in common_keys:

        score = compare_attribute_values(
            first_attributes[key],
            second_attributes[key]
        )

        scores.append(score)

    return sum(scores) / len(scores)


# Підсумковий коефіцієнт подібності
def calculate_combined_similarity(
    first,
    second,
    text_similarity
):

    attribute_similarity = (
        calculate_attribute_similarity(first, second)
    )

    category_similarity = float(
        first.category_id == second.category_id
    )

    similarity = (
        TEXT_WEIGHT * text_similarity
        + ATTRIBUTE_WEIGHT * attribute_similarity
        + CATEGORY_WEIGHT * category_similarity
    )

    return max(0.0, min(1.0, similarity))


# ПОШУК СХОЖИХ ТОВАРІВ

def get_similar_products(product_id, limit=4):

    products, vectorizer, matrix = build_tfidf_matrix()

    if len(products) < 2 or limit <= 0:
        return []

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

    selected_product = products[product_index]

    root_category_id = get_root_category_id(
        selected_product
    )

    candidate_indices = [
        index
        for index, product in enumerate(products)
        if product.id != product_id
        and product.stock > 0
        and get_root_category_id(product) == root_category_id
    ]

    if not candidate_indices:
        return []

    candidate_matrix = matrix[candidate_indices]

    model = NearestNeighbors(
        metric="cosine",
        algorithm="brute"
    )

    model.fit(candidate_matrix)

    # Пошук усіх кандидатів для повторного ранжування
    distances, indices = model.kneighbors(
        matrix[product_index],
        n_neighbors=len(candidate_indices)
    )

    recommendations = []

    for distance, index in zip(
        distances[0],
        indices[0]
    ):

        product = products[candidate_indices[index]]

        text_similarity = max(
            0.0,
            min(1.0, 1 - float(distance))
        )

        similarity = calculate_combined_similarity(
            selected_product,
            product,
            text_similarity
        )

        if similarity <= 0:
            continue

        recommendations.append({
            "product": product,
            "similarity": similarity
        })

    # Сортування за підсумковою подібністю
    recommendations.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    return recommendations[:limit]


# ІСТОРІЯ ПЕРЕГЛЯДІВ

def record_product_view(user_id, product_id):

    existing_view = ViewHistory.query.filter_by(
        user_id=user_id,
        product_id=product_id
    ).first()

    if existing_view:

        existing_view.viewed_at = datetime.now(
            timezone.utc
        )

    else:

        new_view = ViewHistory(
            user_id=user_id,
            product_id=product_id,
            viewed_at=datetime.now(timezone.utc)
        )

        db.session.add(new_view)

    db.session.commit()


def get_user_view_history(user_id, limit=10):

    return ViewHistory.query.filter_by(
        user_id=user_id
    ).order_by(
        ViewHistory.viewed_at.desc(),
        ViewHistory.id.desc()
    ).limit(limit).all()


# ПЕРСОНАЛІЗОВАНІ РЕКОМЕНДАЦІЇ

def get_personal_recommendations(user_id, limit=4):

    if limit <= 0:
        return []

    history = get_user_view_history(
        user_id,
        limit=10
    )

    if not history:
        return []

    products, vectorizer, matrix = build_tfidf_matrix()

    if not products:
        return []

    product_indices = {
        product.id: index
        for index, product in enumerate(products)
    }

    viewed_ids = {
        item.product_id
        for item in ViewHistory.query.filter_by(
            user_id=user_id
        ).all()
    }

    viewed_indices = []
    weights = []
    preferred_categories = set()

    # Врахування порядку переглядів
    for position, item in enumerate(history):

        if item.product_id not in product_indices:
            continue

        index = product_indices[item.product_id]

        viewed_indices.append(index)

        weights.append(1 / (position + 1))

        preferred_categories.add(
            get_root_category_id(products[index])
        )

    if not viewed_indices:
        return []

    # Зважений текстовий профіль користувача
    user_profile = np.average(
        matrix[viewed_indices].toarray(),
        axis=0,
        weights=weights
    ).reshape(1, -1)

    candidate_indices = [
        index
        for index, product in enumerate(products)
        if product.id not in viewed_ids
        and product.stock > 0
        and get_root_category_id(product)
        in preferred_categories
    ]

    if not candidate_indices:
        return []

    candidate_matrix = matrix[candidate_indices]

    model = NearestNeighbors(
        metric="cosine",
        algorithm="brute"
    )

    model.fit(candidate_matrix)

    distances, indices = model.kneighbors(
        user_profile,
        n_neighbors=len(candidate_indices)
    )

    recommendations = []

    for distance, index in zip(
        distances[0],
        indices[0]
    ):

        product = products[candidate_indices[index]]

        text_similarity = max(
            0.0,
            min(1.0, 1 - float(distance))
        )

        attribute_scores = []
        category_scores = []

        # Порівняння з історією переглядів
        for viewed_index in viewed_indices:

            viewed_product = products[viewed_index]

            same_root = (
                get_root_category_id(product)
                == get_root_category_id(viewed_product)
            )

            if same_root:

                attribute_scores.append(
                    calculate_attribute_similarity(
                        product,
                        viewed_product
                    )
                )

            else:

                attribute_scores.append(0.0)

            category_scores.append(
                float(
                    product.category_id
                    == viewed_product.category_id
                )
            )

        attribute_similarity = np.average(
            attribute_scores,
            weights=weights
        )

        category_similarity = np.average(
            category_scores,
            weights=weights
        )

        similarity = float(
            TEXT_WEIGHT * text_similarity
            + ATTRIBUTE_WEIGHT * attribute_similarity
            + CATEGORY_WEIGHT * category_similarity
        )

        if similarity <= 0:
            continue

        recommendations.append({
            "product": product,
            "similarity": max(
                0.0,
                min(1.0, similarity)
            )
        })

    recommendations.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    return recommendations[:limit]
