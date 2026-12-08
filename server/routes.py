"""HTTP routes for the Match resource and the Players inside a match."""
# TODO: Add responses in the decorators

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from server.schemas import (
    CreateMatchRequest,
    JoinMatchRequest,
    PlayerResponse,
    MatchStateResponse,
    GuessRequest,
    GuessResponse,
    ErrorResponse,
)
from server.connection_manager import ConnectionManager
from server.match_manager import JoinResult, MatchManager
from server.match_runner import MatchRunner
from server.dependencies import get_connection_manager, get_match_manager, get_match_runner
from server.ws_messages import OpponentUpdateMessage
from game_engine.player_progress import GuessResult

router = APIRouter(prefix="/matches", tags=["Matches"])

bearer_scheme = HTTPBearer(
    auto_error=False, # Give None instead of FastAPIs own error
    description="Send player_id as: Authorization: Bearer <player_id>"
)

def get_player_token(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)
) -> str | None:
    """The bearer token(player_id), or None if header is absent."""
    return credentials.credentials if credentials else None


@router.post(
    "",
    response_model=PlayerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a match",
    description="Create a match and its first player (the creator)."
)
def create_match(
    data: CreateMatchRequest,
    manager: MatchManager = Depends(get_match_manager),
) -> JoinResult:
    """Pass the validated request to the manager"""
    return manager.create_match(data) 


@router.post(
    "/{match_id}/players",
    response_model=PlayerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Join a match as a player",
    description="Add a player to an existing match.",
)
def join_match(
    match_id: str,
    data: JoinMatchRequest,
    manager: MatchManager = Depends(get_match_manager),
) -> JoinResult:
    """Pass the match ID and validated request to the manager"""
    return manager.join_match(match_id, data)


@router.get(
    "/{match_id}",
    response_model=MatchStateResponse,
    summary="Get a match's public state",
    description="Return public state of a match.",
)
def get_match_state(
    match_id: str, 
    manager: MatchManager = Depends(get_match_manager),
) -> MatchStateResponse:
    match = manager.get_match(match_id)
    return MatchStateResponse(
        match_id=match.config.match_id,
        status=match.status,
        player_count=len(match.players),
        player_names=[player.name for player in match.players.values()],
        guess_limit=match.config.guess_limit,
        duration_seconds=match.config.duration_seconds,
    )


@router.post(
    "/{match_id}/guesses",
    response_model=GuessResponse,
    summary="Submit a guess",
    description="Score a submitted guess for the authenticated player."
)
async def submit_guess(
    match_id: str, 
    data: GuessRequest,
    token: str | None = Depends(get_player_token),
    manager: MatchManager = Depends(get_match_manager),
    connections: ConnectionManager = Depends(get_connection_manager),
    runner: MatchRunner = Depends(get_match_runner),
) -> GuessResponse:
    """Score the guess, then update the progress to send to the opponent."""
    
    # Pass match ID, bearer token, and guess to manager.
    result = manager.submit_guess(match_id, token, data.guess)

    match = manager.get_match(match_id)
    player = manager.authenticate_player(match, token)

    # player.puzzle_number already moved on if this guess ended the puzzle
    guess_puzzle = player.puzzle_number - 1 if result.puzzle_ended else player.puzzle_number

    await connections.send_to_others(
        match.config.match_id,
        player.player_id,
        OpponentUpdateMessage(
            colors=result.colors,
            solved_count=player.solved_count,
            puzzle_number=guess_puzzle,
            puzzle_ended=result.puzzle_ended
        ),
    )

    await runner.end_if_decided(match.config.match_id)

    return GuessResponse(
        colors=result.colors,
        puzzle_ended=result.puzzle_ended,
        solved=result.solved,
        all_puzzles_done=player.puzzle_number >= len(match.config.word_sequence),
    )