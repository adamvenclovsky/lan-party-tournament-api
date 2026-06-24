"""FastAPI routes for the LAN Party Tournament API."""

from fastapi import FastAPI, HTTPException, status

from app.errors import (
    DuplicatePlayerError,
    MatchNotFoundError,
    MatchesAlreadyGeneratedError,
    NotEnoughPlayersError,
    TournamentNotFoundError,
)
from app.models import (
    ApiInfoResponse,
    HealthResponse,
    Leaderboard,
    Match,
    MatchGenerationResult,
    MatchList,
    MatchResultCreate,
    Player,
    PlayerCreate,
    PlayerList,
    Tournament,
    TournamentCreate,
    TournamentList,
)
from app.services import TournamentService
from app.store import InMemoryStore

app = FastAPI(
    title="LAN Party Tournament API",
    version="1.0.0",
    description="A small API for round-robin LAN party tournaments.",
)
service = TournamentService(InMemoryStore())


def not_found(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


@app.get("/", response_model=ApiInfoResponse)
def api_info() -> ApiInfoResponse:
    return ApiInfoResponse(
        name="LAN Party Tournament API",
        status="ok",
        docs="/docs",
        health="/health",
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post(
    "/tournaments",
    response_model=Tournament,
    status_code=status.HTTP_201_CREATED,
)
def create_tournament(data: TournamentCreate) -> Tournament:
    return service.create_tournament(data)


@app.get("/tournaments", response_model=TournamentList)
def list_tournaments() -> TournamentList:
    tournaments = service.list_tournaments()
    return TournamentList(count=len(tournaments), items=tournaments)


@app.get("/tournaments/{tournament_id}", response_model=Tournament)
def get_tournament(tournament_id: str) -> Tournament:
    try:
        return service.get_tournament(tournament_id)
    except TournamentNotFoundError as error:
        raise not_found("Tournament not found") from error


@app.post(
    "/tournaments/{tournament_id}/players",
    response_model=Player,
    status_code=status.HTTP_201_CREATED,
)
def add_player(tournament_id: str, data: PlayerCreate) -> Player:
    try:
        return service.add_player(tournament_id, data)
    except TournamentNotFoundError as error:
        raise not_found("Tournament not found") from error
    except DuplicatePlayerError as error:
        raise conflict("Player nickname already exists in this tournament") from error


@app.get("/tournaments/{tournament_id}/players", response_model=PlayerList)
def list_players(tournament_id: str) -> PlayerList:
    try:
        players = service.list_players(tournament_id)
    except TournamentNotFoundError as error:
        raise not_found("Tournament not found") from error
    return PlayerList(count=len(players), items=players)


@app.post(
    "/tournaments/{tournament_id}/matches/generate",
    response_model=MatchGenerationResult,
    status_code=status.HTTP_201_CREATED,
)
def generate_matches(tournament_id: str) -> MatchGenerationResult:
    try:
        matches = service.generate_matches(tournament_id)
    except TournamentNotFoundError as error:
        raise not_found("Tournament not found") from error
    except NotEnoughPlayersError as error:
        raise conflict("At least two players are required") from error
    except MatchesAlreadyGeneratedError as error:
        raise conflict("Matches have already been generated") from error
    return MatchGenerationResult(
        tournament_id=tournament_id,
        created=len(matches),
        matches=matches,
    )


@app.get("/tournaments/{tournament_id}/matches", response_model=MatchList)
def list_matches(tournament_id: str) -> MatchList:
    try:
        matches = service.list_matches(tournament_id)
    except TournamentNotFoundError as error:
        raise not_found("Tournament not found") from error
    return MatchList(count=len(matches), items=matches)


@app.post("/matches/{match_id}/result", response_model=Match)
def record_match_result(match_id: str, data: MatchResultCreate) -> Match:
    try:
        return service.record_match_result(match_id, data)
    except MatchNotFoundError as error:
        raise not_found("Match not found") from error


@app.get(
    "/tournaments/{tournament_id}/leaderboard",
    response_model=Leaderboard,
)
def get_leaderboard(tournament_id: str) -> Leaderboard:
    try:
        rows = service.calculate_leaderboard(tournament_id)
    except TournamentNotFoundError as error:
        raise not_found("Tournament not found") from error
    return Leaderboard(count=len(rows), items=rows)
