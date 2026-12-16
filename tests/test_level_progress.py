def sign_up(api, username="alice") -> str:
    response = api(
        "POST",
        "/auth/register",
        json={"username": username, "email": f"{username}@example.com", "password": "secret1"},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def play(api, token, level_id=1, score=800, matched=6, total=6, completed=True):
    response = api(
        "POST",
        "/game/results",
        json={
            "level_id": level_id,
            "score": score,
            "time_spent_seconds": 30,
            "words_matched": matched,
            "total_words": total,
            "is_completed": completed,
        },
        token=token,
    )
    assert response.status_code == 201, response.text
    return response.json()


# --- GET /users/progress ----------------------------------------------------


def test_progress_requires_sign_in(api) -> None:
    assert api("GET", "/users/progress").status_code == 401


def test_new_player_only_has_the_first_level_open(api) -> None:
    token = sign_up(api)

    progress = api("GET", "/users/progress", token=token).json()

    assert [level["level_id"] for level in progress] == [1, 2, 3, 4, 5, 6]
    assert [level["is_unlocked"] for level in progress] == [True] + [False] * 5
    assert all(level["attempts"] == 0 for level in progress)
    assert all(level["best_score"] == 0 and level["best_stars"] == 0 for level in progress)
    assert progress[0]["title"].startswith("Level 1")
    assert progress[0]["target_score"] == 600


def test_progress_tracks_best_result_and_unlocks_in_order(api) -> None:
    token = sign_up(api)
    play(api, token, level_id=1, score=800)  # completed, 3 stars
    play(api, token, level_id=2, score=300, matched=3, completed=False)  # tried, not cleared

    progress = {level["level_id"]: level for level in api("GET", "/users/progress", token=token).json()}

    assert progress[1]["is_completed"] is True
    assert progress[1]["best_score"] == 800
    assert progress[1]["best_stars"] == 3
    assert progress[1]["attempts"] == 1
    assert progress[2]["is_unlocked"] is True  # level 1 was cleared
    assert progress[2]["is_completed"] is False
    assert progress[2]["attempts"] == 1
    assert progress[2]["best_score"] == 300
    assert progress[3]["is_unlocked"] is False  # level 2 not cleared yet


def test_replays_keep_the_best_score_and_stars(api) -> None:
    token = sign_up(api)
    play(api, token, score=900, matched=6)
    play(api, token, score=500, matched=3, completed=False)

    level_one = api("GET", "/users/progress", token=token).json()[0]

    assert level_one["best_score"] == 900
    assert level_one["best_stars"] == 3
    assert level_one["attempts"] == 2
    assert level_one["is_completed"] is True


def test_progress_is_private_to_each_player(api) -> None:
    alice, bob = sign_up(api, "alice"), sign_up(api, "bob")
    play(api, alice)

    bobs = api("GET", "/users/progress", token=bob).json()

    assert bobs[0]["attempts"] == 0
    assert bobs[1]["is_unlocked"] is False


# --- GET /leaderboard/me ----------------------------------------------------


def test_my_rank_requires_sign_in(api) -> None:
    assert api("GET", "/leaderboard/me").status_code == 401


def test_my_rank_is_empty_before_the_first_game(api) -> None:
    token = sign_up(api)

    assert api("GET", "/leaderboard/me", token=token).json() == {
        "rank": None,
        "score": 0,
        "total_players": 0,
    }


def test_my_rank_matches_the_leaderboard_position(api) -> None:
    alice, bob, cara = (sign_up(api, name) for name in ("alice", "bob", "cara"))
    play(api, alice, level_id=1, score=900)
    play(api, alice, level_id=2, score=500)
    play(api, bob, level_id=1, score=1000)
    # cara has not played, so she is not ranked

    assert api("GET", "/leaderboard/me", token=alice).json() == {
        "rank": 1,
        "score": 1400,
        "total_players": 2,
    }
    assert api("GET", "/leaderboard/me", token=bob).json() == {
        "rank": 2,
        "score": 1000,
        "total_players": 2,
    }
    assert api("GET", "/leaderboard/me", token=cara).json()["rank"] is None


def test_ties_rank_the_same_way_in_the_list_and_in_my_rank(api) -> None:
    first, second = sign_up(api, "first"), sign_up(api, "second")
    play(api, second, score=700)
    play(api, first, score=700)

    board = api("GET", "/leaderboard").json()

    assert [row["username"] for row in board] == ["first", "second"]
    assert api("GET", "/leaderboard/me", token=first).json()["rank"] == 1
    assert api("GET", "/leaderboard/me", token=second).json()["rank"] == 2
