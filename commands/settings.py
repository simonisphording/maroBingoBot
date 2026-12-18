"""
Settings commands
"""

import discord
from discord.ext import commands

from services.storage import load_server_data, save_server_data
from services.logging_service import log_action

@commands.command(name="freeSpace", help="Make middle spaces free")
async def free_space_on(ctx, toggle: str):
    data = load_server_data(ctx.guild.id)

    bingo_role = data.settings.bingo_role

    has_bingo_role = discord.utils.get(ctx.author.roles, name=bingo_role)

    if not (ctx.author.guild_permissions.administrator or has_bingo_role):
        await ctx.send("You need to be an administrator to change settings.")
        return

    # Check if the toggle input is valid
    toggle = toggle.lower()
    if toggle == "on":
        data.settings.free_space_enabled = True
        await ctx.send("The middle free space has been enabled.")
    elif toggle == "off":
        data.settings.free_space_enabled = False
        await ctx.send("The middle free space has been disabled.")
    else:
        await ctx.send("Invalid option. Use '/freeSpace on' to enable or '/freeSpace off' to disable.")
        return

    save_server_data(data)

    log_action(
        server_id=ctx.guild.id,
        action="free_space_toggled",
        user_id=ctx.author.id,
        details={
            "toggle": toggle.lower()
        }
    )

@commands.command(name="setRoleName", help="Set role name")
async def set_role_name(ctx, role_name: str):
    data = load_server_data(ctx.guild.id)

    guild_id = ctx.guild.id
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("You need to be an administrator to change settings.")
        return

    data.settings.bingo_role = role_name

    save_server_data(data)


async def setup(bot):
    bot.add_command(free_space_on)
    bot.add_command(set_role_name)