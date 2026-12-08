"""Decides who won a match

RULES:
Player with more solved words total wins
If tied, player with fewer total guesses during match wins
If still tied it's a draw
The word player is working on when timer rings doesn't count
"""

from game_engine.models import PlayerState, MatchConfig

def total_guesses(player: PlayerState) -> int:
    return sum(puzzle.guesses_used for puzzle in player.finished_puzzles)


def remaining_puzzles(player: PlayerState, config: MatchConfig) -> int:
    return max(0, len(config.word_sequence) - len(player.finished_puzzles))

def best_case_outcome(player: PlayerState, config: MatchConfig) -> tuple[int, int]:
    remaining = remaining_puzzles(player, config)
    return (player.solved_count + remaining, -(total_guesses(player) + remaining))

def worst_case_outcome(player: PlayerState, config: MatchConfig) -> tuple[int, int]:
    remaining = remaining_puzzles(player, config)
    guesses = total_guesses(player) + remaining * config.guess_limit
    return (player.solved_count, -guesses)


def is_decided(first: PlayerState, second: PlayerState, config: MatchConfig) -> bool:
    if remaining_puzzles(first, config) == 0 and remaining_puzzles(second, config) == 0:
        return True
    if worst_case_outcome(first, config) > best_case_outcome(second, config):
        return True
    return worst_case_outcome(second, config) > best_case_outcome(first, config)


def decide_winner(first: PlayerState, second: PlayerState) -> PlayerState | None:
    first_player_outcome = (first.solved_count, -total_guesses(first))
    second_player_outcome = (second.solved_count, -total_guesses(second))
    if first_player_outcome == second_player_outcome:
        return None
    
    return first if first_player_outcome > second_player_outcome else second


def build_result(player: PlayerState, winner: PlayerState | None) -> str:
    if winner is None:
        return "draw"
    return "win" if winner.player_id == player.player_id else "lose"