from pathlib import Path

import pytest
from werkzeug.security import check_password_hash, generate_password_hash

from app import create_app
from app.extensions import db
from app.models.user import User

RAIZ = Path(__file__).resolve().parents[2]
DIST = RAIZ / "frontend" / "dist"


def test_producao_recusa_chaves_padrao():
    with pytest.raises(RuntimeError, match="produção insegura"):
        create_app(
            "production",
            {
                "SECRET_KEY": "dev-only-change-me",
                "JWT_SECRET_KEY": "troque-esta-chave-jwt",
            },
        )


def test_producao_aceita_chaves_fortes(tmp_path):
    app = create_app(
        "production",
        {
            "SECRET_KEY": "a" * 48,
            "JWT_SECRET_KEY": "b" * 48,
            "FRONTEND_DIST": str(tmp_path / "sem_dist"),
        },
    )

    assert app.config["ENVIRONMENT"] == "production"
    assert app.config["DEBUG"] is False


def test_cli_troca_senha_admin(tmp_path):
    app = create_app(
        "testing",
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'cli.db').as_posix()}",
            "BACKUP_PATH": str(tmp_path / "backups"),
        },
    )

    with app.app_context():
        db.create_all()
        db.session.add(
            User(username="admin", password_hash=generate_password_hash("SenhaAntiga1"))
        )
        db.session.commit()

        runner = app.test_cli_runner()
        resultado = runner.invoke(
            args=["change-admin-password", "--username", "admin"],
            input="NovaSenha123\nNovaSenha123\n",
        )

        assert resultado.exit_code == 0, resultado.output
        usuario = db.session.query(User).filter_by(username="admin").one()
        assert check_password_hash(usuario.password_hash, "NovaSenha123")
        assert not check_password_hash(usuario.password_hash, "SenhaAntiga1")


def test_cli_rejeita_senha_fraca(tmp_path):
    app = create_app(
        "testing",
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'cli.db').as_posix()}",
            "BACKUP_PATH": str(tmp_path / "backups"),
        },
    )

    with app.app_context():
        db.create_all()
        db.session.add(
            User(username="admin", password_hash=generate_password_hash("SenhaAntiga1"))
        )
        db.session.commit()

        resultado = app.test_cli_runner().invoke(
            args=["change-admin-password"],
            input="curta\ncurta\n",
        )

        assert resultado.exit_code != 0
        assert "10 caracteres" in resultado.output
        usuario = db.session.query(User).filter_by(username="admin").one()
        assert check_password_hash(usuario.password_hash, "SenhaAntiga1")


def test_cli_gera_chaves():
    app = create_app("testing")
    resultado = app.test_cli_runner().invoke(args=["generate-secrets"])

    assert resultado.exit_code == 0
    assert "SECRET_KEY=" in resultado.output
    assert "JWT_SECRET_KEY=" in resultado.output


@pytest.mark.skipif(not (DIST / "index.html").is_file(), reason="build ausente")
def test_spa_fallback_e_api_404():
    app = create_app("testing", {"FRONTEND_DIST": str(DIST)})
    client = app.test_client()

    for rota in ("/", "/relatorios", "/backups", "/dashboard"):
        resposta = client.get(rota)
        assert resposta.status_code == 200, rota
        assert b'<div id="root">' in resposta.data, rota

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    inexistente = client.get("/api/rota-inexistente")
    assert inexistente.status_code == 404
    assert inexistente.get_json()["status"] == "error"

    asset = client.get("/assets/arquivo-inexistente.js")
    assert asset.status_code == 404


@pytest.mark.skipif(not (DIST / "index.html").is_file(), reason="build ausente")
def test_build_offline_sem_cdn_de_fontes():
    textos = []
    for arquivo in DIST.rglob("*"):
        if arquivo.is_file() and arquivo.suffix in {".html", ".js", ".css"}:
            textos.append(arquivo.read_text(encoding="utf-8", errors="ignore"))

    conteudo = "\n".join(textos)
    assert "fonts.googleapis.com" not in conteudo
    assert "fonts.gstatic.com" not in conteudo
    assert "cdn.jsdelivr.net" not in conteudo
    assert "unpkg.com" not in conteudo

    fontes = list((DIST / "assets").glob("*.woff2"))
    assert fontes, "Fontes locais não foram incluídas no build."
    assert not list((DIST / "assets").glob("*.ttf")), "Fonte Trial ainda no build."


def test_fontes_trial_removidas_do_codigo():
    pasta = RAIZ / "frontend" / "src" / "assets" / "fonts"
    arquivos = list(pasta.glob("*")) if pasta.is_dir() else []
    assert not any("TTInterphases" in arquivo.name for arquivo in arquivos)
