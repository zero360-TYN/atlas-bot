import os
import discord
import logging
from discord.app_commands.tree import CommandTree
from discord.ext import commands
from discord.ext.commands.bot import _default
from discord.utils import MISSING
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
IS_DEV = os.getenv('IS_DEV',"False").lower() == 'true'

if not TOKEN:
    raise ValueError("Error: \"DISCORD_TOKEN\" was not found in the environment variables or in .env")


intents = discord.Intents.default()
intents.message_content = True
intents.members = True
# intents.presences = True

class init_Bot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix='!',intents=intents)

    async def setup_hook(self):
        await self.load_extension('cogs.music')
        await self.load_extension('cogs.general')
        await self.tree.sync()
        print('extension loaded...')

    async def on_ready(self):
        print(f"{self.user.name} is running...")

bot = init_Bot()
if IS_DEV:
    # dev
    handler = logging.FileHandler(filename='discord.log',encoding='utf-8',mode= 'w')
    bot.run(TOKEN,log_handler=handler, log_level=logging.DEBUG)
else:
    #prod
    bot.run(TOKEN,log_level=logging.INFO)