(function () {

    const initializedForms = new WeakSet();

    let activeCheckoutController = null;

    function initProductCheckout() {

        const checkoutForm = document.getElementById(
            "checkoutForm"
        );

        if (
            !checkoutForm ||
            initializedForms.has(checkoutForm)
        ) {

            return;

        }

        initializedForms.add(checkoutForm);

        const controller = new AbortController();

        activeCheckoutController = controller;

        const method = document.getElementById(
            "id_fulfillment_method"
        );

        const addressSection = document.getElementById(
            "deliveryAddressSection"
        );

        const address = document.getElementById(
            "id_delivery_address"
        );

        const pickupInfo = document.getElementById(
            "pickupInformation"
        );

        const placeOrderButton = document.getElementById(
            "placeOrderButton"
        );


        function updateDeliveryMethod() {

            if (!method || !addressSection || !pickupInfo) {

                return;

            }

            const isDelivery = method.value === "delivery";

            addressSection.hidden = !isDelivery;

            pickupInfo.hidden = isDelivery;

            if (address) {

                address.required = isDelivery;

            }

        }


        if (method) {

            method.addEventListener(

                "change",

                updateDeliveryMethod

            );

            updateDeliveryMethod();

        }


        if (placeOrderButton) {

            const originalButtonHTML =
                placeOrderButton.innerHTML;

            const originalDisabled =
                placeOrderButton.disabled;

            let submitting = false;

            checkoutForm.addEventListener(

                "submit",

                function (event) {

                    if (event.defaultPrevented) {

                        return;

                    }

                    if (submitting) {

                        event.preventDefault();

                        return;

                    }

                    submitting = true;

                    placeOrderButton.disabled = true;

                    placeOrderButton.textContent =
                        "Placing Order...";

                }

            );


            window.addEventListener(

                "pageshow",

                function () {

                    submitting = false;

                    placeOrderButton.disabled =
                        originalDisabled;

                    placeOrderButton.innerHTML =
                        originalButtonHTML;

                    updateDeliveryMethod();

                },

                {

                    signal: controller.signal

                }

            );

        }

    }


    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initProductCheckout,

            { once: true }

        );

    } else {

        initProductCheckout();

    }


    document.addEventListener(

        "agrisetu:page-load",

        initProductCheckout

    );


    document.addEventListener(

        "agrisetu:page-unload",

        function () {

            activeCheckoutController?.abort();

            activeCheckoutController = null;

        }

    );

})();