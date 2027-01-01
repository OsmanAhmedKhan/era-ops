import pytest
from app.services.incident_service import seed_default_categories
from tests.conftest import make_token


@pytest.fixture()
def default_category_id(app):
    with app.app_context():
        cats = seed_default_categories()
        return cats[0].id


def test_full_incident_lifecycle(client, seed_users, default_category_id):
    # 1. Reporter creates incident
    res = client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
        json={
            "title": "Checkout API returning 502",
            "description": "Production checkout endpoint fails intermittently with 502 Bad Gateway.",
            "category_id": default_category_id,
            "severity": "CRITICAL",
            "priority": "HIGH",
        },
    )
    assert res.status_code == 201
    inc = res.get_json()["data"]
    assert inc["incident_number"] == "INC-0001"
    assert inc["status"] == "OPEN"
    inc_id = inc["id"]

    # 2. Reporter cannot assign
    res = client.post(
        f"/api/v1/incidents/{inc_id}/assign",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
        json={"assignee_id": seed_users["responder_id"], "version": 1},
    )
    assert res.status_code == 403

    # 3. Admin assigns to Responder
    res = client.post(
        f"/api/v1/incidents/{inc_id}/assign",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        json={"assignee_id": seed_users["responder_id"], "version": 1},
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["version"] == 2

    # 4. Responder cannot jump straight to RESOLVED from OPEN
    res = client.post(
        f"/api/v1/incidents/{inc_id}/resolve",
        headers={"Authorization": f"Bearer {seed_users['responder_token']}"},
        json={"resolution_summary": "Restarted pods and verified traffic.", "version": 2},
    )
    assert res.status_code == 409

    # 5. Responder transitions OPEN -> IN_PROGRESS -> RESOLVED
    res = client.post(
        f"/api/v1/incidents/{inc_id}/status",
        headers={"Authorization": f"Bearer {seed_users['responder_token']}"},
        json={"status": "IN_PROGRESS", "version": 2},
    )
    assert res.status_code == 200

    res = client.post(
        f"/api/v1/incidents/{inc_id}/resolve",
        headers={"Authorization": f"Bearer {seed_users['responder_token']}"},
        json={"resolution_summary": "Fixed upstream timeout config and verified 200 OK.", "version": 3},
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["status"] == "RESOLVED"

    # 6. Admin closes incident
    res = client.post(
        f"/api/v1/incidents/{inc_id}/status",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        json={"status": "CLOSED", "version": 4},
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["status"] == "CLOSED"

    # 7. Admin reopens incident with reason
    res = client.post(
        f"/api/v1/incidents/{inc_id}/reopen",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        json={"reason": "502 errors reappeared after traffic spike.", "version": 5},
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["status"] == "OPEN"


def test_reporter_isolation_and_optimistic_locking(client, seed_users, default_category_id):
    # Reporter 1 creates an incident
    res = client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
        json={
            "title": "Database connection pool exhausted",
            "description": "Queries timing out during peak load in eu-west.",
            "category_id": default_category_id,
            "severity": "HIGH",
            "priority": "HIGH",
        },
    )
    inc_id = res.get_json()["data"]["id"]

    # Second independent reporter cannot view Reporter 1's incident
    other_token = make_token("55555555-5555-5555-5555-555555555555", "other@eraops.dev")
    res = client.get(
        f"/api/v1/incidents/{inc_id}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert res.status_code == 403

    # Stale version update returns 409 Conflict
    res = client.patch(
        f"/api/v1/incidents/{inc_id}",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
        json={"title": "Updated title", "version": 99},
    )
    assert res.status_code == 409