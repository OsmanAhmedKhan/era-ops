from functools import wraps
from flask import current_app, g, jsonify, request
import jwt
from jwt import PyJWKClient
from app.core.extensions import db
from app.models.user import UserProfile, UserRole

_jwks_clients: dict[str, PyJWKClient] = {}


def _get_jwks_client(supabase_url: str) -> PyJWKClient:
    jwks_url = f"{supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
    if jwks_url not in _jwks_clients:
        _jwks_clients[jwks_url] = PyJWKClient(jwks_url, cache_keys=True)
    return _jwks_clients[jwks_url]


def verify_supabase_token(token: str) -> dict:
    """Verify JWT signature, expiry, audience, and issuer."""
    header = jwt.get_unverified_header(token)
    alg = header.get("alg", "")
    supabase_url = current_app.config.get("SUPABASE_URL", "").rstrip("/")
    jwt_secret = current_app.config.get("SUPABASE_JWT_SECRET", "")

    decode_kwargs = {
        "audience": "authenticated",
        "options": {"require": ["exp", "sub"]},
    }
    if supabase_url:
        decode_kwargs["issuer"] = f"{supabase_url}/auth/v1"

    if alg == "HS256":
        if not jwt_secret:
            raise jwt.InvalidTokenError("JWT secret is not configured.")
        return jwt.decode(token, jwt_secret, algorithms=["HS256"], **decode_kwargs)

    if alg in ("RS256", "ES256"):
        if not supabase_url:
            raise jwt.InvalidTokenError("SUPABASE_URL is not configured for JWKS.")
        signing_key = _get_jwks_client(supabase_url).get_signing_key_from_jwt(token)
        return jwt.decode(token, signing_key.key, algorithms=[alg], **decode_kwargs)

    raise jwt.InvalidAlgorithmError(f"Unsupported JWT algorithm: {alg}")


def _get_or_create_profile(claims: dict) -> UserProfile:
    user_id = claims["sub"]
    profile = db.session.get(UserProfile, user_id)
    if profile:
        return profile

    email = claims.get("email") or f"{user_id}@unknown.local"
    user_meta = claims.get("user_metadata") or {}
    display_name = (
        user_meta.get("display_name")
        or user_meta.get("full_name")
        or email.split("@")[0]
    )

    profile = UserProfile(
        id=user_id,
        email=email.lower(),
        display_name=display_name[:120],
        role=UserRole.REPORTER,  # Always enforce safe default role
        is_active=True,
    )
    db.session.add(profile)
    db.session.commit()
    return profile


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "UNAUTHORIZED",
                            "message": "Missing or invalid Authorization header.",
                        }
                    }
                ),
                401,
            )

        token = auth_header.split(" ", 1)[1].strip()
        try:
            claims = verify_supabase_token(token)
        except jwt.ExpiredSignatureError:
            return (
                jsonify(
                    {
                        "error": {
                            "code": "TOKEN_EXPIRED",
                            "message": "Authentication token has expired.",
                        }
                    }
                ),
                401,
            )
        except jwt.PyJWTError:
            return (
                jsonify(
                    {
                        "error": {
                            "code": "INVALID_TOKEN",
                            "message": "Authentication token is invalid.",
                        }
                    }
                ),
                401,
            )

        profile = _get_or_create_profile(claims)
        if not profile.is_active:
            return (
                jsonify(
                    {
                        "error": {
                            "code": "ACCOUNT_DISABLED",
                            "message": "This user account is inactive.",
                        }
                    }
                ),
                403,
            )

        g.current_user = profile
        return fn(*args, **kwargs)

    return wrapper


def require_role(*allowed_roles: UserRole):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if g.current_user.role not in allowed_roles:
                return (
                    jsonify(
                        {
                            "error": {
                                "code": "FORBIDDEN",
                                "message": "You do not have permission to perform this action.",
                            }
                        }
                    ),
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator