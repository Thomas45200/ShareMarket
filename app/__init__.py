import os
from flask import Flask, render_template
from flask_talisman import Talisman
from dotenv import load_dotenv
from .models import User
from .extensions import db, login_manager, limiter



def create_app():
    load_dotenv()

    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///sharemarket.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Cookies de session sécurisés (démontrable)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    db.init_app(app)
    login_manager.init_app(app)
    limiter.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))


    # Headers de sécurité + CSP simple
    Talisman(app, content_security_policy={
        "default-src": "'self'",
        "style-src": ["'self'", "'unsafe-inline'"],
        "script-src": "'self'",
    })

    @app.get("/")
    def home():
        return render_template("services.html", services=[])
    
    from .routes_auth import bp as auth_bp
    app.register_blueprint(auth_bp)

    from .routes_services import bp as services_bp
    app.register_blueprint(services_bp)

    from .routes_orders import bp as orders_bp
    app.register_blueprint(orders_bp)

    from .routes_admin import bp as admin_bp
    app.register_blueprint(admin_bp)

    return app