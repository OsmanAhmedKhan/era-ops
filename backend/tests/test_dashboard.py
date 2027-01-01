import pytest
from app.services.incident_service import seed_default_categories
from tests.conftest import make_token


@pytest.fixture()
def category_id(app):
    with app.app_context():
        return seed_default_categories()[0].id


def test_role_scoped_dashboard_metrics(client, seed_users, category_id):
    # Reporter 1 creates 1 CRITICAL incident
    inc1 = client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
        json={
            "title": "Payment gateway timeout",
            "description": "Stripe webhook requests timing out across workers.",
            "category_id": category_id,
            "severity": "CRITICAL",
            "priority": "CRITICAL",
        },
    ).get_json()["data"]

    # Admin creates a second LOW incident
    client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        json={
            "title": "Minor CSS alignment issue",
            "description": "Footer padding slightly off on tablet viewport.",
            "category_id": category_id,
            "severity": "LOW",
            "priority": "LOW",
        },
    )

    # Admin assigns inc1 to Responder
    client.post(
        f"/api/v1/incidents/{inc1['id']}/assign",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        json={"assignee_id": seed_users["responder_id"], "version": 1},
    )

    # Admin sees all 2 incidents
    admin_sum = client.get(
        "/api/v1/dashboard/summary",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
    ).get_json()["data"]
    assert admin_sum["total_incidents"] == 2
    assert admin_sum["critical_incidents"] == 1

    # Reporter 1 sees only their own 1 incident
    rep_sum = client.get(
        "/api/v1/dashboard/summary",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
    ).get_json()["data"]
    assert rep_sum["total_incidents"] == 1

    # Second reporter with no incidents sees 0
    other_token = make_token("66666666-6666-6666-6666-666666666666", "empty@eraops.dev")
    other_sum = client.get(
        "/api/v1/dashboard/summary",
        headers={"Authorization": f"Bearer {other_token}"},
    ).get_json()["data"]
    assert other_sum["total_incidents"] == 0

    # Responder sees assigned_to_me == 1
    resp_sum = client.get(
        "/api/v1/dashboard/summary",
        headers={"Authorization": f"Bearer {seed_users['responder_token']}"},
    ).get_json()["data"]
    assert resp_sum["assigned_to_me"] == 1

    # Statistics & recent activity return valid data
    stats = client.get(
        "/api/v1/dashboard/statistics",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
    ).get_json()["data"]
    assert stats["by_severity"]["CRITICAL"] == 1
    assert len(stats["by_assignee"]) == 1

    activity = client.get(
        "/api/v1/dashboard/recent-activity",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
    ).get_json()["data"]
    assert len(activity["recent_incidents"]) == 2
    assert len(activity["recent_events"]) >= 3