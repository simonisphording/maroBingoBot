"""
Fluff commands
"""

from discord.ext import commands

@commands.command(name="rigged")
async def rigged(ctx):
    await ctx.send("Shhhh don't worry about it.")

async def setup(bot):
    bot.add_command(rigged)