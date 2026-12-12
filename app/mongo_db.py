"""MongoDB storage for Zonesport's operational data and audit events."""

import os
from contextlib import contextmanager
from datetime import datetime, timezone

from pymongo import ASCENDING, DESCENDING, MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError

_client = None


def get_client():
    global _client
    if _client is None:
        uri = os.getenv("MONGO_URI", "").strip()
        if not uri:
            raise RuntimeError("MONGO_URI no está configurado")
        _client = MongoClient(
            uri,
            serverSelectionTimeoutMS=8000,
            connectTimeoutMS=8000,
            appname="Zonesport",
            tz_aware=False,
        )
    return _client


def get_db():
    name = os.getenv("MONGO_DB", "zonesport").strip()
    if not name or name.lower() in {"admin", "local", "config"}:
        raise RuntimeError("MONGO_DB debe ser una base de datos propia")
    return get_client()[name]


@contextmanager
def transaction():
    """Use Atlas transactions for operations spanning collections."""
    with get_client().start_session() as session:
        with session.start_transaction():
            yield session


def next_id(collection_name, session=None):
    doc = get_db().counters.find_one_and_update(
        {"_id": collection_name},
        {"$inc": {"value": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
        session=session,
    )
    return doc["value"]


def ensure_indexes():
    db = get_db()
    db.users.create_index([("email", ASCENDING)], unique=True, name="uq_user_email")
    db.users.create_index([("id", ASCENDING)], unique=True, name="uq_user_id")
    db.users.create_index([("username_key", ASCENDING)], unique=True, name="uq_username")
    db.users.create_index([("created_at", DESCENDING)], name="ix_user_created")
    db.facilities.create_index([("name_key", ASCENDING)], unique=True, name="uq_facility_name")
    db.facilities.create_index([("id", ASCENDING)], unique=True, name="uq_facility_id")
    db.facilities.create_index([("is_active", ASCENDING), ("name_key", ASCENDING)], name="ix_active_facilities")
    db.reservations.create_index([("id", ASCENDING)], unique=True, name="uq_reservation_id")
    db.reservations.create_index([("user_id", ASCENDING), ("starts_at", DESCENDING)], name="ix_user_reservations")
    db.reservations.create_index([("facility_id", ASCENDING), ("starts_at", ASCENDING), ("ends_at", ASCENDING), ("status", ASCENDING)], name="ix_facility_schedule")
    db.reservations.create_index([("starts_at", ASCENDING), ("status", ASCENDING)], name="ix_reservation_calendar")
    db.blocked_dates.create_index([("day", ASCENDING)], unique=True, name="uq_blocked_day")
    db.blocked_dates.create_index([("id", ASCENDING)], unique=True, name="uq_blocked_id")
    db.maintenance_blocks.create_index([("facility_id", ASCENDING), ("starts_at", ASCENDING), ("ends_at", ASCENDING)], name="ix_maintenance_schedule")
    db.password_reset_tokens.create_index([("token_hash", ASCENDING)], unique=True, name="uq_reset_token")
    db.password_reset_tokens.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_reset_token")
    db.reservation_slots.create_index([("facility_id", ASCENDING), ("slot_start", ASCENDING)], unique=True, name="uq_facility_time_slot")
    db.reservation_slots.create_index([("reservation_id", ASCENDING)], name="ix_reservation_locks")
    db.audit_events.create_index([("created_at", DESCENDING)], name="ix_audit_created")


def seed_initial_facilities():
    """Insert missing default Valdivia facilities without changing existing ones."""
    db = get_db()
    rows = [
        ("Coliseo Municipal Antonio Azurmendy", "Multideporte", "Instalación deportiva para actividades multideportivas en Valdivia.", "Av. Pedro Montt, esquina Errázuriz, Valdivia"),
        ("Estadio Parque Municipal", "Fútbol y atletismo", "Espacio deportivo para fútbol y atletismo en Valdivia.", "Valdivia, Región de Los Ríos"),
        ("Estadio Félix Gallardo", "Fútbol", "Espacio deportivo para la práctica de fútbol en Valdivia.", "Alonso de Ercilla 690, Valdivia"),
        ("Estadio El Nacional (Municipal 2)", "Fútbol", "Espacio deportivo para la práctica de fútbol en Valdivia.", "Sector Salida Sur, Valdivia"),
        ("Piscina Aqua", "Natación", "Espacio para actividades de natación en Valdivia.", "Av. Clemente Holzapfel 665, Valdivia"),
        ("Cancha Techada de Tenis", "Tenis", "Cancha techada para la práctica de tenis en Valdivia.", "Valdivia, Región de Los Ríos"),
        ("Gimnasio Gil de Castro", "Multideporte", "Gimnasio para actividades multideportivas en Valdivia.", "Mackenna 366, Valdivia"),
        ("Complejo ANFA", "Fútbol amateur", "Complejo deportivo para la práctica de fútbol amateur en Valdivia.", "Valdivia, Región de Los Ríos"),
        ("Cancha El Trébol", "Fútbol", "Cancha para la práctica de fútbol en Valdivia.", "Andrés Bello s/n, Valdivia"),
        ("Estadio de Niebla", "Fútbol", "Espacio deportivo para fútbol en Niebla, comuna de Valdivia.", "Niebla, comuna de Valdivia, Región de Los Ríos"),
        ("Sala de Tenis de Mesa", "Tenis de mesa", "Sala para reservar bloques de práctica de tenis de mesa en Valdivia.", "Valdivia, Región de Los Ríos"),
    ]
    inserted = 0
    for name, sport, description, location in rows:
        name_key = name.casefold()
        if db.facilities.find_one({"name_key": name_key}, {"_id": 1}):
            continue
        facility = {"id": next_id("facilities"), "name": name, "name_key": name_key,
            "sport": sport, "description": description, "location": location, "image_url": None,
            "opens_at": "10:00", "closes_at": "22:00", "slot_minutes": 60,
            "is_active": True, "created_at": datetime.now(timezone.utc).replace(tzinfo=None)}
        try:
            result = db.facilities.update_one({"name_key": facility["name_key"]}, {"$setOnInsert": facility}, upsert=True)
            inserted += int(result.upserted_id is not None)
        except DuplicateKeyError:
            # Another app process may have seeded this same facility at startup.
            continue
    return inserted


def initialize_database():
    ensure_indexes()
    return seed_initial_facilities()


def ping_mongo():
    try:
        get_db().command("ping")
        return True
    except Exception:
        return False


def log_event(event, actor_id=None, details=None):
    try:
        get_db().audit_events.insert_one({
            "event": event,
            "actor_id": actor_id,
            "details": details or {},
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None),
        })
    except Exception:
        # Audit storage must not undo a confirmed user action.
        pass
