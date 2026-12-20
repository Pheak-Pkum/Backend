"""End-to-end checks of the API as the Flutter app uses it.

The other test files check each endpoint on its own. These follow one player
through the app in the order the screens call the API, and check that every
response has the fields, with the types, that the app's `fromJson` code reads.
A field the app reads with a hard cast (`json['x'] as int`) crashes the screen
if it is missing or has the wrong type, so those are checked strictly.
"""

from collections import Counter

import pytest

from app.api.v1.routes.levels import LEVEL_CONFIGS

PASSWORD = "secret-pass"


# --- helpers ----------------------------------------------------------------


def _is_int(value) -> bool:
    # JSON true/false arrive in Python as bool, which is also an int; Dart's
    # `as int` rejects them, so they must not count as ints here.
    return isinstance(value, int) and not isinstance(value, bool)


_CHECKS = {
    int: _is_int,
    float: lambda v: _is_int(v) or isinstance(v, float),  # Dart reads `num`
    str: lambda v: isinstance(v, str),
    bool: lambda v: isinstance(v, bool),
    list: lambda v: isinstance(v, list),
    "str?": lambda v: v is None or isinstance(v, str),
    "int?": lambda v: v is None or _is_int(v),
}


def assert_contract(body: dict, fields: dict, where: str) -> None:
    """Fail with a readable message if a field the app reads is missing or mistyped."""
    assert isinstance(body, dict), f"{where}: expected a JSON object, got {body!r}"
    for name, kind in fields.items():
        assert name in body, f"{where}: missing field '{name}'"
        assert _CHECKS[kind](body[name]), (
            f"{where}: field '{name}' should be {kind}, got {body[name]!r}"
        )


# Fields the app reads, per response type (see the Flutter models).
LEVEL_SUMMARY = {"id": int, "title": str, "difficulty": str, "piece_count": int,
                 "time_limit_seconds": int}
LEVEL_DETAIL = {**LEVEL_SUMMARY, "grid_columns": int, "max_add_rows": int,
                "target_score": int, "tiles": list}
TILE = {"char": str, "is_dependent": bool}
WORD = {"id": str, "word": str, "romanization": str, "meaning_km": str,
        "meaning_en": str, "grade_level": int}
USER = {"id": int, "username": str, "email": str, "full_name": "str?",
        "avatar_url": "str?", "level": int, "xp": int, "total_xp": int,
        "games_played": int, "games_won": int, "total_score": int,
        "created_at": "str?", "updated_at": "str?"}
AUTH = {"access_token": str, "refresh_token": str}
STATS = {"games_played": int, "games_won": int, "total_score": int,
         "best_score": int, "average_score": float, "total_xp": int,
         "current_level": int, "completed_levels": list}
RESULT = {"id": int, "level_id": int, "score": int, "stars_earned": int,
          "xp_earned": int, "is_completed": bool, "is_target_reached": bool,
          "is_new_best": bool, "next_level_unlocked": "int?"}
PROGRESS = {"level_id": int, "title": str, "difficulty": str, "target_score": int,
            "best_score": int, "best_stars": int, "attempts": int,
            "is_completed": bool, "is_unlocked": bool}
LEADERBOARD_ENTRY = {"rank": int, "user_id": int, "username": str, "score": int,
                     "level": int, "xp": int, "avatar_url": "str?"}
MY_RANK = {"rank": "int?", "score": int, "total_players": int}


def _clean(text: str) -> str:
    # Same clean-up as GameScreen._cleanKhmer in the app.
    for ch in ("\u200b", "\u200c", "\u200d", "\ufeff"):
        text = text.replace(ch, "")
    return text.strip()


def _can_clear_board(chars: list[str], dictionary: set[str]) -> bool:
    """True if the tiles can all be paired so that every pair spells a word.

    The app joins two tiles (either order) and looks the result up in
    /levels/words, so this is the condition for a level to be winnable.
    """
    if not chars:
        return True
    first, rest = chars[0], chars[1:]
    for i, other in enumerate(rest):
        if _clean(first + other) in dictionary or _clean(other + first) in dictionary:
            if _can_clear_board(rest[:i] + rest[i + 1:], dictionary):
                return True
    return False


