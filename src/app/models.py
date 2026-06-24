"""Pydantic models used by the API and service layer."""

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class MatchStatus(str, Enum):
    PENDING = "pending"
    FINISHED = "finished"


class TournamentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    game: str = Field(min_length=1, max_length=100)


class Tournament(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    game: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TournamentList(BaseModel):
    count: int
    items: list[Tournament]


class PlayerCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nickname: str = Field(min_length=1, max_length=32)


class Player(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    tournament_id: str
    nickname: str


class PlayerList(BaseModel):
    count: int
    items: list[Player]


class Match(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    tournament_id: str
    player1_id: str
    player2_id: str
    player1_score: int | None = None
    player2_score: int | None = None
    status: MatchStatus = MatchStatus.PENDING


class MatchList(BaseModel):
    count: int
    items: list[Match]


class MatchGenerationResult(BaseModel):
    tournament_id: str
    created: int
    matches: list[Match]


class MatchResultCreate(BaseModel):
    player1_score: int = Field(ge=0)
    player2_score: int = Field(ge=0)


class LeaderboardRow(BaseModel):
    player_id: str
    nickname: str
    played: int
    wins: int
    draws: int
    losses: int
    points: int
    score_for: int
    score_against: int
    score_difference: int


class Leaderboard(BaseModel):
    count: int
    items: list[LeaderboardRow]


class HealthResponse(BaseModel):
    status: str


class ApiInfoResponse(BaseModel):
    name: str
    status: str
    docs: str
    health: str
