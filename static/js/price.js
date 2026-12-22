(function () {

    const initializedForms = new WeakSet();
    const initializedCharts = new WeakSet();
    const initializedDeleteForms = new WeakSet();

    let cleanupPriceForm = null;
    let cleanupPriceChart = null;


    // ==================================================
    // PRICE FORECAST FORM
    // ==================================================

    function initPriceForm() {

        const form = document.getElementById("priceForecastForm");

        if (!form || initializedForms.has(form)) {
            return;
        }

        const fields = [
            "commodity",
            "district",
            "market",
            "variety",
            "grade"
        ];

        const elements = fields.map(field =>
            document.getElementById(`id_${field}`)
        );

        if (elements.some(element => !element)) {
            return;
        }

        const status = document.getElementById(
            "priceDropdownStatus"
        );

        const submit = document.getElementById(
            "priceSubmitButton"
        );

        if (!status || !submit) {
            return;
        }

        initializedForms.add(form);

        let controller = null;
        let requestNumber = 0;
        let loading = false;


        // Cancel unfinished requests when leaving the page

        cleanupPriceForm = function () {

            requestNumber++;

            controller?.abort();

            controller = null;

        };


        // Update the submit button

        function updateSubmit() {

            submit.disabled = (

                loading ||

                elements.some(element => !element.value)

            );

        }


        // Reset dependent dropdowns

        function resetSelect(index) {

            elements[index].replaceChildren(

                new Option(
                    `Choose ${fields[index]}`,
                    ""
                )

            );

            elements[index].disabled = true;

        }


        // Load the next dropdown options

        async function loadNext(index) {

            if (controller) {
                controller.abort();
            }

            const currentRequest = ++requestNumber;

            for (
                let i = index + 1;
                i < elements.length;
                i++
            ) {

                resetSelect(i);

            }

            loading = false;

            status.textContent = "";

            updateSubmit();

            if (!elements[index].value) {
                return;
            }

            const nextIndex = index + 1;

            if (nextIndex >= elements.length) {
                return;
            }

            controller = new AbortController();

            const params = new URLSearchParams();

            params.set("field", fields[nextIndex]);

            for (let i = 0; i < nextIndex; i++) {

                params.set(
                    fields[i],
                    elements[i].value
                );

            }

            loading = true;

            status.textContent =
                "Loading available options...";

            updateSubmit();

            try {

                const response = await fetch(

                    `${form.dataset.choicesUrl}?${params}`,

                    {
                        signal: controller.signal,
                        credentials: "same-origin"
                    }

                );

                if (!response.ok) {

                    throw new Error(
                        "Unable to load options."
                    );

                }

                const data = await response.json();

                if (
                    currentRequest !== requestNumber ||
                    !form.isConnected
                ) {

                    return;

                }

                if (!Array.isArray(data.choices)) {

                    throw new Error(
                        "Invalid choices response."
                    );

                }

                data.choices.forEach(item => {

                    elements[nextIndex].add(

                        new Option(
                            item.label,
                            item.value
                        )

                    );

                });

                elements[nextIndex].disabled =
                    !data.choices.length;

                status.textContent = data.choices.length

                    ? ""

                    : "No options available for this selection.";

            } catch (error) {

                if (
                    error.name !== "AbortError" &&
                    currentRequest === requestNumber &&
                    form.isConnected
                ) {

                    status.textContent =
                        "Unable to load options. Select the previous field again.";

                }

            } finally {

                if (
                    currentRequest === requestNumber &&
                    form.isConnected
                ) {

                    loading = false;

                    updateSubmit();

                }

            }

        }


        // Initialize dropdown events

        elements.forEach((element, index) => {

            if (index > 0) {

                element.disabled = (

                    elements.slice(0, index).some(
                        previous => !previous.value
                    ) ||

                    element.options.length <= 1

                );

            }

            element.addEventListener(

                "change",

                () => loadNext(index)

            );

        });


        // Validate before submission

        form.addEventListener("submit", function (event) {

            if (

                loading ||

                elements.some(element => !element.value)

            ) {

                event.preventDefault();

                status.textContent =
                    "Complete all market selections.";

            }

        });

        updateSubmit();

    }


    // ==================================================
    // HISTORICAL PRICE CHART
    // ==================================================

    function initPriceChart() {

        const canvas = document.getElementById(
            "historicalPriceChart"
        );

        const source = document.getElementById(
            "historical-price-data"
        );

        if (

            !canvas ||

            !source ||

            initializedCharts.has(canvas)

        ) {

            return;

        }

        let rawData;

        try {

            rawData = JSON.parse(source.textContent);

        } catch (error) {

            console.warn(
                "Unable to read historical price data.",
                error
            );

            return;

        }

        if (!Array.isArray(rawData)) {
            return;
        }

        const points = rawData

            .map(point => ({

                time: Date.parse(point.date),

                price: Number(point.modal_price)

            }))

            .filter(point =>

                Number.isFinite(point.time) &&

                Number.isFinite(point.price)

            )

            .sort((a, b) => a.time - b.time);

        if (!points.length) {
            return;
        }

        const ctx = canvas.getContext("2d");

        if (!ctx) {
            return;
        }

        initializedCharts.add(canvas);


        // Draw the historical price chart

        function drawChart() {

            if (!canvas.isConnected) {
                return;
            }

            const width = canvas.clientWidth;
            const height = canvas.clientHeight;

            if (!width || !height) {
                return;
            }

            const ratio = window.devicePixelRatio || 1;

            canvas.width =
                Math.round(width * ratio);

            canvas.height =
                Math.round(height * ratio);

            ctx.setTransform(
                ratio, 0, 0, ratio, 0, 0
            );

            ctx.clearRect(
                0, 0, width, height
            );

            const padding = {

                left: 65,
                right: 20,
                top: 20,
                bottom: 40

            };

            const chartWidth =
                width - padding.left - padding.right;

            const chartHeight =
                height - padding.top - padding.bottom;

            if (
                chartWidth <= 0 ||
                chartHeight <= 0
            ) {

                return;

            }

            const prices = points.map(
                point => point.price
            );

            const minimum = Math.min(...prices);

            const maximum = Math.max(...prices);

            const margin = Math.max(

                1,

                (maximum - minimum) * 0.12,

                maximum * 0.01

            );

            const lower = Math.max(
                0,
                minimum - margin
            );

            const upper = maximum + margin;

            const firstTime = points[0].time;

            const lastTime =
                points[points.length - 1].time;

            const duration = lastTime - firstTime;


            // X-axis position

            function x(time) {

                if (!duration) {

                    return padding.left +
                        chartWidth / 2;

                }

                return padding.left +

                    ((time - firstTime) / duration)

                    * chartWidth;

            }


            // Y-axis position

            function y(price) {

                return padding.top +

                    chartHeight -

                    ((price - lower) / (upper - lower))

                    * chartHeight;

            }


            // Horizontal grid lines

            ctx.font = "11px Arial";

            ctx.textAlign = "right";

            ctx.textBaseline = "middle";

            for (let i = 0; i <= 4; i++) {

                const value =
                    lower + (upper - lower) * i / 4;

                const position = y(value);

                ctx.strokeStyle = "#e3eae3";

                ctx.lineWidth = 1;

                ctx.beginPath();

                ctx.moveTo(
                    padding.left,
                    position
                );

                ctx.lineTo(
                    width - padding.right,
                    position
                );

                ctx.stroke();

                ctx.fillStyle = "#68776d";

                ctx.fillText(

                    value.toLocaleString("en-IN", {

                        maximumFractionDigits: 0

                    }),

                    padding.left - 8,

                    position

                );

            }


            // Date labels

            const dateFormatter =
                new Intl.DateTimeFormat(

                    "en-GB",

                    {
                        day: "2-digit",
                        month: "short",
                        year: "2-digit",
                        timeZone: "UTC"
                    }

                );

            const labelCount = duration

                ? (width < 500 ? 2 : 4)

                : 1;

            for (let i = 0; i < labelCount; i++) {

                const time = labelCount === 1

                    ? firstTime

                    : firstTime +

                      duration * i / (labelCount - 1);

                ctx.textAlign = labelCount === 1

                    ? "center"

                    : i === 0

                        ? "left"

                        : i === labelCount - 1

                            ? "right"

                            : "center";

                ctx.fillText(

                    dateFormatter.format(
                        new Date(time)
                    ),

                    x(time),

                    height - 15

                );

            }


            // Historical price line

            ctx.strokeStyle = "#237a43";

            ctx.lineWidth = 2;

            ctx.lineJoin = "round";

            ctx.beginPath();

            points.forEach((point, index) => {

                if (index === 0) {

                    ctx.moveTo(
                        x(point.time),
                        y(point.price)
                    );

                } else {

                    ctx.lineTo(
                        x(point.time),
                        y(point.price)
                    );

                }

            });

            ctx.stroke();


            // Historical price points

            ctx.fillStyle = "#237a43";

            points.forEach(point => {

                ctx.beginPath();

                ctx.arc(

                    x(point.time),

                    y(point.price),

                    points.length > 80 ? 1.5 : 3,

                    0,

                    Math.PI * 2

                );

                ctx.fill();

            });

        }


        // Initial chart drawing

        drawChart();


        // Responsive chart resizing

        let observer = null;

        if (
            typeof ResizeObserver !== "undefined" &&
            canvas.parentElement
        ) {

            observer = new ResizeObserver(
                drawChart
            );

            observer.observe(
                canvas.parentElement
            );

        } else {

            window.addEventListener(
                "resize",
                drawChart
            );

        }


        // Clean up when leaving the page

        cleanupPriceChart = function () {

            observer?.disconnect();

            window.removeEventListener(
                "resize",
                drawChart
            );

        };

    }


    // ==================================================
    // FORECAST DELETE CONFIRMATION
    // ==================================================

    function initPriceDeleteForms() {

        document.querySelectorAll(".price-delete-form")

            .forEach(function (form) {

                if (initializedDeleteForms.has(form)) {

                    return;

                }

                initializedDeleteForms.add(form);

                form.addEventListener(

                    "submit",

                    function (event) {

                        const confirmed = window.confirm(

                            "Are you sure you want to delete this forecast?"

                        );

                        if (!confirmed) {

                            event.preventDefault();

                        }

                    }

                );

            });

    }


    // ==================================================
    // INITIALIZE PRICE FORECASTING
    // ==================================================

    function initPriceForecasting() {

        initPriceForm();

        initPriceChart();

        initPriceDeleteForms();

    }


    // ==================================================
    // NORMAL PAGE LOAD
    // ==================================================

    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initPriceForecasting,

            { once: true }

        );

    } else {

        initPriceForecasting();

    }


    // ==================================================
    // PARTIAL PAGE NAVIGATION
    // ==================================================

    document.addEventListener(

        "agrisetu:page-load",

        initPriceForecasting

    );


    // ==================================================
    // PAGE CLEANUP
    // ==================================================

    document.addEventListener(

        "agrisetu:page-unload",

        function () {

            cleanupPriceForm?.();

            cleanupPriceChart?.();

            cleanupPriceForm = null;

            cleanupPriceChart = null;

        }

    );

})();