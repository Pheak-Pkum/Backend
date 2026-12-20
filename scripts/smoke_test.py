"""Check a running backend over real HTTP, the way the Flutter app reaches it.

Start the server first (uvicorn app.main:app), then from the Backend folder:

    python scripts/smoke_test.py                                  # local server
    python scripts/smoke_test.py --base-url http://192.168.1.20:8000/api/v1

It creates a new throwaway player each run, so it is safe to run many times,
but it does write to the server's database. Exits with status 1 if a step fails.
"""

import argparse
import sys
import time

import httpx

# Flutter web runs on a random localhost port; the API must allow it (CORS).
WEB_ORIGIN = "http://localhost:5555"


class Smoke:
    def __init__(self, base_url: str) -> None:
        self.client = httpx.Client(base_url=base_url.rstrip("/"), timeout=10)
        self.failures = 0

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail and not ok else ""))
        if not ok:
            self.failures += 1
        return ok

    def request(self, method: str, path: str, token: str | None = None, **kwargs) -> httpx.Response:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return self.client.request(method, path, headers=headers, **kwargs)


def run(base_url: str) -> int:
    s = Smoke(base_url)
    print(f"Backend smoke test against {base_url}\n")

    print("Server")
    try:
        health = s.client.get("/health", headers={"Origin": WEB_ORIGIN})
    except httpx.HTTPError as error:
        s.check("server is reachable", False, f"{type(error).__name__}: {error}")
        print("\nIs the backend running? Start it with: uvicorn app.main:app --reload")
        return 1
    s.check("GET /health", health.status_code == 200, health.text)
    s.check(
        "CORS allows Flutter web on localhost",
        health.headers.get("access-control-allow-origin") == WEB_ORIGIN,
        f"got {health.headers.get('access-control-allow-origin')!r}",
    )

    print("\nPublic data")
    levels = s.request("GET", "/levels")
    s.check("GET /levels", levels.status_code == 200 and len(levels.json()) > 0, levels.text[:200])
    words = s.request("GET", "/levels/words")
    s.check("GET /levels/words", words.status_code == 200 and len(words.json()) > 0, words.text[:200])
    detail = s.request("GET", "/levels/1")
    if s.check("GET /levels/1", detail.status_code == 200, detail.text[:200]):
        tiles = detail.json()["tiles"]
        s.check("level 1 has an even number of tiles", tiles and len(tiles) % 2 == 0, str(len(tiles)))
        s.check("Khmer text survives the trip", all(t["char"].strip() for t in tiles),
                str([t["char"] for t in tiles]))

    print("\nGuest")
    s.check("GET /users/me without login is refused",
            s.request("GET", "/users/me").status_code == 401)

    print("\nPlayer")
    username = f"smoke_{int(time.time())}"
    password = "smoke-pass-123"
    registered = s.request("POST", "/auth/register", json={
        "username": username, "email": f"{username}@example.com", "password": password,
    })
    if not s.check("POST /auth/register", registered.status_code == 201, registered.text[:200]):
        print("\nCannot continue without an account.")
        return 1

    login = s.request("POST", "/auth/login", json={"username": username, "password": password})
    s.check("POST /auth/login", login.status_code == 200, login.text[:200])
    token = login.json().get("access_token") if login.status_code == 200 else None
    refresh_token = login.json().get("refresh_token") if login.status_code == 200 else None

    me = s.request("GET", "/users/me", token)
    s.check("GET /users/me", me.status_code == 200 and me.json().get("username") == username, me.text[:200])

    level = detail.json() if detail.status_code == 200 else {"id": 1, "piece_count": 12}
    pairs = level["piece_count"] // 2
    saved = s.request("POST", "/game/results", token, json={
        "level_id": level["id"], "score": pairs * 100, "time_spent_seconds": 20,
        "words_matched": pairs, "total_words": pairs, "is_completed": True,
        "is_target_reached": True, "stars_earned": 0, "xp_earned": 0,
    })
    s.check("POST /game/results", saved.status_code == 201, saved.text[:200])
    if saved.status_code == 201:
        s.check("winning level 1 unlocks level 2", saved.json().get("next_level_unlocked") == 2,
                str(saved.json().get("next_level_unlocked")))

    stats = s.request("GET", "/users/stats", token)
    s.check("GET /users/stats counts the game",
            stats.status_code == 200 and stats.json().get("games_played") == 1, stats.text[:200])

    progress = s.request("GET", "/users/progress", token)
    unlocked = [p["level_id"] for p in progress.json() if p["is_unlocked"]] if progress.status_code == 200 else []
    s.check("GET /users/progress shows levels 1 and 2 open", unlocked[:2] == [1, 2], str(unlocked))

    board = s.request("GET", "/leaderboard")
    names = [entry["username"] for entry in board.json()] if board.status_code == 200 else []
    s.check("GET /leaderboard lists the player", username in names, f"{len(names)} players")

    rank = s.request("GET", "/leaderboard/me", token)
    s.check("GET /leaderboard/me gives a rank",
            rank.status_code == 200 and rank.json().get("rank") is not None, rank.text[:200])

    refreshed = s.request("POST", "/auth/refresh", json={"refresh_token": refresh_token})
    s.check("POST /auth/refresh", refreshed.status_code == 200, refreshed.text[:200])

    s.check("POST /auth/logout", s.request("POST", "/auth/logout", token).status_code == 200)

    print()
    if s.failures:
        print(f"{s.failures} check(s) failed.")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    sys.exit(run(parser.parse_args().base_url))
