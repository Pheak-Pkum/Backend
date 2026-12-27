from tests.test_accounts_and_progress import result, sign_up
def test_merge_guest_best_progress_and_idempotency(api) -> None:
    token = sign_up(api)

    # Account already has Level 1 with a lower score
    api(
        "POST",
        "/game/results",
        json=result(level_id=1, score=300),
        token=token,
    )

    guest_payload = {
        "guest_id": "11111111-2222-3333-4444-555555555555",
        "results": [
            result(level_id=1, score=800),  # Guest beats account -> keep 800
            result(level_id=2, score=500),  # New level -> insert
        ],
    }

    first = api("POST", "/game/merge-guest", json=guest_payload, token=token)
    assert first.status_code == 200
    body = first.json()
    assert body["merged_count"] == 2
    assert body["skipped_already_merged"] is False

    # Re-sending the same guest_id must be skipped (idempotent)
    second = api("POST", "/game/merge-guest", json=guest_payload, token=token)
    assert second.status_code == 200
    assert second.json()["skipped_already_merged"] is True