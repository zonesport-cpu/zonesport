import os
from getpass import getpass
from datetime import timedelta
import click
from flask import Flask, jsonify, render_template
from dotenv import load_dotenv
from flask_wtf.csrf import CSRFError
from werkzeug.security import check_password_hash, generate_password_hash
from .mongo_db import get_db, initialize_database, ping_mongo, log_event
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

    # Keep the web process alive during a temporary Atlas outage so that the
    # health endpoint can report the dependency failure instead of restarting
    # the service in a loop. Database-backed routes already handle unavailable
    # storage and return a user-facing error.
    try:
        initialize_database()
    except Exception as exc:
        # Log only the exception class: driver messages may include connection
        # details, so never write them to application logs.
        app.logger.error(
            "MongoDB initialization failed at startup (%s); /health will report unavailable.",
            type(exc).__name__,
        )

    @app.cli.command("bootstrap-admin")
    @click.argument("email")
    def bootstrap_admin(email):
        """Promote an existing account after verifying its current password."""
        email = email.strip().lower()
        try:
            db = get_db()
            user = db.users.find_one({"email": email, "is_active": True})
        except Exception as exc:
            raise click.ClickException(
                f"No se pudo consultar MongoDB Atlas ({type(exc).__name__}). "
                "Revisa MONGO_URI, el acceso de red de Atlas y vuelve a intentarlo."
            ) from None
        if not user:
            raise click.ClickException("No existe una cuenta activa con ese correo. Regístrala primero.")
        try:
            current_admin = db.users.find_one({"roles": "admin"}, {"id": 1})
        except Exception as exc:
            raise click.ClickException(
                f"No se pudo verificar el administrador existente ({type(exc).__name__}). "
                "Revisa la conexión a Atlas y vuelve a intentarlo."
            ) from None
        if current_admin and current_admin["id"] != user["id"]:
            raise click.ClickException("Ya existe una cuenta administradora. Las demás cuentas deben seguir como clientes.")
        password = getpass("Contraseña actual de esa cuenta: ")
        if not check_password_hash(user["password_hash"], password):
            raise click.ClickException("La contraseña no coincide; no se hicieron cambios.")
        try:
            db.users.update_one({"id": user["id"]}, {"$addToSet": {"roles": "admin"}})
        except Exception as exc:
            raise click.ClickException(
                f"No se pudo actualizar el rol en MongoDB Atlas ({type(exc).__name__}). "
                "No se confirmó ningún cambio; revisa la conexión y vuelve a intentarlo."
            ) from None
        click.echo("Cuenta administradora configurada. Cierra e inicia sesión para actualizar tu acceso.")

    @app.cli.command("reset-admin-password")
    @click.argument("email")
    def reset_admin_password(email):
        """Reset the password of an existing active administrator from the local CLI."""
        email = email.strip().lower()
        try:
            db = get_db()
            user = db.users.find_one(
                {"email": email, "is_active": True, "roles": "admin"},
                {"id": 1, "email": 1},
            )
        except Exception as exc:
            raise click.ClickException(
                f"No se pudo consultar MongoDB Atlas ({type(exc).__name__}). "
                "Revisa MONGO_URI, el acceso de red de Atlas y vuelve a intentarlo."
            ) from None
        if not user:
            raise click.ClickException(
                "No existe una cuenta activa con rol administrador para ese correo. "
                "No se hicieron cambios."
            )

        password = click.prompt(
            "Nueva contraseña (mínimo 10 caracteres)",
            hide_input=True,
            confirmation_prompt=True,
        )
        if len(password) < 10:
            raise click.ClickException(
                "La contraseña debe tener al menos 10 caracteres; no se hicieron cambios."
            )

        try:
            result = db.users.update_one(
                {"id": user["id"], "email": email, "is_active": True, "roles": "admin"},
                {"$set": {"password_hash": generate_password_hash(password)}},
            )
        except Exception as exc:
            raise click.ClickException(
                f"No se pudo restablecer la contraseña en MongoDB Atlas ({type(exc).__name__}). "
                "Revisa la conexión y vuelve a intentarlo."
            ) from None
        if result.matched_count != 1:
            raise click.ClickException(
                "La cuenta cambió durante la operación; no se confirmó el restablecimiento."
            )
        try:
            db.password_reset_tokens.delete_many({"user_id": user["id"]})
        except Exception:
            click.echo(
                "Advertencia: la contraseña se cambió, pero no se pudieron limpiar los enlaces "
                "pendientes de recuperación.",
                err=True,
            )
        log_event(
            "admin.password.reset.cli",
            actor_id=user["id"],
            details={"method": "local_flask_cli"},
        )
        click.echo("Contraseña del administrador actualizada. Inicia sesión con la nueva contraseña.")

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'self'; object-src 'none'; "
            "frame-ancestors 'none'; form-action 'self'; script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' https: data:; "
            "font-src 'self' data:; connect-src 'self'",
        )
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if app.config["SESSION_COOKIE_SECURE"]:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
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

    @app.errorhandler(400)
    def bad_request(_):
        return render_template(
            "message.html",
            title="No pudimos procesar la solicitud",
            message="La dirección o los datos enviados no son válidos. Recarga la página; si el problema continúa, cierra sesión e inicia nuevamente.",
        ), 400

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
