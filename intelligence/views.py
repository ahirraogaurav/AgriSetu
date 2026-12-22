from .models import FertilizerPrediction
from .models import NutrientScan
from .models import SoilClassification

from .forms import SoilClassificationForm

from .services.soil_service import (

    classify_soil,

    get_supported_soil_textures,

    get_soil_model_info

)
from .forms import NutrientUploadForm

from .services.nutrient_service import (
    predict_nutrient_research
)
from .forms import FertilizerRecommendationForm
from .models import YieldPrediction

from .forms import YieldPredictionForm

from .services.yield_service import predict_yield
from .services.fertilizer_service import predict_fertilizer
import logging

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)
import json
import sqlite3
import logging

from datetime import date
from decimal import Decimal

from django.contrib import messages

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)
from .models import IrrigationPlan

from .forms import IrrigationPlanForm

from .services.irrigation_service import (

    generate_irrigation_plan,

    get_irrigation_options,

    get_crop_parameters,

    get_soil_parameters

)
from django.http import JsonResponse

from django.core.paginator import Paginator

from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods
)

from .models import PriceForecast

from .forms import PriceForecastForm

from .services.price_service import (

    load_price_config,

    get_price_choices,

    get_price_history,

    predict_price,

    SERIES_FIELDS

)

price_logger = logging.getLogger(__name__)
from django.contrib import messages

from django.core.paginator import Paginator

from django.views.decorators.http import require_POST

from accounts.decorators import role_required

from accounts.models import CustomUser

from .forms import CropRecommendationForm

from .models import CropPrediction

from .services.crop_service import (
    predict_crop,
    soil_notes
)

from .services.crop_data import crop_ctx

import logging
logger = logging.getLogger(__name__)
from io import BytesIO
from uuid import uuid4

from PIL import Image, UnidentifiedImageError

from django.contrib import messages
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import DiseaseScan
from .forms import DiseaseUploadForm

from .services.disease_service import scan_leaf
from .services.disease_info import describe
import json
import logging

from decimal import Decimal

from .models import ExportForecast

from .forms import ExportForecastForm

from .services.export_service import (

    load_export_config,

    get_export_history,

    predict_export

)
import logging

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.views.decorators.http import (
    require_http_methods,
    require_GET,
    require_POST
)

from django.core.paginator import Paginator

from accounts.decorators import role_required

from accounts.models import CustomUser

from .models import CropQualityScan

from .forms import CropQualityForm

from .services.quality_service import (
    predict_quality,
    load_quality_config,
    PRODUCE_NAMES
)
from django.http import FileResponse, Http404

from .services.nutrient_service import (

    load_nutrient_config,

    get_nutrient_classes,

    get_nutrient_demo_samples,

    get_nutrient_demo_sample,

    get_nutrient_demo_image

)

logger = logging.getLogger(__name__)

export_logger = logging.getLogger(__name__)

logger = logging.getLogger(__name__)


@role_required(CustomUser.Role.FARMER)
def crop_recommendation(request):

    form = CropRecommendationForm(

        request.POST

        if request.method == "POST"

        else None
    )

    if request.method == "POST" and form.is_valid():

        data = form.cleaned_data

        values = {

            "N": data["nitrogen"],

            "P": data["phosphorus"],

            "K": data["potassium"],

            "temperature": data["temperature"],

            "humidity": data["humidity"],

            "ph": data["ph"],

            "rainfall": data["rainfall"],
        }

        try:

            predictions = predict_crop(values)

        except Exception:

            logger.exception(
                "Crop prediction failed"
            )

            messages.error(

                request,

                "Prediction service is unavailable. Please try again."

            )

        else:

            prediction = CropPrediction.objects.create(

                user=request.user,

                **data,

                recommended_crop=predictions[0][0],

                confidence=predictions[0][1],

                top3=[

                    [crop, probability]

                    for crop, probability in predictions

                ]
            )

            return redirect(

                "intelligence:crop_result",

                pk=prediction.pk
            )

    return render(

        request,

        "intelligence/crop_recommendation.html",

        {
            "form": form,
            "model_ready": True,
        }
    )


@role_required(CustomUser.Role.FARMER)
def crop_result(request, pk):

    prediction = get_object_or_404(

        CropPrediction,

        pk=pk,

        user=request.user
    )

    top = [

    dict(

        crop_ctx(crop),

        label=crop.replace("_", " ").title(),

        pct=round(probability * 100, 1)

    )

    for crop, probability in prediction.top3
    ]

    best = dict(
        crop_ctx(prediction.recommended_crop)
    )

    best["pct"] = (

        round(prediction.confidence * 100, 1)

        if prediction.confidence is not None

        else None
    )

    close_scores = (

        len(prediction.top3) >= 2

        and (

            prediction.top3[0][1]

            - prediction.top3[1][1]

        ) < 0.10
    )

    readings = [

        ("Nitrogen", prediction.nitrogen, "kg/ha"),

        ("Phosphorus", prediction.phosphorus, "kg/ha"),

        ("Potassium", prediction.potassium, "kg/ha"),

        ("Temperature", prediction.temperature, "\u00b0C"),

        ("Humidity", prediction.humidity, "%"),

        ("Soil pH", prediction.ph, ""),

        ("Rainfall", prediction.rainfall, "mm/month"),
    ]

    return render(

        request,

        "intelligence/crop_result.html",

        {

            "prediction": prediction,

            "best": best,

            "top": top,

            "notes": soil_notes(prediction.values()),

            "readings": readings,

            "close_scores": close_scores,
        }
    )


@role_required(CustomUser.Role.FARMER)
def history(request):

    predictions = CropPrediction.objects.filter(

        user=request.user

    ).order_by("-created_at")

    paginator = Paginator(

        predictions,

        10
    )

    page_obj = paginator.get_page(
        request.GET.get("page")
    )
    for prediction in page_obj:

        prediction.score_pct = (

        round(prediction.confidence * 100, 1)

        if prediction.confidence is not None

        else None
    )

    return render(

        request,

        "intelligence/history.html",

        {

            "page_obj": page_obj,

            "total_predictions": predictions.count(),
        }
    )


