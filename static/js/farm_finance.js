(function () {

    const initializedForms = new WeakSet();

    function initFarmFinance() {

        const recordForm = document.getElementById(
            "financeRecordForm"
        );

        if (recordForm && !initializedForms.has(recordForm)) {

            initializedForms.add(recordForm);

            const type = recordForm.querySelector(
                "#id_transaction_type"
            );

            const category = recordForm.querySelector(
                "#id_category"
            );

            const incomeCategories = new Set([
                "crop_sale",
                "livestock_sale",
                "subsidy",
                "other_income"
            ]);

            const expenseCategories = new Set([
                "seeds",
                "fertilizer",
                "crop_protection",
                "labour",
                "irrigation",
                "equipment",
                "transport",
                "land_rent",
                "other_expense"
            ]);

            function updateCategories() {

                if (!type || !category) {
                    return;
                }

                const allowed = type.value === "income"
                    ? incomeCategories
                    : type.value === "expense"
                        ? expenseCategories
                        : new Set();

                Array.from(category.options).forEach(option => {

                    const visible =
                        !option.value ||
                        allowed.has(option.value);

                    option.hidden = !visible;
                    option.disabled = !visible;

                });

                if (!allowed.has(category.value)) {

                    category.value = "";

                }

            }

            if (type && category) {

                type.addEventListener(
                    "change",
                    updateCategories
                );

                updateCategories();

            }

        }

        const filterForm = document.getElementById(
            "financeFilterForm"
        );

        if (filterForm && !initializedForms.has(filterForm)) {

            initializedForms.add(filterForm);

            const period = filterForm.querySelector(
                "#id_period"
            );

            const dateFields = filterForm.querySelectorAll(
                ".finance-custom-date"
            );

            function updateDateFields() {

                if (!period) {
                    return;
                }

                const visible = period.value === "custom";

                dateFields.forEach(container => {

                    container.hidden = !visible;

                    container.querySelectorAll("input")
                        .forEach(input => {

                            input.disabled = !visible;
                            input.required = visible;

                        });

                });

            }

            if (period) {

                period.addEventListener(
                    "change",
                    updateDateFields
                );

                updateDateFields();

            }

        }

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initFarmFinance,
            { once: true }
        );

    } else {

        initFarmFinance();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initFarmFinance
    );

})();