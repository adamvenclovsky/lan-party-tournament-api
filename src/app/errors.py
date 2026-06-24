"""Domain exceptions raised by the tournament service."""


class TournamentError(Exception):
    """Base class for expected domain errors."""


class TournamentNotFoundError(TournamentError):
    """Raised when a tournament does not exist."""


class MatchNotFoundError(TournamentError):
    """Raised when a match does not exist."""


class DuplicatePlayerError(TournamentError):
    """Raised when a nickname is already used in a tournament."""


class NotEnoughPlayersError(TournamentError):
    """Raised when match generation has fewer than two players."""


class MatchesAlreadyGeneratedError(TournamentError):
    """Raised when a tournament already has generated matches."""
