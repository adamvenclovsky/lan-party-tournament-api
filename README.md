# LAN Party Tournament API

A small, polished REST API for managing round-robin tournaments at a LAN
party. It supports tournament creation, player registration, deterministic
match generation, result recording, and leaderboard calculation.

## Why this project exists

This is an intentionally small MVP portfolio project focused on the backend
engineering concerns that matter in an API codebase: clear REST design,
request and response validation, explicit business rules, separation of
responsibilities, and automated testing.

The scope is deliberately constrained. The project uses in-memory storage and
does not include authentication, database persistence, or a frontend UI.

## Features

- Create and list tournaments
- Register uniquely named players within each tournament
- Generate deterministic round-robin schedules
- Prevent duplicate schedule generation
- Record non-negative match scores
- Calculate standings from finished matches only
- Rank players by points, score difference, score for, and nickname
- Return consistent list wrappers and clear HTTP errors
- Exercise business logic with unit tests and full API flows with Tavern

## Tech stack

- Python 3.11+
- FastAPI and Pydantic
- Uvicorn
- pytest
- Tavern
- HTTPX
- GitHub Actions

## Architecture overview

```text
HTTP request
    |
    v
main.py       Routes, response models, status codes, HTTP error mapping
    |
    v
services.py   Tournament rules and leaderboard calculations
    |
    v
store.py      In-memory repository for tournaments, players, and matches
```

`models.py` defines validated request, domain, and response models.
`errors.py` contains the expected domain exceptions. Route handlers remain
small and do not implement tournament rules.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | Show basic API information and useful links |
| `GET` | `/health` | Check API availability |
| `POST` | `/tournaments` | Create a tournament |
| `GET` | `/tournaments` | List tournaments |
| `GET` | `/tournaments/{tournament_id}` | Get one tournament |
| `POST` | `/tournaments/{tournament_id}/players` | Register a player |
| `GET` | `/tournaments/{tournament_id}/players` | List registered players |
| `POST` | `/tournaments/{tournament_id}/matches/generate` | Generate round-robin matches |
| `GET` | `/tournaments/{tournament_id}/matches` | List tournament matches |
| `POST` | `/matches/{match_id}/result` | Record a match result |
| `GET` | `/tournaments/{tournament_id}/leaderboard` | Get current standings |

Opening `/` shows basic API information. `/health` is the machine-readable
health check, and `/docs` opens FastAPI's interactive Swagger UI.

## Example API flow

Create a tournament:

```bash
curl -X POST http://127.0.0.1:8000/tournaments \
  -H "Content-Type: application/json" \
  -d '{"name":"Friday LAN","game":"Quake III Arena"}'
```

Use the returned tournament ID to add players:

```bash
curl -X POST http://127.0.0.1:8000/tournaments/<tournament_id>/players \
  -H "Content-Type: application/json" \
  -d '{"nickname":"Alice"}'
```

After adding at least two players, generate every unique pairing:

```bash
curl -X POST \
  http://127.0.0.1:8000/tournaments/<tournament_id>/matches/generate
```

Record a result and fetch the recalculated leaderboard:

```bash
curl -X POST http://127.0.0.1:8000/matches/<match_id>/result \
  -H "Content-Type: application/json" \
  -d '{"player1_score":3,"player2_score":1}'

curl http://127.0.0.1:8000/tournaments/<tournament_id>/leaderboard
```

## Running locally

Create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, activate with:

```powershell
.\.venv\Scripts\Activate.ps1
```

Start the API from the repository root:

```bash
PYTHONPATH=src uvicorn app.main:app --reload
```

Windows PowerShell equivalent:

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`.

If port 8000 is occupied locally, use port 8001:

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

## Running tests

Run the service-layer unit tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit
```

Tavern tests require a running API server. On Windows, the local helper starts
Uvicorn on port 8001, waits for `/health`, runs all Tavern scenarios, and stops
only the server process it created:

```powershell
.\scripts\run-local-api-tests.ps1
```

The Tavern suite covers the health check, a complete four-player tournament,
and validation and conflict responses.

## CI

The GitHub Actions workflow runs on pushes and pull requests using Python 3.11.
It installs the declared dependency ranges, runs unit tests, starts Uvicorn,
waits for the health endpoint, and runs all Tavern scenarios against the live
API process.

## Limitations

- Data exists only in process memory and is lost when the app restarts.
- The API is intended for a single process; in-memory state is not shared
  between multiple workers.
- Players and tournaments cannot be edited or deleted.
- Match results can be corrected by posting a replacement result, but no
  result history is retained.
- Scheduling is round-robin only.

## Possible future improvements

- Add a persistent repository implementation without changing service rules
- Add tournament lifecycle states and registration deadlines
- Support configurable scoring rules
- Add pagination for larger collections
- Add structured logging and request correlation IDs
- Publish test coverage reports
