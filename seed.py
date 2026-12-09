import json
from pathlib import Path
from app import app
from models import db, Category, Product


def seed_database():
    # Зчитуємо початкові дані
    path = Path(__file__).resolve().parent / 'data' / 'products.json'
    data = json.loads(path.read_text(encoding='utf-8'))

    with app.app_context():
        db.create_all()
        subcategories = {}
        # Спочатку створюємо основні категорії та підкатегорії
        for item in data['categories']:
            parent = Category.query.filter_by(name=item['name'], parent_id=None).first()
            if parent is None:
                parent = Category(name=item['name'], description=item['description'])
                db.session.add(parent)
                db.session.flush()

            for name in item['subcategories']:
                sub = Category.query.filter_by(name=name, parent_id=parent.id).first()
                if sub is None:
                    sub = Category(name=name, parent_id=parent.id)
                    db.session.add(sub)
                    db.session.flush()
                subcategories[(item['name'], name)] = sub.id

        # Прив'язуємо кожен товар до його підкатегорії
        added = 0
        for item in data['products']:
            category_id = subcategories[(item['category'], item['subcategory'])]
            existing = Product.query.filter_by(name=item['name'], category_id=category_id).first()
            if existing is None:
                product = Product(category_id=category_id, name=item['name'],
                                  description=item['description'], features=item['features'],
                                  attributes=item['attributes'], price=item['price'],
                                  stock=item['stock'], image=item['image'], is_active=True)
                db.session.add(product)
                added += 1

        db.session.commit()
        print('Основних категорій:', Category.query.filter_by(parent_id=None).count())
        print('Підкатегорій:', Category.query.filter(Category.parent_id.is_not(None)).count())
        print('Додано товарів:', added)
        print('Усього товарів:', Product.query.count())


if __name__ == '__main__':
    seed_database()
