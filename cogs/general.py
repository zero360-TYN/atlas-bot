import discord
from discord import app_commands
from discord.ext import commands

class General(commands.Cog):
    def __init__(self,bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="text", description= "let the bot say something")
    async def text(self, interaction: discord.Interaction,  message: str):
        await interaction.channel.send(message, allowed_mentions= discord.AllowedMentions.none())
        await interaction.response.send_message("your message sent",ephemeral= True)

async def setup(bot: commands.Bot):
    await bot.add_cog(General(bot))