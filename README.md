
# AgriSetu

### AI-Powered Agricultural Intelligence and Marketplace Platform

AgriSetu is a full-stack agricultural platform that combines
machine learning, computer vision, agricultural decision support,
digital commerce, and community collaboration.

## Key Highlights

- Four role-based dashboards: Farmer, Buyer, Seller, Administrator
- 11 agricultural intelligence and decision-support tools
- Groq-powered multilingual AI Assistant
- Integrated crop and agricultural product marketplace
- Inventory management and demand forecasting
- Community networking and private messaging
- 714 passing automated tests

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, Django |
| Frontend | HTML, CSS, JavaScript, Bootstrap |
| Database | SQLite (local development), Django ORM |
| Machine Learning | Scikit-learn, XGBoost |
| Deep Learning | TensorFlow, Keras, MobileNetV2 |
| Computer Vision | YOLO11n |
| Generative AI | Groq API |
| Testing | Django TestCase, unittest.mock |

## Core Features

### Farmer Dashboard

- Agricultural intelligence tools
- Crop recommendation and disease detection
- Crop yield and quality analysis
- Smart irrigation planning
- Farm diary and calendar
- Crop season and farm finance management
- Crop marketplace listings

### Buyer Dashboard

- Browse and compare agricultural crops
- Saved crops and purchase requests
- Agricultural product shopping cart
- Order tracking
- Ratings and verified purchase reviews

### Seller Dashboard

- Product and inventory management
- Stock movement history
- Product order management
- Sales analytics
- Demand forecasting
- Inventory-based product recommendations

### Administration

- User account management
- Marketplace listing moderation
- Order monitoring
- AI usage analytics
- Review report moderation
- Administration audit logs

### Community and AI Assistant

- Community posts and discussions
- Member connections
- Private messaging
- Group management
- Multilingual AI conversations

## Machine Learning Modules

| Module | Model or Method |
|---|---|
| Crop Recommendation | Random Forest indicated |
| Plant Disease Detection | Keras image classifier |
| Fertilizer Recommendation | Research prototype |
| Yield Prediction | Extra Trees Regressor |
| Crop Quality Analysis | MobileNetV2 |
| Nutrient Deficiency | Frozen MobileNetV2 |
| Weed Detection | YOLO11n |
| Soil Classification | Rule-based classification |
| Crop Price Forecasting | Historical forecasting |
| Export Forecasting | Historical forecasting |
| Smart Irrigation | Data-driven calculations |

The crop quality model achieved 95.59% accuracy on
726 accepted test images, with 94.04% coverage across
772 test images.

Detailed model information and limitations:
[ML Model Documentation](docs/ML_MODELS.md)

## System Architecture

```mermaid
flowchart TD
    U[Farmers, Buyers, Sellers, Administrators]
    U --> UI[Responsive Web Interface]
    UI --> DJ[Django Application]
    DJ --> AUTH[Authentication and Access Control]
    DJ --> MKT[Marketplace and Orders]
    DJ --> FARM[Farm Management]
    DJ --> COM[Community]
    DJ --> AI[Agricultural Intelligence]
    DJ --> LLM[AI Assistant]
    AUTH --> DB[(Application Database)]
    MKT --> DB
    FARM --> DB
    COM --> DB
    AI --> ML[ML Models and Prediction Workers]
    AI --> DB
    LLM --> GROQ[Groq API]
    LLM --> DB
```

## Security and Reliability

- Role-based access control
- Email verification and account recovery
- Password hashing
- CSRF protection
- Request rate limiting
- Transaction-based order and stock updates
- Private conversation access restrictions
- Administrative audit logs
- Automated regression testing

## Testing

The application passed all 714 automated tests during
local verification.

```bash
python manage.py check
python manage.py test
```
## Project Screenshots

### Farmer Dashboard

![Farmer Dashboard](docs/screenshots/farmer-dashboard.png)

### Plant Disease Detection

![Disease Detection](docs/screenshots/disease-detection.png)

### Agricultural Marketplace

![Marketplace](docs/screenshots/marketplace.png)

### Seller Analytics

![Seller Analytics](docs/screenshots/seller-analytics.png)

### AI Assistant

![AI Assistant](docs/screenshots/ai-assistant.png)

## Local Setup

### Prerequisites

- Python 3.13.5
- Pip
- Supported web browser
- Required ML model artifacts
- Groq API key for live AI conversations

### 1. Main Python Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Fertilizer Prediction Environment

```powershell
python -m venv .venv_fertilizer
& .\.venv_fertilizer\Scripts\python.exe -m pip install -r requirements_fertilizer.txt
```

### 3. Environment Configuration

Create a local `.env` file from `.env.example` if
one does not already exist.

```powershell
if (-not (Test-Path .\.env)) {
    Copy-Item .\.env.example .\.env
}
```

Configure the required API keys and email settings.

### 4. Machine Learning Artifacts

Restore the required trained model files to their
original locations under `ml_models/`.

Large model artifacts and historical databases are
maintained separately from the source repository.

Prediction worker scripts:

- `scripts/fertilizer_worker.py`
- `scripts/yield_worker.py`
- `scripts/weed_inference_worker.py`

### 5. Database Setup

```powershell
python manage.py migrate
```

### 6. Run the Application

```powershell
python manage.py runserver
```

Open http://127.0.0.1:8000/

### 7. Run Automated Tests

```powershell
python manage.py check
python manage.py test
```

The project passed 714 automated tests in the
Windows development environment.

A clean installation on a new machine has not
yet been independently verified.


## Limitations

Some agricultural models are experimental research
prototypes. Their outputs are intended for decision
support and require real-world validation.

Online payment processing is not enabled.

## Repository Distribution

This repository contains the AgriSetu application
source code, documentation and prediction workers.

Trained model weights, historical datasets, local
databases and private configuration are distributed
separately.

The reported 714 passing automated tests were
obtained using the complete local development
environment, including its required artifacts.

## Author

**Gaurav Dinesh Ahirrao**

Bachelor of Engineering - Electronics and
Telecommunication Engineering

Interests: Artificial Intelligence, Machine Learning,
Python Development and Software Engineering.
