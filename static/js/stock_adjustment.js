(function () {

    const initializedForms = new WeakSet();

    let activeStockController = null;

    function initStockAdjustment() {

        const form = document.getElementById(
            "stockAdjustmentForm"
        );

        if (!form || initializedForms.has(form)) {

            return;

        }

        const currentStock = Number(
            form.dataset.currentStock
        );

        const movement = document.getElementById(
            "id_movement_type"
        );

        const quantity = document.getElementById(
            "id_quantity"
        );

        const preview = document.getElementById(
            "stockBalancePreview"
        );

        const message = document.getElementById(
            "stockValidationMessage"
        );

        const button = document.getElementById(
            "stockSaveButton"
        );

        if (
            !movement ||
            !quantity ||
            !preview ||
            !message ||
            !button
        ) {

            return;

        }

        initializedForms.add(form);

        const controller = new AbortController();

        activeStockController = controller;

        const originalButtonHTML = button.innerHTML;

        let saving = false;


        // Calculate updated stock

        function updateStock() {

            const amount = Number(quantity.value);

            let newStock = currentStock;

            if (movement.value === "add") {

                newStock += amount;

            } else {

                newStock -= amount;

            }

            const valid =

                quantity.value !== "" &&

                Number.isSafeInteger(currentStock) &&

                Number.isSafeInteger(amount) &&

                amount > 0 &&

                newStock >= 0 &&

                newStock <= 2147483647;

            if (valid) {

                preview.textContent = newStock;

                preview.classList.remove("text-danger");

                preview.classList.add("text-success");

                message.textContent = "";

            } else {

                preview.textContent = quantity.value

                    ? "Invalid"

                    : currentStock;

                message.textContent = quantity.value

                    ? "Enter a valid quantity without making the stock negative."

                    : "";

                preview.classList.remove("text-success");

                preview.classList.toggle(

                    "text-danger",

                    Boolean(quantity.value)

                );

            }

            button.disabled = !valid || saving;

            return valid;

        }


        movement.addEventListener(

            "change",

            updateStock

        );

        quantity.addEventListener(

            "input",

            updateStock

        );


        // Validate submission

        form.addEventListener("submit", function (event) {

            if (event.defaultPrevented) {

                return;

            }

            if (saving || !updateStock()) {

                event.preventDefault();

                return;

            }

            saving = true;

            button.disabled = true;

            button.textContent = "Saving...";

        });


        // Restore button on browser back navigation

        window.addEventListener(

            "pageshow",

            function () {

                saving = false;

                button.innerHTML = originalButtonHTML;

                updateStock();

            },

            {

                signal: controller.signal

            }

        );

        updateStock();

    }


    // Normal page load

    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initStockAdjustment,

            { once: true }

        );

    } else {

        initStockAdjustment();

    }


    // Partial navigation

    document.addEventListener(

        "agrisetu:page-load",

        initStockAdjustment

    );


    // Page cleanup

    document.addEventListener(

        "agrisetu:page-unload",

        function () {

            activeStockController?.abort();

            activeStockController = null;

        }

    );

})();