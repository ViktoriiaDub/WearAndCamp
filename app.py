
from flask import Flask, render_template
from models import db
from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3


# Увімкнення перевірки зовнішніх ключів SQLite
@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, connection_record):
    if isinstance(connection, sqlite3.Connection):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# Створення веб-додатку
app = Flask(__name__)

# Налаштування бази даних
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///wearandcamp.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Підключення бази даних до Flask
db.init_app(app)

# Створення всіх таблиць бази даних
with app.app_context():
    db.create_all()


# Маршрут головної сторінки
@app.route("/")
def index():
    return render_template("index.html")


# Запуск локального веб-сервера
if __name__ == "__main__":
    app.run(debug=True)
