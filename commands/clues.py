"""
Clues commands
"""

import asyncio
import re

import discord
from discord.ext import commands

from ..services.storage import load_server_data, save_server_data
from ..services.clue_service import create_bingo_game, update_clue
from ..services.bingo_service import get_current_game
from ..services.permissions import has_bingo_permission


@commands.command(name="setMaroClues", help="Set clues for the upcoming expansion.")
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
        if len(clues) < 25:
            await ctx.send("You must provide at least 24 clues. Please try again.")
            return
        
        create_bingo_game(data, clues)

        save_server_data(data)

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

    update_clue(game, old_clue, new_clue)
    save_server_data(data)

    await ctx.send(f"Updated bingo sheet(s) with the new clue text.")


@commands.command(name="listMaroClues", help="List all clues", aliases=["viewMaroClues", "showMaroClues"])
async def list_maro_clues(ctx):
    data = load_server_data(ctx.guild.id)
    game = get_current_game(data)
    
    clues_text = "\n".join([clue.clue_text for clue in game.clues])
    await ctx.send(f"**Clues for {game.expansion}:**\n```{clues_text}```")


async def setup(bot):
    bot.add_command(set_maro_clues)
    bot.add_command(replace_clue)
    bot.add_command(list_maro_clues)