
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SERVERS_DIR = BASE_DIR / "servers"


def write_log(server_id: int, filename: str, data: dict) -> None:
    log_dir = SERVERS_DIR / str(server_id)
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / filename

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **data,
    }

    try:
        with log_file.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        logging.exception("Could not write log file: %s", log_file)


def log_command(ctx, command: str) -> None:
    if ctx.guild is None:
        return

    write_log(ctx.guild.id, "commands.jsonl", {
        "type": "command",
        "channel_id": ctx.channel.id,
        "user_id": ctx.author.id,
        "command": command,
        "message": ctx.message.content,
    })


def log_action(
    server_id: int,
    action: str,
    user_id: int | None = None,
    details: dict | None = None,
) -> None:
    write_log(server_id, "actions.jsonl", {
        "type": "action",
        "user_id": user_id,
        "action": action,
        "details": details or {},
    })
