# AgriSetu - Machine Learning Documentation

## Overview

AgriSetu integrates machine learning, computer vision,
forecasting, and data-driven agricultural decision-support
tools into a modular Django application.

## Model Inventory

| Module | Technology | Evaluation or Dataset |
|---|---|---|
| Crop Recommendation | Random Forest indicated | Metrics pending verification |
| Plant Disease Detection | TensorFlow/Keras | 38 classes |
| Fertilizer Recommendation | Research prototype | 99 records |
| Yield Prediction | Extra Trees Regressor | 19,577 records |
| Crop Quality | MobileNetV2 | 95.59% accepted-image accuracy |
| Nutrient Deficiency | Frozen MobileNetV2 | 5 classes |
| Weed Detection | YOLO11n | mAP50: 43.78% |
| Soil Classification | Rules and XGBoost prototype | Prototype disabled |
| Crop Price Forecasting | Historical and hybrid forecasting | Baseline comparison |
| Export Forecasting | Historical forecasting | Data through 2024 |
| Smart Irrigation | Data-driven calculations | Weather, crop and soil data |

## Crop Quality Model

- Architecture: MobileNetV2
- Classification categories: 24
- Test images: 772
- Accepted images: 726
- Rejected images: 46
- Accepted-image accuracy: 95.59%
- Test coverage: 94.04%

## Weed Detection Model

- Architecture: YOLO11n
- Classes: 15
- Test images: 225
- Precision: 56.27%
- Recall: 38.00%
- mAP@50: 43.78%
- mAP@75: 18.05%
- mAP@50-95: 21.13%

This model remains experimental and requires further
improvement and real-world validation.

## Yield Prediction

- Algorithm: Extra Trees Regressor
- Dataset records: 19,577
- Input features: 8
- Status: Historical research prototype

## Model Integration

The Django intelligence module separates prediction
services, input forms, application views, historical
records and model artifacts.

Dedicated prediction workers handle models requiring
separate Python environments.

## Limitations

- Recorded metrics are taken from existing model
  configuration files.
- Independent reproduction of all evaluation results
  has not been completed.
- Fertilizer recommendation is based on a small
  research dataset.
- The XGBoost soil classification prototype is disabled.
- Nutrient deficiency and weed detection require
  further external validation.
- Price forecast ranges have not completed
  independent validation.
- Predictions are decision-support estimates,
  not guaranteed agricultural outcomes.

## Application Testing

- Automated Django tests: 714
- Passed: 714
- Failed: 0

Application tests verify software functionality and
do not establish machine learning model accuracy.