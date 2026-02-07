from flask import Blueprint, redirect, url_for, abort, render_template
from flask_login import login_required, current_user
from sqlalchemy import select

from .extensions import db, limiter
from .models import Service, Order

bp = Blueprint("orders", __name__)

def require_client():
    if not current_user.is_authenticated:
        abort(401)
    if current_user.role not in ("CLIENT", "ADMIN"):
        abort(403)

def require_provider():
    if not current_user.is_authenticated:
        abort(401)
    if current_user.role not in ("PROVIDER", "ADMIN"):
        abort(403)

@bp.post("/services/<int:service_id>/order")
@login_required
@limiter.limit("10/minute")
def create_order(service_id: int):
    require_client()

    service = db.session.get(Service, service_id)
    if not service or not service.is_active:
        abort(404)

    # Création d'une commande PENDING
    order = Order(service_id=service.id, buyer_id=current_user.id, status="PENDING")
    db.session.add(order)
    db.session.commit()

    return redirect(url_for("orders.my_orders"))

@bp.get("/my/orders")
@login_required
def my_orders():
    # CLIENT voit ses commandes, PROVIDER voit les commandes sur ses services
    if current_user.role in ("CLIENT", "ADMIN"):
        orders = db.session.execute(
            select(Order).where(Order.buyer_id == current_user.id).order_by(Order.id.desc())
        ).scalars().all()
        title = "Mes commandes (client)"
        return render_template("orders_list.html", orders=orders, title=title)

    if current_user.role == "PROVIDER":
        # commandes liées aux services du provider (anti-IDOR)
        orders = db.session.execute(
            select(Order).join(Service, Order.service_id == Service.id)
            .where(Service.owner_id == current_user.id)
            .order_by(Order.id.desc())
        ).scalars().all()
        title = "Commandes reçues (fournisseur)"
        return render_template("orders_list.html", orders=orders, title=title)

    abort(403)

@bp.post("/orders/<int:order_id>/accept")
@login_required
def accept_order(order_id: int):
    require_provider()
    order = db.session.get(Order, order_id)
    if not order:
        abort(404)

    service = db.session.get(Service, order.service_id)
    if current_user.role != "ADMIN" and service.owner_id != current_user.id:
        abort(403)

    order.status = "ACCEPTED"
    db.session.commit()
    return redirect(url_for("orders.my_orders"))

@bp.post("/orders/<int:order_id>/reject")
@login_required
def reject_order(order_id: int):
    require_provider()
    order = db.session.get(Order, order_id)
    if not order:
        abort(404)

    service = db.session.get(Service, order.service_id)
    if current_user.role != "ADMIN" and service.owner_id != current_user.id:
        abort(403)

    order.status = "REJECTED"
    db.session.commit()
    return redirect(url_for("orders.my_orders"))
