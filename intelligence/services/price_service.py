import json
import sqlite3

from pathlib import Path
from functools import lru_cache
from contextlib import closing
from datetime import date, timedelta

from decimal import (
    Decimal,
    InvalidOperation,
    ROUND_FLOOR,
    ROUND_CEILING
)

from django.conf import settings


PRICE_DIR = (

    settings.BASE_DIR

    / "ml_models"

    / "price_forecasting"

)

CONFIG_PATH = PRICE_DIR / "price_forecast_config.json"

DATABASE_PATH = PRICE_DIR / "market_prices.sqlite3"


SERIES_FIELDS = (

    "commodity",

    "district",

    "market",

    "variety",

    "grade"

)


@lru_cache(maxsize=1)
def load_price_config():

    with open(

        CONFIG_PATH,

        encoding="utf-8"

    ) as file:

        return json.load(file)


def get_connection():

    if not DATABASE_PATH.is_file():

        raise FileNotFoundError(

            "Historical price database not found."

        )

    connection = sqlite3.connect(

        DATABASE_PATH.resolve().as_uri() + "?mode=ro",

        uri=True

    )

    connection.row_factory = sqlite3.Row

    return connection
def get_price_choices(field, **filters):

    if field not in SERIES_FIELDS:

        raise ValueError("Invalid selection field.")

    config = load_price_config()

    if field == "commodity":

        return sorted(config["supported_crops"])

    required_fields = SERIES_FIELDS[

        :SERIES_FIELDS.index(field)

    ]

    conditions = []

    parameters = []

    for column in required_fields:

        value = str(

            filters.get(column, "")

        ).strip().lower()

        if not value:

            return []

        conditions.append(f"{column} = ?")

        parameters.append(value)

    if parameters[0] not in config["supported_crops"]:

        return []

    where_clause = " AND ".join(conditions)

    query = f"""

        SELECT DISTINCT {field}

        FROM historical_prices

        WHERE {where_clause}

        ORDER BY {field}

    """

    with closing(get_connection()) as connection:

        rows = connection.execute(

            query,

            parameters

        ).fetchall()

    return [

        row[field]

        for row in rows

    ]
def normalise_series(series):

    result = {}

    for field in SERIES_FIELDS:

        value = str(

            series.get(field, "")

        ).strip().lower()

        if not value:

            raise ValueError(

                f"{field.title()} is required."

            )

        result[field] = value

    if result["commodity"] not in (

        load_price_config()["supported_crops"]

    ):

        raise ValueError("Unsupported crop.")

    return result


def get_price_history(

    commodity,

    district,

    market,

    variety,

    grade,

    limit=180,

    as_of=None

):

    series = normalise_series({

        "commodity": commodity,

        "district": district,

        "market": market,

        "variety": variety,

        "grade": grade

    })

    limit = max(1, min(int(limit), 1000))

    if as_of is None:

        as_of = load_price_config()[

            "historical_end_date"

        ]

    as_of = date.fromisoformat(

        str(as_of)

    ).isoformat()

    query = """

        SELECT

            arrival_date,

            modal_price

        FROM historical_prices

        WHERE commodity = ?

        AND district = ?

        AND market = ?

        AND variety = ?

        AND grade = ?

        AND arrival_date <= ?

        ORDER BY arrival_date DESC

        LIMIT ?

    """

    parameters = [

        series[field]

        for field in SERIES_FIELDS

    ] + [as_of, limit]

    with closing(get_connection()) as connection:

        rows = connection.execute(

            query,

            parameters

        ).fetchall()

    return [

        {

            "date": row["arrival_date"],

            "modal_price": float(

                row["modal_price"]

            )

        }

        for row in reversed(rows)

    ]
def predict_price(

    commodity,

    district,

    market,

    variety,

    grade,

    current_price,

    horizon_days,

    price_date

):

    config = load_price_config()

    series = normalise_series({

        "commodity": commodity,

        "district": district,

        "market": market,

        "variety": variety,

        "grade": grade

    })

    horizon_text = str(horizon_days).strip()

    if horizon_text not in [

        str(h) for h in config["horizons"]

    ]:

        raise ValueError(

            "Unsupported forecasting horizon."

        )

    horizon_days = int(horizon_text)

    try:

        current_price = Decimal(

            str(current_price)

        )

    except (InvalidOperation, ValueError):

        raise ValueError("Invalid current price.")

    if (

        not current_price.is_finite()

        or current_price <= 0

        or current_price > Decimal("9999999999.99")

    ):

        raise ValueError(

            "Enter a valid positive price."

        )

    if current_price != current_price.quantize(

        Decimal("0.01")

    ):

        raise ValueError(

            "Enter a price with up to two decimal places."

        )

    price_date = date.fromisoformat(

        str(price_date)

    )

    if price_date > date.today():

        raise ValueError(

            "Price observation date cannot be in the future."

        )

    history = get_price_history(

        **series,

        limit=1,

        as_of=price_date.isoformat()

    )

    if not history:

        raise ValueError(

            "No historical records available for this selection."

        )

    matching_range = next(

        (

            row

            for row in config["historical_error_ranges"]

            if row["commodity"] == series["commodity"]

            and row["horizon_days"] == horizon_days

        ),

        None

    )

    if matching_range is None:

        raise ValueError(

            "Insufficient forecasting data."

        )

    error = Decimal(

        str(matching_range["error_90"])

    )

    reference_price = current_price

    lower_price = max(

        reference_price - error,

        Decimal("0")

    ).quantize(

        Decimal("0.01"),

        rounding=ROUND_FLOOR

    )

    upper_price = (

        reference_price + error

    ).quantize(

        Decimal("0.01"),

        rounding=ROUND_CEILING

    )

    forecast_date = (

        price_date

        + timedelta(days=horizon_days)

    )

    independently_evaluated = (

        series["commodity"]

        in config["independently_evaluated_crops"]

    )

    return {

        "status": "success",

        **series,

        "current_price": float(current_price),

        "reference_price": float(reference_price),

        "lower_price": float(lower_price),

        "upper_price": float(upper_price),

        "horizon_days": horizon_days,

        "price_date": price_date.isoformat(),

        "forecast_date": forecast_date.isoformat(),

        "price_source": "user_provided",

        "historical_error_90": float(error),

        "historical_records": matching_range["records"],

        "last_historical_date": history[-1]["date"],

        "independently_evaluated_crop": independently_evaluated,

        "updated_range_independently_validated": False,

        "price_unit_verified": config["price_unit_verified"],

        "method": "Persistence baseline",

        "model_status": "Research prototype",

        "warning": config["warning"]

    }