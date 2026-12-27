from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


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