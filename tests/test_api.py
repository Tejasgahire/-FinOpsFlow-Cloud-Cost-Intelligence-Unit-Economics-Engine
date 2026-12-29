from fastapi.testclient import TestClient

from backend.app.main import app
import backend.app.main as main

client = TestClient(app)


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