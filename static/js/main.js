
// Виконуємо код після завантаження HTML
document.addEventListener("DOMContentLoaded", function () {

    const header = document.getElementById("site-header");

    // Зміна кольору меню під час прокручування
    function updateHeader() {

        if (!header) {
            return;
        }

        if (window.scrollY > 50) {
            header.classList.add("scrolled");
        } else {
            header.classList.remove("scrolled");
        }
    }

    window.addEventListener("scroll", updateHeader);
    updateHeader();


    // Керування банером-слайдером
    const carouselElement = document.getElementById("heroCarousel");
    const toggleButton = document.getElementById("carousel-toggle");

    if (carouselElement && toggleButton) {

        const carousel = bootstrap.Carousel.getOrCreateInstance(
            carouselElement,
            {
                interval: 7000,
                pause: false
            }
        );

        let isPaused = false;

        // Призупинення та відновлення слайдера
        toggleButton.addEventListener("click", function () {

            if (isPaused) {

                carousel.cycle();

                toggleButton.innerHTML =
                    '<i class="bi bi-pause-fill"></i>';

                toggleButton.setAttribute(
                    "aria-label", "Призупинити слайдер"
                );

            } else {

                carousel.pause();

                toggleButton.innerHTML =
                    '<i class="bi bi-play-fill"></i>';

                toggleButton.setAttribute(
                    "aria-label", "Відновити слайдер"
                );
            }

            isPaused = !isPaused;
        });
    }


    // Ініціалізація іконок Lucide
    if (typeof lucide !== "undefined") {
        lucide.createIcons();
    }


    // Автоматичне закриття повідомлення
    function closeAlert(alert) {

        setTimeout(function () {

            if (alert.isConnected) {
                bootstrap.Alert.getOrCreateInstance(alert).close();
            }

        }, 3000);
    }


    // Закриття повідомлень, отриманих від Flask
    document.querySelectorAll(
        ".flash-container .alert"
    ).forEach(closeAlert);


    // Створення нового системного повідомлення
    function showMessage(message, category) {

        const container = document.getElementById(
            "flash-container"
        );

        if (!container) {
            return;
        }

        container.replaceChildren();

        const alert = document.createElement("div");

        alert.className =
            "alert alert-" + category +
            " alert-dismissible fade show";

        alert.setAttribute("role", "alert");

        alert.textContent = message;

        const closeButton = document.createElement("button");

        closeButton.type = "button";
        closeButton.className = "btn-close";

        closeButton.setAttribute(
            "data-bs-dismiss", "alert"
        );

        closeButton.setAttribute(
            "aria-label", "Закрити"
        );

        alert.appendChild(closeButton);
        container.appendChild(alert);

        closeAlert(alert);
    }


    // Оновлення лічильника товарів
    function updateCartCount(count) {

        const counter = document.getElementById("cart-count");

        if (counter) {

            counter.textContent = count;

            counter.hidden = count === 0;
        }
    }


    // Блокування одночасних запитів додавання
    let cartRequestPending = false;


    // Асинхронне додавання товарів до кошика
    document.addEventListener("submit", async function (event) {

        const form = event.target;

        if (!form.classList.contains("add-to-cart-form")) {
            return;
        }

        // Скасування стандартного переходу
        event.preventDefault();

        if (cartRequestPending) {
            return;
        }

        const button = form.querySelector(
            'button[type="submit"]'
        );

        if (!button || button.disabled) {
            return;
        }

        cartRequestPending = true;
        button.disabled = true;

        try {

            // Надсилання POST-запиту до Flask
            const response = await fetch(form.action, {

                method: "POST",

                body: new FormData(form),

                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }

            });

            // Перехід до авторизації для гостя
            if (response.redirected) {

                window.location.href = response.url;
                return;
            }

            // Перевірка формату відповіді
            const contentType =
                response.headers.get("content-type") || "";

            if (!contentType.includes("application/json")) {

                throw new Error("Помилка відповіді сервера.");
            }

            // Отримання результату від сервера
            const data = await response.json();

            showMessage(
                data.message,
                data.category
            );

            updateCartCount(data.cart_count);

        } catch (error) {

            showMessage(
                "Не вдалося додати товар. Оновіть сторінку та спробуйте ще раз.",
                "danger"
            );

            console.error(error);

        } finally {

            button.disabled = false;
            cartRequestPending = false;
        }

    });

});
