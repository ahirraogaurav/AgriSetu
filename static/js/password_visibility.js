(function () {

    const initializedFields = new WeakSet();

    function initPasswordVisibility() {

        const passwordFields = document.querySelectorAll(
            ".auth-password-field"
        );

        passwordFields.forEach(function (field) {

            if (initializedFields.has(field)) {

                return;

            }

            const passwordInput = field.querySelector("input");

            const toggleButton = field.querySelector(
                ".auth-password-toggle"
            );

            if (!passwordInput || !toggleButton) {

                return;

            }

            initializedFields.add(field);

            const icon = toggleButton.querySelector("i");

            toggleButton.hidden = false;

            toggleButton.addEventListener("click", function () {

                const isHidden = passwordInput.type === "password";

                passwordInput.type = isHidden
                    ? "text"
                    : "password";

                const label = isHidden
                    ? "Hide password"
                    : "Show password";

                toggleButton.setAttribute("aria-label", label);

                toggleButton.setAttribute("title", label);

                if (icon) {

                    icon.classList.toggle("bi-eye", !isHidden);

                    icon.classList.toggle("bi-eye-slash", isHidden);

                }

            });

        });

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initPasswordVisibility,
            { once: true }
        );

    } else {

        initPasswordVisibility();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initPasswordVisibility
    );

})();