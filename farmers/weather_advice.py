def build_weather_advice(forecast):

    advice = []

    categories = set()

    if not isinstance(forecast, list):
        return advice

    for day in forecast[:2]:

        if not isinstance(day, dict):
            continue

        day_label = day.get("display_date", "Upcoming day")

        rain_probability = day.get(
            "precipitation_probability"
        )

        maximum_temperature = day.get(
            "maximum_temperature"
        )

        wind_speed = day.get(
            "maximum_wind_speed"
        )

        weather_code = day.get(
            "weather_code"
        )

        if (
            weather_code in (95, 96, 97, 99)
            and "thunderstorm" not in categories
        ):

            advice.append({

                "category": "thunderstorm",

                "title": "Thunderstorm forecast",

                "message": (
                    f"Thunderstorms are forecast for "
                    f"{day_label}. Check official IMD "
                    "warnings before outdoor activities."
                )

            })

            categories.add("thunderstorm")

        if (
            rain_probability is not None
            and rain_probability >= 60
            and "rain" not in categories
        ):

            advice.append({

                "category": "rain",

                "title": "Rain possibility",

                "message": (
                    f"The maximum hourly precipitation "
                    f"chance on {day_label} is "
                    f"{rain_probability:g}%. Review your "
                    "irrigation plans using actual soil moisture "
                    "and updated weather information."
                )

            })

            categories.add("rain")

        if (
            maximum_temperature is not None
            and maximum_temperature >= 35
            and "temperature" not in categories
        ):

            advice.append({

                "category": "temperature",

                "title": "High temperature forecast",

                "message": (
                    f"A maximum temperature of "
                    f"{maximum_temperature:g}°C is forecast "
                    f"for {day_label}. Review crop-specific "
                    "heat tolerance and soil moisture."
                )

            })

            categories.add("temperature")

        if (
            wind_speed is not None
            and wind_speed >= 25
            and "wind" not in categories
        ):

            advice.append({

                "category": "wind",

                "title": "Wind conditions",

                "message": (
                    f"Maximum wind speed may reach "
                    f"{wind_speed:g} km/h on {day_label}. "
                    "Review scheduled outdoor field activities."
                )

            })

            categories.add("wind")

    return advice