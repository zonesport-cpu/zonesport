import hashlib
import json
import os
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta
from email.message import EmailMessage
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import Blueprint, current_app, flash, make_response, redirect, render_template, request, session, url_for
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import limiter
from .mongo_db import get_db, log_event, next_id, transaction

auth = Blueprint("auth", __name__)


def _now():
    return datetime.utcnow()


def _reset_token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _send_password_reset_email(recipient, reset_url):
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    sender = os.getenv("MAIL_FROM", "").strip()
    if api_key:
        if not sender:
            raise RuntimeError("Falta configurar MAIL_FROM para el proveedor de correo")
        body = (
            "Recibimos una solicitud para cambiar la contraseña de tu cuenta Zonesport.\n\n"
            f"Abre este enlace dentro de los próximos 30 minutos:\n{reset_url}\n\n"
            "El enlace se puede usar una sola vez. Si no solicitaste este cambio, ignora este mensaje."
        )
        payload = json.dumps({
            "from": sender,
            "to": [recipient],
            "subject": "Restablece tu contraseña de Zonesport",
            "text": body,
        }).encode("utf-8")
        api_request = Request(
            "https://api.resend.com/emails",
            data=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(api_request, timeout=15) as response:
                if response.status < 200 or response.status >= 300:
                    raise RuntimeError("El proveedor rechazó el envío del correo")
        except (HTTPError, URLError, TimeoutError) as exc:
            raise RuntimeError("No se pudo enviar el correo mediante la API HTTPS") from exc
        return

    host = os.getenv("MAIL_HOST", "").strip()
    username = os.getenv("MAIL_USERNAME", "").strip()
    password = os.getenv("MAIL_PASSWORD", "")
    sender = sender or username
    if not host or not sender or os.getenv("MAIL_USE_TLS", "true").lower() != "true":
        raise RuntimeError("SMTP seguro no está configurado")

    message = EmailMessage()
    message["Subject"] = "Restablece tu contraseña de Zonesport"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        "Recibimos una solicitud para cambiar la contraseña de tu cuenta Zonesport.\n\n"
        f"Abre este enlace dentro de los próximos 30 minutos:\n{reset_url}\n\n"
        "El enlace se puede usar una sola vez. Si no solicitaste este cambio, ignora este mensaje."
    )
    with smtplib.SMTP(host, int(os.getenv("MAIL_PORT", "587")), timeout=15) as smtp:
        smtp.ehlo()
        smtp.starttls(context=ssl.create_default_context())
        smtp.ehlo()
        if username:
            smtp.login(username, password)
        smtp.send_message(message)


