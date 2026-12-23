import pytest
from sqlalchemy.pool import StaticPool

from app import create_app


@pytest.fixture
def app():
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test",
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SQLALCHEMY_ENGINE_OPTIONS": {"poolclass": StaticPool},
    })


def connect(app, name):
    client = app.test_client()
    data = {"username": name, "password": "motdepasse"}
    client.post("/register", data=data)
    client.post("/login", data=data)
    return client


def test_health(app):
    assert app.test_client().get("/health").json == {"status": "ok"}


def test_api_requires_login(app):
    assert app.test_client().get("/api/tasks").status_code == 401


def test_add_task(app):
    client = connect(app, "malak")
    client.post("/tasks", data={"title": "Rapport"})
    assert client.get("/api/tasks").json[0]["title"] == "Rapport"
    assert "Rapport" in client.get("/").text


def test_tasks_are_private(app):
    connect(app, "alice").post("/tasks", data={"title": "Secret"})
    bob = connect(app, "bob")
    assert bob.get("/api/tasks").json == []
    assert bob.post("/tasks/1/delete").status_code == 404


def test_search(app):
    connect(app, "alice").post("/tasks", data={"title": "Rapport secret"})
    bob = connect(app, "bob")
    bob.post("/tasks", data={"title": "Rapport PFA"})
    found = bob.get("/api/search", query_string={"q": "Rapport"}).json
    assert [t["title"] for t in found] == ["Rapport PFA"]


def test_search_blocks_sql_injection(app):
    client = connect(app, "malak")
    attack = "zz' UNION SELECT id, username FROM users --"
    assert client.get("/api/search", query_string={"q": attack}).json == []


def test_security_headers(app):
    client = app.test_client()
    for page in ("/login", "/static/style.css"):
        headers = client.get(page).headers
        assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
        assert headers["X-Content-Type-Options"] == "nosniff"
    assert client.get("/login").headers["Cache-Control"] == "no-store"
