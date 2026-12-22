(function () {

    "use strict";

    const confirmations = {

        confirmed:

            "Confirm this order and start preparing the products?",

        ready:

            "Are all products ready for collection or delivery?",

        completed:

            "Have all products been handed over to the customer? " +
            "This will complete the order.",

        cancelled:

            "Are you sure you want to cancel this order? " +
            "Reserved inventory will be restored."

    };

    document.addEventListener("submit", function (event) {

        const form = event.target;

        if (!(form instanceof HTMLFormElement)) {

            return;

        }

        if (!form.matches("[data-seller-order-status-form]")) {

            return;

        }

        if (event.defaultPrevented) {

            return;

        }

        const statusField = form.querySelector(

            'select[name="status"]'

        );

        if (!statusField) {

            return;

        }

        const selectedStatus = statusField.value;

        const message = confirmations[selectedStatus];

        if (message && !window.confirm(message)) {

            event.preventDefault();

        }

    });

})();