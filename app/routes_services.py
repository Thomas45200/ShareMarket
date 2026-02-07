from flask import Blueprint, render_template, request, redirect, url_for, abort
from flask_login import login_required, current_user
from sqlalchemy import select

from .extensions import db, limiter
from .models import Service

bp = Blueprint("services", __name__)

def require_provider():
    # RBAC simple et démontrable
    if not current_user.is_authenticated:
        abort(401)
    if current_user.role not in ("PROVIDER", "ADMIN"):
        abort(403)

@bp.get("/services")
def services_list():
    services = db.session.execute(
        select(Service).where(Service.is_active == True).order_by(Service.id.desc())
    ).scalars().all()
    return render_template("services_list.html", services=services)

@bp.get("/services/new")
@login_required
def service_new_form():
    require_provider()
    return render_template("service_new.html")

@bp.post("/services/new")
@login_required
@limiter.limit("10/minute")  # anti spam création
def service_new_post():
    require_provider()

    title = (request.form.get("title") or "").strip()
    description = (request.form.get("description") or "").strip()
    price = (request.form.get("price") or "").strip()

    # Validation minimale
    if not title or len(title) > 120:
        return "Titre invalide", 400
    if not description or len(description) > 2000:
        return "Description invalide", 400
    if not price.isdigit():
        return "Prix invalide", 400

    price_cents = int(price) * 100
    if price_cents < 0:
        return "Prix invalide", 400

    s = Service(
        owner_id=current_user.id,
        title=title,
        description=description,
        price_cents=price_cents,
        is_active=True
    )
    db.session.add(s)
    db.session.commit()

    return redirect(url_for("services.services_list"))

@bp.post("/services/<int:service_id>/delete")
@login_required
def service_delete(service_id: int):
    service = db.session.get(Service, service_id)
    if not service:
        abort(404)

    # Anti-IDOR : seul owner (ou admin)
    if current_user.role != "ADMIN" and service.owner_id != current_user.id:
        abort(403)

    service.is_active = False
    db.session.commit()
    return redirect(url_for("services.services_list"))
