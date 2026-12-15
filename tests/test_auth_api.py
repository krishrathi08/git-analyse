USER = {"email": "dev@example.com", "username": "devuser", "password": "s3cure-pass"}


def _register(client, **overrides):
    return client.post("/auth/register", json={**USER, **overrides})


def _login(client, email=USER["email"], password=USER["password"]):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
    assert resp.headers.get("x-correlation-id")


def test_register_returns_user_without_password(client):
    resp = _register(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == USER["email"]
    assert body["username"] == USER["username"]
    assert body["is_active"] is True
    assert "password" not in body and "hashed_password" not in body


def test_duplicate_email_and_username_rejected(client):
    assert _register(client).status_code == 201
    dup_email = _register(client, username="other")
    assert dup_email.status_code == 400
    assert dup_email.json()["detail"] == "Email already registered"
    dup_name = _register(client, email="other@example.com")
    assert dup_name.status_code == 400
    assert dup_name.json()["detail"] == "Username already taken"


def test_register_validates_input(client):
    assert _register(client, password="short").status_code == 422
    assert _register(client, email="not-an-email").status_code == 422
    assert _register(client, username="ab").status_code == 422


def test_login_and_me(client):
    _register(client)
    resp = _login(client)
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    assert resp.json()["token_type"] == "bearer"

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == USER["email"]


def test_login_wrong_password_and_unknown_user_look_the_same(client):
    _register(client)
    wrong_pw = _login(client, password="wrong-password")
    unknown = _login(client, email="nobody@example.com")
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json() == unknown.json() == {"detail": "Invalid credentials"}


def test_me_requires_valid_token(client):
    assert client.get("/auth/me").status_code == 401
    bad = client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert bad.status_code == 401
