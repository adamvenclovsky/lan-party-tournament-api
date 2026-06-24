import pytest

from app.errors import DuplicatePlayerError, NotEnoughPlayersError
from app.models import MatchResultCreate, MatchStatus, PlayerCreate, TournamentCreate
from app.services import TournamentService
from app.store import InMemoryStore


@pytest.fixture
def service() -> TournamentService:
    return TournamentService(InMemoryStore())


def create_tournament(service: TournamentService) -> str:
    tournament = service.create_tournament(
        TournamentCreate(name="Friday LAN", game="Quake III Arena")
    )
    return tournament.id


def add_players(
    service: TournamentService, tournament_id: str, nicknames: list[str]
) -> None:
    for nickname in nicknames:
        service.add_player(tournament_id, PlayerCreate(nickname=nickname))


def test_round_robin_with_4_players_creates_6_matches(
    service: TournamentService,
) -> None:
    tournament_id = create_tournament(service)
    add_players(service, tournament_id, ["Alice", "Bob", "Carol", "Dave"])

    matches = service.generate_matches(tournament_id)

    assert len(matches) == 6
    assert [(match.player1_id, match.player2_id) for match in matches] == [
        (player1.id, player2.id)
        for index, player1 in enumerate(service.list_players(tournament_id))
        for player2 in service.list_players(tournament_id)[index + 1 :]
    ]


def test_round_robin_with_2_players_creates_1_match(
    service: TournamentService,
) -> None:
    tournament_id = create_tournament(service)
    add_players(service, tournament_id, ["Alice", "Bob"])

    matches = service.generate_matches(tournament_id)

    assert len(matches) == 1


def test_generate_matches_requires_at_least_2_players(
    service: TournamentService,
) -> None:
    tournament_id = create_tournament(service)
    add_players(service, tournament_id, ["Alice"])

    with pytest.raises(NotEnoughPlayersError):
        service.generate_matches(tournament_id)


def test_duplicate_player_nickname_is_rejected(
    service: TournamentService,
) -> None:
    tournament_id = create_tournament(service)
    service.add_player(tournament_id, PlayerCreate(nickname="Alice"))

    with pytest.raises(DuplicatePlayerError):
        service.add_player(tournament_id, PlayerCreate(nickname="Alice"))


def test_record_match_result_updates_match_status(
    service: TournamentService,
) -> None:
    tournament_id = create_tournament(service)
    add_players(service, tournament_id, ["Alice", "Bob"])
    match = service.generate_matches(tournament_id)[0]

    updated = service.record_match_result(
        match.id, MatchResultCreate(player1_score=5, player2_score=2)
    )

    assert updated.status == MatchStatus.FINISHED
    assert updated.player1_score == 5
    assert updated.player2_score == 2


def test_leaderboard_orders_players_by_points(
    service: TournamentService,
) -> None:
    tournament_id = create_tournament(service)
    add_players(service, tournament_id, ["Alice", "Bob", "Carol"])
    matches = service.generate_matches(tournament_id)
    service.record_match_result(
        matches[0].id, MatchResultCreate(player1_score=2, player2_score=0)
    )
    service.record_match_result(
        matches[1].id, MatchResultCreate(player1_score=3, player2_score=0)
    )
    service.record_match_result(
        matches[2].id, MatchResultCreate(player1_score=1, player2_score=0)
    )

    leaderboard = service.calculate_leaderboard(tournament_id)

    assert [(row.nickname, row.points) for row in leaderboard] == [
        ("Alice", 6),
        ("Bob", 3),
        ("Carol", 0),
    ]


def test_leaderboard_uses_score_difference_as_tiebreaker(
    service: TournamentService,
) -> None:
    tournament_id = create_tournament(service)
    add_players(service, tournament_id, ["Alice", "Bob", "Carol"])
    matches = service.generate_matches(tournament_id)
    service.record_match_result(
        matches[0].id, MatchResultCreate(player1_score=1, player2_score=0)
    )
    service.record_match_result(
        matches[1].id, MatchResultCreate(player1_score=0, player2_score=4)
    )
    service.record_match_result(
        matches[2].id, MatchResultCreate(player1_score=1, player2_score=0)
    )

    leaderboard = service.calculate_leaderboard(tournament_id)

    assert [row.nickname for row in leaderboard] == ["Carol", "Bob", "Alice"]
    assert leaderboard[0].points == leaderboard[1].points == 3
    assert leaderboard[0].score_difference > leaderboard[1].score_difference


def test_leaderboard_ignores_pending_matches(
    service: TournamentService,
) -> None:
    tournament_id = create_tournament(service)
    add_players(service, tournament_id, ["Alice", "Bob", "Carol"])
    matches = service.generate_matches(tournament_id)
    service.record_match_result(
        matches[0].id, MatchResultCreate(player1_score=2, player2_score=1)
    )

    leaderboard = service.calculate_leaderboard(tournament_id)

    rows = {row.nickname: row for row in leaderboard}
    assert rows["Alice"].played == 1
    assert rows["Bob"].played == 1
    assert rows["Carol"].played == 0
    assert sum(row.played for row in leaderboard) == 2
