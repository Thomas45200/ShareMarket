from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user
from sqlalchemy import select

from .extensions import db
from .models import User, Service, Order

bp = Blueprint("admin", __name__)

def require_admin():
    if not current_user.is_authenticated:
        abort(401)
    if current_user.role != "ADMIN":
        abort(403)

@bp.get("/admin")
@login_required
def dashboard():
    require_admin()

    users = db.session.execute(select(User).order_by(User.id.desc())).scalars().all()
    services = db.session.execute(select(Service).order_by(Service.id.desc())).scalars().all()
    orders = db.session.execute(select(Order).order_by(Order.id.desc())).scalars().all()

    return render_template("admin_dashboard.html", users=users, services=services, orders=orders)
