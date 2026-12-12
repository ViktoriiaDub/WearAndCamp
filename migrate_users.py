
import sqlite3
from pathlib import Path


# Шлях до наявної бази даних
db_path = (
    Path(__file__).resolve().parent
    / "instance"
    / "wearandcamp.db"
)


# Перевірка існування бази даних
if not db_path.is_file():
    raise FileNotFoundError("Базу даних не знайдено.")


connection = sqlite3.connect(db_path)

try:
    cursor = connection.cursor()

    # Отримання структури таблиці users
    cursor.execute("PRAGMA table_info(users)")

    columns = [column[1] for column in cursor.fetchall()]

    # Додавання поля, якщо воно ще не існує
    if "is_blocked" not in columns:

        cursor.execute("""
            ALTER TABLE users
            ADD COLUMN is_blocked BOOLEAN NOT NULL DEFAULT 0
        """)

        connection.commit()

        print("Поле is_blocked успішно додано.")

    else:
        print("Поле is_blocked вже існує.")

    # Перевірка збережених користувачів
    cursor.execute("""
        SELECT id, username, role, is_blocked
        FROM users
        ORDER BY id
    """)

    print("\nКористувачі після міграції:")

    for user in cursor.fetchall():
        print(user)

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()
