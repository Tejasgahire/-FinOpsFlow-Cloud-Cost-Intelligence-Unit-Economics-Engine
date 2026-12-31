# FinOpsFlow – Cloud Cost Intelligence and Unit Economics Engine

**Team No:** 17
**Domain:** Data Analytics
**Organization:** Infotact Solutions

## Project Overview

FinOpsFlow is a Cloud Cost Intelligence and Unit Economics Engine designed to analyze AWS and Azure cloud billing data. It provides insights into cloud spending, service-wise costs, regional expenses, daily cost trends, and negative billing adjustments.

## Team Members

1. Tejas Gahire – Team Lead, Backend & Database
2. Nisha Richel – Frontend & Machine Learning
3. Vaishnavi Bhatsangave – Data Cleaning & Transformation
4. Narmada Somgani – Data Ingestion & Documentation

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API development |
| DuckDB | Analytical database |
| Pandas | Data processing |
| PyArrow | Parquet data handling |
| Pydantic | API response validation |
| Pytest | Automated testing |
| dbt | Data transformation |
| React + Vite | Frontend development |
| Git & GitHub | Version control |

## Project Structure

```text
FinOpsFlow/
│
├── backend/
│   └── app/
│       ├── main.py
│       ├── routes/
│       │   └── analytics_routes.py
│       ├── schemas/
│       │   └── analytics_schemas.py
│       └── services/
│           └── analytics.py
│
├── database/
│   ├── duckdb_manager.py
│   └── parquet_loader.py
│
├── data/
│   ├── processed/
│   └── normalized/
│
├── tests/
│   ├── test_api.py
│   └── test_duckdb_manager.py
│
├── dbt_project/
├── postman/
├── requirements.txt
└── README.md
```

## Backend Setup Instructions

### 1. Prerequisites

- Python 3.13 or compatible version
- Git
- Windows, Linux, or macOS

### 2. Clone the Repository

```bash
git clone <git clone https://github.com/Tejasgahire/-FinOpsFlow-Cloud-Cost-Intelligence-Unit-Economics-Engine.git>
cd FinOpsFlow
```

### 3. Create Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```cmd
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Database and Dataset Setup

The backend uses DuckDB to analyze processed and normalized AWS and Azure billing datasets stored in Parquet format.

Ensure the required datasets are available in:

- `data/processed/`
- `data/normalized/`

The DuckDB database is maintained in the project's data directory.
Note: The AWS and Azure datasets must be available in the required directories before running the backend.
### 6. Start Backend Server

Run from the project root directory:

```bash
uvicorn backend.app.main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

## API Documentation

Interactive Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

Health check:

```text
http://127.0.0.1:8000/health
```

## Backend API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Backend welcome message |
| GET | `/health` | Database connectivity status |
| GET | `/api/summary` | Provider-wise cost summary |
| GET | `/api/service-breakdown` | Service-wise cost analysis |
| GET | `/api/daily-trends` | Daily cloud spending trends |
| GET | `/api/negative-costs` | Negative billing analysis |
| GET | `/api/top-services?top_n=10` | Top cloud services by cost |
| GET | `/api/region-breakdown` | Region-wise cost analysis |
| GET | `/api/category-breakdown` | Category-wise cost analysis |

## Frontend Integration

The backend supports frontend communication through FastAPI CORS middleware.

Configured frontend origins:

```text
http://localhost:5173
http://127.0.0.1:5173
```

Frontend API base URL:

```text
http://127.0.0.1:8000
```

## Testing

Run the complete automated test suite:

```bash
python -m pytest -v
```

The backend test suite currently contains **41 passing tests**.

## API Testing

The APIs can be tested using:

- Swagger UI
- Postman collection
- cURL commands

## Current Development Status

- AWS and Azure dataset integration – Completed
- Data cleaning and FOCUS normalization – Completed
- DuckDB database integration – Completed
- FastAPI backend development – Completed
- Seven analytics APIs – Completed
- API validation and error handling – Completed
- Structured logging – Completed
- CORS configuration – Completed
- Automated backend testing – Completed
- Frontend integration – In progress
- Machine learning anomaly detection integration – Pending

## Project Objective

The objective of FinOpsFlow is to provide a centralized platform for cloud cost monitoring, analytics, and optimization insights across AWS and Azure.