import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})
    return app.test_client()


def make_report(client, **overrides):
    payload = {"location": "Velachery", "waste_type": "Plastic", "priority": "High",
               "description": "Bottles near bus stop"}
    payload.update(overrides)
    return client.post("/api/reports", json=payload)


def test_pages_load(client):
    assert client.get("/").status_code == 200
    assert client.get("/dashboard").status_code == 200


def test_create_and_get_report(client):
    response = make_report(client)
    assert response.status_code == 201
    report = response.get_json()
    assert report["status"] == "Reported"

    fetched = client.get(f"/api/reports/{report['id']}").get_json()
    assert fetched["location"] == "Velachery"


def test_validation_errors(client):
    response = make_report(client, location="  ", waste_type="Glass")
    assert response.status_code == 400
    errors = response.get_json()["errors"]
    assert "location" in errors and "waste_type" in errors


def test_update_status(client):
    report_id = make_report(client).get_json()["id"]
    response = client.patch(f"/api/reports/{report_id}", json={"status": "Resolved"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "Resolved"

    bad = client.patch(f"/api/reports/{report_id}", json={"status": "Done"})
    assert bad.status_code == 400


def test_filter_reports(client):
    make_report(client, waste_type="Plastic")
    make_report(client, waste_type="Organic")
    result = client.get("/api/reports?waste_type=Organic").get_json()
    assert len(result) == 1 and result[0]["waste_type"] == "Organic"


def test_delete_report(client):
    report_id = make_report(client).get_json()["id"]
    assert client.delete(f"/api/reports/{report_id}").status_code == 204
    assert client.get(f"/api/reports/{report_id}").status_code == 404


def test_stats(client):
    make_report(client, location="Adyar", priority="High")
    second = make_report(client, location="Adyar", waste_type="Organic").get_json()
    client.patch(f"/api/reports/{second['id']}", json={"status": "Resolved"})

    stats = client.get("/api/stats").get_json()
    assert stats["total"] == 2
    assert stats["resolved"] == 1
    assert stats["resolution_rate"] == 50.0
    assert stats["by_waste_type"] == {"Organic": 1, "Plastic": 1}
    assert stats["hotspots"] == [{"location": "Adyar", "total": 1}]
