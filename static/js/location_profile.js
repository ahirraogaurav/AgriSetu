(function () {

    const initializedLocations = new WeakSet();

    const initializedCropPickers = new WeakSet();

    const activeControllers = new Set();

    function initLocationProfile() {

        const OTHER = "__other__";

        document.querySelectorAll("[data-profile-location]")
            .forEach(function (root) {

                const state = root.querySelector('[name="state"]');

                const district = root.querySelector('[name="district"]');

                const village = root.querySelector('[name="village"]');

                const status = root.querySelector("[data-location-status]");

                const locationURL = root.dataset.locationUrl;

                if (
                    !state ||
                    !district ||
                    !village ||
                    !status ||
                    !locationURL ||
                    initializedLocations.has(root)
                ) {

                    return;

                }

                initializedLocations.add(root);

                const controller = new AbortController();

                activeControllers.add(controller);

                let generation = 0;

                function toggleOther(name, select) {

                    const wrapper = root.querySelector(
                        `[data-custom-location="other_${name}"]`
                    );

                    if (!wrapper) return;

                    const input = wrapper.querySelector("input");

                    const show = select.value === OTHER;

                    wrapper.hidden = !show;

                    input.disabled = !show;

                    input.required = show;

                }

                function resetOptions(select, label, options = []) {

                    select.replaceChildren();

                    select.add(new Option(label, ""));

                    options.forEach(function (name) {

                        select.add(new Option(name, name));

                    });

                    select.add(new Option("Other", OTHER));

                }

                async function loadOptions(

                    select,
                    label,
                    parameters,
                    currentGeneration

                ) {

                    status.textContent = "Loading locations...";

                    try {

                        const query = new URLSearchParams(parameters);

                        const response = await fetch(

                            locationURL + "?" + query.toString(),

                            {
                                credentials: "same-origin",
                                signal: controller.signal
                            }

                        );

                        if (!response.ok) {

                            throw new Error("Location request failed");

                        }

                        const data = await response.json();

                        if (!Array.isArray(data.options)) {

                            throw new Error("Invalid location response");

                        }

                        if (
                            !root.isConnected ||
                            generation !== currentGeneration ||
                            controller.signal.aborted
                        ) {

                            return;

                        }

                        resetOptions(

                            select,

                            label,

                            data.options

                        );

                        status.textContent = "";

                    } catch (error) {

                        if (generation !== currentGeneration) return;

                        status.textContent =

                            "Unable to load locations. Please select Other.";

                    } finally {

                        if (
                            root.isConnected &&
                            generation === currentGeneration &&
                            !controller.signal.aborted
                        ) {

                            select.disabled = false;

                        }

                    }

                }

                state.addEventListener("change", function () {

                    const current = ++generation;

                    status.textContent = "";

                    resetOptions(district, "Select District");

                    resetOptions(village, "Select Village / City");

                    toggleOther("state", state);

                    toggleOther("district", district);

                    toggleOther("village", village);

                    district.disabled = true;

                    village.disabled = true;

                    if (!state.value) return;

                    if (state.value === OTHER) {

                        district.disabled = false;

                        return;

                    }

                    loadOptions(

                        district,

                        "Select District",

                        { state: state.value },

                        current

                    );

                });

                district.addEventListener("change", function () {

                    const current = ++generation;

                    status.textContent = "";

                    resetOptions(village, "Select Village / City");

                    toggleOther("district", district);

                    toggleOther("village", village);

                    village.disabled = true;

                    if (!district.value) return;

                    if (

                        state.value === OTHER ||

                        district.value === OTHER

                    ) {

                        village.disabled = false;

                        return;

                    }

                    loadOptions(

                        village,

                        "Select Village / City",

                        {

                            state: state.value,

                            district: district.value

                        },

                        current

                    );

                });

                village.addEventListener("change", function () {

                    toggleOther("village", village);

                });

                district.disabled = !state.value;

                village.disabled = !district.value;

                toggleOther("state", state);

                toggleOther("district", district);

                toggleOther("village", village);

            });


        // Buyer crop dropdown

        document.querySelectorAll("[data-crop-picker]")
            .forEach(function (root) {

                const checkboxes = root.querySelectorAll(

                    'input[name="interested_crops"]'

                );

                const summary = root.querySelector("[data-crop-summary]");

                const custom = root.querySelector("[data-other-crops]");

                if (
                    !summary ||
                    !custom ||
                    initializedCropPickers.has(root)
                ) {

                    return;

                }

                const input = custom.querySelector("input");

                if (!input) {

                    return;

                }

                initializedCropPickers.add(root);

                function updateCrops() {

                    const selected = Array.from(checkboxes)

                        .filter(box => box.checked)

                        .map(box => box.value);

                    const showOther = selected.includes(OTHER);

                    custom.hidden = !showOther;

                    input.disabled = !showOther;

                    input.required = showOther;

                    summary.textContent = selected.length

                        ? selected.map(

                            name => name === OTHER ? "Other" : name

                        ).join(", ")

                        : "Select Interested Crops";

                }

                checkboxes.forEach(function (box) {

                    box.addEventListener("change", updateCrops);

                });

                           updateCrops();

        });

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initLocationProfile,
            { once: true }
        );

    } else {

        initLocationProfile();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initLocationProfile
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            activeControllers.forEach(function (controller) {

                controller.abort();

            });

            activeControllers.clear();

        }
    );

})();