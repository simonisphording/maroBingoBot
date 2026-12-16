
"""
Contains the Pydantic bingo models
"""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


def utc_now():
    return datetime.now(timezone.utc)


class BingoSettings(BaseModel):
    bingo_role: str = "Bingo Master"
    free_space_enabled: bool = False


class BingoClue(BaseModel):
    clue_id: int
    clue_text: str
    found: bool = False


class BoardSquare(BaseModel):
    clue_id: int | None = None
    position: int = Field(ge=0, le=24)
    crossed: bool = False


class BingoPlayer(BaseModel):
    user_id: int
    board: list[BoardSquare] = Field(default_factory=list)
    board_created_at: datetime = Field(default_factory=utc_now)
    bingo: bool = False
    bingo_time: Optional[datetime] = None


class BingoGame(BaseModel):
    bingo_id: str
    expansion: str
    created_at: datetime = Field(default_factory=utc_now)
    ended_at: Optional[datetime] = None
    clues: dict[int, BingoClue] = Field(default_factory=dict)
    players: dict[int, BingoPlayer] = Field(default_factory=dict)


class ServerData(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    server_id: int
    settings: BingoSettings = Field(default_factory=BingoSettings)
    current_bingo_id: Optional[str] = None
    bingo_history: dict[str, BingoGame] = Field(default_factory=dict)
