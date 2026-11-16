import pytest
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db


class AuthenticatedClient(FlaskClient):
    def __init__(self, *args, token: str | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.token = token

    def open(self, *args, **kwargs):
        headers = dict(kwargs.pop("headers", None) or {})
        if self.token and "Authorization" not in headers:
            headers["Authorization"] = f"Bearer {self.token}"
        return super().open(*args, **kwargs, headers=headers)


@pytest.fixture()
def app(tmp_path):
    application = create_app("testing")
    application.config["STORAGE_PATH"] = str(tmp_path / "storage")
    application.test_client_class = AuthenticatedClient
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def anon_client(app):
    return app.test_client()


@pytest.fixture()
def client(app):
    token = create_access_token(identity="test-suite")
    return app.test_client(token=token)
