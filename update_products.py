
import json
from pathlib import Path

from app import app
from models import db, Product, Category


# Шлях до JSON-файлу
DATA_PATH = (
    Path(__file__).resolve().parent
    / "data"
    / "products.json"
)


# Формування короткого опису товару
def build_description(item):

    category = item["category"]
    subcategory = item["subcategory"]
    attributes = item["attributes"]

    # Намети
    if category == "Намети":

        types = {
            "Туристичні": "Туристичний",
            "Кемпінгові": "Кемпінговий",
            "Зимові": "Зимовий"
        }

        tent_type = types[subcategory]

        return (
            f"{tent_type} намет на "
            f"{attributes['capacity']} ос. "
            f"Сезон: {attributes['season'].lower()}. "
            f"Водостійкість: {attributes['waterproof']} мм."
        )

    # Спальні мішки
    if category == "Спальні мішки":

        temperature = attributes["comfort_temperature"]

        return (
            "Спальний мішок. "
            f"Сезон: {attributes['season'].lower()}. "
            f"Температура комфорту: {temperature:+g} °C."
        )

    # Рюкзаки
    if category == "Рюкзаки":

        types = {
            "Міські": "Міський",
            "Туристичні": "Туристичний",
            "Експедиційні": "Експедиційний"
        }

        waterproof = (
            "так" if attributes["waterproof"] else "ні"
        )

        return (
            f"{types[subcategory]} рюкзак. "
            f"Об'єм: {attributes['volume']} л. "
            f"Водостійкість: {waterproof}."
        )

    # Кемпінгові меблі
    if category == "Кемпінгові меблі":

        types = {
            "Крісла та стільці": "Складне крісло",
            "Столи": "Складний стіл",
            "Складні ліжка": "Складне ліжко"
        }

        furniture_type = types[subcategory]

        if item["name"] == "Travel Stool":
            furniture_type = "Складний стілець"

        return (
            f"{furniture_type}. "
            f"Матеріал: {attributes['material'].lower()}. "
            f"Навантаження: до {attributes['max_load']} кг."
        )

    # Освітлення
    if category == "Освітлення":

        types = {
            "Налобні ліхтарі": "Налобний ліхтар",
            "Ручні ліхтарі": "Ручний ліхтар",
            "Кемпінгові лампи": "Кемпінгова лампа"
        }

        return (
            f"{types[subcategory]}. "
            f"Яскравість: {attributes['brightness']} лм. "
            f"Живлення: {attributes['power'].lower()}."
        )

    # Туристичний посуд
    if category == "Туристичний посуд":

        types = {
            "Trek Cook Solo": "Набір посуду на одну особу",
            "Trek Cook Duo": "Набір посуду на двох осіб",
            "Family Cook Set": "Набір посуду для кемпінгу",
            "Titanium Mug": "Туристична чашка",
            "Travel Thermos": "Термос",
            "Camp Kettle": "Туристичний чайник",
            "Trek Bottle": "Пляшка для води"
        }

        return (
            f"{types[item['name']]}. "
            f"Матеріал: {attributes['material'].lower()}. "
            f"Об'єм: {attributes['volume']} л."
        )

    # Туристичний одяг
    if category == "Туристичний одяг":

        types = {
            "Куртки": "Туристична куртка",
            "Флісовий одяг": "Флісова кофта",
            "Штани": "Туристичні штани",
            "Термобілизна": "Комплект термобілизни"
        }

        waterproof = (
            "так" if attributes["waterproof"] else "ні"
        )

        return (
            f"{types[subcategory]}. "
            f"Сезон: {attributes['season'].lower()}. "
            f"Водостійкість: {waterproof}."
        )

    # Туристичне взуття
    if category == "Туристичне взуття":

        waterproof = (
            "так" if attributes["waterproof"] else "ні"
        )

        return (
            f"{subcategory}. "
            f"Сезон: {attributes['season'].lower()}. "
            f"Водостійкість: {waterproof}."
        )

    return item["description"]


# Оновлення описів
def update_products():

    with open(DATA_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    updated = 0
    missing = []

    with app.app_context():

        try:

            for item in data["products"]:

                # Врахування перейменованого товару
                if item["name"] == "Alpine Light 2":

                    item["name"] = "Naturehike2"
                    item["image"] = (
                        "images/products/naturehike2.webp"
                    )

                # Пошук відповідної категорії
                parent = Category.query.filter_by(
                    name=item["category"],
                    parent_id=None
                ).one_or_none()

                if parent is None:
                    missing.append(item["name"])
                    continue

                category = Category.query.filter_by(
                    name=item["subcategory"],
                    parent_id=parent.id
                ).one_or_none()

                if category is None:
                    missing.append(item["name"])
                    continue

                # Пошук товару в базі даних
                product = Product.query.filter_by(
                    name=item["name"],
                    category_id=category.id
                ).one_or_none()

                if product is None:
                    missing.append(item["name"])
                    continue

                # Використання актуальних характеристик
                # товару з бази даних
                item["attributes"] = product.attributes or {}

                description = build_description(item)

                # Оновлення лише опису в базі даних
                product.description = description

                # Оновлення опису в JSON
                item["description"] = description

                updated += 1

                print(f"{product.name}: {description}")

            # Якщо товар не знайдено, скасовуємо зміни
            if missing:

                db.session.rollback()

                print("\nНе знайдено товари:")
                for name in missing:
                    print(name)

                print("Оновлення скасовано.")
                return

            db.session.commit()

        except Exception:

            db.session.rollback()
            raise

    # Збереження оновленого JSON
    with open(DATA_PATH, "w", encoding="utf-8") as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nОновлення завершено.")
    print(f"Оновлено товарів: {updated}")


if __name__ == "__main__":
    update_products()
