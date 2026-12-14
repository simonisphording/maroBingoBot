"""
Save and load json
"""

import json
import os

from pathlib import Path

from model import ServerData


# Root directory for all server data
SERVERS_DIRECTORY = Path("servers")


def get_server_directory(server_id: int) -> Path:
    """Get the directory belonging to a Discord server."""
    return SERVERS_DIRECTORY / str(server_id)


def get_server_data_path(server_id: int) -> Path:
    """Get the JSON file belonging to a Discord server."""
    return get_server_directory(server_id) / "data.json"


def load_server_data(server_id: int) -> ServerData:
    """
    Load server data from JSON.

    If no file exists, create a new ServerData instance.
    """

    path = get_server_data_path(server_id)

    if not path.exists():
        return ServerData(server_id=server_id)

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        return ServerData.model_validate(data)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON in server data file: {path}"
        ) from error

    except Exception as error:
        raise RuntimeError(
            f"Could not load server data for {server_id}"
        ) from error


def save_server_data(data: ServerData) -> None:
    """
    Save server data to JSON.

    Uses a temporary file and atomic replacement
    to prevent incomplete JSON files.
    """

    path = get_server_data_path(data.server_id)

    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = path.with_suffix(".tmp")

    try:
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(
                data.model_dump(mode="json"),
                file,
                indent=4,
                ensure_ascii=False
            )

            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_path, path)

    finally:
        if temp_path.exists():
            temp_path.unlink()
