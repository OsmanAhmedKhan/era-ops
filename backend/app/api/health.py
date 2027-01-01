from flask import Blueprint, jsonify
from sqlalchemy import text
from app.core.extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health_check():
    """Liveness check: confirms the Flask process is running."""
    return jsonify({"status": "ok", "service": "era-ops-api"}), 200


@health_bp.get("/ready")
def readiness_check():
    """Readiness check: confirms database connectivity."""
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ready", "database": "connected"}), 200
    except Exception:
        return jsonify({"status": "unavailable", "database": "unreachable"}), 503