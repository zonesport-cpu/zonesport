import calendar
import csv
import io
import re
from datetime import date, datetime, time, timedelta
from functools import wraps
from urllib.parse import urlsplit

from flask import Blueprint, abort, flash, jsonify, make_response, redirect, render_template, request, session, url_for
from pymongo.errors import DuplicateKeyError

from .calendar_utils import chile_holidays, local_now, public_holiday, time_to_minutes
from .extensions import limiter
from .mongo_db import get_db, log_event, next_id, transaction

main = Blueprint("main", __name__)
TURNOVER_MINUTES = 15
FACILITY_LOCAL_IMAGES = {
    "coliseo municipal antonio azurmendy": "images/coliseo-valdivia.png",
    "cancha san antonio": "images/cancha-san-antonio.jpg",
    "estadio parque municipal": "images/parque-municipal.jpeg",
    "complejo anfa": "images/complejo-anfa.jpg",
    "estadio de niebla": "images/estadio-de-niebla.jpg",
}


def _turnover(facility):
    return int(facility.get("turnover_minutes", TURNOVER_MINUTES))


def _hours_for_day(facility, day):
    weekly = facility.get("hours_by_weekday")
    if weekly is None:
        return facility.get("opens_at"), facility.get("closes_at")
    hours = weekly.get(str(day.weekday()))
    if hours is None:
        return None, None
    return hours.get("opens_at"), hours.get("closes_at")


def _csv_safe(value):
    value = "" if value is None else str(value)
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def _validate_admin_slot(facility, starts, reservation_id=None):
    """Validate an admin-selected slot against the same rules used by customers."""
    if starts <= local_now():
        raise ValueError("Selecciona una fecha y hora futura.")
    blocked = _date_block_reason(starts.date())
    if blocked:
        raise ValueError(f"No se reciben reservas ese día: {blocked}.")
    opens_at, closes_at = _hours_for_day(facility, starts.date())
    if not opens_at or not closes_at:
        raise ValueError("La instalación está cerrada ese día de la semana.")
    opens = time_to_minutes(time.fromisoformat(opens_at))
    closes = time_to_minutes(time.fromisoformat(closes_at))
    duration = int(facility["slot_minutes"])
    start_minute = starts.hour * 60 + starts.minute
    turnover = _turnover(facility)
    if start_minute < opens or start_minute + duration > closes:
        raise ValueError("El horario está fuera del horario de atención.")
    if (start_minute - opens) % (duration + turnover) != 0:
        raise ValueError("La hora debe coincidir con los bloques y el tiempo de recambio del recinto.")
    ends = starts + timedelta(minutes=duration)
    query = {"facility_id": facility["id"], "status": "confirmed",
             "starts_at": {"$lt": ends + timedelta(minutes=turnover)},
             "ends_at": {"$gt": starts - timedelta(minutes=turnover)}}
    if reservation_id is not None:
        query["id"] = {"$ne": reservation_id}
    if get_db().reservations.find_one(query):
        raise ValueError("Ese horario se cruza con otra reserva o su tiempo de recambio.")
    if get_db().maintenance_blocks.find_one({"facility_id": facility["id"], "starts_at": {"$lt": ends}, "ends_at": {"$gt": starts}}):
        raise ValueError("La instalación está bloqueada por mantención en ese horario.")
    return ends, turnover


