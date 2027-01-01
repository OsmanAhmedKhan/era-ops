import click
from flask import Flask
from app.core.extensions import db
from app.models.user import UserProfile, UserRole
from app.services.incident_service import seed_default_categories


def register_cli_commands(app: Flask) -> None:
    @app.cli.command("bootstrap-admin")
    @click.option("--email", required=True, help="Email of an existing user to promote to ADMIN.")
    def bootstrap_admin(email: str):
        """Promote an existing user profile to ADMIN safely via CLI."""
        user = UserProfile.query.filter_by(email=email.lower()).first()
        if not user:
            click.echo(f"Error: No user profile found with email '{email}'. Log in once first.")
            raise SystemExit(1)

        user.role = UserRole.ADMIN
        db.session.commit()
        click.echo(f"Success: {user.email} is now an ADMIN.")

    @app.cli.command("seed-categories")
    def seed_categories():
        """Seed default incident categories."""
        created = seed_default_categories()
        click.echo(f"Seeded {len(created)} new categories.")