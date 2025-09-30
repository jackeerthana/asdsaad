import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
import asyncio
from database import Database

load_dotenv()

if not discord.opus.is_loaded():
    try:
        discord.opus.load_opus('libopus.so.0')
    except:
        try:
            discord.opus.load_opus('libopus.so')
        except:
            print("Warning: Could not load opus library. Voice features may not work.")

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.guilds = True
intents.moderation = True
intents.voice_states = True

bot = commands.Bot(command_prefix='!', intents=intents)
bot.db = Database()

@bot.event
async def on_ready():
    await bot.db.initialize()
    print(f'Bot is ready! Logged in as {bot.user}')
    print(f'Bot ID: {bot.user.id}')
    print('Syncing slash commands...')
    try:
        synced = await bot.tree.sync()
        print(f'Synced {len(synced)} slash commands')
    except Exception as e:
        print(f'Failed to sync commands: {e}')
    print('-----------------------------------')
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name="for security threats"))

@bot.event
async def on_guild_join(guild):
    await bot.db.setup_guild(guild.id)

async def load_cogs():
    cogs = [
        'cogs.antinuke',
        'cogs.raid_prevention',
        'cogs.moderation',
        'cogs.autorole',
        'cogs.welcome',
        'cogs.logging',
        'cogs.music'
    ]
    
    for cog in cogs:
        try:
            await bot.load_extension(cog)
            print(f'Loaded {cog}')
        except Exception as e:
            print(f'Failed to load {cog}: {e}')

async def main():
    async with bot:
        await load_cogs()
        token = os.getenv('DISCORD_TOKEN')
        if not token:
            print("ERROR: DISCORD_TOKEN not found in environment variables!")
            print("Please add your Discord bot token to the Secrets.")
            return
        await bot.start(token)

if __name__ == '__main__':
    asyncio.run(main())
