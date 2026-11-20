import os

# Ponto de entrada de produção: Waitress + build React na mesma porta.
os.environ["APP_ENV"] = "production"

from waitress import serve  # noqa: E402

from app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    serve(
        app,
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5050")),
        threads=int(os.getenv("WAITRESS_THREADS", "8")),
        url_scheme="http",
        ident="Club Girassol",
    )
