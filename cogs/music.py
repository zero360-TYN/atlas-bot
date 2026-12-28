import asyncio
from collections import deque
import discord
from discord import app_commands
from discord.ext import commands, tasks
import yt_dlp
import imageio_ffmpeg
import os
from dotenv import load_dotenv
load_dotenv()
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
proxy_url = os.getenv('PROXY_URL')

YTDL_OPTIONS ={
    'format': 'bestaudio[ext=m4a]/bestaudio[protocol^=http]/bestaudio/best',
    'noplaylist': True,
    'quiet': True,
    'default_search': 'ytsearch',
    "proxy": proxy_url
}
YTDL_FLAT_OPTIONS ={
    'extract_flat': True,      
    'quiet': True,
    'default_search': 'ytsearch',
    "proxy": proxy_url
}

FFMPEG_OPTIONS = {
    'before_options': (
        # f'-http_proxy {proxy_url} '
        '-reconnect 1 '
        '-reconnect_streamed 1 '
        '-reconnect_on_http_error 4xx,5xx ' 
        '-reconnect_delay_max 5 '
        '-user_agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"'
    ),
    'options': '-vn -b:a 96k'
}

ytdl = yt_dlp.YoutubeDL(YTDL_OPTIONS)
ytdl_flat = yt_dlp.YoutubeDL(YTDL_FLAT_OPTIONS)
class Music(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.queues: dict[int, deque] = {}
        self.current_track: dict[int, dict] = {}

        self.idle_counts: dict[int, int] = {}
        self.auto_leave_loop.start()

    def cog_unload(self):
        self.auto_leave_loop.cancel()
    
    @tasks.loop(seconds=30)
    async def auto_leave_loop(self):
        for voice_client in list(self.bot.voice_clients):
            try:
                guild = voice_client.guild
                queue = self.get_queue(guild.id)
                has_human = bool(voice_client.channel) and any(not m.bot for m in voice_client.channel.members)

                if has_human and (voice_client.is_playing() or voice_client.is_paused() or queue):
                    self.idle_counts.pop(guild.id,None)
                    continue
                count = self.idle_counts.get(guild.id,0) + 1
                self.idle_counts[guild.id] = count

                if count >= 10:
                    queue.clear()
                    self.current_track.pop(guild.id, None)
                    self.idle_counts.pop(guild.id, None)
                    voice_client.stop()
                    await voice_client.disconnect()
            except Exception as e:
                print(f"[[Music] auto leave loop] Error: {e}")

    def get_queue(self,guild_id: int) -> deque:
        if guild_id not in self.queues:
            self.queues[guild_id] = deque()
        return self.queues[guild_id]

    async def play_next(self, guild: discord.Guild, text_channel: discord.abc.Messageable):
        queue = self.get_queue(guild.id)
        voice_client = guild.voice_client
        if not queue or not voice_client or not voice_client.is_connected():
            queue.clear()
            self.current_track.pop(guild.id,None)
            return

        current_audio = queue.popleft()
        self.current_track[guild.id] = current_audio

        loop = asyncio.get_running_loop()
        try:
            data = await loop.run_in_executor(None, lambda: ytdl.extract_info(current_audio["webpage_url"], download=False))
            if not data:
                await text_channel.send("cannot get the audio, auto skip")
                return await self.play_next(guild, text_channel)
            #some result may occur multiple audio result if happen pick the first one
            if "entries" in data:
                if not data["entries"]:
                    raise ValueError("Entries list is empty")
                data = data["entries"][0]
            stream_url = data["url"]
        except Exception as e:
            print(f"[YTDL Stream Error] {e}")
            await text_channel.send(f"failed to analysis the audio,auto skip")
            return await self.play_next(guild, text_channel)

        source = discord.FFmpegPCMAudio(stream_url, executable=FFMPEG, **FFMPEG_OPTIONS)
        audio = discord.PCMVolumeTransformer(source, volume=0.2)

        def after_playing(error):
            if error:
                print(f"Music Cog error[play next]] {error}")
            asyncio.run_coroutine_threadsafe(self.play_next(guild, text_channel),loop)

        voice_client.play(audio, after = after_playing)
        embed = discord.Embed(
            title="Now playing...",
            description=f"**[{current_audio['title']}]({current_audio['webpage_url']})**",
            color=discord.Color.green()
        )
        file = discord.File("./assets/music/thumbnail.gif",filename="thumbnail.gif")
        embed.set_thumbnail(url="attachment://thumbnail.gif")
        if current_audio.get("thumbnail"):
            embed.set_image(url=current_audio["thumbnail"])
            await text_channel.send(embed=embed,file=file)
        else:
            embed.set_image(url="attachment://thumbnail.gif")
            await text_channel.send(embed=embed,file=file)
    
    @app_commands.command(name="play", description= "play audio/music with text or url")
    async def play(self,interaction: discord.Interaction,url_or_text: str):

        if not interaction.user.voice or not interaction.user.voice.channel:
            return await interaction.response.send_message('please join a voice channel fist')

        await interaction.response.defer()

        #if is url and have &list, cut it,let it clean
        if "youtube.com/watch" in url_or_text and "&list=" in url_or_text:
            url_or_text = url_or_text.split("&list=")[0]
        if not url_or_text.startswith(("http://", "https://")):
            url_or_text = f"ytsearch1:{url_or_text}"
        
        loop = asyncio.get_running_loop()
        try:
            results = await loop.run_in_executor(None, lambda: ytdl_flat.extract_info(url_or_text,download=False))
            if not results:
                return await interaction.followup.send("result is empty")
            queue = self.get_queue(interaction.guild_id)
            if 'entries' in results:
                if not results["entries"]:
                    return await interaction.followup.send("Result is empty")
                result = results["entries"][0]
            else:
                result = results
            
            raw_url = result.get("webpage_url") or result.get("url")
            if raw_url and raw_url.startswith("http"):
                fixed_url = raw_url
            elif result.get("id") and len(result["id"]) == 11:
                fixed_url = f"https://www.youtube.com/watch?v={result['id']}"
            else:
                return await interaction.followup.send("Unable to retrieve a valid video link")

            audio = {
                "title": result.get("title","Unknown Title"), 
                "webpage_url": fixed_url,
                "thumbnail": result.get("thumbnail") or (result["thumbnails"][-1]["url"] if result.get("thumbnails") else None),
                "requester": interaction.user.display_name
            }
            queue.append(audio)

        except Exception as e:
            print(f"[YTDL FLAT Error] {e}")
            return await interaction.followup.send("failed to get the audio")

        voice_channel = interaction.user.voice.channel
        voice_client = interaction.guild.voice_client

        try:
            if voice_client is None:
                voice_client = await voice_channel.connect(timeout=10.0)
            elif voice_client.channel != voice_channel:
                await voice_client.move_to(voice_channel)
        except Exception as e:
            return await interaction.followup.send(f"Connection error(if just show connection error,this mean the time of bot join the channel is too long(more than 10s)):\n{e}")
        
        embed = discord.Embed(
            title = "Ready to play",
            description = f"**[{audio['title']}]({audio['webpage_url']})**",
            color= discord.Color.blue()
        )
        if audio.get("thumbnail"):
            embed.set_image(url=audio["thumbnail"])
        embed.add_field(name="Play status", value="ready to play",inline=True)
        file = discord.File("./assets/music/thumbnail.gif",filename="thumbnail.gif")
        embed.set_thumbnail(url="attachment://thumbnail.gif")
        embed.set_footer(text=f"Requested by {audio['requester']}")

        if not voice_client.is_playing() and not voice_client.is_paused():
            await interaction.followup.send(embed=embed,file=file)
            await self.play_next(interaction.guild,interaction.channel)
        else:
            embed.title = "Added to playlist"
            embed.set_field_at(0,name="Play status",value=f"waiting for {len(queue)} audio in the queue")
            await interaction.followup.send(embed=embed,file=file)

    @app_commands.command(name="stop",description="stop and exit")
    async def stop(self,interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client

        if not voice_client or not voice_client.is_connected():
            return await interaction.response.send_message("I am not currently on any voice channel.")

        queue = self.get_queue(interaction.guild_id)
        queue.clear()
        self.current_track.pop(interaction.guild_id,None)
        voice_client.stop()
        await voice_client.disconnect()
        await interaction.response.send_message("bot exit from the channel")

    @app_commands.command(name="skip", description="skip current audio")
    async def skip(self, interaction: discord.Interaction):
        if not interaction.guild:
            return await interaction.response.send_message("this command only can use in server", ephemeral=True)

        voice_client = interaction.guild.voice_client

        if not voice_client or not voice_client.is_connected():
            return await interaction.response.send_message("I am not currently on any voice channel.", ephemeral=True)

        if not voice_client.is_playing() and not voice_client.is_paused():
            return await interaction.response.send_message("nothing is play", ephemeral=True)

        skipped_song = self.current_track.get(interaction.guild.id)
        title = skipped_song["title"] if skipped_song else "current audio"
        voice_client.stop()
        await interaction.response.send_message(f"Skipped：**{title}**")

    @app_commands.command(name="queue", description="show queue")
    async def show_queue(self,interaction: discord.Interaction):
        if not interaction.guild:
            return await interaction.response.send_message("this command only can use in server", ephemeral=True)

        queue = self.get_queue(interaction.guild_id)
        current_audio = self.current_track.get(interaction.guild_id)
        if not queue and not current_audio:
            return await interaction.response.send_message("The queue is empty. there is nothing currently playing.")
        title = "**========Queue List========**\n" 
        body_row = []
        count = 1
        for audio in queue:
            body_row.append(f"{count}.Title: {audio["title"]}")
            count = count + 1
        body = "\n".join(body_row)
        await interaction.response.send_message(title + body)

        


async def setup(bot: commands.Bot):
    await bot.add_cog(Music(bot))