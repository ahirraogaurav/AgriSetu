(function () {

    const initializedFields = new WeakSet();

    function initCropVarieties() {

        const crop = document.getElementById("id_crop_name");

        const variety = document.getElementById("id_variety");

        const options = document.getElementById(
            "crop-variety-options"
        );

        const data = document.getElementById(
            "crop-variety-data"
        );

        if (
            !crop ||
            !variety ||
            !options ||
            !data ||
            initializedFields.has(crop)
        ) {

            return;

        }

        let cropVarieties;

        try {

            cropVarieties = JSON.parse(data.textContent);

        } catch (error) {

            console.warn("Unable to load crop varieties", error);

            return;

        }

        initializedFields.add(crop);

        function updateVarieties(clearValue = false) {

            options.replaceChildren();

            const cropName = crop.value;

            const varieties = cropVarieties[cropName] || [];

            varieties.forEach(function (name) {

                const option = document.createElement("option");

                option.value = name;

                options.appendChild(option);

            });

            if (clearValue) {

                variety.value = "";

            }

            variety.placeholder = varieties.length

                ? "Select or enter crop variety"

                : "Enter crop variety";

        }

        crop.addEventListener("change", function () {

            updateVarieties(true);

        });

        updateVarieties();

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initCropVarieties,
            { once: true }
        );

    } else {

        initCropVarieties();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initCropVarieties
    );

})();