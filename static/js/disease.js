(function () {

    const initializedForms = new WeakSet();

    let cleanupDisease = null;

    function initDiseaseDetection() {

    const form = document.getElementById("diseaseForm");

    const input = document.getElementById("leafImage");

    const preview = document.getElementById("leafPreview");

    const placeholder = document.getElementById(
        "uploadPlaceholder"
    );

    const information = document.getElementById(
        "fileInformation"
    );

    const analyzeButton = document.getElementById(
        "analyzeButton"
    );

    const buttonText = document.getElementById(
        "analyzeButtonText"
    );

    const loading = document.getElementById(
        "analysisLoading"
    );

   if (
    !form ||
    !input ||
    !preview ||
    !placeholder ||
    !information ||
    !analyzeButton ||
    !buttonText ||
    !loading ||
    initializedForms.has(form)
) {

    return;

}

initializedForms.add(form);

const controller = new AbortController();

    const maxSize = 8 * 1024 * 1024;

    const allowedTypes = [
        "image/jpeg",
        "image/png",
        "image/webp"
    ];

    let imageUrl = null;
    cleanupDisease = function () {

    controller.abort();

    if (imageUrl) {

        URL.revokeObjectURL(imageUrl);

        imageUrl = null;

    }

};

    input.addEventListener("change", function () {

        if (imageUrl) {

            URL.revokeObjectURL(imageUrl);

            imageUrl = null;

        }

        input.setCustomValidity("");

        preview.hidden = true;

        preview.removeAttribute("src");

        placeholder.hidden = false;

        information.textContent = "";

        const file = input.files[0];

        if (!file) {
            return;
        }

        if (
            file.type &&
            !allowedTypes.includes(file.type)
        ) {

            input.setCustomValidity(
                "Please select a JPEG, PNG or WebP image."
            );

            information.textContent =
                "Unsupported image format.";

            input.reportValidity();

            return;

        }

        if (file.size > maxSize) {

            input.setCustomValidity(
                "Image must be smaller than 8 MB."
            );

            information.textContent =
                "Selected image is too large.";

            input.reportValidity();

            return;

        }

        imageUrl = URL.createObjectURL(file);

        preview.src = imageUrl;

        preview.hidden = false;

        placeholder.hidden = true;

        const sizeMB = (
            file.size / (1024 * 1024)
        ).toFixed(2);

        information.textContent =
            `${file.name} | ${sizeMB} MB`;

    });

    form.addEventListener("submit", function (event) {

        if (!input.files.length) {

            event.preventDefault();

            information.textContent =
                "Please select a leaf image first.";

            return;

        }

        if (!form.checkValidity()) {

            event.preventDefault();

            form.reportValidity();

            return;

        }

        analyzeButton.disabled = true;

        buttonText.textContent = "Analyzing...";

        loading.hidden = false;

    });

        window.addEventListener("pageshow", function () {

        analyzeButton.disabled = false;

        buttonText.textContent = "Analyze Leaf";

        loading.hidden = true;

    }, {

        signal: controller.signal

    });

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initDiseaseDetection,
            { once: true }
        );

    } else {

        initDiseaseDetection();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initDiseaseDetection
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            cleanupDisease?.();

            cleanupDisease = null;

        }
    );

})();