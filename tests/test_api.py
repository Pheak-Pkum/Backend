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


def test_levels_endpoint_lists_the_playable_levels() -> None:
    response = _get("/api/v1/levels")

    assert response.status_code == 200
    levels = response.json()
    assert [level["id"] for level in levels] == [1, 2, 3, 4, 5, 6]
    assert all(level["piece_count"] > 0 for level in levels)


def test_local_flutter_web_origin_is_allowed_by_cors() -> None:
    response = _get(
        "/api/v1/levels",
        headers={"Origin": "http://localhost:35195"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:35195"
