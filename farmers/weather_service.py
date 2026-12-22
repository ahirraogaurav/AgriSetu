import hashlib
import math
import unicodedata
from datetime import date
import httpx

from django.conf import settings
from django.core.cache import cache


GEOCODING_URL = (
    "https://geocoding-api.open-meteo.com/v1/search"
)

WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast"
)


def normalize_location(value):

    value = unicodedata.normalize(
        "NFKD",
        value
    )

    value = "".join(
        character
        for character in value
        if not unicodedata.combining(character)
    )

    return (
        value.strip()
        .casefold()
        .removesuffix(" district")
        .strip()
    )


def weather_cache_key(prefix, *values):

    raw = "|".join(
        str(value) for value in values
    )

    digest = hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()

    return f"farm_weather:{prefix}:{digest}"


def request_weather_json(url, params):

    response = httpx.get(
        url,
        params=params,
        timeout=settings.FARM_WEATHER_TIMEOUT,
        follow_redirects=False
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Invalid service response.")

    if data.get("error"):
        raise ValueError("Weather service error.")

    return data


def find_district_location(state, district):

    state_key = normalize_location(state)

    district_key = normalize_location(district)

    cache_key = weather_cache_key(
        "location",
        state_key,
        district_key
    )

    cached = cache.get(cache_key)

    if cached is not None:
        return cached or None

    data = request_weather_json(
        GEOCODING_URL,
        {
            "name": district,
            "countryCode": "IN",
            "count": 50,
            "language": "en",
            "format": "json"
        }
    )

    candidates = []

    for result in data.get("results", []):

        if result.get("country_code") != "IN":
            continue

        result_state = normalize_location(
            result.get("admin1", "")
        )

        result_district = normalize_location(
            result.get("admin2", "")
        )

        result_name = normalize_location(
            result.get("name", "")
        )

        if result_state != state_key:
            continue

        if result_district != district_key:

            if not (
                result_name == district_key
                and result.get("feature_code") == "ADM2"
            ):
                continue

        latitude = float(result["latitude"])

        longitude = float(result["longitude"])

        if not (
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            continue

        priority = (
            0 if result_name == district_key else 1,
            0 if result.get("feature_code") == "ADM2" else 1
        )

        candidates.append(
            (
                priority,
                {
                    "name": result["name"],
                    "district": district,
                    "state": state,
                    "latitude": latitude,
                    "longitude": longitude
                }
            )
        )

    if not candidates:

        cache.set(cache_key, {}, 3600)

        return None

    candidates.sort(
        key=lambda item: item[0]
    )

    location = candidates[0][1]

    cache.set(
        cache_key,
        location,
        settings.FARM_WEATHER_LOCATION_CACHE_SECONDS
    )

    return location


def describe_weather(code):

    if code == 0:
        return "Clear"

    if code == 1:
        return "Mostly clear"

    if code == 2:
        return "Partly cloudy"

    if code == 3:
        return "Cloudy"

    if code in (45, 48):
        return "Fog"

    if code in (51, 53, 55, 56, 57):
        return "Drizzle"

    if code in (61, 63, 65, 66, 67):
        return "Rain"

    if code in (71, 73, 75, 77, 85, 86):
        return "Snow"

    if code in (80, 81, 82):
        return "Rain showers"

    if code in (95, 96, 97, 99):
        return "Thunderstorm"

    return "Conditions unavailable"


def numeric_value(value):

    if isinstance(value, bool):
        return None

    if not isinstance(value, (int, float)):
        return None

    if not math.isfinite(value):
        return None

    return value

def parse_daily_forecast(data):

    daily = data.get("daily", {})

    if not isinstance(daily, dict):
        return []

    dates = daily.get("time", [])

    if not isinstance(dates, list):
        return []

    def get_value(field, index):

        values = daily.get(field, [])

        if not isinstance(values, list):
            return None

        if index >= len(values):
            return None

        return numeric_value(values[index])

    forecast = []

    for index, raw_date in enumerate(dates[:7]):

        try:

            forecast_date = date.fromisoformat(raw_date)

        except (ValueError, TypeError):

            continue

        code = get_value("weather_code", index)

        forecast.append({

            "date": forecast_date.isoformat(),

            "day": forecast_date.strftime("%a"),

            "display_date": forecast_date.strftime("%d %b"),

            "maximum_temperature": get_value(
                "temperature_2m_max",
                index
            ),

            "minimum_temperature": get_value(
                "temperature_2m_min",
                index
            ),

            "precipitation_probability": get_value(
                "precipitation_probability_max",
                index
            ),

            "precipitation": get_value(
                "precipitation_sum",
                index
            ),

            "maximum_wind_speed": get_value(
                "wind_speed_10m_max",
                index
            ),

            "weather_code": code,

            "description": describe_weather(code)

        })

    return forecast
def get_current_weather(state, district):

    if not settings.FARM_WEATHER_ENABLED:

        return {
            "status": "disabled"
        }

    state = (state or "").strip()

    district = (district or "").strip()

    if not state or not district:

        return {
            "status": "missing_location"
        }

    cache_key = weather_cache_key(
        "current_v2",
        normalize_location(state),
        normalize_location(district)
    )

    cached = cache.get(cache_key)

    if cached is not None:
        return cached

    try:

        location = find_district_location(
            state,
            district
        )

        if location is None:

            result = {
                "status": "location_not_found"
            }

            cache.set(cache_key, result, 3600)

            return result

        data = request_weather_json(
            WEATHER_URL,
            {
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "precipitation,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "temperature_unit": "celsius",
                "wind_speed_unit": "kmh",
                "precipitation_unit": "mm",
                "timezone": "Asia/Kolkata",
                "forecast_days": 7,

                "daily": (
                    "weather_code,"
                    "temperature_2m_max,"
                    "temperature_2m_min,"
                    "precipitation_probability_max,"
                    "precipitation_sum,"
                    "wind_speed_10m_max"
                )
            }
        )

        current = data["current"]

        temperature = numeric_value(
            current.get("temperature_2m")
        )

        if temperature is None:
            raise ValueError("Temperature unavailable.")

        result = {
            "status": "success",

            "location": location["name"],

            "district": location["district"],

            "state": location["state"],

            "temperature": temperature,

            "humidity": numeric_value(
                current.get("relative_humidity_2m")
            ),

            "feels_like": numeric_value(
                current.get("apparent_temperature")
            ),

            "precipitation": numeric_value(
                current.get("precipitation")
            ),

            "precipitation_interval_seconds": current.get(
                "interval"
            ),

            "wind_speed": numeric_value(
                current.get("wind_speed_10m")
            ),

            "weather_code": numeric_value(
                current.get("weather_code")
            ),

            "description": describe_weather(
                current.get("weather_code")
            ),

            "weather_time": current.get("time"),

            "timezone": "Asia/Kolkata",

            "source": "Open-Meteo",

            "forecast": parse_daily_forecast(data)

        }

        cache.set(
            cache_key,
            result,
            settings.FARM_WEATHER_CACHE_SECONDS
        )

        return result

    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError,
        OverflowError
    ):

        result = {
            "status": "unavailable"
        }

        cache.set(cache_key, result, 60)

        return result