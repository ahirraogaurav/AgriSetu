(function () {

    const initializedPages = new WeakSet();

    let cleanupWeed = null;

    function initWeedDetection() {

        const page = document.querySelector(".weed-page");

        if (!page || initializedPages.has(page)) {

            return;

        }

        initializedPages.add(page);

        const controller = new AbortController();

        const input = document.getElementById("weedImage");

        const dropZone = document.getElementById("weedDropZone");

        const preview = document.getElementById("weedPreview");

        const container = document.getElementById(
            "weedPreviewContainer"
        );

        const filename = document.getElementById("weedFilename");

        const removeButton = document.getElementById(
            "weedRemoveImage"
        );

        const errorBox = document.getElementById("weedImageError");

        const form = document.getElementById("weedForm");

        const submit = document.getElementById("weedSubmit");

        let previewUrl = null;
        cleanupWeed = function () {

            controller.abort();

            if (previewUrl) {

                URL.revokeObjectURL(previewUrl);

                previewUrl = null;

            }

        };


        function clearPreview() {

            if (previewUrl) {

                URL.revokeObjectURL(previewUrl);

                previewUrl = null;

            }

            preview.removeAttribute("src");

            container.hidden = true;

        }


        function showImage(file) {

            clearPreview();

            errorBox.hidden = true;

            input.setCustomValidity("");

            if (!file) {

                return;

            }

            const allowed = [

                "image/jpeg",

                "image/png",

                "image/webp"

            ];

            if (!allowed.includes(file.type)) {

                errorBox.textContent =
                    "Please upload a JPG, PNG or WEBP image.";

                errorBox.hidden = false;

                input.value = "";

                return;

            }

            if (file.size > 5 * 1024 * 1024) {

                errorBox.textContent =
                    "Image size must be below 5 MB.";

                errorBox.hidden = false;

                input.value = "";

                return;

            }

            previewUrl = URL.createObjectURL(file);

            preview.src = previewUrl;

            filename.textContent = file.name;

            container.hidden = false;

        }


        if (input && dropZone && preview &&
            container && errorBox && filename) {

            input.addEventListener("change", function () {

                showImage(input.files[0]);

            });

            dropZone.addEventListener("dragover", function (event) {

                event.preventDefault();

                dropZone.classList.add("dragging");

            });

            dropZone.addEventListener("dragleave", function () {

                dropZone.classList.remove("dragging");

            });

            dropZone.addEventListener("drop", function (event) {

                event.preventDefault();

                dropZone.classList.remove("dragging");

                if (!event.dataTransfer.files.length) {

                    return;

                }

                const file = event.dataTransfer.files[0];

                const transfer = new DataTransfer();

                transfer.items.add(file);

                input.files = transfer.files;

                showImage(file);

            });

            if (removeButton) {

                removeButton.addEventListener("click", function () {

                    input.value = "";

                    clearPreview();

                    errorBox.hidden = true;

                });

            }

        }


        if (form && submit) {

            const originalButtonHTML = submit.innerHTML;

            form.addEventListener("submit", function () {

                submit.disabled = true;

                submit.textContent = "Analysing image...";

            });

            window.addEventListener("pageshow", function () {

                submit.disabled = false;

                submit.innerHTML = originalButtonHTML;

            }, {

                signal: controller.signal

            });

        }


        page.querySelectorAll(".weed-delete-form").forEach(

            function (deleteForm) {

                deleteForm.addEventListener(
                    "submit",
                    function (event) {

                        if (!confirm(
                            "Delete this weed detection record?"
                        )) {

                            event.preventDefault();

                        }

                    }
                );

            }

        );

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initWeedDetection,
            { once: true }
        );

    } else {

        initWeedDetection();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initWeedDetection
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            cleanupWeed?.();

            cleanupWeed = null;

        }
    );

})();