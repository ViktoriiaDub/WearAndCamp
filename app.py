from flask import Flask

app = Flask(__name__) # Створення екземпляра веб-додатку

# Маршрут головної сторінки
@app.route("/")
def index():
    return "Wear&Camp запущено"

# Запуск локального веб-сервера
if __name__ == "__main__":
    app.run(debug=True)
