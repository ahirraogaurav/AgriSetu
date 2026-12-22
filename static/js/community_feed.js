(function () {

    let initializedRoot = null;

    let controller = null;

    let previewUrl = null;


    function releasePreview() {

        if (previewUrl) {

            URL.revokeObjectURL(previewUrl);

            previewUrl = null;

        }

    }


    function cleanupCommunityFeed() {

        if (controller) {

            controller.abort();

            controller = null;

        }

        releasePreview();

        initializedRoot = null;

    }


    function initCommunityFeed() {

        const root =
            document.getElementById("dashboardContent")
            || document;

        if (initializedRoot === root) return;

        cleanupCommunityFeed();

        const content = root.querySelector("#id_content");

        const count = root.querySelector("#postCharacterCount");

        const imageInput = root.querySelector("#id_image");

        const preview = root.querySelector("#postImagePreview");

        const previewError = root.querySelector("#imagePreviewError");

        const deleteForms = root.querySelectorAll(
            ".delete-post-form"
        );

        if (!count && !preview && !deleteForms.length) {

            return;

        }

        initializedRoot = root;

        controller = new AbortController();

        const signal = controller.signal;


        // Character counter

        if (content && count) {

            function updateCharacterCount() {

                count.textContent = content.value.length;

            }

            content.addEventListener(

                "input",

                updateCharacterCount,

                { signal }

            );

            updateCharacterCount();

        }


        // Image preview

        if (imageInput && preview && previewError) {

            imageInput.addEventListener("change", function () {

                releasePreview();

                preview.hidden = true;

                preview.removeAttribute("src");

                previewError.hidden = true;

                previewError.textContent = "";

                imageInput.setCustomValidity("");

                const file = imageInput.files[0];

                if (!file) return;

                if (file.size > 5 * 1024 * 1024) {

                    const message =
                        "Image size cannot exceed 5 MB.";

                    previewError.textContent = message;

                    previewError.hidden = false;

                    imageInput.setCustomValidity(message);

                    return;

                }

                previewUrl = URL.createObjectURL(file);

                preview.src = previewUrl;

                preview.hidden = false;

            }, { signal });

        }


        // Delete confirmation

        deleteForms.forEach(function (form) {

            form.addEventListener("submit", function (event) {

                if (!window.confirm(
                    "Are you sure you want to delete this post?"
                )) {

                    event.preventDefault();

                }

            }, { signal });

        });

    }


    // Initial page load

    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initCommunityFeed,

            { once: true }

        );

    } else {

        initCommunityFeed();

    }


    // Partial navigation

    document.addEventListener(

        "agrisetu:page-load",

        initCommunityFeed

    );

    document.addEventListener(

        "agrisetu:page-unload",

        cleanupCommunityFeed

    );


    window.addEventListener("pagehide", function (event) {

        if (!event.persisted) {

            cleanupCommunityFeed();

        }

    });

})();