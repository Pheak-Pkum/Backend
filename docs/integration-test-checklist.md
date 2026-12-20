# Frontend–backend integration test checklist

Run this after any change that touches both the app and the API, and before a demo.
Write the result (✅ / ❌ + note) in the last column and file a bug for each ❌.

## 0. Setup

1. Backend: from `Backend/`, `.venv\Scripts\python.exe -m uvicorn app.main:app --reload`
2. Automated checks, in a second terminal from `Backend/`:
   - `.venv\Scripts\python.exe -m pytest` — every endpoint, plus the full player journey in `tests/test_integration_flow.py`
   - `.venv\Scripts\python.exe scripts\smoke_test.py` — the same journey against the running server over real HTTP
3. App: from `Frontend/`, `flutter run -d chrome` (or an Android emulator)

Tester: ________ Date: ________ Device / browser: ________

## 1. Guest

| # | Step | Expected | Result |
|---|---|---|---|
| 1.1 | Open the app | Splash and loading screens, then home. No error message | |
| 1.2 | Open the level list | 6 levels grouped Easy / Medium / Hard. Only level 1 is open | |
| 1.3 | Play level 1 | Board fills with Khmer tiles; vowels such as េ ែ ោ display correctly | |
| 1.4 | Match two tiles that make a word | Tiles clear, score goes up, the word and its meaning are shown | |
| 1.5 | Match two tiles that do not make a word | Nothing clears | |
| 1.6 | Finish the level | Result dialog appears. Nothing is saved (guest) and the app says so or stays quiet — no error | |
| 1.7 | Open Ranking | Leaderboard loads (may be empty) | |

## 2. Account

| # | Step | Expected | Result |
|---|---|---|---|
| 2.1 | Register with a new username, email, password | Signed in, taken to home | |
| 2.2 | Register again with the same username | Message "Username is already taken" | |
| 2.3 | Register with a 3-character password | Message about password length | |
| 2.4 | Log out, then log in with the username | Signed in | |
| 2.5 | Log out, then log in with the email | Signed in | |
| 2.6 | Log in with a wrong password | Message "Invalid username or password" | |
| 2.7 | Close and reopen the app | Still signed in | |

## 3. Playing while signed in

| # | Step | Expected | Result |
|---|---|---|---|
| 3.1 | Play level 1 and let the timer run out | Result dialog; level 2 stays locked | |
| 3.2 | Play level 1 and clear the board | Result dialog with score, stars and XP; "level 2 unlocked" | |
| 3.3 | Go back to the level list | Level 1 shows best score and stars; level 2 is open | |
| 3.4 | Home and Profile | Games played, XP and tier match the games you played | |
| 3.5 | Ranking | You appear with your best score; "your rank" is shown | |
| 3.6 | Replay level 1 with a lower score | Best score on the level list does not go down | |
| 3.7 | Edit your name on Profile | New name shows after reopening the app | |

## 4. Two players

| # | Step | Expected | Result |
|---|---|---|---|
| 4.1 | Sign in as a second player on another device or browser and finish a level | Both players appear on the leaderboard in score order | |
| 4.2 | Check the first player's level list | Shows only the first player's progress | |

## 5. When things go wrong

| # | Step | Expected | Result |
|---|---|---|---|
| 5.1 | Stop the backend, then open the level list | A clear error with a way to retry — not a blank screen or crash | |
| 5.2 | Stop the backend in the middle of a game, then finish it | Game ends normally; the app says the result could not be saved | |
| 5.3 | Start the backend again and press retry | Data loads | |
| 5.4 | Stay signed in for more than 60 minutes, then play | The app refreshes the login by itself; the result is saved | |

## 6. Real phone (for the demo)

| # | Step | Expected | Result |
|---|---|---|---|
| 6.1 | Start the backend with `--host 0.0.0.0` on a laptop; phone on the same Wi-Fi | — | |
| 6.2 | Run `python scripts\smoke_test.py --base-url http://<laptop-ip>:8000/api/v1` from another computer | All checks pass | |
| 6.3 | Run the app with `--dart-define=API_BASE_URL=http://<laptop-ip>:8000/api/v1` | Levels load on the phone; a game is saved | |

## Bugs found

| # | Step | What happened | Who fixes it | Fixed? |
|---|---|---|---|---|
| | | | | |
