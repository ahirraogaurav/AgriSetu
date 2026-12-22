(function () {

    const initializedForms = new WeakSet();

    let activeLocationController = null;

    function initFarmerProfile() {

        const form = document.getElementById("profileForm");

        if (!form || initializedForms.has(form)) {

            return;

        }

        initializedForms.add(form);

        const controller = new AbortController();

        activeLocationController = controller;

        const state = document.getElementById("id_state");

        const district = document.getElementById("id_district");

        const village = document.getElementById("id_village");

        const status = document.getElementById("locationStatus");

        const locationURL = form.dataset.locationUrl;

        const OTHER = "__other__";

        let requestNumber = 0;


        // Show or hide custom input fields

        function toggleOther(fieldName, show) {

            const field = document.getElementById(
                "id_other_" + fieldName
            );

            if (!field) return;

            const wrapper = field.closest("[data-other-field]");

            wrapper.hidden = !show;

            field.disabled = !show;

            field.required = show;
        }


        // Update dropdown options

        function resetOptions(select, placeholder, options = []) {

            select.replaceChildren();

            select.add(new Option(placeholder, ""));

            options.forEach(function (name) {

                select.add(new Option(name, name));

            });

            select.add(new Option("Other", OTHER));
        }


        // Request location options from Django

        async function fetchLocations(parameters) {

            const query = new URLSearchParams(parameters);

            const response = await fetch(

                locationURL + "?" + query.toString(),

                {
                    credentials: "same-origin",
                    signal: controller.signal
                }

            );

            if (!response.ok) {

                throw new Error("Unable to load locations");
            }

            const data = await response.json();

            return data.options;
        }


        // State selection

        state.addEventListener("change", async function () {

            const currentRequest = ++requestNumber;

            status.textContent = "";

            toggleOther("state", state.value === OTHER);

            toggleOther("district", false);

            toggleOther("village", false);

            resetOptions(district, "Select District");

            resetOptions(village, "Select Village");

            district.disabled = true;

            village.disabled = true;

            if (!state.value) return;

            if (state.value === OTHER) {

                district.disabled = false;

                return;
            }

            try {

                const options = await fetchLocations({
                    state: state.value
                });

                if (
                    !form.isConnected ||
                    currentRequest !== requestNumber
                ) {

                    return;

                }

                resetOptions(
                    district,
                    "Select District",
                    options
                );

            } catch (error) {

                if (currentRequest !== requestNumber) return;

                status.textContent =
                    "Unable to load districts. Please select Other.";

            } finally {

                if (currentRequest === requestNumber) {

                    district.disabled = false;
                }
            }

        });


        // District selection

        district.addEventListener("change", async function () {

            const currentRequest = ++requestNumber;

            status.textContent = "";

            toggleOther(
                "district",
                district.value === OTHER
            );

            toggleOther("village", false);

            resetOptions(village, "Select Village");

            village.disabled = true;

            if (!district.value) return;

            if (
                district.value === OTHER ||
                state.value === OTHER
            ) {

                village.disabled = false;

                return;
            }

            try {

                const options = await fetchLocations({

                    state: state.value,

                    district: district.value

                });

                if (currentRequest !== requestNumber) return;

                resetOptions(
                    village,
                    "Select Village",
                    options
                );

            } catch (error) {

                if (currentRequest !== requestNumber) return;

                status.textContent =
                    "Unable to load villages. Please select Other.";

            } finally {

                if (currentRequest === requestNumber) {

                    village.disabled = false;
                }
            }

        });


        // Village selection

        village.addEventListener("change", function () {

            toggleOther(
                "village",
                village.value === OTHER
            );

        });


        // Multiple crop selection

        const cropCheckboxes = form.querySelectorAll(
            'input[name="crops_grown"]'
        );

        const cropSummary = document.getElementById(
            "cropSummary"
        );


        function updateCrops() {

            const selected = Array.from(cropCheckboxes)

                .filter(checkbox => checkbox.checked)

                .map(checkbox => checkbox.value);

            toggleOther(
                "crops",
                selected.includes(OTHER)
            );

            cropSummary.textContent = selected.length

                ? selected.map(crop =>

                    crop === OTHER ? "Other" : crop

                ).join(", ")

                : "Select Crops";
        }


        cropCheckboxes.forEach(function (checkbox) {

            checkbox.addEventListener(
                "change",
                updateCrops
            );

        });


        // Restore existing profile selections

        district.disabled = !state.value;

        village.disabled = !district.value;

        toggleOther("state", state.value === OTHER);

        toggleOther("district", district.value === OTHER);

        toggleOther("village", village.value === OTHER);

                updateCrops();

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initFarmerProfile,
            { once: true }
        );

    } else {

        initFarmerProfile();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initFarmerProfile
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            activeLocationController?.abort();

            activeLocationController = null;

        }
    );

})();