@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_prediction(request, pk):

    prediction = get_object_or_404(

        CropPrediction,

        pk=pk,

        user=request.user
    )

    prediction.delete()

    messages.success(

        request,

        "Prediction deleted successfully."
    )

    return redirect("intelligence:history")
disease_logger = logging.getLogger(__name__)


def jpeg_content(image):

    buffer = BytesIO()

    image.convert("RGB").save(
        buffer,
        format="JPEG",
        quality=90
    )

    return ContentFile(buffer.getvalue())


def cleanup_disease_files(files):

    for storage, filename in files:

        if filename:

            try:

                storage.delete(filename)

            except Exception:

                disease_logger.exception(
                    "Unable to delete disease image"
                )


def save_disease_scan(user, result):

    scan = DiseaseScan(
        user=user,
        predicted_class=result["label"],
        confidence=result["confidence"],
        leaf_score=result["leaf_score"],
        top3=result["predictions"]
    )

    file_id = uuid4().hex

    saved_files = []

    try:

        scan.image.save(
            f"{file_id}_leaf.jpg",
            jpeg_content(result["original_image"]),
            save=False
        )

        saved_files.append(
            (scan.image.storage, scan.image.name)
        )

        if result["gradcam_image"] is not None:

            scan.gradcam.save(
                f"{file_id}_gradcam.jpg",
                jpeg_content(result["gradcam_image"]),
                save=False
            )

            saved_files.append(
                (scan.gradcam.storage, scan.gradcam.name)
            )

        with transaction.atomic():

            scan.save()

        return scan

    except Exception:

        cleanup_disease_files(saved_files)

        raise
@role_required(CustomUser.Role.FARMER)
def disease_detection(request):

    leaf_percentage = None

    if request.method == "POST":

        form = DiseaseUploadForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            try:

                result = scan_leaf(
                    form.cleaned_data["image"]
                )

                leaf_percentage = result[
                    "leaf_percentage"
                ]

                if not result["is_leaf"]:

                    form.add_error(
                        "image",
                        "Please upload a clear crop leaf image."
                    )

                else:

                    scan = save_disease_scan(
                        request.user,
                        result
                    )

                    messages.success(
                        request,
                        "Leaf analysis completed successfully."
                    )

                    return redirect(
                        "intelligence:disease_result",
                        pk=scan.pk
                    )

            except (
                ValueError,
                UnidentifiedImageError,
                Image.DecompressionBombError
            ):

                form.add_error(
                    "image",
                    "Unable to process this image. "
                    "Please upload another clear image."
                )

            except Exception:

                disease_logger.exception(
                    "Disease detection failed"
                )

                messages.error(
                    request,
                    "Disease detection is temporarily unavailable. "
                    "Please try again."
                )

    else:

        form = DiseaseUploadForm()

    context = {
        "form": form,
        "leaf_percentage": leaf_percentage
    }

    return render(
        request,
        "intelligence/disease_detection.html",
        context
    )
@role_required(CustomUser.Role.FARMER)
def disease_result(request, pk):

    scan = get_object_or_404(
        DiseaseScan,
        pk=pk,
        user=request.user
    )

    information = describe(
        scan.predicted_class
    )

    top_predictions = []

    for prediction in scan.top3:

        info = describe(
            prediction["label"]
        )

        top_predictions.append({

            **info,

            "percentage": prediction["percentage"]

        })

    context = {

        "scan": scan,

        "information": information,

        "confidence_percent": round(
            scan.confidence * 100, 2
        ),

        "leaf_percentage": round(
            scan.leaf_score * 100, 2
        ),

        "top_predictions": top_predictions

    }

    return render(
        request,
        "intelligence/disease_result.html",
        context
    )
