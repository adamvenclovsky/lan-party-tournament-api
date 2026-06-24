"""Business logic for LAN party tournaments."""

from itertools import combinations

from app.errors import (
    DuplicatePlayerError,
    MatchNotFoundError,
    MatchesAlreadyGeneratedError,
    NotEnoughPlayersError,
    TournamentNotFoundError,
)
from app.models import (
    LeaderboardRow,
    Match,
    MatchResultCreate,
    MatchStatus,
    Player,
    PlayerCreate,
    Tournament,
    TournamentCreate,
)
from app.store import InMemoryStore


class TournamentService:
    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    def create_tournament(self, data: TournamentCreate) -> Tournament:
        return self.store.add_tournament(
            Tournament(name=data.name, game=data.game)
        )

    def get_tournament(self, tournament_id: str) -> Tournament:
        tournament = self.store.get_tournament(tournament_id)
        if tournament is None:
            raise TournamentNotFoundError(tournament_id)
        return tournament

    def list_tournaments(self) -> list[Tournament]:
        return self.store.list_tournaments()

    def add_player(self, tournament_id: str, data: PlayerCreate) -> Player:
        self.get_tournament(tournament_id)
        players = self.store.list_players(tournament_id)
        if any(player.nickname == data.nickname for player in players):
            raise DuplicatePlayerError(data.nickname)
        return self.store.add_player(
            Player(tournament_id=tournament_id, nickname=data.nickname)
        )

    def list_players(self, tournament_id: str) -> list[Player]:
        self.get_tournament(tournament_id)
        return self.store.list_players(tournament_id)

    def generate_matches(self, tournament_id: str) -> list[Match]:
        self.get_tournament(tournament_id)
        if self.store.list_matches(tournament_id):
            raise MatchesAlreadyGeneratedError(tournament_id)

        players = self.store.list_players(tournament_id)
        if len(players) < 2:
            raise NotEnoughPlayersError(tournament_id)

        matches = [
            Match(
                tournament_id=tournament_id,
                player1_id=player1.id,
                player2_id=player2.id,
            )
            for player1, player2 in combinations(players, 2)
        ]
        return self.store.add_matches(matches)

    def list_matches(self, tournament_id: str) -> list[Match]:
        self.get_tournament(tournament_id)
        return self.store.list_matches(tournament_id)

    def record_match_result(
        self, match_id: str, data: MatchResultCreate
    ) -> Match:
        match = self.store.get_match(match_id)
        if match is None:
            raise MatchNotFoundError(match_id)

        finished_match = match.model_copy(
            update={
                "player1_score": data.player1_score,
                "player2_score": data.player2_score,
                "status": MatchStatus.FINISHED,
            }
        )
        return self.store.update_match(finished_match)

    def calculate_leaderboard(self, tournament_id: str) -> list[LeaderboardRow]:
        players = self.list_players(tournament_id)
        rows = {
            player.id: {
                "player_id": player.id,
                "nickname": player.nickname,
                "played": 0,
                "wins": 0,
                "draws": 0,
                "losses": 0,
                "points": 0,
                "score_for": 0,
                "score_against": 0,
            }
            for player in players
        }

        for match in self.store.list_matches(tournament_id):
            if match.status != MatchStatus.FINISHED:
                continue

            player1 = rows[match.player1_id]
            player2 = rows[match.player2_id]
            score1 = match.player1_score
            score2 = match.player2_score
            assert score1 is not None and score2 is not None

            player1["played"] += 1
            player2["played"] += 1
            player1["score_for"] += score1
            player1["score_against"] += score2
            player2["score_for"] += score2
            player2["score_against"] += score1

            if score1 > score2:
                player1["wins"] += 1
                player1["points"] += 3
                player2["losses"] += 1
            elif score2 > score1:
                player2["wins"] += 1
                player2["points"] += 3
                player1["losses"] += 1
            else:
                player1["draws"] += 1
                player2["draws"] += 1
                player1["points"] += 1
                player2["points"] += 1

        leaderboard = [
            LeaderboardRow(
                **row,
                score_difference=row["score_for"] - row["score_against"],
            )
            for row in rows.values()
        ]
        return sorted(
            leaderboard,
            key=lambda row: (
                -row.points,
                -row.score_difference,
                -row.score_for,
                row.nickname,
            ),
        )
