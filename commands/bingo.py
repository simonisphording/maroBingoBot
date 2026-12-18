"""
Bingo commands
"""

import asyncio
import discord
from discord.ext import commands

from services.storage import load_server_data, save_server_data
from services.bingo_service import create_bingo, get_current_game, get_possible_bingos, cross_squares, uncross_squares, update_bingo_status
from services.image_service import show_board
from services.permissions import has_bingo_permission
from services.logging_service import log_action


def parse_squares_and_user(ctx, args):
    target_user = ctx.author
    squares = []

    # If a user was mentioned, use the first one
    if ctx.message.mentions:
        target_user = ctx.message.mentions[0]

    for arg in args:
        # Skip mention strings entirely
        if arg.startswith("<@") and arg.endswith(">"):
            continue
        squares.append(arg)

    return target_user, squares


@commands.command(name="Cross", help="Cross a square off your bingo sheet.", aliases=[])
@commands.guild_only()
async def cross(ctx, *args):
    data = load_server_data(ctx.guild.id)
    game = get_current_game(data)

    target_user, squares = parse_squares_and_user(ctx, args)

    if target_user != ctx.author and not has_bingo_permission(ctx, data):
        await ctx.send("You need admin or Bingo Master role to modify others' sheets.")
        return

    if not squares:
        await ctx.send("Please provide at least one square (e.g., `/cross A1 B2`).")
        return

    if target_user.id not in game.players:
        await ctx.send(f"{target_user.name} does not have a bingo sheet yet.")
        return

    cross_squares(game, target_user.id, squares)
    has_bingo = update_bingo_status(game, target_user.id)

    save_server_data(data)

    log_action(
        server_id=ctx.guild.id,
        action="squares_crossed",
        user_id=ctx.author.id,
        details={
            "squares": squares,            
        }
    )

    if has_bingo:
        await ctx.send(f"BINGO!")

    player = game.players[target_user.id]
    image = show_board(game, player)
    await ctx.send(
        f"{target_user.name}'s Bingo Sheet",
        file=discord.File(image, filename="bingo_sheet.png")
    )



@commands.command(name="Uncross", help="Uncross a square on your bingo sheet.", aliases=[])
@commands.guild_only()
async def uncross(ctx, *args):
    data = load_server_data(ctx.guild.id)
    game = get_current_game(data)

    target_user, squares = parse_squares_and_user(ctx, args)

    if target_user != ctx.author and not has_bingo_permission(ctx, data):
        await ctx.send("You need admin or Bingo Master role to modify others' sheets.")
        return

    if not squares:
        await ctx.send("Please provide at least one square (e.g., `/uncross A1 B2`).")
        return

    if target_user.id not in game.players:
        await ctx.send(f"{target_user.name} does not have a bingo sheet yet.")
        return

    uncross_squares(game, target_user.id, squares)
    update_bingo_status(game, target_user.id)

    save_server_data(data)

    log_action(
        server_id=ctx.guild.id,
        action="squares_uncrossed",
        user_id=ctx.author.id,
        details={
            "squares": squares,            
        }
    )

    player = game.players[target_user.id]
    image = show_board(game, player)
    await ctx.send(
        f"{target_user.name}'s Bingo Sheet",
        file=discord.File(image, filename="bingo_sheet.png")
    )



@commands.command(name="createBingoSheet", help="Create a new BINGO sheet for yourself or another user.", aliases=["addBingoSheet", "newBingoSheet", "createSheet"])
@commands.guild_only()
async def create_bingo_sheet(ctx, target_user: discord.Member = None):
    data = load_server_data(ctx.guild.id)

    free_space = data.settings.free_space_enabled

    user = target_user if target_user else ctx.author

    if target_user and not has_bingo_permission(ctx, data):
        await ctx.send("You need admin or Bingo Master role to create sheets for others.")
        return
    
    game = get_current_game(data)

    if user.id in game.players:
        await ctx.send(f"{user.mention} already has a bingo sheet for '{game.expansion}'. Overwrite? (yes/no)")

        def check(message):
            return message.author == ctx.author and message.channel == ctx.channel

        try:
            response = await ctx.bot.wait_for("message", check=check, timeout=30.0)
        except asyncio.TimeoutError:
            await ctx.send("Confirmation timed out. Creation canceled.")
            return
        
        if response.content.lower().strip() != "yes":
            await ctx.send("Creation canceled.")
            return

    create_bingo(game, user.id, free_space)
    save_server_data(data)

    log_action(
        server_id=ctx.guild.id,
        action="bingo_sheet_created",
        user_id=ctx.author.id,
        details={
            "player_id": user.id,
            "game_id": game.bingo_id
        }
    )

    player = game.players[user.id]
    image = show_board(game, player)
    await ctx.send(
        f"{user.name}'s Bingo Sheet",
        file=discord.File(image, filename="bingo_sheet.png")
    )



@commands.command(name="viewBingoSheet", help="View your BINGO sheet", aliases=["viewBingoCard", "showBingoSheet", "showBingoStreet", "domineNow"])
@commands.guild_only()
async def view_bingo_sheet(ctx, target_user: discord.Member = None):
    data = load_server_data(ctx.guild.id)
    game = get_current_game(data)

    user = target_user if target_user else ctx.author
    
    # Check if the user has a bingo sheet
    if user.id not in game.players:
        await ctx.channel.send("You don't have a bingo sheet yet. Use `/createBingoSheet` to create one.")
        return

    player = game.players[user.id]

    image = show_board(game, player)

    await ctx.send(
        f"{user.name}'s Bingo Sheet for '{game.expansion}'", 
        file=discord.File(image, filename="bingo_sheet.png")
    )


@commands.command(name="findAllBingos", help="Find all bingo sheets that can have bingo", aliases=[])
async def find_all_bingos(ctx):
    data = load_server_data(ctx.guild.id)
    game = get_current_game(data)

    if not has_bingo_permission(ctx, data):
        await ctx.send("You need admin or Bingo Master role to check for bingos.")
        return

    possible_players = get_possible_bingos(game)

    if not possible_players:
        await ctx.send("No possible bingos found")
        return

    message = "Possible bingos:"

    for player in possible_players:
        try:
            member = await ctx.guild.fetch_member(player.user_id)
            player_name = member.mention
        except discord.NotFound:
            player_name = f"Unknown user ({player.user_id})"
        except discord.HTTPException:
            player_name = f"Could not fetch user ({player.user_id})"

        message += f"\n- {player_name}"

    await ctx.send(message)



async def setup(bot):
    bot.add_command(cross)
    bot.add_command(uncross)
    bot.add_command(create_bingo_sheet)
    bot.add_command(view_bingo_sheet)
    bot.add_command(find_all_bingos)