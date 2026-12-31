from fastapi.testclient import TestClient
import backend.app.routes.analytics_routes as analytics_routes
import backend.app.main as main
import logging
from fastapi import HTTPException

from backend.app.main import app


client = TestClient(app)


# --------------------------------------------------
# Basic API Endpoint Tests
# --------------------------------------------------

def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["database"] == "connected"


def test_summary_endpoint():
    response = client.get("/api/summary")

    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2

    providers = {item["provider"] for item in data}
    assert providers == {"AWS", "Azure"}


def test_service_breakdown_endpoint():
    response = client.get("/api/service-breakdown")

    assert response.status_code == 200
    assert len(response.json()) > 0


def test_daily_trends_endpoint():
    response = client.get("/api/daily-trends")

    assert response.status_code == 200
    assert len(response.json()) > 0


def test_negative_costs_endpoint():
    response = client.get("/api/negative-costs")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_top_services_endpoint():
    response = client.get("/api/top-services?top_n=10")

    assert response.status_code == 200

    data = response.json()
    assert len(data) == 20


def test_top_services_invalid_zero():
    response = client.get("/api/top-services?top_n=0")

    assert response.status_code == 422


def test_top_services_invalid_upper_limit():
    response = client.get("/api/top-services?top_n=101")

    assert response.status_code == 422


def test_region_breakdown_endpoint():
    response = client.get("/api/region-breakdown")

    assert response.status_code == 200
    assert len(response.json()) > 0


def test_category_breakdown_endpoint():
    response = client.get("/api/category-breakdown")

    assert response.status_code == 200
    assert len(response.json()) > 0


# --------------------------------------------------
# Database Health Check Tests
# --------------------------------------------------

def test_health_endpoint_database_failure(monkeypatch):

    class BrokenDatabase:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def fetch_all(self, query):
            raise RuntimeError("Database unavailable")

    monkeypatch.setattr(main, "DuckDBManager", BrokenDatabase)

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database connection unavailable"


def test_health_endpoint_executes_query_and_closes_connection(monkeypatch):
    calls = {"query": None, "closed": False}

    class MockDatabase:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            calls["closed"] = True
            return False

        def fetch_all(self, query):
            calls["query"] = query
            return [(1,)]

    monkeypatch.setattr(main, "DuckDBManager", MockDatabase)

    response = client.get("/health")

    assert response.status_code == 200
    assert calls["query"] == "SELECT 1"
    assert calls["closed"] is True


# --------------------------------------------------
# API Response Schema Tests
# --------------------------------------------------

def test_analytics_response_schema_fields():
    expected_fields = {
        "/api/summary": {
            "provider", "total_records", "positive_cost",
            "negative_cost", "net_cost", "spending_percentage"
        },
        "/api/service-breakdown": {
            "provider", "service", "total_records", "positive_cost",
            "negative_cost", "net_cost", "spending_percentage"
        },
        "/api/daily-trends": {
            "provider", "usage_date", "total_records",
            "positive_cost", "negative_cost", "net_cost"
        },
        "/api/negative-costs": {
            "provider", "total_records", "negative_records",
            "total_negative_cost", "affected_services",
            "negative_record_percentage"
        },
        "/api/top-services": {
            "provider", "service", "total_records", "net_cost", "rank"
        },
        "/api/region-breakdown": {
            "provider", "region", "total_records", "net_cost",
            "negative_cost"
        },
        "/api/category-breakdown": {
            "provider", "category", "total_records", "net_cost",
            "positive_cost", "negative_cost"
        }
    }

    for endpoint, fields in expected_fields.items():
        response = client.get(endpoint)

        assert response.status_code == 200

        data = response.json()

        assert len(data) > 0
        assert set(data[0].keys()) == fields


def test_analytics_response_schemas_in_openapi():
    openapi = client.get("/openapi.json").json()

    endpoints = [
        "/api/summary",
        "/api/service-breakdown",
        "/api/daily-trends",
        "/api/negative-costs",
        "/api/top-services",
        "/api/region-breakdown",
        "/api/category-breakdown"
    ]

    for endpoint in endpoints:
        response_schema = (
            openapi["paths"][endpoint]["get"]
            ["responses"]["200"]["content"]
            ["application/json"]["schema"]
        )

        assert response_schema["type"] == "array"
        assert "items" in response_schema
        assert "$ref" in response_schema["items"]


def test_analytics_response_data_types():
    endpoint_fields = {
        "/api/summary": {
            "string": ["provider"],
            "numeric": [
                "total_records", "positive_cost", "negative_cost",
                "net_cost", "spending_percentage"
            ]
        },
        "/api/service-breakdown": {
            "string": ["provider", "service"],
            "numeric": [
                "total_records", "positive_cost", "negative_cost",
                "net_cost", "spending_percentage"
            ]
        },
        "/api/daily-trends": {
            "string": ["provider", "usage_date"],
            "numeric": [
                "total_records", "positive_cost",
                "negative_cost", "net_cost"
            ]
        },
        "/api/negative-costs": {
            "string": ["provider"],
            "numeric": [
                "total_records", "negative_records",
                "total_negative_cost", "affected_services",
                "negative_record_percentage"
            ]
        },
        "/api/top-services": {
            "string": ["provider", "service"],
            "numeric": ["total_records", "net_cost", "rank"]
        },
        "/api/region-breakdown": {
            "string": ["provider", "region"],
            "numeric": ["total_records", "net_cost", "negative_cost"]
        },
        "/api/category-breakdown": {
            "string": ["provider", "category"],
            "numeric": [
                "total_records", "net_cost",
                "positive_cost", "negative_cost"
            ]
        }
    }

    for endpoint, fields in endpoint_fields.items():
        response = client.get(endpoint)

        assert response.status_code == 200

        for record in response.json():
            for field in fields["string"]:
                assert isinstance(record[field], str)

            for field in fields["numeric"]:
                assert isinstance(record[field], (int, float))
                assert not isinstance(record[field], bool)


