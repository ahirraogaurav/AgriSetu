const initializedCatalogueFilters = new WeakSet();
(function () {

    const initializedImages = new WeakSet();
    const initializedEstimates = new WeakSet();
    const initializedForms = new WeakSet();

    let cleanupImage = null;


    // ==================================================
    // CROP IMAGE PREVIEW
    // ==================================================

    function initCropImagePreview() {

        const input = document.getElementById("id_image");

        const preview = document.getElementById(
            "cropImagePreview"
        );

        const container = document.getElementById(
            "cropPreviewContainer"
        );

        if (
            !input ||
            !preview ||
            !container ||
            initializedImages.has(input)
        ) {

            return;

        }

        initializedImages.add(input);

        let imageUrl = null;

        function releaseImage() {

            if (imageUrl) {

                URL.revokeObjectURL(imageUrl);

                imageUrl = null;

            }

        }

        cleanupImage = releaseImage;

        input.addEventListener("change", function () {

            releaseImage();

            container.hidden = true;

            preview.removeAttribute("src");

            input.setCustomValidity("");

            const file = input.files[0];

            if (!file) {

                return;

            }

            const allowedTypes = [

                "image/jpeg",
                "image/png",
                "image/webp"

            ];

            if (!allowedTypes.includes(file.type)) {

                input.setCustomValidity(
                    "Select a JPG, PNG or WEBP image."
                );

                input.reportValidity();

                return;

            }

            if (file.size > 5 * 1024 * 1024) {

                input.setCustomValidity(
                    "Image must not exceed 5 MB."
                );

                input.reportValidity();

                return;

            }

            imageUrl = URL.createObjectURL(file);

            preview.src = imageUrl;

            container.hidden = false;

        });

    }


    // ==================================================
    // PURCHASE ESTIMATE
    // ==================================================

    function initPurchaseEstimate() {

        const quantityInput = document.getElementById(
            "id_quantity_kg"
        );

        const estimate = document.getElementById(
            "purchaseEstimate"
        );

        const amountOutput = document.getElementById(
            "estimatedAmount"
        );

        if (
            !quantityInput ||
            !estimate ||
            !amountOutput ||
            initializedEstimates.has(quantityInput)
        ) {

            return;

        }

        initializedEstimates.add(quantityInput);

        const unitPrice = Number(estimate.dataset.price);

        const formatter = new Intl.NumberFormat("en-IN", {

            style: "currency",

            currency: "INR"

        });

        function calculateAmount() {

            const quantity = Number(quantityInput.value);

            if (
                !Number.isFinite(quantity) ||
                quantity <= 0 ||
                !Number.isFinite(unitPrice)
            ) {

                amountOutput.textContent =
                    formatter.format(0);

                return;

            }

            amountOutput.textContent = formatter.format(

                quantity * unitPrice

            );

        }

        quantityInput.addEventListener(
            "input",
            calculateAmount
        );

        calculateAmount();

    }


    // ==================================================
    // MARKETPLACE ACTION CONFIRMATIONS
    // ==================================================

    function initMarketplaceConfirmations() {

        const confirmations = {

            ".market-deactivate-form":
                "Deactivate this crop listing?",

            ".request-accept-form":
                "Accept this request and reserve the requested crop quantity?",

            ".request-reject-form":
                "Are you sure you want to reject this request?",

            ".request-cancel-form":
                "Are you sure you want to cancel this purchase request?",

            ".order-confirm-form":
                "Confirm this crop order?",

            ".order-ready-form":
                "Mark this order ready for collection?",

            ".order-complete-form":
                "Have you received the crops? Confirming will complete the order.",

            ".order-cancel-form":
                "Cancel this order and release the reserved stock?"

        };

        Object.entries(confirmations).forEach(

            function ([selector, message]) {

                document.querySelectorAll(selector)

                    .forEach(function (form) {

                        if (initializedForms.has(form)) {

                            return;

                        }

                        initializedForms.add(form);

                        form.addEventListener(

                            "submit",

                            function (event) {

                                if (!window.confirm(message)) {

                                    event.preventDefault();

                                }

                            }

                        );

                    });

            }

        );

    }


    // ==================================================
    // INITIALIZE MARKETPLACE
    // ==================================================
function initProductCatalogueFilters() {

    const state = document.getElementById(
        "productStateFilter"
    );

    if (
        !state ||
        !state.form ||
        initializedCatalogueFilters.has(state)
    ) {

        return;

    }

    initializedCatalogueFilters.add(state);

    const form = state.form;

    state.addEventListener("change", function () {

        const district = form.elements.namedItem(
            "district"
        );

        if (district) {

            district.value = "";

        }

        form.requestSubmit();

    });

}
   function initMarketplace() {

    initCropImagePreview();

    initPurchaseEstimate();

    initMarketplaceConfirmations();

    initProductCatalogueFilters();

}


    // Normal page load

    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initMarketplace,

            { once: true }

        );

    } else {

        initMarketplace();

    }


    // Partial page navigation

    document.addEventListener(

        "agrisetu:page-load",

        initMarketplace

    );


    // Release old image previews

    document.addEventListener(

        "agrisetu:page-unload",

        function () {

            cleanupImage?.();

            cleanupImage = null;

        }

    );

})();