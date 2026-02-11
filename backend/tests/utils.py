from fastapi.testclient import TestClient


def register(client: TestClient, email: str, password: str):
    r = client.post("/api/auth/register", json={"email": email, "password": password})
    assert r.status_code in (200, 201), r.text
    return r.json()


def login(client: TestClient, email: str, password: str) -> str:
    r = client.post(
        "/api/auth/jwt/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert "access_token" in data, data
    return data["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
