import pytest
from app.services.incident_service import seed_default_categories


@pytest.fixture()
def category_id(app):
    with app.app_context():
        return seed_default_categories()[0].id


def test_comments_activity_and_notifications(client, seed_users, category_id):
    # Reporter creates incident
    inc = client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
        json={
            "title": "Redis cache latency spike",
            "description": "P99 latency jumped from 5ms to 400ms on cluster-a.",
            "category_id": category_id,
            "severity": "HIGH",
            "priority": "HIGH",
        },
    ).get_json()["data"]
    inc_id = inc["id"]

    # Admin assigns to Responder -> Responder gets notification
    client.post(
        f"/api/v1/incidents/{inc_id}/assign",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        json={"assignee_id": seed_users["responder_id"], "version": 1},
    )

    resp_notifs = client.get(
        "/api/v1/notifications",
        headers={"Authorization": f"Bearer {seed_users['responder_token']}"},
    ).get_json()
    assert resp_notifs["meta"]["unread_count"] == 1
    notif_id = resp_notifs["data"][0]["id"]

    # Reporter cannot mark Responder's notification as read (IDOR check)
    res = client.patch(
        f"/api/v1/notifications/{notif_id}/read",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
    )
    assert res.status_code == 403

    # Responder marks own notification as read
    res = client.patch(
        f"/api/v1/notifications/{notif_id}/read",
        headers={"Authorization": f"Bearer {seed_users['responder_token']}"},
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["is_read"] is True

    # Responder adds comment -> Reporter gets notification
    res = client.post(
        f"/api/v1/incidents/{inc_id}/comments",
        headers={"Authorization": f"Bearer {seed_users['responder_token']}"},
        json={"content": "Investigating memory fragmentation on primary node."},
    )
    assert res.status_code == 201

    rep_notifs = client.get(
        "/api/v1/notifications",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
    ).get_json()
    assert rep_notifs["meta"]["unread_count"] == 1

    # Activity timeline includes creation, assignment, and comment
    activity = client.get(
        f"/api/v1/incidents/{inc_id}/activity",
        headers={"Authorization": f"Bearer {seed_users['reporter_token']}"},
    ).get_json()["data"]
    actions = [e["action"] for e in activity]
    assert "INCIDENT_CREATED" in actions
    assert "INCIDENT_ASSIGNED" in actions
    assert "COMMENT_ADDED" in actions

    # Global audit logs: Admin allowed, Responder forbidden
    assert (
        client.get(
            "/api/v1/audit-logs",
            headers={"Authorization": f"Bearer {seed_users['responder_token']}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/audit-logs",
            headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        ).status_code
        == 200
    )