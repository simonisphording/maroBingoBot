"""
Create, cross and check bingo sheets
"""

from model import BingoGame, ServerData, BingoPlayer, BoardSquare, utc_now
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

    selection = sample(list(game.clues.values()), number_of_clues)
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


def get_bingo_lines():
    lines = []

    for row in range(5):
        lines.append([
            row * 5 + col for col in range(5)
        ])

    for col in range(5):
        lines.append([
            row * 5 + col for row in range(5)
        ])

    lines.append([i * 5 + i for i in range(5)])
    lines.append([i * 5 + (4 - i) for i in range(5)])

    return lines


def check_bingo(game: BingoGame, user_id: int) -> bool:
    player = game.players.get(user_id)

    if player is None:
        raise ValueError("Player does not have a bingo sheet.")

    board = player.board

    # All possible bingo lines
    lines = get_bingo_lines()

    # Check if a line is fully crossed
    for line in lines:
        if all(board[position].crossed for position in line):
            return True

    return False


def update_bingo_status(game: BingoGame, user_id: int) -> bool:
    player = game.players.get(user_id)

    if player is None:
        raise ValueError("Player does not have a bingo sheet.")

    has_bingo = check_bingo(game, user_id)

    if has_bingo and not player.bingo:
        player.bingo = True
        player.bingo_time = utc_now()

    elif not has_bingo and player.bingo:
        player.bingo = False
        player.bingo_time = None

    return has_bingo


def get_possible_bingos(game: BingoGame) -> list[BingoPlayer]:
    possible_players = []

    for player in game.players.values():
        board = player.board

        for line in get_bingo_lines():
            if all(
                square.clue_id is None
                or (
                    square.clue_id in game.clues
                    and game.clues[square.clue_id].found
                )
                for square in (board[position] for position in line)
            ):
                possible_players.append(player)
                break

    return possible_players