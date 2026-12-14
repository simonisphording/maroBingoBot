import discord

def has_bingo_permission(ctx, data):
    bingo_role = data.settings.bingo_role

    has_bingo_role = discord.utils.get(
        ctx.author.roles,
        name=bingo_role
    )

    return (
        ctx.author.guild_permissions.administrator
        or has_bingo_role is not None
    )