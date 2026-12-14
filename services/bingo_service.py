"""
Create, cross and check bingo sheets
"""

from ..model import BingoGame, ServerData, BingoPlayer, BoardSquare
from random import sample

def square_to_position(square: str) -> int:
    square = square.upper()

    col = ord(square[0]) - ord("A")
    row = int(square[1]) - 1

    if col not in range(5) or row not in range(5):
        raise ValueError("Invalid bingo square")

    return row * 5 + col


def position_to_square(position: int) -> str:
    if position not in range(25):
        raise ValueError("Invalid position")

    col = position % 5
    row = position // 5

    return f"{chr(ord('A') + col)}{row + 1}"


def cross_squares(game: BingoGame, user_id: str, squares: list):
    """
    Crosses squares on a user's board.
    """

    positions = [square_to_position(square) for square in squares]

    for position in positions:
        game.players[user_id].board[position].crossed = True


def uncross_squares(game: BingoGame, user_id: str, squares: list):
    """
    Uncrosses squares on a user's board.
    """

    positions = [square_to_position(square) for square in squares]

    for position in positions:
        game.players[user_id].board[position].crossed = False


def get_current_game(data: ServerData) -> BingoGame:
    if data.current_bingo_id is None:
        raise ValueError("There is no active bingo game.")

    game = data.bingo_history.get(data.current_bingo_id)

    if game is None:
        raise ValueError("The current bingo game could not be found.")

    return game


def create_bingo(game: BingoGame, user_id: int, free_space: bool = False):
    """
    Creates a random bingo sheet for a given user.
    """

    number_of_clues = 24 if free_space else 25

    if len(game.clues) < number_of_clues:
        raise ValueError(
            f"Not enough clues available. Need at least {number_of_clues}."
        )

    selection = sample(game.clues, number_of_clues)
    selected_clues = iter(selection)

    board = []

    for position in range(25):
        if free_space and position == 12:
            square = BoardSquare(
                clue_id=None,
                position=position,
                crossed=True
            )
        else:
            clue = next(selected_clues)

            square = BoardSquare(
                clue_id=clue.clue_id,
                position=position,
                crossed=False
            )

        board.append(square)

    if user_id not in game.players:
        game.players[user_id] = BingoPlayer(user_id=user_id)

    game.players[user_id].board = board
    game.players[user_id].bingo = False
    game.players[user_id].bingo_time = None