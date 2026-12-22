(function () {

    const initializedPages = new WeakSet();

    let cleanupIrrigation = null;

    function initIrrigation() {

        const page = document.querySelector(".irrigation-page");

        if (!page || initializedPages.has(page)) {

            return;

        }

        initializedPages.add(page);
        function readJSON(id, fallback) {

            const element = document.getElementById(id);

            if (!element) {

                return fallback;

            }

            try {

                return JSON.parse(element.textContent);

            } catch (error) {

                console.error("Unable to read irrigation data:", error);

                return fallback;

            }

        }


        const cropParameters = readJSON(
            "irrigation-crop-parameters",
            {}
        );

        const soilParameters = readJSON(
            "irrigation-soil-parameters",
            {}
        );


        // Soils

        const soilSelect = document.getElementById("id_soil_type");

        const fcInput = document.getElementById("id_field_capacity");

        const wpInput = document.getElementById("id_wilting_point");

        const soilReference = document.getElementById("soilReference");


        function updateSoil() {

            if (!soilSelect) {

                return;

            }

            const custom = soilSelect.value === "custom";


            ["field_capacity", "wilting_point"].forEach(function (name) {

                const wrapper = document.querySelector(
                    `[data-field="${name}"]`
                );

                if (wrapper) {

                    wrapper.hidden = !custom;

                }

            });


            if (fcInput) {

                fcInput.required = custom;

            }

            if (wpInput) {

                wpInput.required = custom;

            }


            if (soilReference) {

                if (custom) {

                    soilReference.textContent =
                        "Using user-provided measured properties";

                } else {

                    const soil = soilParameters[soilSelect.value];

                    if (soil) {

                        soilReference.textContent =

                            `FC: ${(soil.field_capacity * 100).toFixed(1)}% | ` +

                            `WP: ${(soil.wilting_point * 100).toFixed(1)}%`;

                    }

                }

            }

        }


        if (soilSelect) {

            soilSelect.addEventListener("change", updateSoil);

            updateSoil();

        }


        // Crop reference parameters

        const cropSelect = document.getElementById("id_crop");

        const cropReference = document.getElementById("cropReference");


        function updateCropReference() {

            if (!cropSelect || !cropReference) {

                return;

            }

            const crop = cropParameters[cropSelect.value];

            if (crop) {

                cropReference.textContent =

                    `Reference maximum root depth: ${crop.maximum_root_depth} m. ` +

                    "Verify growth stages and root depth for your selected crop.";

            }

        }


        if (cropSelect) {

            cropSelect.addEventListener("change", updateCropReference);

            updateCropReference();

        }


        // Growth stage duration and season end

        const stages = [

            ["id_initial_days", "initialStageBar"],

            ["id_development_days", "developmentStageBar"],

            ["id_mid_days", "midStageBar"],

            ["id_late_days", "lateStageBar"]

        ];


        function updateSeason() {

            const totalLabel = document.getElementById(
                "totalSeasonDays"
            );

            const endLabel = document.getElementById(
                "seasonEndDate"
            );

            const dateInput = document.getElementById(
                "id_planting_date"
            );


            if (!totalLabel || !endLabel || !dateInput) {

                return;

            }


            const values = stages.map(function (stage) {

                const input = document.getElementById(stage[0]);

                if (!input || input.value === "") {

                    return 0;

                }

                const value = Number(input.value);

                return Number.isFinite(value) && value > 0

                    ? value

                    : 0;

            });


            const total = values.reduce(
                (sum, value) => sum + value,
                0
            );


            totalLabel.textContent = `${total} days`;


            stages.forEach(function (stage, index) {

                const bar = document.getElementById(stage[1]);

                if (bar) {

                    bar.style.flex = String(values[index]);

                    bar.textContent = `${values[index]}d`;

                }

            });


            if (dateInput.value && total > 0) {

                const date = new Date(
                    `${dateInput.value}T00:00:00Z`
                );

                date.setUTCDate(
                    date.getUTCDate() + total - 1
                );

                endLabel.textContent = date.toLocaleDateString(

                    "en-IN",

                    {

                        day: "numeric",

                        month: "short",

                        year: "numeric",

                        timeZone: "UTC"

                    }

                );

            } else {

                endLabel.textContent = "--";

            }

        }


        stages.forEach(function (stage) {

            const input = document.getElementById(stage[0]);

            if (input) {

                input.addEventListener("input", updateSeason);

            }

        });


        const plantingDate = document.getElementById(
            "id_planting_date"
        );

        if (plantingDate) {

            plantingDate.addEventListener(
                "change",
                updateSeason
            );

            updateSeason();

        }


        // Restore history filter selections

        page.querySelectorAll("select[data-selected]")
            .forEach(function (select) {

                select.value = select.dataset.selected;

            });


        // Delete confirmation

        page.querySelectorAll(".irrigation-delete-form")
            .forEach(function (form) {

                form.addEventListener("submit", function (event) {

                    if (!confirm("Delete this irrigation plan?")) {

                        event.preventDefault();

                    }

                });

            });


        // Historical irrigation charts

        const dailyData = readJSON(
            "irrigation-daily-data",
            []
        );

        const capacity = readJSON(
            "irrigation-capacity",
            0
        );


        function drawChart(canvasId, series, unit) {

            const canvas = document.getElementById(canvasId);

            if (!canvas || !dailyData.length) {

                return;

            }

            const rect = canvas.getBoundingClientRect();

            if (rect.width < 80 || rect.height < 80) {

                return;

            }

            const ratio = window.devicePixelRatio || 1;

            canvas.width = Math.round(rect.width * ratio);

            canvas.height = Math.round(rect.height * ratio);

            const ctx = canvas.getContext("2d");

            ctx.scale(ratio, ratio);


            const width = rect.width;

            const height = rect.height;

            const left = 66;

            const top = 15;

            const bottom = 36;

            const chartWidth = width - left - 15;

            const chartHeight = height - top - bottom;


            const allValues = series.flatMap(

                item => dailyData.map(

                    row => item.value(row)

                )

            ).filter(Number.isFinite);


            const maximum = Math.max(
                1,
                ...allValues
            ) * 1.10;


            function y(value) {

                return top + chartHeight -

                    (value / maximum) * chartHeight;

            }


            const step = chartWidth / dailyData.length;


            // Horizontal grid and axis values

            ctx.font = "11px sans-serif";

            ctx.fillStyle = "#68776e";

            ctx.textAlign = "right";

            for (let i = 0; i <= 4; i++) {

                const value = maximum * i / 4;

                const position = y(value);

                ctx.strokeStyle = "#e1e9e3";

                ctx.beginPath();

                ctx.moveTo(left, position);

                ctx.lineTo(width - 15, position);

                ctx.stroke();

                ctx.fillText(

                    `${Math.round(value).toLocaleString()} ${unit}`,

                    left - 6,

                    position + 3

                );

            }


            // Draw chart series

            series.forEach(function (item) {

                ctx.fillStyle = item.color;

                ctx.strokeStyle = item.color;

                ctx.lineWidth = 1.8;


                if (item.type === "bar") {

                    dailyData.forEach(function (row, index) {

                        const value = item.value(row);

                        const barHeight = (
                            value / maximum
                        ) * chartHeight;

                        ctx.fillRect(

                            left + index * step,

                            y(value),

                            Math.max(0.5, step * 0.8),

                            barHeight

                        );

                    });

                } else {

                    ctx.beginPath();


                    ctx.setLineDash(

                        item.dashed

                            ? [5, 4]

                            : []

                    );


                    dailyData.forEach(function (row, index) {

                        const x = left + index * step + step / 2;

                        const position = y(
                            item.value(row)
                        );

                        if (index === 0) {

                            ctx.moveTo(x, position);

                        } else {

                            ctx.lineTo(x, position);

                        }

                    });


                    ctx.stroke();

                    ctx.setLineDash([]);

                }

            });


            // Date labels

            ctx.fillStyle = "#68776e";

            ctx.textAlign = "center";


            const indices = [

                0,

                Math.floor(dailyData.length / 2),

                dailyData.length - 1

            ];


            [...new Set(indices)].forEach(function (index) {

                const date = dailyData[index].date;

                const x = left + index * step + step / 2;

                const labelX = Math.max(

                    left + 25,

                    Math.min(width - 36, x)

                );


                ctx.fillText(

                    date.substring(5),

                    labelX,

                    height - 12

                );

            });

        }


        function drawAllCharts() {
            if (!page.isConnected) {

                return;

            }

            drawChart(

                "irrigationWaterChart",

                [

                    {

                        type: "bar",

                        color: "#3986ba",

                        value: row => row.water_required_litres

                    },

                    {

                        type: "line",

                        dashed: true,

                        color: "#cf5555",

                        value: () => capacity

                    }

                ],

                "L"

            );


            drawChart(

                "irrigationSoilChart",

                [

                    {

                        type: "line",

                        color: "#237a43",

                        value: row => row.soil_depletion_mm

                    },

                    {

                        type: "line",

                        dashed: true,

                        color: "#cf5555",

                        value: row => row.raw_mm

                    }

                ],

                "mm"

            );

        }


        if (dailyData.length) {

            drawAllCharts();

            window.addEventListener(
                "resize",
                drawAllCharts
            );

            let observer = null;

            if ("ResizeObserver" in window) {

                observer = new ResizeObserver(
                    drawAllCharts
                );

                page.querySelectorAll(".irrigation-chart")

                    .forEach(canvas => observer.observe(canvas));

            }

            cleanupIrrigation = function () {

                observer?.disconnect();

                window.removeEventListener(
                    "resize",
                    drawAllCharts
                );

            };

        }

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initIrrigation,
            { once: true }
        );

    } else {

        initIrrigation();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initIrrigation
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            cleanupIrrigation?.();

            cleanupIrrigation = null;

        }
    );

})();