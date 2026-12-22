(function () {

    const initializedPanels = new WeakSet();

    const descriptions = {

        1: "Very Poor",
        2: "Poor",
        3: "Average",
        4: "Good",
        5: "Excellent"

    };


    function initFeedback() {

        const panels = document.querySelectorAll(

            "[data-feedback-rating]"

        );

        panels.forEach(function (panel) {

            if (initializedPanels.has(panel)) return;

            initializedPanels.add(panel);

            const options = panel.querySelectorAll(
                "[data-rating-value]"
            );

            const inputs = panel.querySelectorAll(
                'input[type="radio"]'
            );

            const description = panel.querySelector(
                "[data-rating-description]"
            );


            function updateRating() {

                const checked = panel.querySelector(
                    'input[type="radio"]:checked'
                );

                const selectedRating = checked

                    ? Number(checked.value)

                    : 0;

                options.forEach(function (option) {

                    const value = Number(
                        option.dataset.ratingValue
                    );

                    const icon = option.querySelector("i");

                    const selected = (

                        selectedRating > 0

                        && value <= selectedRating

                    );

                    option.classList.toggle(

                        "is-selected",

                        selected

                    );

                    if (icon) {

                        icon.classList.toggle(

                            "bi-star-fill",

                            selected

                        );

                        icon.classList.toggle(

                            "bi-star",

                            !selected

                        );

                    }

                });

                if (description) {

                    description.textContent =

                        descriptions[selectedRating]

                        || "No rating selected";

                }

            }


            inputs.forEach(function (input) {

                input.addEventListener(

                    "change",

                    updateRating

                );

            });

            updateRating();

        });

    }


    // Initial page loading

    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initFeedback,

            { once: true }

        );

    } else {

        initFeedback();

    }


    // Partial navigation

    document.addEventListener(

        "agrisetu:page-load",

        initFeedback

    );

})();