import os
import discord
import logging
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

handler = logging.FileHandler(filename='discord.log',encoding='utf-8',mode= 'w')
intents = discord.Intents.default()
intents.all = True

bot = commands.Bot(command_prefix='!', intents=intents) 

@bot.event
async def on_ready():
    print(f"ALTAS is running...")

bot.run(TOKEN,log_handler=handler, log_level=logging.DEBUG)