from datetime import datetime, timedelta, timezone
import jwt
import pytest
from app import create_app
from app.core.extensions import db as _db
from app.models.user import UserProfile, UserRole

TEST_JWT_SECRET = "test-super-secret-jwt-key-for-era-ops-32b"
TEST_SUPABASE_URL = "https://test-project.supabase.co"


@pytest.fixture()
def app():
    app = create_app("testing")
    app.config["SUPABASE_JWT_SECRET"] = TEST_JWT_SECRET
    app.config["SUPABASE_URL"] = TEST_SUPABASE_URL

    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def make_token(user_id: str, email: str, expired: bool = False) -> str:
    now = datetime.now(timezone.utc)
    exp = now - timedelta(minutes=5) if expired else now + timedelta(hours=1)
    payload = {
        "sub": user_id,
        "email": email,
        "aud": "authenticated",
        "iss": f"{TEST_SUPABASE_URL}/auth/v1",
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def seed_users(app):
    with app.app_context():
        admin = UserProfile(
            id="11111111-1111-1111-1111-111111111111",
            email="admin@eraops.dev",
            display_name="Admin User",
            role=UserRole.ADMIN,
        )
        responder = UserProfile(
            id="22222222-2222-2222-2222-222222222222",
            email="responder@eraops.dev",
            display_name="Responder User",
            role=UserRole.RESPONDER,
        )
        reporter = UserProfile(
            id="33333333-3333-3333-3333-333333333333",
            email="reporter@eraops.dev",
            display_name="Reporter User",
            role=UserRole.REPORTER,
        )
        _db.session.add_all([admin, responder, reporter])
        _db.session.commit()
        return {
            "admin_token": make_token(admin.id, admin.email),
            "responder_token": make_token(responder.id, responder.email),
            "reporter_token": make_token(reporter.id, reporter.email),
            "admin_id": admin.id,
            "responder_id": responder.id,
            "reporter_id": reporter.id,
        }