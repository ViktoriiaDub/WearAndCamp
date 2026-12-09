
from models import db, User
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# Реєстрація нового користувача
def register_user(username, email, password):

    username = username.strip()
    email = email.strip().lower()

    if len(username) < 3 or len(username) > 80:
        return None, "Ім'я має містити від 3 до 80 символів."

    if "@" not in email or len(email) > 120:
        return None, "Введіть коректну електронну адресу."

    if len(password) < 8 or len(password) > 128:
        return None, "Пароль має містити від 8 до 128 символів."

    # Перевірка унікальності імені
    if User.query.filter_by(username=username).first():
        return None, "Таке ім'я користувача вже існує."

    # Перевірка унікальності електронної пошти
    if User.query.filter_by(email=email).first():
        return None, "Ця електронна адреса вже використовується."

    # Створення користувача
    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
        role="customer"
    )

    try:
        db.session.add(user)
        db.session.commit()

    except Exception:
        db.session.rollback()
        return None, "Не вдалося зареєструвати користувача."

    return user, None


# Перевірка облікових даних
def authenticate_user(email, password):

    email = email.strip().lower()

    user = User.query.filter_by(email=email).first()

    if user and check_password_hash(
        user.password_hash,
        password
    ):
        return user

    return None