def signed_in(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            flash("Inicia sesión para continuar.", "error")
            return redirect(url_for("auth.login"))
        try:
            account = get_db().users.find_one({"id": user_id}, {"is_active": 1})
        except Exception:
            abort(503)
        if not account or not account.get("is_active"):
            session.clear()
            flash("La cuenta no está activa. Contacta a Zonesport si necesitas ayuda.", "error")
            return redirect(url_for("auth.login"))
        return fn(*args, **kwargs)
    return wrapped


def admin_required(fn):
    @wraps(fn)
    @signed_in
    def wrapped(*args, **kwargs):
        try:
            account = get_db().users.find_one({"id": session["user_id"], "roles": "admin"}, {"id": 1})
        except Exception:
            abort(503)
        if not account:
            abort(403)
        return fn(*args, **kwargs)
    return wrapped


def _date_block_reason(day):
    holiday = public_holiday(day)
    if holiday:
        return holiday
    doc = get_db().blocked_dates.find_one({"day": day.isoformat()}, {"name": 1})
    return doc["name"] if doc else None


def _day_slots(facility_id, day):
    if day < local_now().date():
        return {"blocked": "No puedes reservar una fecha pasada.", "slots": []}
    db = get_db()
    facility = db.facilities.find_one({"id": facility_id, "is_active": True})
    if not facility:
        return {"blocked": "Esta instalación no está disponible.", "slots": []}
    blocked_reason = _date_block_reason(day)
    if blocked_reason:
        return {"blocked": f"No se reciben reservas: {blocked_reason}.", "slots": []}

    start_day = datetime.combine(day, time.min)
    end_day = start_day + timedelta(days=1)
    query = {"facility_id": facility_id, "status": "confirmed",
             "starts_at": {"$lt": end_day}, "ends_at": {"$gt": start_day}}
    reservations = list(db.reservations.find(query, {"starts_at": 1, "ends_at": 1}))
    maintenance = list(db.maintenance_blocks.find(
        {"facility_id": facility_id, "starts_at": {"$lt": end_day}, "ends_at": {"$gt": start_day}},
        {"starts_at": 1, "ends_at": 1},
    ))
    opens_at, closes_at = _hours_for_day(facility, day)
    if not opens_at or not closes_at:
        return {"blocked": "La instalación está cerrada ese día de la semana.", "slots": []}
    opens, closes = time_to_minutes(time.fromisoformat(opens_at)), time_to_minutes(time.fromisoformat(closes_at))
    duration, now, turnover = int(facility["slot_minutes"]), local_now(), _turnover(facility)
    slots = []
    for minute in range(opens, closes - duration + 1, duration + turnover):
        starts = datetime.combine(day, time(minute // 60, minute % 60))
        ends = starts + timedelta(minutes=duration)
        if starts <= now:
            status = "past"
        elif any(starts < r["ends_at"] + timedelta(minutes=turnover) and ends + timedelta(minutes=turnover) > r["starts_at"] for r in reservations):
            status = "occupied"
        elif any(starts < b["ends_at"] and ends > b["starts_at"] for b in maintenance):
            status = "maintenance"
        else:
            status = "available"
        slots.append({"time": starts.strftime("%H:%M"), "ends": ends.strftime("%H:%M"),
                      "status": status, "available": status == "available"})
    return {"blocked": None, "slots": slots}


def _clean_image_url(value):
    value = (value or "").strip()
    if not value:
        return None
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("La imagen debe usar una dirección HTTPS válida.")
    return value[:1000]


def _public_facilities():
    """Return active reservable venues and attach only verified local imagery."""
    try:
        facilities = list(get_db().facilities.find({"is_active": True}).sort("name_key", 1))
    except Exception:
        facilities = []
    for facility in facilities:
        facility["description"] = facility.get("description") or "Espacio deportivo en Valdivia."
        filename = FACILITY_LOCAL_IMAGES.get(facility.get("name_key", ""))
        facility["image_src"] = facility.get("image_url") or (url_for("static", filename=filename) if filename else None)
    return facilities


def _activity_directories():
    gyms = [
        {"name": "KineMove · Open Gym", "location": "Arauco 380, centro de Valdivia", "hours": "Lun–vie 08:00–20:30 · sáb 09:00–14:00 · dom cerrado", "focus": "Fuerza y pesos libres", "equipment": "Barras, discos, mancuernas, kettlebells, rack y anillas.", "description": "Entrenamiento de fuerza con pesos libres y orientación de kinesiólogos.", "url": "https://kinesiologiavaldivia.cl/gimnasio-valdivia/", "url_label": "Página oficial ↗", "map": "Arauco 380, Valdivia, Chile", "icon": "↗", "image_src": url_for("static", filename="images/kinemove.webp")},
        {"name": "Sportlife Valdivia", "location": "Av. Francia 2651, local 16", "hours": "Lun–vie 07:00–22:00 · sáb 08:00–19:00 · dom y festivos 09:00–14:00", "focus": "Sala fitness y clases", "equipment": "Consulta directamente con la sede qué equipamiento está disponible.", "description": "Gimnasio con sala fitness, clases y entrenadores. Revisa sus planes y condiciones en su sitio.", "url": "https://www.sportlife.cl/sedes/sede-valdivia/", "url_label": "Página oficial ↗", "map": "Av. Francia 2651 local 16, Valdivia, Chile", "icon": "✳", "image_src": url_for("static", filename="images/sportlife-valdivia.jpg")},
        {"name": "Gimnasio Municipal Gil de Castro", "location": "Mackenna 366, Valdivia", "hours": "Horario variable según talleres, actividades y arriendos; consultar antes de asistir.", "focus": "Deporte y actividades municipales", "equipment": "Recinto municipal para actividades deportivas; consulta disponibilidad y condiciones de acceso.", "description": "Gimnasio municipal utilizado para actividades y talleres deportivos. Contacta a la Municipalidad para confirmar horarios y acceso.", "url": "https://munivaldivia.cl/recintos-deportivos/", "url_label": "Recintos municipales ↗", "contact": "(63) 224 7729", "map": "Gimnasio Gil de Castro, Mackenna 366, Valdivia, Chile", "icon": "⌖", "image_src": url_for("static", filename="images/gimnasio-gil-de-castro.jpg")},
    ]
    trails = [
        {"name": "Parque Urbano El Bosque", "location": "Av. Simpson 301, sector El Bosque", "kind": "Senderos de bosque y humedal", "description": "Reserva natural urbana con senderos interpretativos. El Sendero de los Sentidos incluye 285 metros de pasarela de acceso universal.", "url": "https://parqueurbano.cl/", "map": "Parque Urbano El Bosque, Av. Simpson 301, Valdivia", "icon": "♧", "image_src": url_for("static", filename="images/parque-urbano-el-bosque.jpg")},
        {"name": "Parque Saval", "location": "Isla Teja, Valdivia", "kind": "Paseo entre áreas verdes y senderos", "description": "Alternativa para pasear y recorrer el parque, sus áreas verdes y la Laguna de los Lotos.", "url": "https://www.munivaldivia.cl/doctos/plan_regulador/anexos_pladetur.pdf#page=4", "map": "Parque Saval, Isla Teja, Valdivia", "icon": "♧", "image_src": None},
        {"name": "Sendero Borde de Humedal Angachilla", "location": "Sector Portal del Sol, Valdivia", "kind": "Caminata junto al humedal", "description": "Recorrido peatonal junto al humedal Angachilla. Revisa avisos locales antes de ir por posibles cierres o trabajos.", "url": "https://munivaldivia.cl/2025/05/23/alcaldesa-amtmann-inaugura-nuevo-sendero-iluminado-que-rodea-humedal-en-sector-portal-del-sol/", "map": "Sendero Borde de Humedal Angachilla, Portal del Sol, Valdivia", "icon": "♧", "image_src": url_for("static", filename="images/humedal-angachilla.jpg")},
        {"name": "Jardín Botánico UACh", "location": "Campus Isla Teja, Universidad Austral de Chile", "kind": "Paseo natural y educación ambiental", "description": "Espacio para conocer colecciones de plantas y biodiversidad. Las visitas guiadas se solicitan a la universidad.", "url": "https://ciencias.uach.cl/jardinbotanico/", "map": "Jardín Botánico UACh, Campus Isla Teja, Valdivia", "icon": "♧", "image_src": None},
    ]
    return gyms, trails


def _decorate_reservation(reservation, include_user=False):
    db = get_db()
    facility = db.facilities.find_one({"id": reservation["facility_id"]}) or {}
    reservation = dict(reservation)
    reservation.update({"facility_name": facility.get("name", "Instalación"),
                        "sport": facility.get("sport", "Deporte"),
                        "facility_location": facility.get("location"),
                        "location": facility.get("location")})
    if include_user:
        user = db.users.find_one({"id": reservation["user_id"]}) or {}
        reservation.update({"username": user.get("username", "Cuenta eliminada"),
                            "email": user.get("email", "")})
    return reservation


@main.get("/")
def index():
    facilities = _public_facilities()
    gyms, trails = _activity_directories()
    return render_template("home.html", facilities=facilities, gyms=gyms, trails=trails)


@main.get("/canchas/")
def courts():
    facilities = _public_facilities()
    return render_template("activity_catalog.html", category="courts", items=[f for f in facilities if f.get("image_src")], pending_items=[f for f in facilities if not f.get("image_src")])


@main.get("/gimnasios/")
def gyms_catalog():
    gyms, _ = _activity_directories()
    return render_template("activity_catalog.html", category="gyms", items=[g for g in gyms if g.get("image_src")], pending_items=[g for g in gyms if not g.get("image_src")])


@main.get("/aire-libre/")
def outdoors_catalog():
    _, trails = _activity_directories()
    return render_template("activity_catalog.html", category="outdoors", items=[p for p in trails if p.get("image_src")], pending_items=[p for p in trails if not p.get("image_src")])


@main.get("/panel/")
@signed_in
def dashboard():
    try:
        rows = get_db().reservations.find({"user_id": session["user_id"]}).sort("starts_at", -1)
        reservations = [_decorate_reservation(dict(r)) for r in rows]
    except Exception:
        reservations = []
        flash("No pudimos cargar tus reservas.", "error")
    return render_template("dashboard.html", reservations=reservations, cancellation_cutoff=local_now() + timedelta(hours=2))


@main.route("/perfil/", methods=["GET", "POST"])
@signed_in
def profile():
    db = get_db()
    user = db.users.find_one({"id": session["user_id"], "is_active": True})
    if not user:
        abort(404)
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        valid_email = re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email or "")
        if not username or len(username) > 30 or len(email) > 254 or not valid_email:
            flash("Revisa el nombre de usuario y el correo electrónico.", "error")
            user.update({"username": username, "email": email})
        else:
            try:
                db.users.update_one({"id": user["id"]}, {"$set": {"username": username, "username_key": username.casefold(), "email": email}})
                session["username"] = username
                log_event("account.profile.updated", session["user_id"])
                flash("Tus datos se actualizaron.", "success")
                return redirect(url_for("main.profile"))
            except DuplicateKeyError:
                flash("Ese correo o nombre de usuario ya está ocupado.", "error")
                user.update({"username": username, "email": email})
    return render_template("profile.html", user=user)


@main.get("/reservar/<int:facility_id>/")
@signed_in
def reserve(facility_id):
    facility = get_db().facilities.find_one({"id": facility_id, "is_active": True})
    if not facility:
        return redirect(url_for("main.index"))
    return render_template("reserve.html", facility=facility,
                           availability_url=url_for("main.availability", facility_id=facility_id),
                           holidays_url=url_for("main.holidays_for_year"))


@main.get("/reservar/<int:facility_id>/horarios/")
@limiter.limit("60 per minute")
def availability(facility_id):
    try:
        day = date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        return jsonify(error="Fecha inválida."), 400
    try:
        return jsonify(date=day.isoformat(), **_day_slots(facility_id, day))
    except Exception:
        return jsonify(error="No pudimos consultar los horarios."), 503


@main.get("/feriados/")
def holidays_for_year():
    try:
        year = int(request.args.get("year", str(local_now().year)))
        month = int(request.args.get("month", "0"))
        if year < local_now().year or year > local_now().year + 3 or (month and not 1 <= month <= 12):
            raise ValueError
    except ValueError:
        return jsonify(error="Periodo inválido."), 400
    blocked = chile_holidays(year)
    if month:
        blocked = {day: name for day, name in blocked.items() if day.month == month}
        first_day, last_day = date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
    else:
        first_day, last_day = date(year, 1, 1), date(year, 12, 31)
    try:
        for row in get_db().blocked_dates.find({"day": {"$gte": first_day.isoformat(), "$lte": last_day.isoformat()}}):
            blocked[date.fromisoformat(row["day"])] = row["name"]
    except Exception:
        return jsonify(error="No pudimos consultar las fechas bloqueadas."), 503
    return jsonify(holidays=[{"date": day.isoformat(), "name": name} for day, name in sorted(blocked.items())])


@main.post("/reservar/<int:facility_id>/")
@signed_in
def create_reservation(facility_id):
    starts = None
    db = get_db()
    try:
        starts = datetime.strptime(request.form.get("starts_at", ""), "%Y-%m-%dT%H:%M")
        if starts <= local_now():
            raise ValueError("Selecciona una fecha y hora futura.")
        with transaction() as mongo_session:
            facility = db.facilities.find_one({"id": facility_id, "is_active": True}, session=mongo_session)
            if not facility:
                raise ValueError("Instalación no disponible.")
            blocked = _date_block_reason(starts.date())
            if blocked:
                raise ValueError(f"No se reciben reservas ese día: {blocked}.")
            ends, turnover = _validate_admin_slot(facility, starts)
            overlap = db.reservations.find_one({
                "facility_id": facility_id, "status": "confirmed",
                "starts_at": {"$lt": ends + timedelta(minutes=turnover)},
                "ends_at": {"$gt": starts - timedelta(minutes=turnover)},
            }, session=mongo_session)
            if overlap:
                raise ValueError("Ese horario no está disponible. Elige otro bloque.")
            maintenance = db.maintenance_blocks.find_one({
                "facility_id": facility_id, "starts_at": {"$lt": ends}, "ends_at": {"$gt": starts}
            }, session=mongo_session)
            if maintenance:
                raise ValueError("La instalación está bloqueada en ese horario.")
            reservation_id = next_id("reservations", mongo_session)
            lock_docs, lock_start = [], starts
            while lock_start < ends + timedelta(minutes=turnover):
                lock_docs.append({"facility_id": facility_id, "slot_start": lock_start, "reservation_id": reservation_id})
                lock_start += timedelta(minutes=15)
            db.reservation_slots.insert_many(lock_docs, ordered=True, session=mongo_session)
            db.reservations.insert_one({"id": reservation_id, "user_id": session["user_id"],
                                        "facility_id": facility_id, "starts_at": starts, "ends_at": ends,
                                        "status": "confirmed", "created_at": local_now(), "cancelled_at": None},
                                       session=mongo_session)
        log_event("reservation.created", session["user_id"], {"facility_id": facility_id, "starts_at": starts.isoformat()})
        return redirect(url_for("main.reservation_receipt", reservation_id=reservation_id))
    except ValueError as exc:
        flash(str(exc), "error")
    except DuplicateKeyError:
        flash("Ese horario acaba de ser reservado. Elige otro bloque.", "error")
    except Exception:
        flash("No se pudo confirmar la reserva. Puede que el horario ya no esté disponible.", "error")
    if starts:
        return redirect(url_for("main.reserve", facility_id=facility_id, fecha=starts.date().isoformat()) + "#disponibilidad")
    return redirect(url_for("main.reserve", facility_id=facility_id))


@main.get("/reserva/<int:reservation_id>/confirmacion/")
@signed_in
def reservation_receipt(reservation_id):
    reservation = get_db().reservations.find_one({"id": reservation_id, "user_id": session["user_id"]})
    if not reservation:
        abort(404)
    return render_template("reservation_receipt.html", reservation=_decorate_reservation(reservation))


@main.post("/reserva/<int:reservation_id>/cancelar")
@signed_in
def cancel(reservation_id):
    db = get_db()
    try:
        with transaction() as mongo_session:
            reservation = db.reservations.find_one_and_update(
                {"id": reservation_id, "user_id": session["user_id"], "status": "confirmed",
                 "starts_at": {"$gt": local_now() + timedelta(hours=2)}},
                {"$set": {"status": "cancelled", "cancelled_at": local_now()}},
                session=mongo_session,
            )
            if reservation:
                db.reservation_slots.delete_many({"reservation_id": reservation_id}, session=mongo_session)
        changed = reservation is not None
        if changed:
            log_event("reservation.cancelled", session["user_id"], {"reservation_id": reservation_id})
        flash("Reserva cancelada." if changed else "Solo puedes cancelar una reserva confirmada hasta 2 horas antes de su inicio.", "success" if changed else "error")
    except Exception:
        flash("No pudimos cancelar la reserva.", "error")
    return redirect(url_for("main.dashboard"))


@main.get("/admin/")
@admin_required
def admin_dashboard():
    db, today = get_db(), local_now().date()
    try:
        year, month = int(request.args.get("year", today.year)), int(request.args.get("month", today.month))
        selected_day = date.fromisoformat(request.args["date"]) if request.args.get("date") else None
        if not today.year <= year <= today.year + 2 or not 1 <= month <= 12 or (selected_day and not today <= selected_day <= date(today.year + 2, 12, 31)):
            raise ValueError
        facility_filter = int(request.args["facility_id"]) if request.args.get("facility_id") else None
        if facility_filter is not None and facility_filter < 1:
            raise ValueError
        status_filter = request.args.get("status", "")
        if status_filter not in ("", "confirmed", "cancelled"):
            raise ValueError
    except (ValueError, TypeError):
        flash("Los filtros del panel estaban vencidos o no eran válidos. Se restablecieron al periodo actual.", "error")
        return redirect(url_for("main.admin_dashboard"))
    search, user_search = request.args.get("q", "").strip()[:100], request.args.get("user_q", "").strip()[:100]
    month_start = date(year, month, 1)
    month_end = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    day_start, day_end = datetime.combine(today, time.min), datetime.combine(today + timedelta(days=1), time.min)
    month_start_dt, month_end_dt = datetime.combine(month_start, time.min), datetime.combine(month_end, time.min)
    facilities = list(db.facilities.find().sort("name_key", 1))
    for facility in facilities:
        local_image = FACILITY_LOCAL_IMAGES.get(facility.get("name_key", ""))
        facility["image_src"] = facility.get("image_url") or (url_for("static", filename=local_image) if local_image else None)
    facilities_pending_image = sum(1 for facility in facilities if not facility.get("image_src"))
    for facility in facilities:
        facility["opens_at_input"] = facility["opens_at"]
        facility["closes_at_input"] = facility["closes_at"]
        weekly = facility.get("hours_by_weekday")
        facility["weekday_hours"] = []
        for weekday, day_name in enumerate(["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]):
            hours = (weekly.get(str(weekday)) if weekly is not None else {"opens_at": facility["opens_at"], "closes_at": facility["closes_at"]})
            facility["weekday_hours"].append({"index": weekday, "name": day_name,
                "opens_at": hours.get("opens_at", "") if hours else "",
                "closes_at": hours.get("closes_at", "") if hours else ""})
    reservations_today = db.reservations.count_documents({"status": "confirmed", "starts_at": {"$gte": day_start, "$lt": day_end}})
    reservations_month = db.reservations.count_documents({"status": "confirmed", "starts_at": {"$gte": month_start_dt, "$lt": month_end_dt}})
    active_facilities = db.facilities.count_documents({"is_active": True})
    active_users = db.users.count_documents({"is_active": True})
    total_slots = 0
    for facility in facilities:
        if not facility.get("is_active"):
            continue
        opens_at, closes_at = _hours_for_day(facility, today)
        if opens_at and closes_at:
            span = time_to_minutes(time.fromisoformat(closes_at)) - time_to_minutes(time.fromisoformat(opens_at))
            total_slots += max(0, (span + _turnover(facility)) // (int(facility["slot_minutes"]) + _turnover(facility)))
    occupancy = round(min(100, reservations_today * 100 / total_slots)) if total_slots else 0

    user_query = {}
    if user_search:
        pattern = re.escape(user_search)
        user_query = {"$or": [{"username": {"$regex": pattern, "$options": "i"}}, {"email": {"$regex": pattern, "$options": "i"}}]}
    users = list(db.users.find(user_query).sort("created_at", -1).limit(200))
    for user in users:
        user["is_admin"] = "admin" in user.get("roles", [])

    count_query = {"starts_at": {"$gte": month_start_dt, "$lt": month_end_dt}}
    reservation_counts = {}
    for reservation in db.reservations.find(count_query, {"starts_at": 1}):
        day = reservation["starts_at"].date()
        reservation_counts[day] = reservation_counts.get(day, 0) + 1
    period_start = datetime.combine(selected_day, time.min) if selected_day else month_start_dt
    period_end = period_start + timedelta(days=1) if selected_day else month_end_dt
    reservation_query = {"starts_at": {"$gte": period_start, "$lt": period_end}}
    if facility_filter:
        reservation_query["facility_id"] = facility_filter
    if status_filter:
        reservation_query["status"] = status_filter
    rows = list(db.reservations.find(reservation_query).sort("starts_at", -1).limit(1000))
    reservations = [_decorate_reservation(r, include_user=True) for r in rows]
    if search:
        pattern = re.compile(re.escape(search), re.I)
        reservations = [r for r in reservations if pattern.search(r["username"] or "") or pattern.search(r["email"] or "") or pattern.search(r["facility_name"] or "")][:500]
    blocked_dates = list(db.blocked_dates.find().sort("day", 1).limit(100))
    for item in blocked_dates:
        item["blocked_date"] = date.fromisoformat(item["day"])

    week_rows = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)
    calendar_weeks = [[{"day": d, "count": reservation_counts.get(d, 0), "in_month": d.month == month} for d in week] for week in week_rows]
    previous_month = date(year, month, 1) - timedelta(days=1)
    maintenance_blocks = list(db.maintenance_blocks.find({"ends_at": {"$gte": local_now()}}).sort("starts_at", 1).limit(200))
    for block in maintenance_blocks:
        block["facility_name"] = next((f["name"] for f in facilities if f["id"] == block["facility_id"]), "Instalación")
    recent_events = list(db.audit_events.find({"$or": [
        {"event": {"$regex": "^admin\\."}},
        {"event": {"$in": ["reservation.created", "reservation.cancelled"]}},
    ]}).sort("created_at", -1).limit(30))
    for event in recent_events:
        event["label"] = {
            "reservation.created": "Nueva reserva",
            "reservation.cancelled": "Reserva cancelada por cliente",
            "admin.reservation.cancelled": "Reserva cancelada por administración",
            "admin.reservation.rescheduled": "Reserva reprogramada",
            "admin.maintenance.created": "Mantención programada",
            "admin.maintenance.deleted": "Mantención eliminada",
            "admin.customer.status_changed": "Estado de cuenta actualizado",
            "admin.facility.created": "Instalación creada",
            "admin.facility.updated": "Instalación actualizada",
            "admin.calendar.blocked": "Fecha bloqueada",
            "admin.calendar.unblocked": "Fecha desbloqueada",
        }.get(event["event"], event["event"])
    return render_template("admin.html", facilities=facilities, users=users, reservations=reservations,
        blocked_dates=blocked_dates, reservations_today=reservations_today, reservations_month=reservations_month,
        active_facilities=active_facilities, active_users=active_users, occupancy=occupancy,
        calendar_weeks=calendar_weeks,
        calendar_title=f"{['', 'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'][month]} {year}",
        month=month, year=year, previous_month=previous_month, next_month=month_end, selected_day=selected_day,
        facility_filter=facility_filter, status_filter=status_filter, search=search, user_search=user_search,
        maintenance_blocks=maintenance_blocks, recent_events=recent_events,
        facilities_pending_image=facilities_pending_image)


def _facility_form():
    name = request.form.get("name", "").strip()[:100]
    sport = request.form.get("sport", "").strip()[:60]
    description = request.form.get("description", "").strip()[:2000] or None
    location = request.form.get("location", "").strip()[:160] or None
    image_url = _clean_image_url(request.form.get("image_url", ""))
    opens = time.fromisoformat(request.form.get("opens_at", ""))
    closes = time.fromisoformat(request.form.get("closes_at", ""))
    slot_minutes = int(request.form.get("slot_minutes", "60"))
    turnover_minutes = int(request.form.get("turnover_minutes", str(TURNOVER_MINUTES)))
    day_names = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    hours_by_weekday = {}
    schedule_supplied = any(f"hours_{day}_open" in request.form for day in range(7))
    if schedule_supplied:
        for day, day_name in enumerate(day_names):
            opens_day, closes_day = request.form.get(f"hours_{day}_open", "").strip(), request.form.get(f"hours_{day}_close", "").strip()
            if not opens_day and not closes_day:
                continue
            if not opens_day or not closes_day:
                raise ValueError(f"Completa ambos horarios o deja cerrado el día {day_name.lower()}.")
            day_open, day_close = time.fromisoformat(opens_day), time.fromisoformat(closes_day)
            if day_close <= day_open or time_to_minutes(day_close) - time_to_minutes(day_open) < slot_minutes:
                raise ValueError(f"Revisa el horario del día {day_name.lower()}.")
            hours_by_weekday[str(day)] = {"opens_at": day_open.strftime("%H:%M"), "closes_at": day_close.strftime("%H:%M")}
        if not hours_by_weekday:
            raise ValueError("La instalación debe abrir al menos un día de la semana.")
    if not name or not sport or closes <= opens or not 15 <= slot_minutes <= 240 or slot_minutes % 15 or turnover_minutes not in (0, 10, 15, 20, 30):
        raise ValueError("Revisa el nombre, deporte, horarios y duración del bloque.")
    if time_to_minutes(closes) - time_to_minutes(opens) < slot_minutes:
        raise ValueError("El horario de atención debe permitir al menos un bloque completo.")
    return {"name": name, "name_key": name.casefold(), "sport": sport, "description": description,
            "location": location, "image_url": image_url, "opens_at": opens.strftime("%H:%M"),
            "closes_at": closes.strftime("%H:%M"), "slot_minutes": slot_minutes,
            "turnover_minutes": turnover_minutes, "hours_by_weekday": hours_by_weekday or None}


@main.post("/admin/instalaciones/nueva/")
@admin_required
def admin_create_facility():
    try:
        facility = _facility_form()
        facility.update({"id": next_id("facilities"), "is_active": True, "created_at": local_now()})
        get_db().facilities.insert_one(facility)
        log_event("admin.facility.created", session["user_id"], {"facility_id": facility["id"]})
        flash("Nueva instalación agregada al catálogo.", "success")
    except DuplicateKeyError:
        flash("Ya existe una instalación con ese nombre.", "error")
    except ValueError as exc:
        flash(str(exc), "error")
    except Exception:
        flash("No pudimos crear la instalación.", "error")
    return redirect(url_for("main.admin_dashboard") + "#instalaciones")


@main.post("/admin/cuentas/<int:user_id>/estado/")
@admin_required
def admin_toggle_customer(user_id):
    db, active = get_db(), request.form.get("is_active") == "1"
    try:
        user = db.users.find_one({"id": user_id})
        if not user or user_id == session["user_id"] or "admin" in user.get("roles", []) or "customer" not in user.get("roles", []):
            raise ValueError("No puedes modificar esta cuenta.")
        if not active and db.reservations.find_one({"user_id": user_id, "status": "confirmed", "starts_at": {"$gt": local_now()}}):
            raise ValueError("Esta cuenta tiene reservas futuras. Resuélvelas antes de desactivarla.")
        db.users.update_one({"id": user_id}, {"$set": {"is_active": active}})
        log_event("admin.customer.status_changed", session["user_id"], {"customer_id": user_id, "is_active": active})
        flash("Cuenta actualizada.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    except Exception:
        flash("No pudimos actualizar la cuenta.", "error")
    return redirect(url_for("main.admin_dashboard", user_q=request.form.get("user_q", "")) + "#cuentas")


@main.post("/admin/reservas/<int:reservation_id>/cancelar/")
@admin_required
def admin_cancel_reservation(reservation_id):
    db = get_db()
    try:
        with transaction() as mongo_session:
            reservation = db.reservations.find_one_and_update(
                {"id": reservation_id, "status": "confirmed"},
                {"$set": {"status": "cancelled", "cancelled_at": local_now()}}, session=mongo_session)
            if reservation:
                db.reservation_slots.delete_many({"reservation_id": reservation_id}, session=mongo_session)
        if reservation:
            log_event("admin.reservation.cancelled", session["user_id"], {"reservation_id": reservation_id})
        flash("Reserva cancelada." if reservation else "No encontramos una reserva confirmada para cancelar.", "success" if reservation else "error")
    except Exception:
        flash("No pudimos cancelar la reserva.", "error")
    filters = {key: request.form.get(key, "") for key in ("date", "month", "year", "facility_id", "status", "q") if request.form.get(key, "")}
    return redirect(url_for("main.admin_dashboard", **filters) + "#reservas")


@main.post("/admin/instalaciones/<int:facility_id>/")
@admin_required
def admin_update_facility(facility_id):
    db = get_db()
    try:
        facility = _facility_form()
        facility["is_active"] = request.form.get("is_active") == "on"
        existing = db.facilities.find_one({"id": facility_id})
        if not existing:
            raise ValueError("No encontramos esa instalación.")
        if db.facilities.find_one({"name_key": facility["name_key"], "id": {"$ne": facility_id}}):
            raise ValueError("Ya existe otra instalación con ese nombre.")
        future = list(db.reservations.find({"facility_id": facility_id, "status": "confirmed", "starts_at": {"$gt": local_now()}}, {"starts_at": 1, "ends_at": 1}).limit(1000))
        if future and not facility["is_active"]:
            raise ValueError("No puedes desactivar una instalación con reservas futuras confirmadas.")
        for reservation in future:
            opens_at, closes_at = _hours_for_day(facility, reservation["starts_at"].date())
            if not opens_at or not closes_at:
                raise ValueError("Hay reservas futuras en un día que quedaría cerrado. Reprográmalas primero.")
            opens, closes = time.fromisoformat(opens_at), time.fromisoformat(closes_at)
            start_minute = reservation["starts_at"].hour * 60 + reservation["starts_at"].minute
            if reservation["starts_at"].time() < opens or reservation["ends_at"].time() > closes or (start_minute - time_to_minutes(opens)) % (int(facility["slot_minutes"]) + _turnover(facility)):
                raise ValueError("Hay reservas futuras incompatibles con el nuevo horario o duración. Revísalas primero.")
        ordered_future = sorted(future, key=lambda row: row["starts_at"])
        if any(left["ends_at"] + timedelta(minutes=_turnover(facility)) > right["starts_at"] for left, right in zip(ordered_future, ordered_future[1:])):
            raise ValueError("El nuevo tiempo de recambio se cruza con reservas futuras. Ajústalas antes de guardar.")
        db.facilities.update_one({"id": facility_id}, {"$set": facility})
        log_event("admin.facility.updated", session["user_id"], {"facility_id": facility_id, "is_active": facility["is_active"]})
        flash("Instalación actualizada.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    except Exception:
        flash("No pudimos actualizar la instalación.", "error")
    return redirect(url_for("main.admin_dashboard") + "#instalaciones")


@main.post("/admin/fechas-bloqueadas/")
@admin_required
def admin_add_blocked_date():
    try:
        blocked_day = date.fromisoformat(request.form.get("blocked_date", ""))
        reason = request.form.get("name", "").strip()[:120]
        if not reason or blocked_day < local_now().date():
            raise ValueError("Revisa la fecha y el motivo del bloqueo.")
        start = datetime.combine(blocked_day, time.min)
        end = start + timedelta(days=1)
        if get_db().reservations.find_one({"status": "confirmed", "starts_at": {"$gte": start, "$lt": end}}):
            raise ValueError("No puedes bloquear una fecha que tiene reservas confirmadas.")
        block_id = next_id("blocked_dates")
        get_db().blocked_dates.insert_one({"id": block_id, "day": blocked_day.isoformat(), "name": reason, "created_by": session["user_id"], "created_at": local_now()})
        log_event("admin.calendar.blocked", session["user_id"], {"date": blocked_day.isoformat()})
        flash("Fecha bloqueada para nuevas reservas.", "success")
    except DuplicateKeyError:
        flash("Esa fecha ya está bloqueada.", "error")
    except ValueError as exc:
        flash(str(exc), "error")
    except Exception:
        flash("No pudimos guardar el bloqueo.", "error")
    return redirect(url_for("main.admin_dashboard") + "#feriados")


@main.post("/admin/fechas-bloqueadas/<int:block_id>/eliminar/")
@admin_required
def admin_remove_blocked_date(block_id):
    try:
        result = get_db().blocked_dates.delete_one({"id": block_id})
        if result.deleted_count:
            log_event("admin.calendar.unblocked", session["user_id"], {"block_id": block_id})
        flash("Fecha desbloqueada." if result.deleted_count else "No encontramos ese bloqueo.", "success" if result.deleted_count else "error")
    except Exception:
        flash("No pudimos eliminar el bloqueo.", "error")
    return redirect(url_for("main.admin_dashboard") + "#feriados")


@main.post("/admin/reservas/<int:reservation_id>/reprogramar/")
@admin_required
def admin_reschedule_reservation(reservation_id):
    db = get_db()
    old = db.reservations.find_one({"id": reservation_id, "status": "confirmed"})
    try:
        if not old:
            raise ValueError("No encontramos una reserva confirmada para reprogramar.")
        facility = db.facilities.find_one({"id": old["facility_id"], "is_active": True})
        if not facility:
            raise ValueError("La instalación ya no está disponible.")
        new_start = datetime.strptime(request.form.get("starts_at", ""), "%Y-%m-%dT%H:%M")
        reason = request.form.get("reason", "").strip()[:240]
        if not reason:
            raise ValueError("Indica el motivo del cambio para dejar registro.")
        new_end, turnover = _validate_admin_slot(facility, new_start, reservation_id)
        with transaction() as mongo_session:
            current = db.reservations.find_one({"id": reservation_id, "status": "confirmed"}, session=mongo_session)
            if not current:
                raise ValueError("La reserva cambió mientras se procesaba. Actualiza el panel.")
            db.reservation_slots.delete_many({"reservation_id": reservation_id}, session=mongo_session)
            lock_docs, lock_start = [], new_start
            while lock_start < new_end + timedelta(minutes=turnover):
                lock_docs.append({"facility_id": facility["id"], "slot_start": lock_start, "reservation_id": reservation_id})
                lock_start += timedelta(minutes=15)
            db.reservation_slots.insert_many(lock_docs, ordered=True, session=mongo_session)
            db.reservations.update_one({"id": reservation_id, "status": "confirmed"},
                {"$set": {"starts_at": new_start, "ends_at": new_end, "updated_at": local_now(),
                          "rescheduled_by": session["user_id"], "reschedule_reason": reason}}, session=mongo_session)
        log_event("admin.reservation.rescheduled", session["user_id"], {
            "reservation_id": reservation_id, "old_start": old["starts_at"].isoformat(),
            "new_start": new_start.isoformat(), "reason": reason})
        flash("Reserva reprogramada y registrada en el historial.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    except DuplicateKeyError:
        flash("Ese bloque acaba de ocuparse. Elige otro horario.", "error")
    except Exception:
        flash("No pudimos reprogramar la reserva.", "error")
    return redirect(url_for("main.admin_dashboard") + "#reservas")


@main.post("/admin/mantenciones/")
@admin_required
def admin_create_maintenance():
    db = get_db()
    try:
        facility_id = int(request.form.get("facility_id", ""))
        starts = datetime.strptime(request.form.get("starts_at", ""), "%Y-%m-%dT%H:%M")
        ends = datetime.strptime(request.form.get("ends_at", ""), "%Y-%m-%dT%H:%M")
        reason = request.form.get("reason", "").strip()[:240]
        if ends <= starts or starts < local_now() or not reason:
            raise ValueError("Revisa el periodo y motivo de la mantención.")
        if not db.facilities.find_one({"id": facility_id, "is_active": True}):
            raise ValueError("Selecciona una instalación activa.")
        if db.reservations.find_one({"facility_id": facility_id, "status": "confirmed",
                "starts_at": {"$lt": ends}, "ends_at": {"$gt": starts}}):
            raise ValueError("Ese periodo tiene reservas confirmadas. Reprográmalas o cancélalas antes de bloquearlo.")
        if db.reservation_slots.find_one({"facility_id": facility_id, "slot_start": {"$gte": starts, "$lt": ends}}):
            raise ValueError("Ese periodo tiene bloques de reserva protegidos. Revisa la agenda antes de bloquearlo.")
        if db.maintenance_blocks.find_one({"facility_id": facility_id, "starts_at": {"$lt": ends}, "ends_at": {"$gt": starts}}):
            raise ValueError("Ya existe una mantención que se cruza con ese periodo.")
        block_id = next_id("maintenance_blocks")
        db.maintenance_blocks.insert_one({"id": block_id, "facility_id": facility_id,
            "starts_at": starts, "ends_at": ends, "reason": reason,
            "created_by": session["user_id"], "created_at": local_now()})
        log_event("admin.maintenance.created", session["user_id"], {"maintenance_id": block_id, "facility_id": facility_id, "starts_at": starts.isoformat(), "ends_at": ends.isoformat(), "reason": reason})
        flash("Mantención programada; el horario quedó bloqueado para nuevas reservas.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    except Exception:
        flash("No pudimos programar la mantención.", "error")
    return redirect(url_for("main.admin_dashboard") + "#mantenciones")


@main.post("/admin/mantenciones/<int:block_id>/eliminar/")
@admin_required
def admin_remove_maintenance(block_id):
    try:
        result = get_db().maintenance_blocks.delete_one({"id": block_id})
        if result.deleted_count:
            log_event("admin.maintenance.deleted", session["user_id"], {"maintenance_id": block_id})
        flash("Mantención eliminada." if result.deleted_count else "No encontramos esa mantención.", "success" if result.deleted_count else "error")
    except Exception:
        flash("No pudimos eliminar la mantención.", "error")
    return redirect(url_for("main.admin_dashboard") + "#mantenciones")


@main.get("/admin/exportar/reservas.csv")
@admin_required
def admin_export_reservations():
    db = get_db()
    today = local_now().date()
    try:
        selected_day = date.fromisoformat(request.args["date"]) if request.args.get("date") else None
        year = int(request.args.get("year", today.year))
        month = int(request.args.get("month", today.month))
        if not today.year <= year <= today.year + 2 or not 1 <= month <= 12 or (selected_day and not today <= selected_day <= date(today.year + 2, 12, 31)):
            raise ValueError
        start_day = selected_day or date(year, month, 1)
        end_day = start_day + timedelta(days=1) if selected_day else date(year + (month == 12), 1 if month == 12 else month + 1, 1)
        query = {"starts_at": {"$gte": datetime.combine(start_day, time.min), "$lt": datetime.combine(end_day, time.min)}}
        if request.args.get("facility_id"):
            query["facility_id"] = int(request.args["facility_id"])
        if request.args.get("status") in ("confirmed", "cancelled"):
            query["status"] = request.args["status"]
    except (ValueError, TypeError):
        abort(400)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Reserva", "Cliente", "Correo", "Instalación", "Inicio", "Término", "Estado"])
    search = request.args.get("q", "").strip()[:100]
    pattern = re.compile(re.escape(search), re.I) if search else None
    for row in db.reservations.find(query).sort("starts_at", 1).limit(10000):
        item = _decorate_reservation(row, include_user=True)
        if pattern and not any(pattern.search(item.get(field, "") or "") for field in ("username", "email", "facility_name")):
            continue
        writer.writerow([item["id"], _csv_safe(item["username"]), _csv_safe(item["email"]), _csv_safe(item["facility_name"]), item["starts_at"].strftime("%Y-%m-%d %H:%M"), item["ends_at"].strftime("%Y-%m-%d %H:%M"), item["status"]])
    response = make_response("\ufeff" + output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=zonesport-reservas.csv"
    return response


@main.get("/admin/exportar/cuentas.csv")
@admin_required
def admin_export_users():
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["ID", "Usuario", "Correo", "Roles", "Estado", "Creada"])
    for user in get_db().users.find({}, {"id": 1, "username": 1, "email": 1, "roles": 1, "is_active": 1, "created_at": 1}).sort("created_at", -1).limit(10000):
        writer.writerow([user.get("id"), _csv_safe(user.get("username", "")), _csv_safe(user.get("email", "")), _csv_safe(",".join(user.get("roles", []))), "activa" if user.get("is_active") else "suspendida", user.get("created_at", "")])
    response = make_response("\ufeff" + output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=zonesport-cuentas.csv"
    return response