def _game_result_payload(level_id: int, *, completed: bool) -> dict:
    """The body GameScreen sends, built the same way as GameResult.toJson()."""
    detail_pairs = LEVEL_CONFIGS[level_id]["pair_count"]
    matched = detail_pairs if completed else detail_pairs // 2
    score = matched * 100 + (30 * 5 if completed else 0)
    return {
        "level_id": level_id,
        "score": score,
        "time_spent_seconds": 30,
        "words_matched": matched,
        "total_words": detail_pairs,
        "is_completed": completed,
        "is_target_reached": score >= LEVEL_CONFIGS[level_id]["target_score"],
        "stars_earned": 0,
        "xp_earned": 0,
    }


# --- public screens: splash, home, level list, game board -------------------


def test_level_list_matches_what_the_level_screen_reads(api) -> None:
    response = api("GET", "/levels")
    assert response.status_code == 200
    levels = response.json()
    assert [level["id"] for level in levels] == sorted(LEVEL_CONFIGS)
    for level in levels:
        assert_contract(level, LEVEL_SUMMARY, f"GET /levels id={level.get('id')}")
        assert level["difficulty"] in {"Easy", "Medium", "Hard"}


def test_word_list_matches_what_the_game_reads(api) -> None:
    response = api("GET", "/levels/words")
    assert response.status_code == 200
    words = response.json()
    assert words, "the dictionary is empty, so no tile pair could ever match"
    for word in words:
        assert_contract(word, WORD, f"GET /levels/words id={word.get('id')}")
    duplicates = [w for w, n in Counter(_clean(w["word"]) for w in words).items() if n > 1]
    assert not duplicates, f"the same word is listed twice: {duplicates}"


@pytest.mark.parametrize("level_id", sorted(LEVEL_CONFIGS))
def test_every_generated_board_can_be_cleared(api, level_id) -> None:
    """Boards are random, so build each level several times."""
    dictionary = {_clean(w["word"]) for w in api("GET", "/levels/words").json()}
    for attempt in range(10):
        response = api("GET", f"/levels/{level_id}")
        assert response.status_code == 200
        detail = response.json()
        where = f"GET /levels/{level_id} (try {attempt + 1})"
        assert_contract(detail, LEVEL_DETAIL, where)
        for tile in detail["tiles"]:
            assert_contract(tile, TILE, where)
        chars = [tile["char"] for tile in detail["tiles"]]
        assert detail["piece_count"] == len(chars)
        assert len(chars) % 2 == 0, f"{where}: odd number of tiles"
        assert _can_clear_board(chars, dictionary), f"{where}: board cannot be cleared: {chars}"


# --- a guest uses the app without signing in --------------------------------


def test_guest_can_browse_but_nothing_private_is_open(api) -> None:
    assert api("GET", "/health").status_code == 200
    assert api("GET", "/levels").status_code == 200
    assert api("GET", "/levels/1").status_code == 200
    assert api("GET", "/leaderboard").json() == []

    for method, path in [("GET", "/users/me"), ("GET", "/users/stats"),
                         ("GET", "/users/progress"), ("GET", "/leaderboard/me")]:
        assert api(method, path).status_code == 401, f"{method} {path} is open to guests"
    saved = api("POST", "/game/results", json=_game_result_payload(1, completed=True))
    assert saved.status_code == 401, "a guest's game was saved"


# --- one player, start to finish --------------------------------------------


