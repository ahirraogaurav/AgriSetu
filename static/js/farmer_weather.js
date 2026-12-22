(function () {

    const initializedContainers = new WeakSet();

    let activeWeatherController = null;

    async function initFarmerWeather() {

        const container = document.getElementById("farmerWeather");

        if (!container || initializedContainers.has(container)) {

            return;

        }

        initializedContainers.add(container);

        const status = document.getElementById("weatherStatus");

        const details = document.getElementById("weatherDetails");

        function setText(id, value) {

            document.getElementById(id).textContent = value;

        }

        function formatValue(value, unit) {

            if (typeof value !== "number" || !Number.isFinite(value)) {
                return "Unavailable";
            }

            return `${value}${unit}`;

        }
        const forecastContainer =
            document.getElementById("weatherForecast");

        const forecastStatus =
            document.getElementById("forecastStatus");

        function showForecastMessage(message) {

            if (forecastStatus) {

                forecastStatus.hidden = false;

                forecastStatus.textContent = message;

            }

        }

        function forecastIcon(code) {

            if (code === 0 || code === 1) {
                return "bi-sun";
            }

            if (code === 2) {
                return "bi-cloud-sun";
            }

            if (code === 95 || code === 96 ||
                code === 97 || code === 99) {

                return "bi-cloud-lightning-rain";

            }

            if (
                [51, 53, 55, 56, 57, 61, 63, 65,
                    66, 67, 80, 81, 82].includes(code)
            ) {

                return "bi-cloud-rain";

            }

            if ([71, 73, 75, 77, 85, 86].includes(code)) {

                return "bi-cloud-snow";

            }

            if ([45, 48].includes(code)) {

                return "bi-cloud-fog2";

            }

            if (code === 3) {

                return "bi-cloud";

            }

            return "bi-question-circle";

        }

        function addForecastText(parent, className, value) {

            const element = document.createElement("div");

            element.className = className;

            element.textContent = value;

            parent.appendChild(element);

        }

        function renderForecast(forecast) {

            if (!forecastContainer || !forecastStatus) {

                return;

            }

            if (!Array.isArray(forecast) || !forecast.length) {

                showForecastMessage("Forecast unavailable.");

                return;

            }

            forecastContainer.replaceChildren();

            forecast.slice(0, 7).forEach(function (day) {

                const card = document.createElement("article");

                card.className = "weather-day-card";

                addForecastText(
                    card,
                    "forecast-day",
                    day.day
                );

                addForecastText(
                    card,
                    "forecast-date",
                    day.display_date
                );

                const icon = document.createElement("i");

                icon.className =
                    "bi forecast-icon " +
                    forecastIcon(day.weather_code);

                icon.setAttribute("aria-hidden", "true");

                card.appendChild(icon);

                addForecastText(
                    card,
                    "forecast-description",
                    day.description
                );

                addForecastText(
                    card,
                    "forecast-temperature",
                    formatValue(day.maximum_temperature, "°") +
                    " / " +
                    formatValue(day.minimum_temperature, "°")
                );

                addForecastText(
                    card,
                    "forecast-extra",
                    "Chance: " +
                    formatValue(day.precipitation_probability, "%")
                );

                addForecastText(
                    card,
                    "forecast-extra",
                    formatValue(day.precipitation, " mm")
                );

                addForecastText(
                    card,
                    "forecast-extra",
                    "Wind: " +
                    formatValue(day.maximum_wind_speed, " km/h")
                );

                forecastContainer.appendChild(card);

            });

            forecastStatus.hidden = true;

            forecastContainer.hidden = false;

        }

        const controller = new AbortController();

        activeWeatherController = controller;
        function renderWeatherAdvice(notes) {

            const section =
                document.getElementById("weatherAdviceSection");

            const list =
                document.getElementById("weatherAdviceList");

            if (!section || !list) {
                return;
            }

            list.replaceChildren();

            if (!Array.isArray(notes) || !notes.length) {

                section.hidden = true;

                return;

            }

            const icons = {

                thunderstorm: "bi-cloud-lightning-rain",

                rain: "bi-cloud-rain",

                temperature: "bi-thermometer-sun",

                wind: "bi-wind"

            };

            notes.forEach(function (note) {

                const item = document.createElement("div");

                item.className = "weather-advice-item";

                const icon = document.createElement("i");

                icon.className =
                    "bi weather-advice-icon " +
                    (icons[note.category] || "bi-info-circle");

                icon.setAttribute("aria-hidden", "true");

                const content = document.createElement("div");

                const title = document.createElement("strong");

                title.textContent = note.title;

                const message = document.createElement("p");

                message.textContent = note.message;

                content.append(title, message);

                item.append(icon, content);

                list.appendChild(item);

            });

            section.hidden = false;

        }

        const timeout = setTimeout(function () {
            controller.abort();
        }, 15000);

        try {

            const response = await fetch(
                container.dataset.weatherUrl,
                {
                    credentials: "same-origin",
                    cache: "no-store",
                    signal: controller.signal
                }
            );

            if (!response.ok || response.redirected) {

                throw new Error("Weather request failed.");

            }

            const data = await response.json();
            if (!container.isConnected) {

                return;

            }

            if (data.status !== "success") {

                const messages = {

                    disabled:
                        "Weather service is currently disabled.",

                    missing_location:
                        "Please update your farm location.",

                    location_not_found:
                        "Weather location could not be matched. Check your state and district.",

                    unavailable:
                        "Weather service is temporarily unavailable."

                };

                status.textContent =
                    messages[data.status] ||
                    "Weather information unavailable.";
                showForecastMessage(
                    "Weather forecast unavailable."
                );

                return;

            }

            setText(
                "weatherTemperature",
                formatValue(data.temperature, "°C")
            );

            setText(
                "weatherDescription",
                data.description
            );

            setText(
                "weatherFeelsLike",
                formatValue(data.feels_like, "°C")
            );

            setText(
                "weatherHumidity",
                formatValue(data.humidity, "%")
            );

            setText(
                "weatherWind",
                formatValue(data.wind_speed, " km/h")
            );

            setText(
                "weatherPrecipitation",
                formatValue(data.precipitation, " mm")
            );

            if (
                typeof data.precipitation_interval_seconds === "number" &&
                data.precipitation_interval_seconds > 0 &&
                data.precipitation_interval_seconds % 60 === 0
            ) {

                const minutes =
                    data.precipitation_interval_seconds / 60;

                setText(
                    "weatherPrecipitationLabel",
                    `Precipitation (${minutes} min)`
                );

            }

            setText(
                "weatherTime",
                data.weather_time
                    ? "Data time: " +
                    data.weather_time.replace("T", " ") +
                    " IST"
                    : "Data time unavailable"
            );

            setText(
                "weatherLocation",
                "Approximate conditions near " +
                data.location
            );

            status.hidden = true;

            details.hidden = false;
            renderForecast(data.forecast);
            renderWeatherAdvice(data.planning_notes);

        } catch (error) {

            status.textContent =
                "Unable to load weather. Please try again later.";
            showForecastMessage(
                "Unable to load the forecast."
            );
            if (!container.isConnected) {

                return;

            }

            } finally {

        clearTimeout(timeout);

        if (activeWeatherController === controller) {

            activeWeatherController = null;

        }

    }

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initFarmerWeather,
            { once: true }
        );

    } else {

        initFarmerWeather();

    }

    document.addEventListener(
        "agrisetu:page-load",
        initFarmerWeather
    );

    document.addEventListener(
        "agrisetu:page-unload",
        function () {

            activeWeatherController?.abort();

        }
    );

})();