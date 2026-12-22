(function () {

    const initializedPages = new WeakSet();

    function initSoilClassification() {

        const page = document.querySelector(".soil-page");

        if (!page || initializedPages.has(page)) {

            return;

        }

        initializedPages.add(page);

    const sandInput = document.getElementById("sandInput");

    const siltInput = document.getElementById("siltInput");

    const clayInput = document.getElementById("clayInput");

    const totalLabel = document.getElementById("soilTotal");

    const statusLabel = document.getElementById("soilValidation");

    const message = document.getElementById("soilMessage");

    const submitButton = document.getElementById("soilSubmit");

    const triangle = document.querySelector("[data-soil-triangle]");


    // Triangle vertices

    const vertices = {

        sand: { x: 36, y: 230 },

        silt: { x: 304, y: 230 },

        clay: { x: 170, y: 30 }

    };


    function initializeTriangle() {

        if (!triangle) {

            return;

        }

        const grid = triangle.querySelector("[data-soil-grid]");

        if (!grid) {

            return;

        }


        function interpolate(a, b, t) {

            return {

                x: a.x + (b.x - a.x) * t,

                y: a.y + (b.y - a.y) * t

            };

        }


        function addLine(a, b) {

            const line = document.createElementNS(

                "http://www.w3.org/2000/svg",

                "line"

            );

            line.setAttribute("x1", a.x);

            line.setAttribute("y1", a.y);

            line.setAttribute("x2", b.x);

            line.setAttribute("y2", b.y);

            line.setAttribute("class", "soil-grid-line");

            grid.appendChild(line);

        }


        for (let i = 1; i < 10; i++) {

            const t = i / 10;


            addLine(

                interpolate(vertices.sand, vertices.clay, t),

                interpolate(vertices.silt, vertices.clay, t)

            );


            addLine(

                interpolate(vertices.sand, vertices.silt, t),

                interpolate(vertices.clay, vertices.silt, t)

            );


            addLine(

                interpolate(vertices.silt, vertices.sand, t),

                interpolate(vertices.clay, vertices.sand, t)

            );

        }

    }


    initializeTriangle();


    function updatePlot(sand, silt, clay) {

        const total = sand + silt + clay;

        if (!Number.isFinite(total) || total <= 0) {

            return;

        }


        const values = [

            sand / total * 100,

            silt / total * 100,

            clay / total * 100

        ];


        const bars = ["sandBar", "siltBar", "clayBar"];

        const legends = [

            "sandLegend",

            "siltLegend",

            "clayLegend"

        ];


        bars.forEach(function (id, index) {

            const element = document.getElementById(id);

            if (element) {

                element.style.flexBasis = `${values[index]}%`;

            }

        });


        legends.forEach(function (id, index) {

            const element = document.getElementById(id);

            if (element) {

                element.textContent = `${values[index].toFixed(2)}%`;

            }

        });


        if (triangle) {

            const point = triangle.querySelector("[data-soil-point]");


            const x = (

                values[0] * vertices.sand.x +

                values[1] * vertices.silt.x +

                values[2] * vertices.clay.x

            ) / 100;


            const y = (

                values[0] * vertices.sand.y +

                values[1] * vertices.silt.y +

                values[2] * vertices.clay.y

            ) / 100;


            if (point) {

                point.setAttribute("cx", x);

                point.setAttribute("cy", y);

                point.style.display = "";

            }


            triangle.setAttribute(

                "aria-label",

                `Soil composition: sand ${values[0].toFixed(2)}%, ` +

                `silt ${values[1].toFixed(2)}%, ` +

                `clay ${values[2].toFixed(2)}%`

            );

        }

    }


    function clearPlot() {

        ["sandBar", "siltBar", "clayBar"].forEach(function (id) {

            const element = document.getElementById(id);

            if (element) {

                element.style.flexBasis = "0%";

            }

        });


        ["sandLegend", "siltLegend", "clayLegend"].forEach(function (id) {

            const element = document.getElementById(id);

            if (element) {

                element.textContent = "--";

            }

        });


        if (triangle) {

            const point = triangle.querySelector("[data-soil-point]");

            if (point) {

                point.style.display = "none";

            }

        }

    }


    function validateComposition() {

        if (!sandInput || !siltInput || !clayInput) {

            return;

        }


        const fields = [sandInput, siltInput, clayInput];

        const values = fields.map(input => Number(input.value));


        statusLabel.classList.remove(

            "soil-status-valid",

            "soil-status-invalid",

            "soil-status-warning"

        );


        const complete = fields.every(

            input => input.value.trim() !== ""

        );


        if (!complete) {

            totalLabel.textContent = "--";

            statusLabel.textContent = "Enter Measurements";

            message.textContent =

                "Enter all three measured soil percentages.";

            submitButton.disabled = true;

            clearPlot();

            return;

        }


        const valid = values.every(

            value => Number.isFinite(value)

                && value >= 0

                && value <= 100

        );


        if (!valid) {

            totalLabel.textContent = "--";

            statusLabel.textContent = "Invalid Values";

            statusLabel.classList.add("soil-status-invalid");

            message.textContent =

                "Each percentage must be between 0 and 100.";

            submitButton.disabled = true;

            clearPlot();

            return;

        }


        const total = values.reduce(
            (sum, value) => sum + value,
            0
        );


        totalLabel.textContent = `${total.toFixed(2)}%`;


        if (Math.abs(total - 100) > 1) {

            statusLabel.textContent = "Invalid Total";

            statusLabel.classList.add("soil-status-invalid");

            submitButton.disabled = true;

            message.textContent =

                "The sum of sand, silt and clay should be 100%.";

            clearPlot();

            return;

        }


        if (Math.abs(total - 100) > 0.000001) {

            statusLabel.textContent = "Rounding Adjustment";

            statusLabel.classList.add("soil-status-warning");

            message.textContent =

                "The percentages will be normalized to 100%.";

        } else {

            statusLabel.textContent = "Valid Composition";

            statusLabel.classList.add("soil-status-valid");

            message.textContent =

                "Your soil composition is ready for classification.";

        }


        submitButton.disabled = false;


        updatePlot(

            values[0],

            values[1],

            values[2]

        );

    }


    if (sandInput && siltInput && clayInput) {

        [sandInput, siltInput, clayInput].forEach(function (input) {

            input.addEventListener(

                "input",

                validateComposition

            );

        });


        const exampleButton = document.getElementById("soilExample");

        if (exampleButton) {

            exampleButton.addEventListener("click", function () {

                sandInput.value = 40;

                siltInput.value = 40;

                clayInput.value = 20;

                validateComposition();

            });

        }


        const resetButton = document.getElementById("soilReset");

        if (resetButton) {

            resetButton.addEventListener("click", function () {

                sandInput.value = "";

                siltInput.value = "";

                clayInput.value = "";

                validateComposition();

            });

        }


        validateComposition();

    }


    // Display saved composition on result page

    const resultData = document.getElementById(
        "soil-result-composition"
    );


    if (resultData) {

        try {

            const composition = JSON.parse(resultData.textContent);

            const values = Object.fromEntries(

                composition.map(

                    item => [item.name, Number(item.value)]

                )

            );


            updatePlot(

                values.Sand,

                values.Silt,

                values.Clay

            );

        } catch (error) {

            console.error("Unable to display soil composition.", error);

        }

    }


    // Restore history filter

   page.querySelectorAll("select[data-selected]")
        .forEach(function (select) {

            select.value = select.dataset.selected;

        });


    // Delete confirmation

  page.querySelectorAll(".soil-delete-form")
        .forEach(function (form) {

            form.addEventListener("submit", function (event) {

                if (!confirm("Delete this soil classification?")) {

                    event.preventDefault();

                }

            });

        });

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initSoilClassification,
            { once: true }
        );

    } else {

        initSoilClassification();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initSoilClassification
    );

})();