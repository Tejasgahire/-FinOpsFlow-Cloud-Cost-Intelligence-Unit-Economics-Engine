# FinOpsFlow API Documentation



**Project:** FinOpsFlow – Cloud Cost Intelligence & Unit Economics Engine

**API Name:** FinOpsFlow API

**Version:** 1.0.0

**Framework:** FastAPI

**Database:** DuckDB

**API Protocol:** REST

**Default Base URL:** `http://127.0.0.1:8000`



---



## 1. API Overview



FinOpsFlow API provides cloud cost analytics for AWS and Microsoft Azure. It retrieves normalized cloud billing data from DuckDB and provides endpoints for cost summaries, service breakdowns, daily trends, negative costs, top-spending services, regional costs and category analysis.



All analytics endpoints use the HTTP GET method.



## 2. Backend Setup



### Requirements

- Python 3.13+

- FastAPI

- Uvicorn

- DuckDB

- Pandas



### Start the Backend



Activate the virtual environment:



```cmd

venv\Scripts\activate

```



Start the FastAPI server:



```cmd

uvicorn backend.app.main:app --reload

```



The API will be available at:



`http://127.0.0.1:8000`



### Interactive API Documentation



FastAPI Swagger UI:



`http://127.0.0.1:8000/docs`



OpenAPI JSON specification:



`http://127.0.0.1:8000/openapi.json`



---



## 3. API Endpoints



### 3.1 Home



**Endpoint:** `GET /`



**Description:** Checks whether the FinOpsFlow API is running.



**Example Response:**



```json

{

  "message": "Welcome to FinOpsFlow API",

  "status": "running",

  "project": "Cloud Cost Intelligence & Unit Economics Engine"

}

```



### 3.2 Database Health Check



**Endpoint:** `GET /health`



**Description:** Checks backend health and DuckDB connectivity.



**Example Response:**



```json

{

  "status": "healthy",

  "service": "FinOpsFlow Backend",

  "database": "connected"

}

```



Returns HTTP 503 if database connectivity is unavailable.



### 3.3 Provider Cost Summary



**Endpoint:** `GET /api/summary`



**Description:** Provides total billing records, positive costs, negative costs, net costs and spending percentages for AWS and Azure.



**Response Fields:**



| Field | Description |

|---|---|

| provider | Cloud provider |

| total_records | Total billing records |

| positive_cost | Sum of positive costs |

| negative_cost | Sum of negative costs |

| net_cost | Net cloud cost |

| spending_percentage | Provider's percentage of total net cost |



### 3.4 Service Cost Breakdown



**Endpoint:** `GET /api/service-breakdown`



**Description:** Provides cloud spending information grouped by provider and service.



**Response Fields:**



| Field | Description |

|---|---|

| provider | Cloud provider |

| service | Cloud service name |

| total_records | Number of billing records |

| positive_cost | Positive cost total |

| negative_cost | Negative cost total |

| net_cost | Net service cost |

| spending_percentage | Service spending percentage within provider |



### 3.5 Daily Cost Trends



**Endpoint:** `GET /api/daily-trends`



**Description:** Provides daily cloud cost information for AWS and Azure.



**Response Fields:**



| Field | Description |

|---|---|

| provider | Cloud provider |

| usage_date | Billing or usage date |

| total_records | Number of billing records |

| positive_cost | Positive cost total |

| negative_cost | Negative cost total |

| net_cost | Net daily cost |



### 3.6 Negative Cost Analysis



**Endpoint:** `GET /api/negative-costs`



**Description:** Analyzes negative billing records for each cloud provider.



**Response Fields:**



| Field | Description |

|---|---|

| provider | Cloud provider |

| total_records | Total billing records |

| negative_records | Number of negative-cost records |

| total_negative_cost | Sum of negative costs |

| affected_services | Number of affected services |

| negative_record_percentage | Percentage of negative records |



### 3.7 Top Spending Services



**Endpoint:** `GET /api/top-services`



**Description:** Returns the highest-spending services for each cloud provider, ranked by net cost.



**Query Parameter:**



| Parameter | Type | Default | Validation |

|---|---|---|---|

| top_n | Integer | 10 | Minimum 1, maximum 100 |



**Example Request:**



`GET /api/top-services?top_n=10`



**Response Fields:**



| Field | Description |

|---|---|

| provider | Cloud provider |

| service | Service name |

| total_records | Number of billing records |

| net_cost | Net service cost |

| rank | Spending rank within provider |



Invalid values outside the permitted range return HTTP 422.



### 3.8 Regional Cost Breakdown



**Endpoint:** `GET /api/region-breakdown`



**Description:** Provides cloud spending information grouped by geographical region.



**Response Fields:**



| Field | Description |

|---|---|

| provider | Cloud provider |

| region | Cloud region |

| total_records | Number of billing records |

| net_cost | Net regional cost |

| negative_cost | Negative cost total |



Missing region values are represented as `Unknown`.



### 3.9 Cost Category Breakdown



**Endpoint:** `GET /api/category-breakdown`



**Description:** Provides cost analysis grouped by cloud service or meter category.



**Response Fields:**



| Field | Description |

|---|---|

| provider | Cloud provider |

| category | Service or meter category |

| total_records | Number of billing records |

| net_cost | Net category cost |

| positive_cost | Positive cost total |

| negative_cost | Negative cost total |



Missing category values are represented as `Unknown`.



---



## 4. HTTP Status Codes



| Status Code | Meaning |

|---|---|

| 200 | Request successful |

| 422 | Invalid request parameters |

| 500 | Analytics execution failed |

| 503 | Database connection unavailable |



---



## 5. Error Handling



The API uses FastAPI HTTP exceptions for error handling.



- Invalid query parameters are rejected through request validation.

- Analytics execution failures return HTTP 500.

- Database connectivity failures return HTTP 503.

- Detailed analytics exceptions are recorded in server logs.



---



## 6. Database Integration



FinOpsFlow uses DuckDB to query normalized cloud billing data.



The analytics services retrieve information from the `focus_normalized` table.



Database connections are managed through the `DuckDBManager` class. Connections are closed after analytics operations.



---



## 7. Postman API Testing



The FinOpsFlow API can be tested using Postman.



**Collection File:**



`postman/FinOpsFlow API.postman_collection.json`



### Testing Steps



1. Start the FastAPI backend.

2. Open Postman.

3. Import the FinOpsFlow API collection.

4. Send GET requests to the available endpoints.

5. Verify response status codes and JSON response fields.



The collection includes requests for the home, health and seven analytics endpoints.



---



## 8. API Endpoint Summary



| Method | Endpoint | Purpose |

|---|---|---|

| GET | `/` | API welcome message |

| GET | `/health` | Backend and database health |

| GET | `/api/summary` | Provider cost summary |

| GET | `/api/service-breakdown` | Service-level cost analysis |

| GET | `/api/daily-trends` | Daily cost trends |

| GET | `/api/negative-costs` | Negative cost analysis |

| GET | `/api/top-services` | Top-spending services |

| GET | `/api/region-breakdown` | Regional cost analysis |

| GET | `/api/category-breakdown` | Category cost analysis |



---



**End of Documentation**
