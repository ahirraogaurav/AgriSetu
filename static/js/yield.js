(function () {

    const initializedForms = new WeakSet();

    let activeYieldController = null;

    function initYieldPrediction() {

        const dataElement = document.getElementById(
            "yield-combinations-data"
        );

        const form = document.getElementById("yieldForm");

        if (
            !dataElement ||
            !form ||
            initializedForms.has(form)
        ) {

            return;

        }

        initializedForms.add(form);

        const controller = new AbortController();

        activeYieldController = controller;

        const combinations = JSON.parse(
            dataElement.textContent
        );

        const crop = document.getElementById("id_crop");

        const state = document.getElementById("id_state");

        const season = document.getElementById("id_season");

        const year = document.getElementById("id_crop_year");

        const status = document.getElementById(
            "yieldRangeStatus"
        );

        const submitButton = document.getElementById(
            "yieldSubmit"
        );

        const buttonText = document.getElementById(
            "yieldButtonText"
        );

        const loading = document.getElementById(
            "yieldLoading"
        );

        const fieldMap = {

            area: "Area",

            annual_rainfall: "Annual_Rainfall",

            fertilizer_per_ha: "Fertilizer_per_ha",

            pesticide_per_ha: "Pesticide_per_ha"

        };

        const originalRanges = {};

        Object.keys(fieldMap).forEach(function (name) {

            const input = document.getElementById(
                `id_${name}`
            );

            const help = document.getElementById(
                `range-${name}`
            );

            originalRanges[name] = {

                min: input.getAttribute("min"),

                max: input.getAttribute("max"),

                help: help.textContent.trim()

            };

        });


        function updateOptions(
            element,
            values,
            placeholder,
            numeric = false
        ) {

            const previous = element.value;

            const unique = [
                ...new Set(values.map(String))
            ];

            if (numeric) {

                unique.sort(
                    (a, b) => Number(b) - Number(a)
                );

            } else {

                unique.sort(
                    (a, b) => a.localeCompare(b)
                );

            }

            element.innerHTML = "";

            element.add(
                new Option(placeholder, "")
            );

            unique.forEach(function (value) {

                element.add(
                    new Option(value, value)
                );

            });

            if (unique.includes(previous)) {

                element.value = previous;

            }

            element.disabled = unique.length === 0;

        }


        function updateRanges(combination) {

            Object.entries(fieldMap).forEach(
                function ([name, feature]) {

                    const input = document.getElementById(
                        `id_${name}`
                    );

                    const help = document.getElementById(
                        `range-${name}`
                    );

                    if (!combination) {

                        const original = originalRanges[name];

                        if (original.min !== null) {

                            input.min = original.min;

                        } else {

                            input.removeAttribute("min");

                        }

                        if (original.max !== null) {

                            input.max = original.max;

                        } else {

                            input.removeAttribute("max");

                        }

                        help.textContent = original.help;

                        return;

                    }

                    const range = combination.ranges[feature];

                    const minimum = range.minimum;

                    const maximum = range.maximum;

                    const tolerance = 1e-9 * Math.max(
                        1,
                        Math.abs(minimum),
                        Math.abs(maximum)
                    );

                    input.min = minimum - tolerance;

                    input.max = maximum + tolerance;

                    help.textContent =

                        "Observed range: " +

                        Number(minimum.toFixed(8)) +

                        " to " +

                        Number(maximum.toFixed(8));

                }
            );

        }


        function updateDropdowns() {

            const cropMatches = combinations.filter(
                item => item.crop === crop.value
            );

            updateOptions(

                state,

                cropMatches.map(item => item.state),

                "Select state"

            );

            const stateMatches = cropMatches.filter(
                item => item.state === state.value
            );

            updateOptions(

                season,

                stateMatches.map(item => item.season),

                "Select season"

            );

            const combination = stateMatches.find(

                item => item.season === season.value

            );

            updateOptions(

                year,

                combination ? combination.years : [],

                "Select year",

                true

            );

            updateRanges(combination);

            if (combination) {

                status.textContent =

                    `${combination.records} historical records ` +

                    "available for this combination.";

            } else {

                status.textContent =

                    "Select crop, state and season to view valid ranges.";

            }

            submitButton.disabled =

                !combination || !year.value;

        }


        crop.addEventListener(
            "change",
            updateDropdowns
        );

        state.addEventListener(
            "change",
            updateDropdowns
        );

        season.addEventListener(
            "change",
            updateDropdowns
        );

        year.addEventListener(
            "change",
            updateDropdowns
        );


        form.addEventListener("submit", function (event) {

            if (!crop.value || !state.value ||
                !season.value || !year.value) {

                event.preventDefault();

                return;

            }

            if (!form.checkValidity()) {

                event.preventDefault();

                form.reportValidity();

                return;

            }

            submitButton.disabled = true;

            buttonText.textContent = "Analyzing...";

            loading.hidden = false;

        });


        window.addEventListener("pageshow", function () {

            buttonText.textContent = "Analyze Crop Yield";

            loading.hidden = true;

            updateDropdowns();

        }, {

            signal: controller.signal

        });

        updateDropdowns();

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initYieldPrediction,
            { once: true }
        );

    } else {

        initYieldPrediction();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initYieldPrediction
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            activeYieldController?.abort();

            activeYieldController = null;

        }
    );

})();