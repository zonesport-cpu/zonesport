import os
from getpass import getpass
from datetime import timedelta
import click
from flask import Flask, jsonify, render_template
from dotenv import load_dotenv
from flask_wtf.csrf import CSRFError
from werkzeug.security import check_password_hash
from .mongo_db import get_db, initialize_database, ping_mongo
from .auth import auth
from .views import main
from .extensions import csrf, limiter

def create_app():
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
    app = Flask(__name__)
    secret_key = os.getenv("SECRET_KEY", "").strip()
    if len(secret_key) < 32:
        raise RuntimeError("Define una SECRET_KEY segura de al menos 32 caracteres en .env.")

    app.config.update(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        SESSION_REFRESH_EACH_REQUEST=False,
        DEBUG=False,
        TEMPLATES_AUTO_RELOAD=True,
        RATELIMIT_STORAGE_URI=os.getenv("RATELIMIT_STORAGE_URI", "memory://"),
    )
    csrf.init_app(app)
    limiter.init_app(app)
    app.register_blueprint(auth)
    app.register_blueprint(main)

    # MongoDB Atlas is the only application database. Indexes protect unique
    # accounts and booking slots; the catalogue is seeded only on a new database.
    initialize_database()

    @app.cli.command("bootstrap-admin")
    @click.argument("email")
    def bootstrap_admin(email):
        """Promote an existing account after verifying its current password."""
        email = email.strip().lower()
        user = get_db().users.find_one({"email": email, "is_active": True})
        if not user:
            raise click.ClickException("No existe una cuenta activa con ese correo. Regístrala primero.")
        current_admin = get_db().users.find_one({"roles": "admin"}, {"id": 1})
        if current_admin and current_admin["id"] != user["id"]:
            raise click.ClickException("Ya existe una cuenta administradora. Las demás cuentas deben seguir como clientes.")
        password = getpass("Contraseña actual de esa cuenta: ")
        if not check_password_hash(user["password_hash"], password):
            raise click.ClickException("La contraseña no coincide; no se hicieron cambios.")
        get_db().users.update_one({"id": user["id"]}, {"$addToSet": {"roles": "admin"}})
        click.echo("Cuenta administradora configurada. Cierra e inicia sesión para actualizar tu acceso.")

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.get("/health")
    def health():
        mongo_ok = ping_mongo()
        status = 200 if mongo_ok else 503
        return jsonify(estado="correcto" if status == 200 else "error",
                       mongodb="conectado" if mongo_ok else "no disponible"), status

    @app.errorhandler(404)
    def not_found(_):
        return render_template("message.html", title="Página no encontrada", message="No encontramos esa página."), 404

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("message.html", title="Acceso restringido", message="Tu cuenta no tiene permiso para ver esta página."), 403

    @app.errorhandler(500)
    def server_error(_):
        return render_template("message.html", title="Algo salió mal", message="Ocurrió un error. Intenta nuevamente."), 500

    @app.errorhandler(429)
    def rate_limited(_):
        return render_template("message.html", title="Intenta más tarde", message="Se alcanzó el límite de intentos. Espera un momento y vuelve a intentarlo."), 429

    @app.errorhandler(CSRFError)
    def csrf_error(_):
        return render_template("message.html", title="Formulario vencido", message="Recarga la página e inténtalo otra vez."), 400
    return app
