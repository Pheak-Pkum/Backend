import pytest

from app.core.config import get_settings
from app.core.security import ACCESS, REFRESH, create_token, hash_password, verify_password


def register(api, username="alice", email="alice@example.com", password="secret1", **extra):
    return api(
        "POST",
        "/auth/register",
        json={"username": username, "email": email, "password": password, **extra},
    )


def sign_up(api, username="alice") -> str:
    response = register(api, username=username, email=f"{username}@example.com")
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def result(level_id=1, score=800, matched=6, total=6, completed=True, **extra):
    return {
        "level_id": level_id,
        "score": score,
        "time_spent_seconds": 30,
        "words_matched": matched,
        "total_words": total,
        "is_completed": completed,
        **extra,
    }


# --- passwords and tokens ---------------------------------------------------


def test_password_hash_verifies_and_is_salted() -> None:
    first, second = hash_password("secret1"), hash_password("secret1")

    assert first != second
    assert verify_password("secret1", first)
    assert not verify_password("wrong", first)
    assert not verify_password("secret1", "not-a-hash")


def test_token_kinds_are_not_interchangeable() -> None:
    from app.core.security import decode_token

    access, refresh = create_token(7, ACCESS), create_token(7, REFRESH)

    assert decode_token(access, ACCESS) == 7
    assert decode_token(refresh, REFRESH) == 7
    assert decode_token(access, REFRESH) is None
    assert decode_token(refresh, ACCESS) is None
    assert decode_token(access + "x", ACCESS) is None
    assert decode_token("garbage", ACCESS) is None


# --- register and login -----------------------------------------------------


def test_register_returns_tokens_and_profile(api) -> None:
    response = register(api, full_name="Alice Smith")

    assert response.status_code == 201
    body = response.json()
    assert body["access_token"] and body["refresh_token"]
    assert body["user"]["username"] == "alice"
    assert body["user"]["email"] == "alice@example.com"
    assert body["user"]["full_name"] == "Alice Smith"
    assert body["user"]["level"] == 1
    assert "password" not in str(body).lower()


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"username": "ab"}, "Username must be"),
        ({"username": "has space"}, "Username must be"),
        ({"email": "not-an-email"}, "valid email"),
        ({"password": "12345"}, "Password must be"),
    ],
)
def test_register_rejects_invalid_input_with_readable_message(api, payload, message) -> None:
    fields = {"username": "alice", "email": "alice@example.com", "password": "secret1"}
    fields.update(payload)

    response = api("POST", "/auth/register", json=fields)

    assert response.status_code == 400
    assert message in response.json()["detail"]


def test_register_rejects_duplicate_username_and_email(api) -> None:
    assert register(api).status_code == 201

    same_name = register(api, username="ALICE", email="other@example.com")
    same_email = register(api, username="bob", email="Alice@Example.com")

    assert same_name.status_code == 400
    assert "Username" in same_name.json()["detail"]
    assert same_email.status_code == 400
    assert "Email" in same_email.json()["detail"]


def test_login_accepts_username_or_email(api) -> None:
    register(api)

    by_name = api("POST", "/auth/login", json={"username": "Alice", "password": "secret1"})
    by_email = api(
        "POST", "/auth/login", json={"username": "alice@example.com", "password": "secret1"}
    )

    assert by_name.status_code == 200
    assert by_email.status_code == 200
    assert by_name.json()["user"]["id"] == by_email.json()["user"]["id"]


def test_login_rejects_wrong_password_and_unknown_user(api) -> None:
    register(api)

    wrong = api("POST", "/auth/login", json={"username": "alice", "password": "nope-nope"})
    unknown = api("POST", "/auth/login", json={"username": "ghost", "password": "secret1"})

    for response in (wrong, unknown):
        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid username or password"


