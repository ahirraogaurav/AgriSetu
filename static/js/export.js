(function () {

    const initializedCharts = new WeakSet();

    const initializedForms = new WeakSet();

    let cleanupExportChart = null;

    function initExportChart() {
        const canvas = document.getElementById("exportHistoryChart");

        const source = document.getElementById("export-history-data");

        const period = document.getElementById("exportChartPeriod");

        if (
            !canvas ||
            !source ||
            !period ||
            initializedCharts.has(canvas)
        ) {

            return;

        }

        initializedCharts.add(canvas);

        const allRecords = JSON.parse(source.textContent)

            .map(row => ({

                year: Number(row.year),

                quantity: Number(row.export_quantity_tonnes)

            }))

            .filter(row =>

                Number.isFinite(row.year) &&

                Number.isFinite(row.quantity) &&

                row.quantity >= 0

            )

            .sort((a, b) => a.year - b.year);

        if (!allRecords.length) return;

        const ctx = canvas.getContext("2d");

        const formatter = new Intl.NumberFormat("en-IN", {

            notation: "compact",

            maximumFractionDigits: 1

        });

        function drawChart() {
            if (!canvas.isConnected) {

                return;

            }

            const records = period.value === "all"

                ? allRecords

                : allRecords.slice(-Number(period.value));

            if (!records.length) return;

            const width = canvas.clientWidth;

            const height = canvas.clientHeight;

            if (!width || !height) return;

            const ratio = window.devicePixelRatio || 1;

            canvas.width = Math.round(width * ratio);

            canvas.height = Math.round(height * ratio);

            ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

            ctx.clearRect(0, 0, width, height);

            const padding = {

                left: 65,

                right: 20,

                top: 25,

                bottom: 40

            };

            const chartWidth =

                width - padding.left - padding.right;

            const chartHeight =

                height - padding.top - padding.bottom;

            if (chartWidth <= 0 || chartHeight <= 0) return;

            const firstYear = records[0].year;

            const lastYear = records[records.length - 1].year;

            const maximum = Math.max(

                ...records.map(row => row.quantity),

                1

            ) * 1.10;

            function x(year) {

                if (firstYear === lastYear) {

                    return padding.left + chartWidth / 2;

                }

                return padding.left +

                    ((year - firstYear) /

                        (lastYear - firstYear)) * chartWidth;

            }

            function y(quantity) {

                return padding.top + chartHeight -

                    (quantity / maximum) * chartHeight;

            }

            ctx.font = "11px Arial";

            ctx.textAlign = "right";

            ctx.textBaseline = "middle";

            for (let i = 0; i <= 4; i++) {

                const value = maximum * i / 4;

                const position = y(value);

                ctx.strokeStyle = "#e3ebe5";

                ctx.lineWidth = 1;

                ctx.beginPath();

                ctx.moveTo(padding.left, position);

                ctx.lineTo(width - padding.right, position);

                ctx.stroke();

                ctx.fillStyle = "#68776d";

                ctx.fillText(

                    formatter.format(value),

                    padding.left - 8,

                    position

                );

            }

            const tickCount = Math.min(

                records.length,

                width < 500 ? 4 : 6

            );

            for (let i = 0; i < tickCount; i++) {

                const index = tickCount === 1

                    ? 0

                    : Math.round(

                        i * (records.length - 1)

                        / (tickCount - 1)

                    );

                const year = records[index].year;

                ctx.textAlign = tickCount === 1

                    ? "center"

                    : i === 0

                        ? "left"

                        : i === tickCount - 1

                            ? "right"

                            : "center";

                ctx.fillText(

                    String(year),

                    x(year),

                    height - 15

                );

            }

            ctx.beginPath();

            ctx.strokeStyle = "#237a43";

            ctx.lineWidth = 2.5;

            ctx.lineJoin = "round";

            records.forEach((row, index) => {

                if (index === 0) {

                    ctx.moveTo(

                        x(row.year),

                        y(row.quantity)

                    );

                } else {

                    ctx.lineTo(

                        x(row.year),

                        y(row.quantity)

                    );

                }

            });

            ctx.stroke();

            ctx.fillStyle = "#237a43";

            records.forEach(row => {

                ctx.beginPath();

                ctx.arc(

                    x(row.year),

                    y(row.quantity),

                    records.length > 30 ? 2 : 3.5,

                    0,

                    Math.PI * 2

                );

                ctx.fill();

            });

        }

        period.addEventListener("change", drawChart);

        drawChart();

        let observer = null;

        if (typeof ResizeObserver !== "undefined") {

            observer = new ResizeObserver(drawChart);

            observer.observe(canvas.parentElement);

        } else {

            window.addEventListener("resize", drawChart);

        }

        cleanupExportChart = function () {

            observer?.disconnect();

            window.removeEventListener("resize", drawChart);

            period.removeEventListener("change", drawChart);

        };

    }

    function initExportDeleteForms() {

        document.querySelectorAll(".export-delete-form")

            .forEach(function (form) {

                if (initializedForms.has(form)) {

                    return;

                }

                initializedForms.add(form);

                form.addEventListener("submit", function (event) {

                    if (!window.confirm(
                        "Are you sure you want to delete this export forecast?"
                    )) {

                        event.preventDefault();

                    }

                });

            });

    }

    function initExportForecasting() {

        initExportChart();

        initExportDeleteForms();

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initExportForecasting,
            { once: true }
        );

    } else {

        initExportForecasting();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initExportForecasting
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            cleanupExportChart?.();

            cleanupExportChart = null;

        }
    );

})();