@role_required(CustomUser.Role.FARMER)
def disease_history(request):

    scans = DiseaseScan.objects.filter(
        user=request.user
    ).order_by("-created_at")

    paginator = Paginator(scans, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    for scan in page_obj:

        information = describe(
            scan.predicted_class
        )

        scan.display_crop = information["crop"]

        scan.display_condition = information["condition"]

        scan.is_healthy = information["healthy"]

        scan.confidence_percent = round(
            scan.confidence * 100, 2
        )

    context = {
        "page_obj": page_obj,
        "total_scans": paginator.count
    }

    return render(
        request,
        "intelligence/disease_history.html",
        context
    )
@role_required(CustomUser.Role.FARMER)
def disease_image(request, pk, kind):

    scan = get_object_or_404(
        DiseaseScan,
        pk=pk,
        user=request.user
    )

    if kind == "original":

        image = scan.image

    elif kind == "gradcam":

        image = scan.gradcam

    else:

        raise Http404("Invalid image type")

    if not image:

        raise Http404("Image not found")

    try:

        response = FileResponse(
            image.open("rb"),
            content_type="image/jpeg"
        )

        response["Cache-Control"] = "private, no-store"

        return response

    except FileNotFoundError:

        raise Http404("Image not found")
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_disease_scan(request, pk):

    scan = get_object_or_404(
        DiseaseScan,
        pk=pk,
        user=request.user
    )

    files = [

        (field.storage, field.name)

        for field in [scan.image, scan.gradcam]

        if field

    ]

    with transaction.atomic():

        scan.delete()

        transaction.on_commit(
            lambda: cleanup_disease_files(files)
        )

    messages.success(
        request,
        "Disease scan deleted successfully."
    )

    return redirect(
        "intelligence:disease_history"
    )
@role_required(CustomUser.Role.FARMER)
def fertilizer_recommendation(request):

    if request.method == "POST":

        form = FertilizerRecommendationForm(
            request.POST
        )

        if form.is_valid():

            try:

                result = predict_fertilizer(

                    form.model_values()

                )

                prediction = FertilizerPrediction.objects.create(

                    user=request.user,

                    **form.cleaned_data,

                    recommended_fertilizer=result[
                        "recommended_fertilizer"
                    ],

                    confidence=result[
                        "confidence"
                    ],

                    top3=result[
                        "top_predictions"
                    ]

                )

                messages.success(

                    request,

                    "Fertilizer analysis completed."

                )

                return redirect(

                    "intelligence:fertilizer_result",

                    pk=prediction.pk

                )

            except Exception:

                logging.getLogger(__name__).exception(
                    "Fertilizer recommendation failed"
                )

                messages.error(

                    request,

                    "Unable to analyze fertilizer options. "
                    "Please try again."

                )

    else:

        form = FertilizerRecommendationForm()

    context = {

        "form": form,

        "dataset_records": form.dataset_records

    }

    return render(

        request,

        "intelligence/fertilizer_recommendation.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
def fertilizer_result(request, pk):

    prediction = get_object_or_404(

        FertilizerPrediction,

        pk=pk,

        user=request.user

    )

    context = {

        "prediction": prediction,

        "confidence_percent": round(

            prediction.confidence * 100,

            2

        ),

        "top_predictions": prediction.top3,

        "readings": prediction.values().items()

    }

    return render(

        request,

        "intelligence/fertilizer_result.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
def fertilizer_history(request):

    predictions = FertilizerPrediction.objects.filter(

        user=request.user

    ).order_by("-created_at")

    paginator = Paginator(

        predictions,

        10

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    for prediction in page_obj:

        prediction.confidence_percent = round(

            prediction.confidence * 100,

            2

        )

    context = {

        "page_obj": page_obj,

        "total_predictions": paginator.count

    }

    return render(

        request,

        "intelligence/fertilizer_history.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_fertilizer_prediction(request, pk):

    prediction = get_object_or_404(

        FertilizerPrediction,

        pk=pk,

        user=request.user

    )

    prediction.delete()

    messages.success(

        request,

        "Fertilizer prediction deleted successfully."

    )

    return redirect(

        "intelligence:fertilizer_history"

    )
@role_required(CustomUser.Role.FARMER)
def yield_prediction(request):

    if request.method == "POST":

        form = YieldPredictionForm(
            request.POST
        )

        if form.is_valid():

            try:

                result = predict_yield(

                    form.model_values()

                )

                prediction = YieldPrediction.objects.create(

                    user=request.user,

                    **form.cleaned_data,

                    predicted_yield=result[
                        "predicted_yield"
                    ],

                    historical_records=result[
                        "historical_records"
                    ],

                    model_name=result[
                        "model_name"
                    ],

                    model_status=result[
                        "model_status"
                    ]

                )

                messages.success(

                    request,

                    "Yield analysis completed successfully."

                )

                return redirect(

                    "intelligence:yield_result",

                    pk=prediction.pk

                )

            except ValueError as error:

                form.add_error(

                    None,

                    str(error)

                )

            except Exception:

                logging.getLogger(__name__).exception(

                    "Yield prediction failed"

                )

                messages.error(

                    request,

                    "Unable to complete yield analysis. "
                    "Please try again."

                )

    else:

        form = YieldPredictionForm()

    context = {

        "form": form,

        "yield_combinations": form.combinations,

        "dataset_records": form.config[
            "dataset_records"
        ],

        "minimum_year": form.config[
            "minimum_year"
        ],

        "maximum_year": form.config[
            "maximum_year"
        ]

    }

    return render(

        request,

        "intelligence/yield_prediction.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
def yield_result(request, pk):

    prediction = get_object_or_404(

        YieldPrediction,

        pk=pk,

        user=request.user

    )

    context = {

        "prediction": prediction,

        "readings": prediction.values().items()

    }

    return render(

        request,

        "intelligence/yield_result.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
def yield_history(request):

    predictions = YieldPrediction.objects.filter(

        user=request.user

    ).order_by("-created_at")

    paginator = Paginator(

        predictions,

        10

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    context = {

        "page_obj": page_obj,

        "total_predictions": paginator.count

    }

    return render(

        request,

        "intelligence/yield_history.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_yield_prediction(request, pk):

    prediction = get_object_or_404(

        YieldPrediction,

        pk=pk,

        user=request.user

    )

    prediction.delete()

    messages.success(

        request,

        "Yield prediction deleted successfully."

    )

    return redirect(

        "intelligence:yield_history"

    )
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def price_forecasting(request):

    form = None

    config = {}

    try:

        config = load_price_config()

        form = PriceForecastForm(

            request.POST

            if request.method == "POST"

            else None

        )

        if request.method == "POST" and form.is_valid():

            try:

                result = predict_price(

                    **form.cleaned_data

                )

            except ValueError as error:

                form.add_error(None, str(error))

            else:

                warning = result["warning"]

                if form.cleaned_data["price_date"] < date.fromisoformat(

                    config["historical_end_date"]

                ):

                    warning += (

                        " This is a historical scenario. "

                        "The error ranges include observations "

                        "after the selected price date."

                    )

                forecast = PriceForecast.objects.create(

                    user=request.user,

                    commodity=result["commodity"],

                    district=result["district"],

                    market=result["market"],

                    variety=result["variety"],

                    grade=result["grade"],

                    current_price=Decimal(

                        str(result["current_price"])

                    ),

                    reference_price=Decimal(

                        str(result["reference_price"])

                    ),

                    lower_price=Decimal(

                        str(result["lower_price"])

                    ),

                    upper_price=Decimal(

                        str(result["upper_price"])

                    ),

                    horizon_days=result["horizon_days"],

                    price_date=date.fromisoformat(

                        result["price_date"]

                    ),

                    forecast_date=date.fromisoformat(

                        result["forecast_date"]

                    ),

                    last_historical_date=date.fromisoformat(

                        result["last_historical_date"]

                    ),

                    price_source=result["price_source"],

                    historical_records=result["historical_records"],

                    historical_error_90=Decimal(

                        str(result["historical_error_90"])

                    ).quantize(Decimal("0.0001")),

                    independently_evaluated_crop=(

                        result["independently_evaluated_crop"]

                    ),

                    updated_range_independently_validated=(

                        result["updated_range_independently_validated"]

                    ),

                    price_unit_verified=(

                        result["price_unit_verified"]

                    ),

                    method=result["method"],

                    model_status=result["model_status"],

                    warning=warning

                )

                messages.success(

                    request,

                    "Price forecast generated successfully."

                )

                return redirect(

                    "intelligence:price_result",

                    pk=forecast.pk

                )

    except (

        OSError,

        sqlite3.Error,

        json.JSONDecodeError,

        KeyError

    ):

        price_logger.exception(

            "Price forecasting service unavailable"

        )

        messages.error(

            request,

            "Price forecasting is currently unavailable."

        )

        return render(

            request,

            "intelligence/price_forecasting.html",

            {

                "form": None,

                "config": config

            },

            status=503

        )

    return render(

        request,

        "intelligence/price_forecasting.html",

        {

            "form": form,

            "config": config

        }

    )
@role_required(CustomUser.Role.FARMER)
@require_GET
def price_choices(request):

    field = request.GET.get("field", "")

    if field not in SERIES_FIELDS:

        return JsonResponse(

            {"error": "Invalid selection field."},

            status=400

        )

    filters = {}

    for column in SERIES_FIELDS[

        :SERIES_FIELDS.index(field)

    ]:

        value = request.GET.get(column, "").strip()

        if len(value) > 150:

            return JsonResponse(

                {"error": "Invalid selection."},

                status=400

            )

        filters[column] = value

    try:

        choices = get_price_choices(

            field,

            **filters

        )

        return JsonResponse({

            "choices": [

                {

                    "value": choice,

                    "label": choice.title()

                }

                for choice in choices

            ]

        })

    except (

        OSError,

        sqlite3.Error,

        json.JSONDecodeError,

        KeyError

    ):

        price_logger.exception(

            "Price dropdown service unavailable"

        )

        return JsonResponse(

            {

                "error": "Market data unavailable."

            },

            status=503

        )
@role_required(CustomUser.Role.FARMER)
@require_GET
def price_result(request, pk):

    forecast = get_object_or_404(

        PriceForecast,

        pk=pk,

        user=request.user

    )

    history_unavailable = False

    try:

        price_history = get_price_history(

            commodity=forecast.commodity,

            district=forecast.district,

            market=forecast.market,

            variety=forecast.variety,

            grade=forecast.grade,

            limit=180,

            as_of=forecast.price_date.isoformat()

        )

    except (

        OSError,

        sqlite3.Error,

        ValueError,

        KeyError

    ):

        price_logger.exception(

            "Unable to load historical price chart"

        )

        price_history = []

        history_unavailable = True

    context = {

        "forecast": forecast,

        "price_history": price_history,

        "history_count": len(price_history),

        "history_unavailable": history_unavailable

    }

    return render(

        request,

        "intelligence/price_result.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
@require_GET
def price_history(request):

    forecasts = PriceForecast.objects.filter(

        user=request.user

    ).order_by(

        "-created_at"

    )

    paginator = Paginator(

        forecasts,

        12

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    context = {

        "forecasts": page_obj.object_list,

        "page_obj": page_obj,

        "total_forecasts": paginator.count

    }

    return render(

        request,

        "intelligence/price_history.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_price_forecast(request, pk):

    forecast = get_object_or_404(

        PriceForecast,

        pk=pk,

        user=request.user

    )

    forecast.delete()

    messages.success(

        request,

        "Price forecast deleted successfully."

    )

    return redirect(

        "intelligence:price_history"

    )
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def export_forecasting(request):

    form = None

    config = {}

    try:

        config = load_export_config()

        form = ExportForecastForm(

            request.POST

            if request.method == "POST"

            else None

        )

        if request.method == "POST" and form.is_valid():

            try:

                result = predict_export(

                    **form.cleaned_data

                )

            except ValueError as error:

                form.add_error(None, str(error))

            else:

                history = get_export_history(

                    result["commodity"]

                )

                forecast = ExportForecast.objects.create(

                    user=request.user,

                    commodity=result["commodity"],

                    commodity_name=result["commodity_name"],

                    country=result["country"],

                    source=result["source"],

                    unit=result["unit"],

                    latest_observed_year=result["latest_observed_year"],

                    forecast_year=result["forecast_year"],

                    horizon_years=result["horizon_years"],

                    last_observed_exports_tonnes=Decimal(

                        str(result["last_observed_exports_tonnes"])

                    ),

                    predicted_exports_tonnes=Decimal(

                        str(result["predicted_exports_tonnes"])

                    ),

                    baseline_exports_tonnes=Decimal(

                        str(result["baseline_exports_tonnes"])

                    ),

                    expected_change_percent=Decimal(

                        str(result["expected_change_percent"])

                    ),

                    method=result["method"],

                    method_name=result["method_name"],

                    period_type=result["period_type"],

                    performance=result["performance"] or {},

                    performance_scope=result["performance_scope"],

                    historical_data=history,

                    actual_export_observation_available=(

                        result["actual_export_observation_available"]

                    ),

                    forecast_source=result["forecast_source"],

                    model_status=result["model_status"],

                    production_ready=result["production_ready"],

                    warning=result["warning"]

                )

                messages.success(

                    request,

                    "Export forecast saved successfully."

                )

                return redirect(

                    "intelligence:export_result",

                    pk=forecast.pk

                )

    except (

        OSError,

        json.JSONDecodeError,

        KeyError

    ):

        export_logger.exception(

            "Export forecasting service unavailable"

        )

        messages.error(

            request,

            "Export forecasting is currently unavailable."

        )

        return render(

            request,

            "intelligence/export_forecasting.html",

            {

                "form": None,

                "config": config

            },

            status=503

        )

    return render(

        request,

        "intelligence/export_forecasting.html",

        {

            "form": form,

            "config": config

        }

    )
@role_required(CustomUser.Role.FARMER)
@require_GET
def export_result(request, pk):

    forecast = get_object_or_404(

        ExportForecast,

        pk=pk,

        user=request.user

    )

    historical_data = sorted(

        forecast.historical_data,

        key=lambda row: row["year"]

    )

    context = {

        "forecast": forecast,

        "historical_data": historical_data,

        "history_count": len(historical_data),

        "recent_history": historical_data[-10:],

        "performance": forecast.performance

    }

    return render(

        request,

        "intelligence/export_result.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
@require_GET
def export_history(request):

    forecasts = ExportForecast.objects.filter(

        user=request.user

    ).order_by("-created_at")

    paginator = Paginator(forecasts, 12)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    context = {

        "forecasts": page_obj.object_list,

        "page_obj": page_obj,

        "total_forecasts": paginator.count

    }

    return render(

        request,

        "intelligence/export_history.html",

        context

    )
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_export_forecast(request, pk):

    forecast = get_object_or_404(

        ExportForecast,

        pk=pk,

        user=request.user

    )

    forecast.delete()

    messages.success(

        request,

        "Export forecast deleted successfully."

    )

    return redirect(

        "intelligence:export_history"

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def crop_quality(request):

    config = load_quality_config()

    if request.method == "POST":

        form = CropQualityForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            selected_crop = form.cleaned_data[
                "selected_crop"
            ]

            uploaded_image = form.cleaned_data[
                "image"
            ]

            try:

                result = predict_quality(
                    uploaded_image,
                    selected_crop
                )

            except ValueError as error:

                form.add_error(
                    "image",
                    str(error)
                )

            except Exception:

                logger.exception(
                    "Crop quality classification failed."
                )

                messages.error(

                    request,

                    "Quality classification is currently unavailable."

                )

            else:

                scan = CropQualityScan.objects.create(

                    user=request.user,

                    selected_crop=selected_crop,

                    predicted_crop=result.get(
                        "produce", ""
                    ),

                    freshness=result.get(
                        "freshness", ""
                    ),

                    predicted_class=result.get(
                        "predicted_class", ""
                    ),

                    confidence=result["confidence"],

                    status=result["status"],

                    result_data=result

                )

                return redirect(

                    "intelligence:crop_quality_result",

                    pk=scan.pk

                )

    else:

        form = CropQualityForm()

    context = {

        "form": form,

        "quality_config": config,

        "supported_produce_count": len(
            config["supported_produce"]
        ),

        "total_scans": CropQualityScan.objects.filter(
            user=request.user
        ).count()

    }

    return render(

        request,

        "intelligence/crop_quality.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def crop_quality_result(request, pk):

    scan = get_object_or_404(

        CropQualityScan,

        pk=pk,

        user=request.user

    )

    context = {

        "scan": scan,

        "result": scan.result_data

    }

    return render(

        request,

        "intelligence/crop_quality_result.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def crop_quality_history(request):

    scans = CropQualityScan.objects.filter(
        user=request.user
    )

    total_scans = scans.count()

    accepted_scans = scans.filter(
        status="Accepted"
    ).count()

    uncertain_scans = scans.filter(
        status="Uncertain"
    ).count()

    selected_crop = request.GET.get(
        "crop", ""
    )

    selected_status = request.GET.get(
        "status", ""
    )

    if selected_crop in PRODUCE_NAMES:

        scans = scans.filter(
            selected_crop=selected_crop
        )

    if selected_status in [

        "Accepted",

        "Uncertain"

    ]:

        scans = scans.filter(
            status=selected_status
        )

    paginator = Paginator(scans, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    context = {

        "scans": page_obj,

        "page_obj": page_obj,

        "total_scans": total_scans,

        "accepted_scans": accepted_scans,

        "uncertain_scans": uncertain_scans,

        "produce_choices": PRODUCE_NAMES.items(),

        "selected_crop": selected_crop,

        "selected_status": selected_status

    }

    return render(

        request,

        "intelligence/crop_quality_history.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_quality_scan(request, pk):

    scan = get_object_or_404(

        CropQualityScan,

        pk=pk,

        user=request.user

    )

    scan.delete()

    messages.success(

        request,

        "Quality scan deleted successfully."

    )

    return redirect(

        "intelligence:crop_quality_history"

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def nutrient_deficiency(request):

    config = load_nutrient_config()

    selected_id = request.GET.get(
    "sample", ""
    )

    samples = [

    {

        **sample,

        "is_selected": (
            sample["sample_id"] == selected_id
        )

    }

    for sample in get_nutrient_demo_samples()

    ]

    selected_sample = None

    if selected_id:

        try:

            selected_sample = get_nutrient_demo_sample(
                selected_id
            )

        except ValueError:

            messages.error(

                request,

                "Invalid demonstration sample."

            )

    context = {

        "config": config,

        "nutrient_classes": get_nutrient_classes(),

        "samples": samples,

        "selected_sample": selected_sample,

        "selected_id": selected_id,

        "total_samples": len(samples),

        "performance": config["performance"],

        "external_testing": config["external_testing"]

    }

    return render(

        request,

        "intelligence/nutrient_deficiency.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def nutrient_sample_image(request, sample_id):

    try:

        image_path = get_nutrient_demo_image(
            sample_id
        )

    except ValueError:

        raise Http404(
            "Demonstration image not found."
        )

    response = FileResponse(

        open(image_path, "rb"),

        content_type="image/jpeg"

    )

    response["Cache-Control"] = "private, no-store"

    return response
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def nutrient_upload(request):

    config = load_nutrient_config()

    if not config.get("research_upload_enabled", False):

        raise Http404(
            "Research uploads are disabled."
        )

    if request.method == "POST":

        form = NutrientUploadForm(

            request.POST,

            request.FILES

        )

        if form.is_valid():

            uploaded_image = form.cleaned_data["image"]

            try:

                result = predict_nutrient_research(
                    uploaded_image
                )

            except ValueError as error:

                form.add_error(
                    "image",
                    str(error)
                )

            except Exception:

                logger.exception(
                    "Nutrient classification failed."
                )

                messages.error(

                    request,

                    "Unable to classify this image. Please try again."

                )

            else:

                scan = NutrientScan.objects.create(

                    user=request.user,

                    crop="maize",

                    predicted_class=(

                        result["predicted_class"]

                        if result["accepted"]

                        else ""

                    ),

                    confidence=result["confidence"],

                    accepted=result["accepted"],

                    result_data=result

                )

                return redirect(

                    "intelligence:nutrient_result",

                    pk=scan.pk

                )

    else:

        form = NutrientUploadForm()


    return render(

        request,

        "intelligence/nutrient_upload.html",

        {

            "form": form,

            "config": config

        }

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def nutrient_result(request, pk):

    scan = get_object_or_404(

        NutrientScan,

        user=request.user,

        pk=pk

    )

    return render(

        request,

        "intelligence/nutrient_result.html",

        {

            "scan": scan,

            "result": scan.result_data

        }

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def nutrient_history(request):

    scans = NutrientScan.objects.filter(
        user=request.user
    )

    paginator = Paginator(
        scans,
        10
    )

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    context = {

        "scans": page_obj,

        "page_obj": page_obj,

        "total_scans": scans.count(),

        "accepted_scans": scans.filter(
            accepted=True
        ).count(),

        "uncertain_scans": scans.filter(
            accepted=False
        ).count()

    }

    return render(

        request,

        "intelligence/nutrient_history.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_nutrient_scan(request, pk):

    scan = get_object_or_404(

        NutrientScan,

        pk=pk,

        user=request.user

    )

    scan.delete()

    messages.success(

        request,

        "Nutrient scan deleted successfully."

    )

    return redirect(
        "intelligence:nutrient_history"
    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def smart_irrigation(request):

    options = get_irrigation_options()


    if request.method == "POST":

        form = IrrigationPlanForm(
            request.POST
        )


        if form.is_valid():

            try:

                inputs = form.get_simulation_inputs()

                result = generate_irrigation_plan(
                    **inputs
                )


            except ValueError as error:

                form.add_error(
                    None,
                    str(error)
                )


            except Exception:

                logger.exception(
                    "Irrigation simulation failed."
                )

                messages.error(

                    request,

                    "Unable to generate the irrigation plan."

                )


            else:

                summary = result["summary"]


                plan = IrrigationPlan.objects.create(

                    user=request.user,

                    crop=result["crop"],

                    district=result["district"],

                    soil_type=result["soil_type"],

                    planting_date=result["planting_date"],

                    harvest_date=result["harvest_date"],

                    area_acres=result["area_acres"],

                    daily_capacity_litres=result[
                        "daily_capacity_litres"
                    ],

                    total_water_litres=summary[
                        "total_water_litres"
                    ],

                    irrigation_events=summary[
                        "irrigation_events"
                    ],

                    water_stress_days=summary[
                        "water_stress_days"
                    ],

                    result_data=result

                )


                return redirect(

                    "intelligence:irrigation_result",

                    pk=plan.pk

                )


    else:

        form = IrrigationPlanForm()


    crop_parameters = {

        crop: get_crop_parameters(crop)

        for crop, label in options["crops"]

    }


    soil_parameters = {

        soil: get_soil_parameters(soil)

        for soil, label in options["soils"]

        if soil != "custom"

    }


    context = {

        "form": form,

        "options": options,

        "crop_parameters": crop_parameters,

        "soil_parameters": soil_parameters,

        "total_plans": IrrigationPlan.objects.filter(

            user=request.user

        ).count()

    }
    context["form_sections"] = [

    {

        "title": "Farm and Crop Information",

        "fields": [

            form[name]

            for name in [

                "crop",

                "district",

                "planting_date",

                "area_acres"

            ]

        ]

    },

    {

        "title": "Crop Growth Stages",

        "fields": [

            form[name]

            for name in [

                "initial_days",

                "development_days",

                "mid_days",

                "late_days"

            ]

        ]

    },

    {

        "title": "Soil and Root Properties",

        "fields": [

            form[name]

            for name in [

                "soil_type",

                "field_capacity",

                "wilting_point",

                "initial_moisture",

                "initial_root_depth",

                "maximum_root_depth"

            ]

        ]

    },

    {

        "title": "Irrigation System",

        "fields": [

            form[name]

            for name in [

                "efficiency",

                "daily_capacity_litres",

                "runoff_fraction"

            ]

        ]

    }

]


    return render(

        request,

        "intelligence/smart_irrigation.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def irrigation_result(request, pk):

    plan = get_object_or_404(

        IrrigationPlan,

        pk=pk,

        user=request.user

    )


    result = plan.result_data

    summary = result["summary"]


    context = {

        "plan": plan,

        "result": result,

        "summary": summary,

        "daily_schedule": result["daily_schedule"],

        "irrigation_schedule": result["irrigation_schedule"]

    }


    return render(

        request,

        "intelligence/irrigation_result.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def irrigation_result(request, pk):

    plan = get_object_or_404(

        IrrigationPlan,

        pk=pk,

        user=request.user

    )


    result = plan.result_data

    summary = result["summary"]


    context = {

        "plan": plan,

        "result": result,

        "summary": summary,

        "daily_schedule": result["daily_schedule"],

        "irrigation_schedule": result["irrigation_schedule"]

    }


    return render(

        request,

        "intelligence/irrigation_result.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def irrigation_history(request):

    plans = IrrigationPlan.objects.filter(
        user=request.user
    )


    total_plans = plans.count()


    selected_crop = request.GET.get(
        "crop", ""
    )

    selected_district = request.GET.get(
        "district", ""
    )


    options = get_irrigation_options()


    if selected_crop in dict(options["crops"]):

        plans = plans.filter(
            crop=selected_crop
        )


    if selected_district in dict(options["districts"]):

        plans = plans.filter(
            district=selected_district
        )


    paginator = Paginator(

        plans,

        10

    )


    page_obj = paginator.get_page(

        request.GET.get("page")

    )


    context = {

        "plans": page_obj,

        "page_obj": page_obj,

        "total_plans": total_plans,

        "crop_choices": options["crops"],

        "district_choices": options["districts"],

        "selected_crop": selected_crop,

        "selected_district": selected_district

    }


    return render(

        request,

        "intelligence/irrigation_history.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_irrigation_plan(request, pk):

    plan = get_object_or_404(

        IrrigationPlan,

        pk=pk,

        user=request.user

    )


    plan.delete()


    messages.success(

        request,

        "Irrigation plan deleted successfully."

    )


    return redirect(

        "intelligence:irrigation_history"

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def soil_classification(request):

    model_info = get_soil_model_info()


    if request.method == "POST":

        form = SoilClassificationForm(
            request.POST
        )


        if form.is_valid():

            try:

                result = classify_soil(

                    sand_pct=form.cleaned_data["sand_pct"],

                    silt_pct=form.cleaned_data["silt_pct"],

                    clay_pct=form.cleaned_data["clay_pct"]

                )


            except ValueError as error:

                form.add_error(

                    None,

                    str(error)

                )


            except Exception:

                logger.exception(
                    "Soil texture classification failed."
                )

                messages.error(

                    request,

                    "Unable to classify the soil composition."

                )


            else:

                record = SoilClassification.objects.create(

                    user=request.user,

                    sand_pct=result["sand_pct"],

                    silt_pct=result["silt_pct"],

                    clay_pct=result["clay_pct"],

                    soil_texture=result["soil_texture"],

                    status=result["status"],

                    result_data=result

                )


                return redirect(

                    "intelligence:soil_classification_result",

                    pk=record.pk

                )


    else:

        form = SoilClassificationForm()


    context = {

        "form": form,

        "model_info": model_info,

        "supported_textures": get_supported_soil_textures(),

        "total_classifications": SoilClassification.objects.filter(

            user=request.user

        ).count()

    }


    return render(

        request,

        "intelligence/soil_classification.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def soil_classification_result(request, pk):

    record = get_object_or_404(

        SoilClassification,

        pk=pk,

        user=request.user

    )


    result = record.result_data


    composition = [

        {

            "name": "Sand",

            "value": result["sand_pct"]

        },

        {

            "name": "Silt",

            "value": result["silt_pct"]

        },

        {

            "name": "Clay",

            "value": result["clay_pct"]

        }

    ]


    context = {

        "record": record,

        "result": result,

        "composition": composition,

        "model_info": get_soil_model_info()

    }


    return render(

        request,

        "intelligence/soil_classification_result.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def soil_classification_history(request):

    records = SoilClassification.objects.filter(

        user=request.user

    )


    total_records = records.count()


    classified_records = records.filter(

        status="Classified"

    ).count()


    unclassified_records = records.filter(

        status="Unclassified"

    ).count()


    selected_texture = request.GET.get(
        "texture",
        ""
    )


    texture_choices = get_supported_soil_textures()


    if selected_texture in dict(texture_choices):

        records = records.filter(

            soil_texture=selected_texture

        )


    elif selected_texture == "unclassified":

        records = records.filter(

            status="Unclassified"

        )


    paginator = Paginator(

        records,

        10

    )


    page_obj = paginator.get_page(

        request.GET.get("page")

    )


    context = {

        "records": page_obj,

        "page_obj": page_obj,

        "total_records": total_records,

        "classified_records": classified_records,

        "unclassified_records": unclassified_records,

        "texture_choices": texture_choices,

        "selected_texture": selected_texture

    }


    return render(

        request,

        "intelligence/soil_classification_history.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_soil_classification(request, pk):

    record = get_object_or_404(

        SoilClassification,

        pk=pk,

        user=request.user

    )


    record.delete()


    messages.success(

        request,

        "Soil classification deleted successfully."

    )


    return redirect(

        "intelligence:soil_classification_history"

    )


from django.http import HttpResponse

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.paginator import Paginator

from django.shortcuts import render, redirect, get_object_or_404

from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods
)

from accounts.decorators import role_required

from accounts.models import CustomUser

from .models import WeedScan

from .forms import WeedDetectionForm

from .services.weed_service import (
    predict_weed,
    load_weed_config,
    WeedInputError,
    WeedInferenceError
)


@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def weed_detection(request):

    config = load_weed_config()

    form = WeedDetectionForm()

    if request.method == "POST":

        form = WeedDetectionForm(

            request.POST,

            request.FILES

        )

        if form.is_valid():

            image = form.cleaned_data["image"]

            try:

                result, annotated_image = predict_weed(image)

                scan = WeedScan.objects.create(

                    user=request.user,

                    annotated_image=annotated_image,

                    original_filename=image.name[:255],

                    total_detections=result[
                        "total_detections"
                    ],

                    image_width=result["image_width"],

                    image_height=result["image_height"],

                    confidence_threshold=result[
                        "confidence_threshold"
                    ],

                    detections=result["detections"],

                    model_name=result["model_name"],

                    model_status=result["model_status"]

                )

                messages.success(

                    request,

                    "Experimental weed detection completed."

                )

                return redirect(

                    "intelligence:weed_result",

                    pk=scan.pk

                )

            except WeedInputError as error:

                form.add_error("image", str(error))

            except WeedInferenceError as error:

                form.add_error(None, str(error))

            except Exception:

                logger.exception("Weed detection failed")

                form.add_error(

                    None,

                    "Unable to process the image. Please try again."

                )

    return render(

        request,

        "intelligence/weed_detection.html",

        {

            "form": form,

            "config": config,

            "active_page": "weed_detection"

        }

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def weed_result(request, pk):

    scan = get_object_or_404(

        WeedScan.objects.defer("annotated_image"),

        pk=pk,

        user=request.user

    )

    class_summary = {}

    for detection in scan.detections:

        class_name = detection["class_name"]

        class_summary[class_name] = (

            class_summary.get(class_name, 0) + 1

        )

    summary = [

        {

            "class_name": class_name,

            "count": count

        }

        for class_name, count in sorted(

            class_summary.items(),

            key=lambda item: item[1],

            reverse=True

        )

    ]

    average_confidence = (

        sum(

            detection["confidence_percent"]

            for detection in scan.detections

        ) / len(scan.detections)

        if scan.detections

        else None

    )

    return render(

        request,

        "intelligence/weed_result.html",

        {

            "scan": scan,

            "class_summary": summary,

            "average_confidence": average_confidence,

            "active_page": "weed_detection"

        }

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def weed_scan_image(request, pk):

    scan = get_object_or_404(

        WeedScan,

        pk=pk,

        user=request.user

    )

    response = HttpResponse(

        bytes(scan.annotated_image),

        content_type="image/jpeg"

    )

    response["Cache-Control"] = "private, no-store"

    response["X-Content-Type-Options"] = "nosniff"

    return response
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def weed_history(request):

    scans = WeedScan.objects.filter(

        user=request.user

    ).defer(

        "annotated_image",

        "detections"

    ).order_by("-created_at")

    paginator = Paginator(scans, 10)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "intelligence/weed_history.html",

        {

            "page_obj": page_obj,

            "total_scans": paginator.count,

            "active_page": "weed_detection",
            "weed_active": True 
            }

    )

import logging

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.paginator import Paginator

from django.http import HttpResponse

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods
)

from accounts.models import CustomUser

from accounts.decorators import role_required

from .models import WeedScan

from .forms import WeedDetectionForm

from .services.weed_service import (
    predict_weed,
    load_weed_config,
    WeedInputError,
    WeedInferenceError
)
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def weed_detection(request):

    config = load_weed_config()

    if request.method == "POST":

        form = WeedDetectionForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            uploaded_image = form.cleaned_data["image"]

            try:

                result, annotated_image = predict_weed(
                    uploaded_image
                )

                scan = WeedScan.objects.create(

                    user=request.user,

                    annotated_image=annotated_image,

                    original_filename=uploaded_image.name[:255],

                    total_detections=result["total_detections"],

                    image_width=result["image_width"],

                    image_height=result["image_height"],

                    confidence_threshold=result[
                        "confidence_threshold"
                    ],

                    detections=result["detections"],

                    model_name=result["model_name"],

                    model_status=result["model_status"]

                )

                return redirect(

                    "intelligence:weed_result",

                    pk=scan.pk

                )

            except WeedInputError as error:

                form.add_error("image", str(error))

            except WeedInferenceError as error:

                form.add_error(None, str(error))

            except Exception:

                logger.exception(
                    "Weed detection failed"
                )

                form.add_error(

                    None,

                    "Something went wrong. Please try again."

                )

    else:

        form = WeedDetectionForm()

    return render(

        request,

        "intelligence/weed_detection.html",

        {

            "form": form,

            "config": config,

            "active_page": "weed_detection",
            "weed_active": True,

        }

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def weed_result(request, pk):

    scan = get_object_or_404(

        WeedScan.objects.defer("annotated_image"),

        pk=pk,

        user=request.user

    )

    config = load_weed_config()

    class_summary = {}

    for detection in scan.detections:

        class_name = detection["class_name"]

        class_summary[class_name] = (

            class_summary.get(class_name, 0) + 1

        )

    summary = [

        {

            "class_name": class_name,

            "count": count

        }

        for class_name, count in sorted(
            class_summary.items()
        )

    ]

    average_confidence = (

        sum(

            detection["confidence_percent"]

            for detection in scan.detections

        ) / len(scan.detections)

        if scan.detections else None

    )

    return render(

        request,

        "intelligence/weed_result.html",

        {

            "scan": scan,

            "config": config,

            "class_summary": summary,

            "average_confidence": (

                round(average_confidence, 2)

                if average_confidence is not None

                else None

            ),

            "active_page": "weed_detection",
            "weed_active": True,

        }

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def weed_scan_image(request, pk):

    scan = get_object_or_404(

        WeedScan,

        pk=pk,

        user=request.user

    )

    response = HttpResponse(

        bytes(scan.annotated_image),

        content_type="image/jpeg"

    )

    response["Cache-Control"] = "private, no-store"

    response["X-Content-Type-Options"] = "nosniff"

    return response
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def weed_history(request):

    scans = (

        WeedScan.objects.filter(

            user=request.user

        )

        .defer(

            "annotated_image",

            "detections"

        )

        .order_by("-created_at")

    )

    paginator = Paginator(scans, 12)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "intelligence/weed_history.html",

        {

            "page_obj": page_obj,

            "total_scans": paginator.count,

            "active_page": "weed_detection"

        }

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def delete_weed_scan(request, pk):

    scan = get_object_or_404(

        WeedScan,

        pk=pk,

        user=request.user

    )

    scan.delete()

    messages.success(

        request,

        "Weed detection record deleted successfully."

    )

    return redirect(

        "intelligence:weed_history"

    )