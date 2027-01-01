from app.models.audit import AuditEvent
from tests.conftest import make_token


def test_health_and_ready(client):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200


def test_unauthenticated_rejected(client):
    res = client.get("/api/v1/users/me")
    assert res.status_code == 401


def test_expired_token_rejected(client):
    expired = make_token("99999999-9999-9999-9999-999999999999", "exp@eraops.dev", expired=True)
    res = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {expired}"})
    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "TOKEN_EXPIRED"


def test_first_login_auto_provisions_reporter(client):
    token = make_token("44444444-4444-4444-4444-444444444444", "newuser@eraops.dev")
    res = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["role"] == "REPORTER"
    assert data["email"] == "newuser@eraops.dev"


def test_reporter_and_responder_cannot_list_users(client, seed_users):
    for role_key in ("reporter_token", "responder_token"):
        res = client.get(
            "/api/v1/users",
            headers={"Authorization": f"Bearer {seed_users[role_key]}"},
        )
        assert res.status_code == 403


def test_admin_can_change_role_and_audit_is_logged(app, client, seed_users):
    res = client.patch(
        f"/api/v1/users/{seed_users['reporter_id']}/role",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        json={"role": "RESPONDER"},
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["role"] == "RESPONDER"

    with app.app_context():
        audit = AuditEvent.query.filter_by(
            action="ROLE_CHANGED", entity_id=seed_users["reporter_id"]
        ).first()
        assert audit is not None
        assert audit.previous_state == {"role": "REPORTER"}
        assert audit.new_state == {"role": "RESPONDER"}


def test_cannot_demote_last_admin(client, seed_users):
    res = client.patch(
        f"/api/v1/users/{seed_users['admin_id']}/role",
        headers={"Authorization": f"Bearer {seed_users['admin_token']}"},
        json={"role": "REPORTER"},
    )
    assert res.status_code == 409