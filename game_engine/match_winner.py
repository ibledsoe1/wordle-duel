"""Decides who won a match

RULES:
Player with more solved words total wins
If tied, player with fewer total guesses during match wins
If still tied it's a draw
The word player is working on when timer rings doesn't count
"""

from game_engine.models import PlayerState

def total_guesses(player: PlayerState) -> int:
    return sum(puzzle.guesses_used for puzzle in player.finished_puzzles)


def decide_winner(first: PlayerState, second: PlayerState) -> PlayerState | None:
    first_key = (first.solved_count, -total_guesses(first))
    second_key = (second.solved_count, -total_guesses(second))
    if first_key == second_key:
        return None
    
    return first if first_key > second_key else second


def build_result(player: PlayerState, winner: PlayerState | None) -> str:
    if winner is None:
        return "draw"
    return "win" if winner.player_id == player.player_id else "lose"