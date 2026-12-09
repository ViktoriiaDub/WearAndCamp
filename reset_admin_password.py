from app import app
from models import db, User
from werkzeug.security import generate_password_hash
from getpass import getpass

with app.app_context():

    admin = User.query.filter_by(
        email="admin@example.com",
        role="admin"
    ).first()

    if admin:
        password = getpass("Введіть новий пароль: ")

        if len(password) < 8:
            print("Пароль має містити мінімум 8 символів.")
        else:
            admin.password_hash = generate_password_hash(password)
            db.session.commit()

            print("Пароль успішно змінено!")
    else:
        print("Адміністратора не знайдено.")