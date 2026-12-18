"""
Clues commands
"""

import asyncio
import re

from discord.ext import commands

from services.storage import load_server_data, save_server_data
from services.clue_service import create_bingo_game, update_clue, set_clues_found
from services.bingo_service import get_current_game
from services.permissions import has_bingo_permission
from services.logging_service import log_action


@commands.command(name="setMaroClues", help="Set clues for the upcoming expansion.", aliases=["setClues"])
async def set_maro_clues(ctx):
    data = load_server_data(ctx.guild.id)

    if not has_bingo_permission(ctx, data):
        await ctx.send("You need to be an administrator or have the Bingo Master role to set the clues.")
        return
    
    def check(message):
        return message.author == ctx.author and message.channel == ctx.channel

    await ctx.send("Please provide the clues for the upcoming expansion...")

    try:
        user_response = await ctx.bot.wait_for('message', check=check, timeout=60.0)
        clues = [line.strip() for line in user_response.content.splitlines() if line.strip()]

        if not clues or not clues[0].startswith("#"):
            await ctx.send("Make sure to start with a # followed by the expansion name")
            return
        if len(clues) < 26:
            await ctx.send("You must provide at least 25 clues. Please try again.")
            return
        
        game = create_bingo_game(data, clues)

        save_server_data(data)

        log_action(
            server_id=ctx.guild.id,
            action="maro_clues_set",
            user_id=ctx.author.id,
            details={
                "game_id": game.bingo_id
            }
        )

        await ctx.send("Clues have been successfully updated!")

    except asyncio.TimeoutError:
        await ctx.send("You took too long to respond. Please try again.")


@commands.command(name="replaceClue", help="Replace a specific clue across all bingo sheets and the main clue file.")
async def replace_clue(ctx, *, args: str):
    data = load_server_data(ctx.guild.id)

    if not has_bingo_permission(ctx, data):
        await ctx.send("You need to be an administrator or have the Bingo Master role to replace clues.")
        return

    # Expecting syntax: /replaceClue old_text -> new_text
    match = re.match(r'(.+?)\s*->\s*(.+)', args)
    if not match:
        await ctx.send("Usage: `/replaceClue old_clue -> new_clue` (use exact text match).")
        return

    old_clue, new_clue = match.groups()
    old_clue, new_clue = old_clue.strip(), new_clue.strip()

    game = get_current_game(data)

    updated_count = update_clue(game, old_clue, new_clue)
    
    save_server_data(data)

    log_action(
        server_id=ctx.guild.id,
        action="clue_replaced",
        user_id=ctx.author.id,
        details={
            "game_id": game.bingo_id,
            "old_clue": old_clue,
            "new_clue": new_clue,
            "updated_count": updated_count
        }
    )

    await ctx.send(f"Updated bingo sheet(s) with the new clue text.")


@commands.command(name="listMaroClues", help="List all clues",
    aliases=["viewMaroClues", "showMaroClues", "viewClues", "showClues"])
async def list_maro_clues(ctx):
    data = load_server_data(ctx.guild.id)
    game = get_current_game(data)

    header = f"**Clues for {game.expansion}:**\n"
    current_message = header

    for clue in game.clues.values():
        status = "✅" if clue.found else "⬜"
        line = f"{status} {clue.clue_id}: {clue.clue_text}\n"

        if len(current_message) + len(line) > 1900: # Take into account max discord message length
            await ctx.send(current_message)
            current_message = ""

        current_message += line

    if current_message:
        await ctx.send(current_message)


@commands.command(name="markClue", help="Mark a clue as found", aliases=["checkClue", "markClues", "checkClues"])
async def mark_clue(ctx, *clues: str):
    data = load_server_data(ctx.guild.id)
    game = get_current_game(data)

    if not has_bingo_permission(ctx, data):
        await ctx.send("You need to be an administrator or have the Bingo Master role to mark clues.")
        return

    marked_clues, not_found = set_clues_found(game, clues, True)

    save_server_data(data)

    log_action(
        server_id=ctx.guild.id,
        action="clue_marked",
        user_id=ctx.author.id,
        details={
            "marked_clues": marked_clues,
            "game_id": game.bingo_id
        }
    )

    if not_found:
        await ctx.send(f"Clues not found for {', '.join(not_found)}")

    if marked_clues:
        noun = "Clue" if len(marked_clues) == 1 else "Clues"
        clues_text = ", ".join(f'"{clue}"' for clue in marked_clues)

        await ctx.send(f"{noun} {clues_text} marked.")


@commands.command(name="unmarkClue", help="Mark a clue as not found", aliases=["uncheckClue", "unmarkClues", "uncheckClues"])
async def unmark_clue(ctx, *clues: str):
    data = load_server_data(ctx.guild.id)
    game = get_current_game(data)

    if not has_bingo_permission(ctx, data):
        await ctx.send("You need to be an administrator or have the Bingo Master role to mark clues.")
        return

    unmarked_clues, not_found = set_clues_found(game, clues, False)

    save_server_data(data)

    log_action(
        server_id=ctx.guild.id,
        action="clue_unmarked",
        user_id=ctx.author.id,
        details={
            "unmarked_clues": unmarked_clues,
            "game_id": game.bingo_id
        }
    )

    if not_found:
        await ctx.send(f"Clues not found for {', '.join(not_found)}")

    if unmarked_clues:
        noun = "Clue" if len(unmarked_clues) == 1 else "Clues"
        clues_text = ", ".join(f'"{clue}"' for clue in unmarked_clues)

        await ctx.send(f"{noun} {clues_text} unmarked.")


async def setup(bot):
    bot.add_command(set_maro_clues)
    bot.add_command(replace_clue)
    bot.add_command(list_maro_clues)
    bot.add_command(mark_clue)
    bot.add_command(unmark_clue)