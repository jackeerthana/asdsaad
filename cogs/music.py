import discord
from discord import app_commands
from discord.ext import commands
import asyncio
from typing import Optional
import yt_dlp
import traceback

YTDL_OPTIONS = {
    'format': 'bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio',
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch',
    'source_address': '0.0.0.0',
    'extract_flat': False,
    'age_limit': None,
}

FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn'
}

ytdl = yt_dlp.YoutubeDL(YTDL_OPTIONS)

class MusicQueue:
    def __init__(self):
        self.queue = []
        self.current = None
    
    def add(self, track):
        self.queue.append(track)
    
    def get_next(self):
        if self.queue:
            return self.queue.pop(0)
        return None
    
    def clear(self):
        self.queue.clear()
        self.current = None
    
    def is_empty(self):
        return len(self.queue) == 0

class Music(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.queues = {}
    
    def get_queue(self, guild_id):
        if guild_id not in self.queues:
            self.queues[guild_id] = MusicQueue()
        return self.queues[guild_id]
    
    async def play_next(self, guild):
        try:
            queue = self.get_queue(guild.id)
            
            if queue.is_empty():
                return
            
            voice_client = guild.voice_client
            if not voice_client or not voice_client.is_connected():
                return
            
            next_track = queue.get_next()
            if next_track:
                queue.current = next_track
                
                loop = self.bot.loop or asyncio.get_event_loop()
                info = await loop.run_in_executor(None, lambda: ytdl.extract_info(next_track['webpage_url'], download=False))
                
                url = info['url']
                source = discord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS)
                voice_client.play(source, after=lambda e: asyncio.run_coroutine_threadsafe(self.play_next(guild), self.bot.loop))
        except Exception as e:
            print(f"Error in play_next: {type(e).__name__}: {e}")
            traceback.print_exc()
    
    @app_commands.command(name='play', description='Play a song or add it to the queue')
    @app_commands.describe(query='Song name or URL to play')
    async def play(self, interaction: discord.Interaction, query: str):
        if not interaction.user.voice:
            await interaction.response.send_message("❌ You must be in a voice channel to use this command!", ephemeral=True)
            return
        
        await interaction.response.defer()
        
        voice_client = interaction.guild.voice_client
        
        if not voice_client:
            try:
                voice_client = await interaction.user.voice.channel.connect(self_deaf=True)
            except Exception as e:
                await interaction.followup.send(f"❌ Failed to connect to voice channel: {str(e)}")
                return
        
        try:
            loop = self.bot.loop or asyncio.get_event_loop()
            
            search_query = query if query.startswith('http') else f"ytsearch:{query}"
            info = await loop.run_in_executor(None, lambda: ytdl.extract_info(search_query, download=False))
            
            if not info:
                await interaction.followup.send("❌ Could not find any results!")
                return
            
            if 'entries' in info:
                if not info['entries']:
                    await interaction.followup.send("❌ Could not find any results!")
                    return
                video_info = info['entries'][0]
            else:
                video_info = info
            
            track = {
                'webpage_url': video_info.get('webpage_url', video_info.get('url')),
                'title': video_info.get('title', 'Unknown'),
                'duration': video_info.get('duration', 0),
                'thumbnail': video_info.get('thumbnail'),
                'uploader': video_info.get('uploader', 'Unknown'),
                'stream_url': video_info.get('url')
            }
            
            queue = self.get_queue(interaction.guild.id)
            
            if voice_client.is_playing() or voice_client.is_paused():
                queue.add(track)
                
                duration_min = track['duration'] // 60
                duration_sec = track['duration'] % 60
                
                embed = discord.Embed(
                    title="🎵 Added to Queue",
                    description=f"**{track['title']}**",
                    color=discord.Color.green()
                )
                if track['uploader']:
                    embed.add_field(name="Channel", value=track['uploader'], inline=True)
                embed.add_field(name="Duration", value=f"{duration_min}:{duration_sec:02d}", inline=True)
                embed.add_field(name="Position", value=str(len(queue.queue)), inline=True)
                if track['thumbnail']:
                    embed.set_thumbnail(url=track['thumbnail'])
                await interaction.followup.send(embed=embed)
            else:
                queue.current = track
                try:
                    print(f"Attempting to play: {track['title']}")
                    print(f"Stream URL exists: {bool(track['stream_url'])}")
                    
                    if not track['stream_url']:
                        await interaction.followup.send("❌ Could not get audio stream URL. Please try another song.")
                        return
                    
                    source = discord.FFmpegPCMAudio(track['stream_url'], **FFMPEG_OPTIONS)
                    print(f"Audio source created successfully")
                    
                    voice_client.play(source, after=lambda e: asyncio.run_coroutine_threadsafe(self.play_next(interaction.guild), self.bot.loop))
                    print(f"Play command executed")
                    
                    duration_min = track['duration'] // 60
                    duration_sec = track['duration'] % 60
                    
                    embed = discord.Embed(
                        title="🎵 Now Playing",
                        description=f"**{track['title']}**",
                        color=discord.Color.blue()
                    )
                    if track['uploader']:
                        embed.add_field(name="Channel", value=track['uploader'], inline=True)
                    embed.add_field(name="Duration", value=f"{duration_min}:{duration_sec:02d}", inline=True)
                    if track['thumbnail']:
                        embed.set_thumbnail(url=track['thumbnail'])
                    await interaction.followup.send(embed=embed)
                except Exception as e:
                    error_type = type(e).__name__
                    error_msg = str(e) if str(e) else "Unknown error"
                    print(f"Play error - Type: {error_type}, Message: {error_msg}")
                    traceback.print_exc()
                    await interaction.followup.send(f"❌ Failed to play audio: {error_type}: {error_msg}\nPlease try a different song.")
                    return
        
        except Exception as e:
            error_msg = str(e)
            print(f"Full error: {type(e).__name__}: {error_msg}")
            traceback.print_exc()
            if "Video unavailable" in error_msg or "unavailable" in error_msg.lower():
                await interaction.followup.send("❌ This video is unavailable or age-restricted!")
            elif "Private video" in error_msg or "private" in error_msg.lower():
                await interaction.followup.send("❌ This video is private!")
            elif "format" in error_msg.lower():
                await interaction.followup.send("❌ Could not find a compatible audio format. Try a different song!")
            else:
                await interaction.followup.send(f"❌ An error occurred: {type(e).__name__}")
    
    @app_commands.command(name='pause', description='Pause the current song')
    async def pause(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        
        if not voice_client or not voice_client.is_playing():
            await interaction.response.send_message("❌ Nothing is playing!", ephemeral=True)
            return
        
        voice_client.pause()
        embed = discord.Embed(
            title="⏸️ Paused",
            description="Music has been paused",
            color=discord.Color.orange()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='resume', description='Resume the paused song')
    async def resume(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        
        if not voice_client or not voice_client.is_paused():
            await interaction.response.send_message("❌ Nothing is paused!", ephemeral=True)
            return
        
        voice_client.resume()
        embed = discord.Embed(
            title="▶️ Resumed",
            description="Music has been resumed",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='stop', description='Stop the music and clear the queue')
    async def stop(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        
        if not voice_client:
            await interaction.response.send_message("❌ Not connected to a voice channel!", ephemeral=True)
            return
        
        queue = self.get_queue(interaction.guild.id)
        queue.clear()
        
        await voice_client.disconnect()
        embed = discord.Embed(
            title="⏹️ Stopped",
            description="Music stopped and queue cleared",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='skip', description='Skip the current song')
    async def skip(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        
        if not voice_client or not voice_client.is_playing():
            await interaction.response.send_message("❌ Nothing is playing!", ephemeral=True)
            return
        
        queue = self.get_queue(interaction.guild.id)
        current_track = queue.current
        
        voice_client.stop()
        
        if not queue.is_empty():
            embed = discord.Embed(
                title="⏭️ Skipped",
                description=f"Skipped **{current_track['title'] if current_track else 'Unknown'}**",
                color=discord.Color.blue()
            )
        else:
            embed = discord.Embed(
                title="⏭️ Skipped",
                description=f"Skipped **{current_track['title'] if current_track else 'Unknown'}**\nQueue is empty",
                color=discord.Color.orange()
            )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='queue', description='View the current music queue')
    async def queue_command(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        
        if not voice_client or not voice_client.is_playing():
            await interaction.response.send_message("❌ Nothing is playing!", ephemeral=True)
            return
        
        queue = self.get_queue(interaction.guild.id)
        
        embed = discord.Embed(
            title="🎵 Music Queue",
            color=discord.Color.blue()
        )
        
        if queue.current:
            current = queue.current
            duration_min = current['duration'] // 60
            duration_sec = current['duration'] % 60
            embed.add_field(
                name="Now Playing",
                value=f"**{current['title']}**\n{current['uploader']} • {duration_min}:{duration_sec:02d}",
                inline=False
            )
        
        if not queue.is_empty():
            queue_list = []
            for i, track in enumerate(queue.queue[:10], 1):
                duration_min = track['duration'] // 60
                duration_sec = track['duration'] % 60
                queue_list.append(f"`{i}.` **{track['title']}** • {duration_min}:{duration_sec:02d}")
            
            embed.add_field(
                name=f"Up Next ({len(queue.queue)} tracks)",
                value="\n".join(queue_list),
                inline=False
            )
        else:
            embed.add_field(name="Up Next", value="Queue is empty", inline=False)
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='nowplaying', description='Show the currently playing song')
    async def nowplaying(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        
        if not voice_client or not voice_client.is_playing():
            await interaction.response.send_message("❌ Nothing is playing!", ephemeral=True)
            return
        
        queue = self.get_queue(interaction.guild.id)
        track = queue.current
        
        if not track:
            await interaction.response.send_message("❌ No track information available!", ephemeral=True)
            return
        
        duration_min = track['duration'] // 60
        duration_sec = track['duration'] % 60
        
        embed = discord.Embed(
            title="🎵 Now Playing",
            description=f"**{track['title']}**",
            color=discord.Color.blue()
        )
        if track['uploader']:
            embed.add_field(name="Channel", value=track['uploader'], inline=True)
        embed.add_field(name="Duration", value=f"{duration_min}:{duration_sec:02d}", inline=True)
        
        if track['thumbnail']:
            embed.set_thumbnail(url=track['thumbnail'])
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='volume', description='Set the player volume')
    @app_commands.describe(volume='Volume level (1-100)')
    async def volume(self, interaction: discord.Interaction, volume: int):
        voice_client = interaction.guild.voice_client
        
        if not voice_client:
            await interaction.response.send_message("❌ Not connected to a voice channel!", ephemeral=True)
            return
        
        if volume < 1 or volume > 100:
            await interaction.response.send_message("❌ Volume must be between 1 and 100!", ephemeral=True)
            return
        
        if voice_client.source and hasattr(voice_client.source, 'volume'):
            voice_client.source.volume = volume / 100
            embed = discord.Embed(
                title="🔊 Volume Set",
                description=f"Volume set to **{volume}%**",
                color=discord.Color.green()
            )
        else:
            embed = discord.Embed(
                title="⚠️ Volume Control",
                description="Volume control is not available for the current audio source",
                color=discord.Color.orange()
            )
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Music(bot))
