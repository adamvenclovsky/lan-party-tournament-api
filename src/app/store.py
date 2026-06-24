"""In-memory repository for tournaments, players, and matches."""

from collections import defaultdict

from app.models import Match, Player, Tournament


class InMemoryStore:
    def __init__(self) -> None:
        self._tournaments: dict[str, Tournament] = {}
        self._players: dict[str, list[Player]] = defaultdict(list)
        self._matches: dict[str, Match] = {}
        self._tournament_matches: dict[str, list[str]] = defaultdict(list)

    def add_tournament(self, tournament: Tournament) -> Tournament:
        self._tournaments[tournament.id] = tournament
        return tournament

    def get_tournament(self, tournament_id: str) -> Tournament | None:
        return self._tournaments.get(tournament_id)

    def list_tournaments(self) -> list[Tournament]:
        return list(self._tournaments.values())

    def add_player(self, player: Player) -> Player:
        self._players[player.tournament_id].append(player)
        return player

    def list_players(self, tournament_id: str) -> list[Player]:
        return list(self._players[tournament_id])

    def add_matches(self, matches: list[Match]) -> list[Match]:
        for match in matches:
            self._matches[match.id] = match
            self._tournament_matches[match.tournament_id].append(match.id)
        return matches

    def get_match(self, match_id: str) -> Match | None:
        return self._matches.get(match_id)

    def update_match(self, match: Match) -> Match:
        self._matches[match.id] = match
        return match

    def list_matches(self, tournament_id: str) -> list[Match]:
        return [
            self._matches[match_id]
            for match_id in self._tournament_matches[tournament_id]
        ]
