from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_user, logout_user, current_user
from sqlalchemy import select

from .extensions import db, limiter
from .models import User
from .security import hash_password, verify_password

bp = Blueprint("auth", __name__)

def _normalize_email(email: str) -> str:
    return (email or "").strip().lower()

@bp.get("/register")
def register_form():
    if current_user.is_authenticated:
        return redirect(url_for("home"))
    return render_template("register.html")

@bp.post("/register")
@limiter.limit("10/minute")
def register_post():
    if current_user.is_authenticated:
        return redirect(url_for("home"))

    email = _normalize_email(request.form.get("email"))
    password = request.form.get("password", "")
    role = request.form.get("role", "CLIENT")

    if not email or "@" not in email:
        return "Email invalide", 400
    if len(password) < 8:
        return "Mot de passe trop court", 400

    # anti élévation de privilèges
    if role not in ("CLIENT", "PROVIDER"):
        role = "CLIENT"

    exists = db.session.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if exists:
        return "Inscription impossible", 400

    user = User(email=email, password_hash=hash_password(password), role=role)
    db.session.add(user)
    db.session.commit()

    login_user(user)
    return redirect(url_for("home"))

@bp.get("/login")
def login_form():
    if current_user.is_authenticated:
        return redirect(url_for("home"))
    return render_template("login.html")

@bp.post("/login")
@limiter.limit("5/minute")
def login_post():
    email = _normalize_email(request.form.get("email"))
    password = request.form.get("password", "")

    user = db.session.execute(select(User).where(User.email == email)).scalar_one_or_none()

    if not user or not user.is_active or not verify_password(user.password_hash, password):
        return "Identifiants invalides", 401

    login_user(user)
    return redirect(url_for("home"))

@bp.post("/logout")
def logout_post():
    logout_user()
    return redirect(url_for("home"))