def test_refresh_issues_new_tokens_only_for_refresh_tokens(api) -> None:
    tokens = register(api).json()

    good = api("POST", "/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    bad = api("POST", "/auth/refresh", json={"refresh_token": tokens["access_token"]})

    assert good.status_code == 200
    assert good.json()["user"]["username"] == "alice"
    assert bad.status_code == 401


def test_logout_succeeds(api) -> None:
    token = sign_up(api)

    assert api("POST", "/auth/logout", token=token).status_code == 200


# --- protected routes -------------------------------------------------------


def test_protected_routes_require_a_valid_access_token(api) -> None:
    tokens = register(api).json()
    paths = [("GET", "/users/me"), ("GET", "/users/stats"), ("POST", "/game/results")]

    for method, path in paths:
        assert api(method, path).status_code == 401
        assert api(method, path, token="garbage").status_code == 401
        # a refresh token must not work as an access token
        assert api(method, path, token=tokens["refresh_token"]).status_code == 401


def test_expired_access_token_is_rejected(api, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "access_token_minutes", -1)
    token = sign_up(api)

    assert api("GET", "/users/me", token=token).status_code == 401


def test_update_profile(api) -> None:
    token = sign_up(api)
    sign_up(api, username="bob")

    updated = api(
        "PUT",
        "/users/me",
        json={"full_name": "  Alice A.  ", "email": "NEW@example.com"},
        token=token,
    )
    clash = api("PUT", "/users/me", json={"email": "bob@example.com"}, token=token)

    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Alice A."
    assert updated.json()["email"] == "new@example.com"
    assert clash.status_code == 400
    assert api("GET", "/users/me", token=token).json()["email"] == "new@example.com"


# --- game results and stats -------------------------------------------------


def test_new_player_has_empty_stats(api) -> None:
    token = sign_up(api)

    stats = api("GET", "/users/stats", token=token).json()

    assert stats == {
        "games_played": 0,
        "games_won": 0,
        "total_score": 0,
        "best_score": 0,
        "average_score": 0.0,
        "total_xp": 0,
        "current_level": 1,
        "completed_levels": [],
    }


def test_submit_result_scores_on_the_server_and_unlocks_next_level(api) -> None:
    token = sign_up(api)

    # The client claims 99 stars and 9999 XP; the server must ignore both.
    response = api(
        "POST",
        "/game/results",
        json=result(score=800, stars_earned=99, xp_earned=9999),
        token=token,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["stars_earned"] == 3
    assert body["xp_earned"] == 800 // 10 + 6 * 5
    assert body["is_target_reached"] is True
    assert body["is_new_best"] is True
    assert body["next_level_unlocked"] == 2
    assert body["stats"]["completed_levels"] == [1]
    assert body["stats"]["current_level"] == 2


def test_stats_accumulate_across_games(api) -> None:
    token = sign_up(api)
    api("POST", "/game/results", json=result(score=800), token=token)
    second = api(
        "POST",
        "/game/results",
        json=result(score=500, matched=3, completed=False),
        token=token,
    ).json()

    assert second["is_new_best"] is False
    assert second["stars_earned"] == 1
    assert second["is_target_reached"] is False
    assert second["next_level_unlocked"] is None

    stats = api("GET", "/users/stats", token=token).json()
    assert stats["games_played"] == 2
    assert stats["games_won"] == 1
    assert stats["total_score"] == 1300
    assert stats["best_score"] == 800
    assert stats["average_score"] == 650.0
    assert stats["total_xp"] == (80 + 30) + (50 + 15)

    me = api("GET", "/users/me", token=token).json()
    assert me["games_played"] == 2
    assert me["total_score"] == 1300
    assert me["level"] == 2


def test_failed_attempt_does_not_unlock_anything(api) -> None:
    token = sign_up(api)

    body = api(
        "POST", "/game/results", json=result(score=100, matched=1, completed=False), token=token
    ).json()

    assert body["stats"]["completed_levels"] == []
    assert body["stats"]["current_level"] == 1


def test_score_and_matches_are_clamped_to_what_the_level_allows(api) -> None:
    token = sign_up(api)

    body = api(
        "POST", "/game/results", json=result(score=10**9, matched=50, total=6), token=token
    ).json()

    # Level 1: 6 pairs * 2 boards * 100 + 60 s * 5 = 1500
    assert body["score"] == 1500
    assert body["xp_earned"] == 1500 // 10 + 6 * 5


def test_last_level_does_not_unlock_a_missing_level(api) -> None:
    token = sign_up(api)

    body = api("POST", "/game/results", json=result(level_id=6, score=1000), token=token).json()

    assert body["next_level_unlocked"] is None
    assert body["stats"]["current_level"] == 6


@pytest.mark.parametrize("bad", [{"level_id": 99}, {"level_id": 0}])
def test_unknown_level_is_not_found(api, bad) -> None:
    token = sign_up(api)

    response = api("POST", "/game/results", json=result(**bad), token=token)

    assert response.status_code == 404


def test_negative_numbers_are_rejected(api) -> None:
    token = sign_up(api)

    assert api("POST", "/game/results", json=result(score=-5), token=token).status_code == 422


# --- leaderboard ------------------------------------------------------------


def test_leaderboard_is_empty_without_games(api) -> None:
    sign_up(api)

    response = api("GET", "/leaderboard")

    assert response.status_code == 200
    assert response.json() == []


def test_leaderboard_ranks_by_best_score_per_level(api) -> None:
    alice, bob = sign_up(api, "alice"), sign_up(api, "bob")
    for score in (800, 900, 100):  # replays of one level only count the best run
        api("POST", "/game/results", json=result(level_id=1, score=score), token=alice)
    api("POST", "/game/results", json=result(level_id=2, score=500), token=alice)
    api("POST", "/game/results", json=result(level_id=1, score=1000), token=bob)

    board = api("GET", "/leaderboard").json()  # public: no token needed

    assert [(row["rank"], row["username"], row["score"]) for row in board] == [
        (1, "alice", 1400),
        (2, "bob", 1000),
    ]
    assert board[0]["level"] == 3
    assert board[0]["xp"] > 0
    assert api("GET", "/leaderboard?limit=1").json()[0]["username"] == "alice"
    assert len(api("GET", "/leaderboard?limit=1").json()) == 1
    assert api("GET", "/leaderboard?limit=0").status_code == 422
