
// Виконуємо код після завантаження HTML
document.addEventListener("DOMContentLoaded", function () {

    const header = document.getElementById("site-header");

    // Зміна кольору меню під час прокручування
    function updateHeader() {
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

});
// Автоматичне закриття системних повідомлень
document.addEventListener("DOMContentLoaded", function () {

    const alerts = document.querySelectorAll(
        ".flash-container .alert"
    );

    alerts.forEach(function (alert) {

        setTimeout(function () {

            if (alert.isConnected) {
                bootstrap.Alert.getOrCreateInstance(alert).close();
            }

        }, 5000);

    });

});
