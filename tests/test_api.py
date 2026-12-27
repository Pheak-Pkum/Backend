import asyncio

import httpx

from app.main import app


def _get(path: str, headers: dict[str, str] | None = None) -> httpx.Response:
    async def request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            return await client.get(path, headers=headers)

    return asyncio.run(request())


def test_health_endpoint() -> None:
    response = _get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_levels_endpoint_returns_configured_levels() -> None:
    response = _get("/api/v1/levels")

    assert response.status_code == 200
    levels = response.json()
    assert len(levels) == 6
    assert levels[0]["id"] == 1


def test_local_flutter_web_origin_is_allowed_by_cors() -> None:
    response = _get(
        "/api/v1/levels",
        headers={"Origin": "http://localhost:35195"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:35195"


def test_register_login_and_profile_flow() -> None:
    async def request() -> tuple[httpx.Response, httpx.Response, httpx.Response]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            register = await client.post(
                "/api/v1/auth/register",
                json={
                    "username": "frontend-user",
                    "email": "front@example.com",
                    "password": "secret123",
                    "full_name": "Frontend User",
                },
            )
            token = register.json()["access_token"]
            profile = await client.get(
                "/api/v1/users/me",
                headers={"Authorization": f"Bearer {token}"},
            )
            login = await client.post(
                "/api/v1/auth/login",
                json={"username": "frontend-user", "password": "secret123"},
            )
            return register, login, profile

    register, login, profile = asyncio.run(request())
    assert register.status_code == 201
    assert login.status_code == 200
    assert profile.status_code == 200
    assert profile.json()["username"] == "frontend-user"
