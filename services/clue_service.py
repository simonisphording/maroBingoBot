"""
Manage and replace current clues.
"""

from uuid import uuid4

from model import ServerData, BingoClue, BingoGame, utc_now

def create_bingo_game(data: ServerData, clues: list[str]):
    """
    Create a new bingo game from a list of clues.
    """

    if not clues:
        raise ValueError("No clues provided")

    expansion = clues[0].strip()

    if not expansion.startswith("#"):
        raise ValueError("Expansion must start with #")

    expansion = expansion[1:]

    if not expansion:
        raise ValueError("Expansion must not be empty")

    clue_texts = [clue.strip() for clue in clues[1:] if clue.strip()]

    if len(clue_texts) < 25:
        raise ValueError("You need at least 25 clues to create a bingo game")

    bingo_clues = {
        clue_id: BingoClue(
            clue_id=clue_id,
            clue_text=clue_text
        )
        for clue_id, clue_text in enumerate(clue_texts, start=1)
    }

    if data.current_bingo_id is not None:
        previous_game = data.bingo_history.get(data.current_bingo_id)

        if previous_game is not None:
            previous_game.ended_at = utc_now()

    game = BingoGame(
        bingo_id=str(uuid4()),
        expansion=expansion,
        clues=bingo_clues,
        players={}
    )

    data.bingo_history[game.bingo_id] = game
    data.current_bingo_id = game.bingo_id

    return game


def update_clue(game: BingoGame, old_clue: str, new_clue: str):
    """
    Replace a clue's text while keeping its ID.
    """

    old_clue = old_clue.strip()
    new_clue = new_clue.strip()

    if not old_clue:
        raise ValueError("Old clue must not be empty")
    if not new_clue:
        raise ValueError("New clue must not be empty")

    updated = 0

    for clue in game.clues.values():
        if clue.text == old_clue:
            clue.text = new_clue
            updated += 1

    if updated == 0:
        raise ValueError(f"Could not find clue: {old_clue}")

    return updated


def set_clues_found(game: BingoGame, clues: list[str], found: bool) -> tuple[list[str], list[str]]:
    marked_clues = []
    not_found = []

    for input_clue in clues:
        input_clue = input_clue.strip()

        if not input_clue:
            continue

        clue = None

        if input_clue.isdigit():
            clue = game.clues.get(int(input_clue))

        if clue is None:
            clue = next(
                (
                    clue for clue in game.clues.values()
                    if clue.clue_text.casefold() == input_clue.casefold()
                ),
                None
            )

        if clue is not None:
            clue.found = found
            marked_clues.append(clue.clue_text)
        else:
            not_found.append(input_clue)

    return marked_clues, not_found