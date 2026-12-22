(function () {

    const initializedPages = new WeakSet();

    let cleanupQuality = null;

    function initQuality() {

        const page = document.querySelector("[data-quality-module]");

        if (!page || initializedPages.has(page)) {

            return;

        }

        initializedPages.add(page);

        const controller = new AbortController();

        const imageInput = document.getElementById("qualityImage");

        const previewContainer = document.getElementById("previewContainer");

        const imagePreview = document.getElementById("imagePreview");

        const imageName = document.getElementById("imageName");

        const removeImage = document.getElementById("removeImage");

        const imageError = document.getElementById("imageError");

        const qualityForm = document.getElementById("qualityForm");

        const submitButton = document.getElementById("qualitySubmit");

        let previewURL = null;

        function releasePreview() {

            if (previewURL) {

                URL.revokeObjectURL(previewURL);

                previewURL = null;

            }

        }

        function clearPreview() {

            releasePreview();

            imagePreview.removeAttribute("src");

            previewContainer.hidden = true;

            imageName.textContent = "";

        }

        cleanupQuality = function () {

            controller.abort();

            releasePreview();

        };

        if (
            imageInput &&
            previewContainer &&
            imagePreview &&
            imageName &&
            imageError &&
            removeImage
        ) {

            imageInput.addEventListener("change", function () {

                clearPreview();

                imageError.textContent = "";

                const file = imageInput.files[0];

                if (!file) {

                    return;

                }

                const allowedTypes = [

                    "image/jpeg",
                    "image/png",
                    "image/webp"

                ];

                if (
                    file.type &&
                    !allowedTypes.includes(file.type)
                ) {

                    imageError.textContent =
                        "Please select a JPG, PNG or WEBP image.";

                    imageInput.value = "";

                    return;

                }

                if (file.size > 5 * 1024 * 1024) {

                    imageError.textContent =
                        "Image size must not exceed 5 MB.";

                    imageInput.value = "";

                    return;

                }

                previewURL = URL.createObjectURL(file);

                imagePreview.src = previewURL;

                imageName.textContent = file.name;

                previewContainer.hidden = false;

            });

            imagePreview.addEventListener("error", function () {

                clearPreview();

                imageInput.value = "";

                imageError.textContent =
                    "The selected image could not be opened.";

            });

            removeImage.addEventListener("click", function () {

                imageInput.value = "";

                imageError.textContent = "";

                clearPreview();

            });

        }

        if (qualityForm && submitButton) {

            const originalButtonHTML = submitButton.innerHTML;

            qualityForm.addEventListener("submit", function () {

                submitButton.disabled = true;

                submitButton.textContent = "Analyzing image...";

                qualityForm.setAttribute("aria-busy", "true");

            });

            window.addEventListener("pageshow", function () {

                submitButton.disabled = false;

                submitButton.innerHTML = originalButtonHTML;

                qualityForm.removeAttribute("aria-busy");

            }, {

                signal: controller.signal

            });

        }

        page.querySelectorAll(".quality-delete-form")

            .forEach(function (form) {

                form.addEventListener("submit", function (event) {

                    if (!confirm("Delete this quality scan?")) {

                        event.preventDefault();

                    }

                });

            });

        window.addEventListener("pagehide", function (event) {

            if (!event.persisted) {

                releasePreview();

            }

        }, {

            signal: controller.signal

        });

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initQuality,
            { once: true }
        );

    } else {

        initQuality();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initQuality
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            cleanupQuality?.();

            cleanupQuality = null;

        }
    );

})();