def test_full_player_journey(api) -> None:
    # Register screen (body as RegisterRequest.toJson builds it).
    registered = api("POST", "/auth/register", json={
        "username": "dara", "email": "dara@example.com",
        "password": PASSWORD, "full_name": "Dara Sok",
    })
    assert registered.status_code == 201, registered.text
    assert_contract(registered.json(), AUTH, "POST /auth/register")
    assert_contract(registered.json()["user"], USER, "POST /auth/register user")

    # Login screen accepts the username or the email.
    for identifier in ("dara", "DARA@example.com"):
        login = api("POST", "/auth/login", json={"username": identifier, "password": PASSWORD})
        assert login.status_code == 200, f"login with {identifier!r}: {login.text}"
        assert_contract(login.json(), AUTH, "POST /auth/login")
    token = login.json()["access_token"]
    refresh_token = login.json()["refresh_token"]

    # Profile and home screens before any game.
    me = api("GET", "/users/me", token=token)
    assert_contract(me.json(), USER, "GET /users/me")
    assert me.json()["full_name"] == "Dara Sok"
    stats = api("GET", "/users/stats", token=token).json()
    assert_contract(stats, STATS, "GET /users/stats")
    assert stats["games_played"] == 0

    progress = api("GET", "/users/progress", token=token).json()
    assert len(progress) == len(LEVEL_CONFIGS)
    for entry in progress:
        assert_contract(entry, PROGRESS, f"GET /users/progress level={entry.get('level_id')}")
    assert [p["level_id"] for p in progress if p["is_unlocked"]] == [1]

    assert api("GET", "/leaderboard/me", token=token).json()["rank"] is None

    # Play level 1 and lose: nothing unlocks, but the attempt is saved.
    lost = api("POST", "/game/results", token=token,
               json=_game_result_payload(1, completed=False))
    assert lost.status_code == 201, lost.text
    assert_contract(lost.json(), RESULT, "POST /game/results (lost)")
    assert_contract(lost.json()["stats"], STATS, "POST /game/results stats")
    assert lost.json()["next_level_unlocked"] is None

    # Play level 1 again and win: level 2 opens.
    won = api("POST", "/game/results", token=token,
              json=_game_result_payload(1, completed=True))
    assert won.status_code == 201, won.text
    body = won.json()
    assert body["next_level_unlocked"] == 2
    assert body["is_new_best"] is True
    assert body["stars_earned"] == 3
    assert body["stats"]["games_played"] == 2

    # Result dialog, level list, home and ranking screens all agree afterwards.
    stats = api("GET", "/users/stats", token=token).json()
    assert stats["games_played"] == 2
    assert stats["completed_levels"] == [1]
    assert all(_is_int(level) for level in stats["completed_levels"])

    progress = {p["level_id"]: p for p in api("GET", "/users/progress", token=token).json()}
    assert progress[1]["is_completed"] and progress[1]["attempts"] == 2
    assert progress[1]["best_score"] == body["score"]
    assert progress[2]["is_unlocked"] and not progress[3]["is_unlocked"]

    leaderboard = api("GET", "/leaderboard").json()
    assert len(leaderboard) == 1
    assert_contract(leaderboard[0], LEADERBOARD_ENTRY, "GET /leaderboard")
    assert leaderboard[0]["username"] == "dara"
    assert leaderboard[0]["score"] == body["score"]

    my_rank = api("GET", "/leaderboard/me", token=token).json()
    assert_contract(my_rank, MY_RANK, "GET /leaderboard/me")
    assert my_rank == {"rank": 1, "score": body["score"], "total_players": 1}

    # The app refreshes an expired access token, then keeps going.
    refreshed = api("POST", "/auth/refresh", json={"refresh_token": refresh_token})
    assert refreshed.status_code == 200
    assert_contract(refreshed.json(), AUTH, "POST /auth/refresh")
    new_token = refreshed.json()["access_token"]
    assert api("GET", "/users/me", token=new_token).json()["username"] == "dara"

    # Profile screen edit.
    updated = api("PUT", "/users/me", token=new_token, json={"full_name": "Dara S."})
    assert updated.status_code == 200
    assert_contract(updated.json(), USER, "PUT /users/me")
    assert updated.json()["full_name"] == "Dara S."

    # Logout.
    assert api("POST", "/auth/logout", token=new_token).status_code == 200
