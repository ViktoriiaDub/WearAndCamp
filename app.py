
from flask import Flask, render_template, send_from_directory
from flask_login import LoginManager, logout_user
from flask_wtf.csrf import CSRFProtect

from werkzeug.middleware.proxy_fix import ProxyFix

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


# Режим роботи через HTTPS
https_mode = os.environ.get("HTTPS_MODE", "0") == "1"


# Підтримка довіреного зворотного проксі
if https_mode:

    app.wsgi_app = ProxyFix(
        app.wsgi_app,
        x_proto=1
    )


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


# Налаштування безпеки cookies
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = https_mode

app.config["REMEMBER_COOKIE_HTTPONLY"] = True
app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"
app.config["REMEMBER_COOKIE_SECURE"] = https_mode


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
        user = db.session.get(User, int(user_id))

        # Заблокований користувач не отримує доступу
        if user is None or user.is_blocked:
            return None

        return user

    except (ValueError, TypeError):
        return None


# Припинення недійсного сеансу користувача
@app.before_request
def check_user_session():

    from flask import session
    from flask_login import current_user

    if "_user_id" in session:
        if not current_user.is_authenticated:
            logout_user()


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


# PWA: сторінка за відсутності з'єднання
@app.route("/offline")
def offline():

    return render_template("offline.html")


# PWA: доступ до Service Worker з кореня сайту
@app.route("/service-worker.js")
def service_worker():

    response = send_from_directory(
        app.static_folder,
        "service-worker.js",
        mimetype="application/javascript"
    )

    response.headers["Cache-Control"] = "no-cache"

    return response

# Обробка помилки доступу
@app.errorhandler(403)
def forbidden(error):

    return render_template(
        "error.html",
        code=403,
        error_icon="bi-shield-lock",
        error_title="Доступ заборонено",
        error_message=(
            "Ви не маєте необхідних прав "
            "для перегляду цієї сторінки."
        )
    ), 403


# Обробка помилки відсутності сторінки
@app.errorhandler(404)
def page_not_found(error):

    return render_template(
        "error.html",
        code=404,
        error_icon="bi-compass",
        error_title="Сторінку не знайдено",
        error_message=(
            "Можливо, сторінку було видалено "
            "або ви перейшли за неправильною адресою."
        )
    ), 404
    
# Запуск локального сервера
if __name__ == "__main__":

    app.run(
        host="127.0.0.1" if https_mode else "0.0.0.0",
        port=5000,
        debug=False
    )
