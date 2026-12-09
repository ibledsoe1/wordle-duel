from dataclasses import dataclass

@dataclass
class Player:
    name: str = ""
    player_id: str | None = None
    match_id: str | None = None


@dataclass
class MatchResult:
    result: str = "draw" # can be win, lose, or draw
    solved_count: int = 0
    total_guesses: int = 0