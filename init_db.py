from dotenv import load_dotenv

load_dotenv()

from app.mongo_db import get_db, initialize_database


if __name__ == "__main__":
    inserted = initialize_database()
    database = get_db()
    print(f"MongoDB Atlas conectado. Base: {database.name}")
    print(f"Instalaciones nuevas cargadas: {inserted}")
    print("Índices de seguridad y reservas revisados.")
