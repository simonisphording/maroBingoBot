
"""
Generate images of bingo boards
"""

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from ..model import BingoGame, BingoPlayer


def get_font(size: int):
    """Load a font, falling back to Pillow's default font."""
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default()


def wrap_text(text: str, font, draw, max_width: int):
    """Wrap text to fit within the specified width."""
    words = text.split()
    lines = []
    current_line = ""

    for word in words:
        test_line = f"{current_line} {word}".strip()
        bbox = draw.textbbox((0, 0), test_line, font=font)
        width = bbox[2] - bbox[0]

        if width <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    return lines


def fit_text(text: str, draw, max_width: int, max_height: int):
    """Find a font size that allows the text to fit inside a cell."""

    for size in range(15, 5, -1):
        font = get_font(size)
        lines = wrap_text(text, font, draw, max_width)

        line_heights = [
            draw.textbbox((0, 0), line, font=font)[3]
            - draw.textbbox((0, 0), line, font=font)[1]
            for line in lines
        ]

        total_height = sum(line_heights)

        max_line_width = max(
            (
                draw.textbbox((0, 0), line, font=font)[2]
                - draw.textbbox((0, 0), line, font=font)[0]
                for line in lines
            ),
            default=0
        )

        if total_height <= max_height and max_line_width <= max_width:
            return font, lines, line_heights

    font = get_font(6)
    lines = wrap_text(text, font, draw, max_width)

    line_heights = [
        draw.textbbox((0, 0), line, font=font)[3]
        - draw.textbbox((0, 0), line, font=font)[1]
        for line in lines
    ]

    return font, lines, line_heights


def show_board(game: BingoGame, player: BingoPlayer) -> BytesIO:
    """
    Generate an image of a player's bingo board.

    Returns the generated image as a BytesIO object.
    """

    if len(player.board) != 25:
        raise ValueError("The bingo board must contain exactly 25 squares.")

    img_size = 650
    cell_size = 120
    label_offset = 50

    img = Image.new("RGB", (img_size, img_size), color="white")
    draw = ImageDraw.Draw(img)

    font = get_font(15)

    # Draw column labels.
    for i, label in enumerate(["A", "B", "C", "D", "E"]):
        x = label_offset + i * cell_size + cell_size // 2
        y = label_offset // 2

        draw.text((x, y), label, fill="black", font=font, anchor="mm")

    # Draw row labels.
    for i, label in enumerate(["1", "2", "3", "4", "5"]):
        x = label_offset // 2
        y = label_offset + i * cell_size + cell_size // 2

        draw.text((x, y), label, fill="black", font=font, anchor="mm")

    # Draw the bingo squares.
    for square in player.board:
        position = square.position

        row = position // 5
        col = position % 5

        x = label_offset + col * cell_size
        y = label_offset + row * cell_size

        draw.rectangle(
            [x, y, x + cell_size, y + cell_size],
            outline="black",
            width=2
        )

        # Resolve the clue text using its ID.
        if square.clue_id is None:
            text = "FREE SPACE"
        else:
            clue = game.clues.get(square.clue_id)

            if clue is None:
                text = "Unknown clue"
            else:
                text = clue.clue_text

        # Clean up special quotation marks.
        text = text.replace("\u201c", '"').replace("\u201d", '"')

        adjusted_font, lines, line_heights = fit_text(
            text,
            draw,
            cell_size - 10,
            cell_size - 10
        )

        total_height = sum(line_heights)
        current_y = y + (cell_size - total_height) / 2

        # Draw centered text.
        for line, line_height in zip(lines, line_heights):
            bbox = draw.textbbox((0, 0), line, font=adjusted_font)
            text_width = bbox[2] - bbox[0]

            text_x = x + (cell_size - text_width) / 2

            draw.text(
                (text_x, current_y),
                line,
                fill="black",
                font=adjusted_font
            )

            current_y += line_height

        # Draw a red cross if the square is crossed.
        # The free space is already automatically crossed,
        # but should not get a red cross over its text.
        if square.crossed and square.clue_id is not None:
            draw.line(
                [x, y, x + cell_size, y + cell_size],
                fill="red",
                width=3
            )
            draw.line(
                [x + cell_size, y, x, y + cell_size],
                fill="red",
                width=3
            )

    # Return the image without creating a temporary file.
    image_buffer = BytesIO()
    img.save(image_buffer, format="PNG")
    image_buffer.seek(0)

    return image_buffer