def test_analytics_response_required_values_not_null():
    endpoints = [
        "/api/summary",
        "/api/service-breakdown",
        "/api/daily-trends",
        "/api/negative-costs",
        "/api/top-services",
        "/api/region-breakdown",
        "/api/category-breakdown"
    ]

    for endpoint in endpoints:
        response = client.get(endpoint)

        assert response.status_code == 200

        data = response.json()
        assert len(data) > 0

        for record in data:
            for field, value in record.items():
                assert value is not None, (
                    f"{endpoint}: Required field '{field}' is None"
                )


# --------------------------------------------------
# API Parameter Validation Tests
# --------------------------------------------------

def test_top_services_valid_boundary_values():
    for top_n in [1, 100]:
        response = client.get(
            f"/api/top-services?top_n={top_n}"
        )

        assert response.status_code == 200

        data = response.json()
        assert len(data) > 0

        for record in data:
            assert record["rank"] <= top_n
            assert record["rank"] >= 1


def test_top_services_invalid_parameter_types():
    invalid_values = ["abc", "1.5", ""]

    for value in invalid_values:
        response = client.get(
            f"/api/top-services?top_n={value}"
        )

        assert response.status_code == 422


# --------------------------------------------------
# Analytics Error Handling Tests
# --------------------------------------------------

# --------------------------------------------------
# Analytics Error Handling Tests
# --------------------------------------------------

def test_analytics_endpoint_database_failure(monkeypatch, caplog):

    def broken_analytics():
        raise RuntimeError("Database unavailable")

    monkeypatch.setattr(
        analytics_routes,
        "get_provider_cost_summary",
        broken_analytics
    )

    with caplog.at_level(
        logging.ERROR,
        logger="backend.app.routes.analytics_routes"
    ):
        response = client.get("/api/summary")

    assert response.status_code == 500

    assert response.json()["detail"] == (
        "Analytics request failed. Check server logs."
    )

    assert (
        "Analytics execution failed for endpoint: summary"
        in caplog.text
    )

    assert "RuntimeError: Database unavailable" in caplog.text


def test_analytics_endpoint_preserves_http_exception(monkeypatch):

    def forbidden_analytics():
        raise HTTPException(
            status_code=403,
            detail="Access forbidden"
        )

    monkeypatch.setattr(
        analytics_routes,
        "get_provider_cost_summary",
        forbidden_analytics
    )

    response = client.get("/api/summary")

    assert response.status_code == 403
    assert response.json()["detail"] == "Access forbidden"


def test_analytics_endpoint_preserves_not_found_exception(monkeypatch):

    def missing_resource():
        raise HTTPException(
            status_code=404,
            detail="Resource not found"
        )

    monkeypatch.setattr(
        analytics_routes,
        "get_service_cost_breakdown",
        missing_resource
    )

    response = client.get("/api/service-breakdown")

    assert response.status_code == 404
    assert response.json()["detail"] == "Resource not found"


def test_analytics_endpoint_logs_correct_endpoint(monkeypatch, caplog):

    def broken_analytics():
        raise RuntimeError("Region database failure")

    monkeypatch.setattr(
        analytics_routes,
        "get_region_cost_breakdown",
        broken_analytics
    )

    with caplog.at_level(
        logging.ERROR,
        logger="backend.app.routes.analytics_routes"
    ):
        response = client.get("/api/region-breakdown")

    assert response.status_code == 500

    assert (
        "Analytics execution failed for endpoint: region-breakdown"
        in caplog.text
    )


def test_analytics_endpoint_empty_response(monkeypatch):

    def empty_analytics():
        return []

    monkeypatch.setattr(
        analytics_routes,
        "get_provider_cost_summary",
        empty_analytics
    )

    response = client.get("/api/summary")

    assert response.status_code == 200
    assert response.json() == []

# --------------------------------------------------
# CORS Configuration and Security Tests
# --------------------------------------------------

def test_cors_allows_frontend_origin():
    response = client.get(
        "/",
        headers={"Origin": "http://localhost:5173"}
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )


def test_cors_preflight_request():
    response = client.options(
        "/api/summary",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET"
        }
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )
    assert "GET" in response.headers["access-control-allow-methods"]


def test_cors_allows_alternate_frontend_origin():
    response = client.get(
        "/",
        headers={"Origin": "http://127.0.0.1:5173"}
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://127.0.0.1:5173"
    )


def test_cors_rejects_unauthorized_origin():
    response = client.get(
        "/",
        headers={"Origin": "http://unauthorized.example"}
    )

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers
