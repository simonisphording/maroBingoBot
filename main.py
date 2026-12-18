import os
import argparse
import discord

from discord.ext import commands
from dotenv import load_dotenv


class BingoBot(commands.Bot):

    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(
            command_prefix="/",
            intents=intents,
            case_insensitive=True
        )

    async def setup_hook(self):
        await self.load_extension("commands.clues")
        await self.load_extension("commands.bingo")
        await self.load_extension("commands.settings")
        await self.load_extension("commands.misc")

    async def on_ready(self):
        print(
            f"Bot is ready and connected to "
            f"{len(self.guilds)} server(s)."
        )

    async def on_guild_join(self, guild):
        from services.storage import load_server_data, save_server_data

        data = load_server_data(guild.id)
        save_server_data(data)


def create_bot():
    return BingoBot()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-t", "--token", type=str, default=None)
    args = parser.parse_args()

    load_dotenv()

    token = args.token or os.environ["DISCORD_BOT_TOKEN"]

    if not token:
        raise RuntimeError("No Discord bot token provided.")

    bot = create_bot()
    bot.run(token)


if __name__ == "__main__":
    main()