@auth.route("/registro/", methods=["GET", "POST"])
@limiter.limit("3 per hour", methods=["POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not username or len(username) > 30 or "@" not in email or len(email) > 254 or len(password) < 10:
            flash("Completa los datos. La contraseña debe tener al menos 10 caracteres.", "error")
            return render_template("register.html")
        now = _now()
        try:
            with transaction() as mongo_session:
                user_id = next_id("users", mongo_session)
                get_db().users.insert_one({
                    "id": user_id,
                    "username": username,
                    "username_key": username.casefold(),
                    "email": email,
                    "password_hash": generate_password_hash(password),
                    "roles": ["customer"],
                    "is_active": True,
                    "created_at": now,
                }, session=mongo_session)
            session.clear()
            session.permanent = True
            session["user_id"] = user_id
            session["username"] = username
            session["is_admin"] = False
            log_event("account.registered", user_id)
            return redirect(url_for("main.dashboard"))
        except DuplicateKeyError:
            flash("Ese correo o nombre de usuario ya está registrado.", "error")
        except Exception:
            current_app.logger.exception("No se pudo completar el registro en MongoDB")
            flash("No pudimos crear la cuenta. Inténtalo nuevamente.", "error")
    return render_template("register.html")


@auth.route("/entrar/", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        try:
            user = get_db().users.find_one({"email": email, "is_active": True})
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session.permanent = True
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["is_admin"] = "admin" in user.get("roles", [])
                log_event("account.login", user["id"])
                return redirect(url_for("main.dashboard"))
            flash("Correo o contraseña incorrectos.", "error")
        except Exception:
            current_app.logger.exception("No se pudo completar el inicio de sesión en MongoDB")
            flash("No pudimos conectar con la base de datos.", "error")
    return render_template("login.html")


@auth.post("/salir/")
def logout():
    session.clear()
    return redirect(url_for("main.index"))


@auth.route("/recuperar/", methods=["GET", "POST"])
@limiter.limit("3 per hour", methods=["POST"])
def request_password_reset():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        try:
            user = get_db().users.find_one({"email": email, "is_active": True}, {"id": 1, "email": 1})
            if user:
                token = secrets.token_urlsafe(32)
                token_hash = _reset_token_hash(token)
                now = _now()
                get_db().password_reset_tokens.delete_many({"user_id": user["id"]})
                get_db().password_reset_tokens.insert_one({
                    "token_hash": token_hash,
                    "user_id": user["id"],
                    "created_at": now,
                    "expires_at": now + timedelta(minutes=30),
                })
                base_url = (
                    os.getenv("PUBLIC_BASE_URL", "").strip()
                    or os.getenv("RENDER_EXTERNAL_URL", "").strip()
                    or request.url_root.rstrip("/")
                ).rstrip("/")
                reset_url = base_url + url_for("auth.reset_password", token=token)
                try:
                    _send_password_reset_email(user["email"], reset_url)
                except Exception:
                    get_db().password_reset_tokens.delete_one({"token_hash": token_hash})
                    raise
        except Exception as exc:
            current_app.logger.warning("Password recovery request failed (%s).", type(exc).__name__)
        flash("Si el correo pertenece a una cuenta activa, recibirás un enlace para restablecer la contraseña.", "success")
        return redirect(url_for("auth.login"))
    return render_template("recover_password.html")


@auth.route("/restablecer/<token>/", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def reset_password(token):
    token_hash = _reset_token_hash(token)
    now = _now()
    token_doc = get_db().password_reset_tokens.find_one({"token_hash": token_hash, "expires_at": {"$gt": now}})
    if not token_doc:
        response = make_response(render_template("reset_password.html", valid=False))
        response.headers["Referrer-Policy"] = "no-referrer"
        return response, 400

    if request.method == "POST":
        password = request.form.get("password", "")
        confirmation = request.form.get("password_confirmation", "")
        if len(password) < 10:
            flash("La contraseña debe tener al menos 10 caracteres.", "error")
        elif password != confirmation:
            flash("Las contraseñas no coinciden.", "error")
        else:
            try:
                with transaction() as mongo_session:
                    token_doc = get_db().password_reset_tokens.find_one_and_delete(
                        {"token_hash": token_hash, "expires_at": {"$gt": _now()}},
                        session=mongo_session,
                    )
                    if token_doc:
                        changed = get_db().users.update_one(
                            {"id": token_doc["user_id"], "is_active": True},
                            {"$set": {"password_hash": generate_password_hash(password)}},
                            session=mongo_session,
                        )
                        if changed.modified_count != 1:
                            raise ValueError("La cuenta ya no está activa.")
                        get_db().password_reset_tokens.delete_many(
                            {"user_id": token_doc["user_id"]}, session=mongo_session
                        )
                if token_doc:
                    session.clear()
                    flash("Contraseña actualizada. Ya puedes iniciar sesión.", "success")
                    return redirect(url_for("auth.login"))
                flash("El enlace venció o ya fue utilizado. Solicita uno nuevo.", "error")
            except Exception as exc:
                current_app.logger.warning("Password reset failed (%s).", type(exc).__name__)
                flash("No pudimos actualizar la contraseña. Inténtalo nuevamente.", "error")

    response = make_response(render_template("reset_password.html", valid=True))
    response.headers["Referrer-Policy"] = "no-referrer"
    return response
