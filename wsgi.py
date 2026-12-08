import os

from waitress import serve

from app import create_app

app = create_app()


if __name__ == "__main__":
    serve(
        app,
        host=os.getenv("BIND_HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8080")),
        threads=int(os.getenv("WEB_CONCURRENCY", "8")),
    )
