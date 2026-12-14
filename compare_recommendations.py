from app import app

from sklearn.metrics.pairwise import cosine_similarity
from statistics import mean

from services.recommendation_service import (
    build_tfidf_matrix,
    get_root_category_id,
    calculate_attribute_similarity,
    get_similar_products
)


LIMIT = 4


# Оцінювання списку рекомендацій
def evaluate(source, recommendations):

    if not recommendations:
        return 0.0, 0.0

    attribute_score = mean(
        calculate_attribute_similarity(source, product)
        for product in recommendations
    )

    category_score = mean(
        source.category_id == product.category_id
        for product in recommendations
    )

    return attribute_score, category_score


# Виведення рекомендованих товарів
def print_results(title, source, recommendations):

    print(f"\n{title}")

    for position, product in enumerate(recommendations, 1):

        similarity = calculate_attribute_similarity(
            source, product
        )

        print(
            f"{position}. {product.name} | "
            f"Attributes: {similarity:.4f}"
        )

    attributes, categories = evaluate(
        source, recommendations
    )

    print(f"Mean attribute similarity: {attributes:.4f}")
    print(f"Same subcategory: {categories:.2%}")


def run_experiment():

    with app.app_context():

        products, vectorizer, matrix = build_tfidf_matrix()

        if matrix is None:
            print("No products available.")
            return

        similarities = cosine_similarity(matrix)

        baseline_attributes = []
        combined_attributes = []

        baseline_categories = []
        combined_categories = []

        changed_rankings = 0

        # Демонстраційні товари:
        # намет, спальник, рюкзак
        example_ids = {1, 9, 16}

        # Перевірка всіх активних товарів
        for index, source in enumerate(products):

            root_id = get_root_category_id(source)

            candidates = [
                i for i, product in enumerate(products)
                if product.id != source.id
                and product.stock > 0
                and get_root_category_id(product) == root_id
            ]

            if not candidates:
                continue

            # Базовий алгоритм:
            # лише косинусна подібність TF-IDF
            ranked = sorted(
                candidates,
                key=lambda i: similarities[index, i],
                reverse=True
            )

            baseline = [
                products[i]
                for i in ranked[:LIMIT]
            ]

            # Комбінований алгоритм магазину
            combined = [
                item["product"]
                for item in get_similar_products(
                    source.id, LIMIT
                )
            ]

            if not combined:
                continue

            # Порівнюємо списки однакової довжини
            count = min(len(baseline), len(combined))

            baseline = baseline[:count]
            combined = combined[:count]

            a1, c1 = evaluate(source, baseline)
            a2, c2 = evaluate(source, combined)

            baseline_attributes.append(a1)
            combined_attributes.append(a2)

            baseline_categories.append(c1)
            combined_categories.append(c2)

            if (
                [p.id for p in baseline]
                != [p.id for p in combined]
            ):
                changed_rankings += 1

            if source.id in example_ids:

                print("\n" + "=" * 60)
                print(f"PRODUCT: {source.name}")
                print("=" * 60)

                print_results(
                    "BASELINE TF-IDF",
                    source,
                    baseline
                )

                print_results(
                    "COMBINED ALGORITHM",
                    source,
                    combined
                )

        if not baseline_attributes:
            print("No recommendations to compare.")
            return

        print("\n" + "=" * 60)
        print("SUMMARY OF EXPERIMENT")
        print("=" * 60)

        print(
            f"Products evaluated: "
            f"{len(baseline_attributes)}"
        )

        print(f"Changed rankings: {changed_rankings}")

        print("\nMEAN ATTRIBUTE SIMILARITY")

        print(
            f"Baseline: "
            f"{mean(baseline_attributes):.4f}"
        )

        print(
            f"Combined: "
            f"{mean(combined_attributes):.4f}"
        )

        print("\nSAME SUBCATEGORY RATE")

        print(
            f"Baseline: "
            f"{mean(baseline_categories):.2%}"
        )

        print(
            f"Combined: "
            f"{mean(combined_categories):.2%}"
        )


if __name__ == "__main__":
    run_experiment()

