
from app import app
from models import db, User
from werkzeug.security import generate_password_hash
from getpass import getpass


with app.app_context():

    # Перевірка наявності адміністратора
    admin = User.query.filter_by(
        email="admin@example.com"
    ).first()

    if admin:

        print("Обліковий запис уже існує.")

    else:

        password = getpass("Введіть пароль адміністратора: ")

        if len(password) < 8:

            print("Пароль має містити щонайменше 8 символів.")

        else:

            admin = User(
                username="admin",
                email="admin@example.com",
                password_hash=generate_password_hash(password),
                role="admin"
            )

            db.session.add(admin)
            db.session.commit()

            print("Адміністратора успішно створено.")
