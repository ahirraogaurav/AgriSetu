from django.urls import path

from . import views


app_name = "intelligence"


urlpatterns = [

    path(
        "crop-recommendation/",
        views.crop_recommendation,
        name="crop_recommendation"
    ),

    path(
        "crop-result/<int:pk>/",
        views.crop_result,
        name="crop_result"
    ),

    path(
        "history/",
        views.history,
        name="history"
    ),

    path(
        "history/<int:pk>/delete/",
        views.delete_prediction,
        name="delete_prediction"
    ),
    

]
urlpatterns += [

    path(
        "disease-detection/",
        views.disease_detection,
        name="disease_detection"
    ),

    path(
        "disease-result/<int:pk>/",
        views.disease_result,
        name="disease_result"
    ),

    path(
        "disease-history/",
        views.disease_history,
        name="disease_history"
    ),

    path(
        "disease-image/<int:pk>/<str:kind>/",
        views.disease_image,
        name="disease_image"
    ),

    path(
        "disease-history/<int:pk>/delete/",
        views.delete_disease_scan,
        name="delete_disease_scan"
    ),

]
urlpatterns += [

    path(

        "fertilizer-recommendation/",

        views.fertilizer_recommendation,

        name="fertilizer_recommendation"

    ),

    path(

        "fertilizer-result/<int:pk>/",

        views.fertilizer_result,

        name="fertilizer_result"

    ),

    path(

        "fertilizer-history/",

        views.fertilizer_history,

        name="fertilizer_history"

    ),

    path(

        "fertilizer-history/<int:pk>/delete/",

        views.delete_fertilizer_prediction,

        name="delete_fertilizer_prediction"

    ),

]
urlpatterns += [

    path(

        "yield-prediction/",

        views.yield_prediction,

        name="yield_prediction"

    ),

    path(

        "yield-result/<int:pk>/",

        views.yield_result,

        name="yield_result"

    ),

    path(

        "yield-history/",

        views.yield_history,

        name="yield_history"

    ),

    path(

        "yield-history/<int:pk>/delete/",

        views.delete_yield_prediction,

        name="delete_yield_prediction"

    ),
    path(

    "price-forecasting/",

    views.price_forecasting,

    name="price_forecasting"

),

path(

    "price-forecasting/choices/",

    views.price_choices,

    name="price_choices"

),

path(

    "price-forecasting/history/",

    views.price_history,

    name="price_history"

),

path(

    "price-forecasting/result/<int:pk>/",

    views.price_result,

    name="price_result"

),

path(

    "price-forecasting/delete/<int:pk>/",

    views.delete_price_forecast,

    name="delete_price_forecast"

),
path(

    "export-forecasting/",

    views.export_forecasting,

    name="export_forecasting"

),

path(

    "export-forecasting/result/<int:pk>/",

    views.export_result,

    name="export_result"

),

path(

    "export-forecasting/history/",

    views.export_history,

    name="export_history"

),

path(

    "export-forecasting/delete/<int:pk>/",

    views.delete_export_forecast,

    name="delete_export_forecast"

),
path(

    "crop-quality/",

    views.crop_quality,

    name="crop_quality"

),

path(

    "crop-quality/history/",

    views.crop_quality_history,

    name="crop_quality_history"

),

path(

    "crop-quality/result/<int:pk>/",

    views.crop_quality_result,

    name="crop_quality_result"

),

path(

    "crop-quality/delete/<int:pk>/",

    views.delete_quality_scan,

    name="delete_quality_scan"

),
path(

    "nutrient-deficiency/",

    views.nutrient_deficiency,

    name="nutrient_deficiency"

),

path(

    "nutrient-deficiency/sample/<str:sample_id>/",

    views.nutrient_sample_image,

    name="nutrient_sample_image"

),
path(

    "nutrient-deficiency/upload/",

    views.nutrient_upload,

    name="nutrient_upload"

),

path(

    "nutrient-deficiency/result/<int:pk>/",

    views.nutrient_result,

    name="nutrient_result"

),

path(

    "nutrient-deficiency/history/",

    views.nutrient_history,

    name="nutrient_history"

),

path(

    "nutrient-deficiency/delete/<int:pk>/",

    views.delete_nutrient_scan,

    name="delete_nutrient_scan"

),
path(

    "smart-irrigation/",

    views.smart_irrigation,

    name="smart_irrigation"

),

path(

    "smart-irrigation/result/<int:pk>/",

    views.irrigation_result,

    name="irrigation_result"

),

path(

    "smart-irrigation/history/",

    views.irrigation_history,

    name="irrigation_history"

),

path(

    "smart-irrigation/delete/<int:pk>/",

    views.delete_irrigation_plan,

    name="delete_irrigation_plan"

),
path(

    "soil-classification/",

    views.soil_classification,

    name="soil_classification"

),

path(

    "soil-classification/result/<int:pk>/",

    views.soil_classification_result,

    name="soil_classification_result"

),

path(

    "soil-classification/history/",

    views.soil_classification_history,

    name="soil_classification_history"

),

path(

    "soil-classification/delete/<int:pk>/",

    views.delete_soil_classification,

    name="delete_soil_classification"

),
path(

    "weed-detection/",

    views.weed_detection,

    name="weed_detection"

),

path(

    "weed-detection/result/<int:pk>/",

    views.weed_result,

    name="weed_result"

),

path(

    "weed-detection/image/<int:pk>/",

    views.weed_scan_image,

    name="weed_scan_image"

),

path(

    "weed-detection/history/",

    views.weed_history,

    name="weed_history"

),

path(

    "weed-detection/delete/<int:pk>/",

    views.delete_weed_scan,

    name="delete_weed_scan"

),
]