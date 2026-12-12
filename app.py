
from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from models import db, User

from sqlalchemy import event
from sqlalchemy.engine import Engine

from routes.catalog import catalog_bp
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.cart import cart_bp

from pathlib import Path

import sqlite3
import secrets
import os


# Активація зовнішніх ключів SQLite
@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, connection_record):

    if isinstance(connection, sqlite3.Connection):

        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# Створення веб-додатку
app = Flask(__name__)


# Конфігурація бази даних
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///wearandcamp.db"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# Секретний ключ для захисту сеансів
instance_path = Path(app.instance_path)
instance_path.mkdir(parents=True, exist_ok=True)

secret_file = instance_path / "secret_key"

secret_key = os.environ.get("SECRET_KEY")

if not secret_key:

    if not secret_file.exists():
        secret_file.write_text(
            secrets.token_hex(32),
            encoding="utf-8"
        )

    secret_key = secret_file.read_text(
        encoding="utf-8"
    ).strip()

app.config["SECRET_KEY"] = secret_key

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# Ініціалізація бази даних
db.init_app(app)


# Захист HTML-форм
csrf = CSRFProtect(app)


# Налаштування Flask-Login
login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "auth.login"

login_manager.login_message = (
    "Для доступу необхідно увійти в обліковий запис."
)

login_manager.login_message_category = "warning"


# Завантаження користувача за ID
@login_manager.user_loader
def load_user(user_id):

    try:
        return db.session.get(User, int(user_id))
    except (ValueError, TypeError):
        return None


# Підключення модулів маршрутів
app.register_blueprint(catalog_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(cart_bp)


# Створення таблиць
with app.app_context():
    db.create_all()

# Перевірка наявності фотографії товару
@app.template_global()
def product_image_exists(image):

    if not image:
        return False

    image_path = Path(app.static_folder) / image

    return image_path.is_file()

# Запуск локального сервера
if __name__ == "__main__":
    app.run(debug=True)
    
