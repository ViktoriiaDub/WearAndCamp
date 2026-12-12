
import re

from models import db, User

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# Перевірка імені та електронної пошти
def validate_user_data(username, email):

    if len(username) < 3 or len(username) > 80:
        return "Ім'я має містити від 3 до 80 символів."

    if len(email) > 120 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        return "Введіть коректну електронну адресу."

    return None


# Реєстрація нового користувача
def register_user(username, email, password):

    username = username.strip()
    email = email.strip().lower()

    error = validate_user_data(username, email)

    if error:
        return None, error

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
        role="customer",
        is_blocked=False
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

    if not user:
        return None, "Неправильна електронна адреса або пароль."

    if not check_password_hash(user.password_hash, password):
        return None, "Неправильна електронна адреса або пароль."

    # Перевірка статусу облікового запису
    if user.is_blocked:
        return None, "Ваш обліковий запис заблоковано."

    return user, None


# Редагування особистих даних
def update_user_profile(user, username, email, current_password):

    username = username.strip()
    email = email.strip().lower()

    error = validate_user_data(username, email)

    if error:
        return False, error

    # Підтвердження особи поточним паролем
    if not check_password_hash(
        user.password_hash, current_password
    ):
        return False, "Неправильний поточний пароль."

    # Перевірка імені серед інших користувачів
    existing_username = User.query.filter(
        User.username == username,
        User.id != user.id
    ).first()

    if existing_username:
        return False, "Таке ім'я користувача вже існує."

    # Перевірка пошти серед інших користувачів
    existing_email = User.query.filter(
        User.email == email,
        User.id != user.id
    ).first()

    if existing_email:
        return False, "Ця електронна адреса вже використовується."

    user.username = username
    user.email = email

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        return False, "Не вдалося оновити особисті дані."

    return True, "Особисті дані успішно оновлено."


# Зміна пароля користувача
def change_user_password(
    user,
    current_password,
    new_password,
    confirm_password
):

    # Перевірка поточного пароля
    if not check_password_hash(
        user.password_hash, current_password
    ):
        return False, "Неправильний поточний пароль."

    # Перевірка довжини нового пароля
    if len(new_password) < 8 or len(new_password) > 128:
        return False, "Пароль має містити від 8 до 128 символів."

    # Перевірка підтвердження
    if new_password != confirm_password:
        return False, "Нові паролі не збігаються."

    # Новий пароль має відрізнятися від поточного
    if check_password_hash(user.password_hash, new_password):
        return False, "Новий пароль має відрізнятися від поточного."

    # Збереження нового хешу пароля
    user.password_hash = generate_password_hash(new_password)

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        return False, "Не вдалося змінити пароль."

    return True, "Пароль успішно змінено."
