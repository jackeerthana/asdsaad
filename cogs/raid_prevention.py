import discord
from discord import app_commands
from discord.ext import commands
import time
from collections import deque
from datetime import datetime, timedelta

class RaidPrevention(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.join_tracker = {}
    
    @commands.Cog.listener()
    async def on_member_join(self, member):
        guild = member.guild
        config = await self.bot.db.get_guild_config(guild.id)
        
        if not config or not config[2]:
            return
        
        if guild.id not in self.join_tracker:
            self.join_tracker[guild.id] = deque(maxlen=config[11] or 10)
        
        current_time = time.time()
        self.join_tracker[guild.id].append(current_time)
        
        window = config[12] or 10
        recent_joins = [t for t in self.join_tracker[guild.id] if current_time - t < window]
        
        if len(recent_joins) >= (config[11] or 10):
            await self._handle_raid(guild, member)
            return
        
        if member.bot:
            await self._check_bot_account(member, guild)
            return
        
        account_age = (datetime.utcnow() - member.created_at).days
        min_age = config[13] or 7
        
        if account_age < min_age:
            await self._handle_new_account(member, guild, account_age)
    
    async def _handle_raid(self, guild, member):
        log_channel = await self._get_log_channel(guild)
        
        try:
            await member.kick(reason="Raid Prevention: Mass join detected")
            
            if log_channel:
                embed = discord.Embed(
                    title="🛡️ Raid Prevention Activated",
                    description=f"Mass join detected! Kicked {member.mention}\n**Account Created:** {member.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
                    color=discord.Color.orange(),
                    timestamp=discord.utils.utcnow()
                )
                await log_channel.send(embed=embed)
        except Exception as e:
            print(f"Error handling raid: {e}")
    
    async def _check_bot_account(self, member, guild):
        log_channel = await self._get_log_channel(guild)
        
        try:
            account_age = (datetime.utcnow() - member.created_at).days
            
            if account_age < 1:
                await member.kick(reason="Raid Prevention: Suspicious bot account")
                
                if log_channel:
                    embed = discord.Embed(
                        title="🤖 Bot Account Kicked",
                        description=f"Kicked suspicious bot: {member.mention}\n**Reason:** Account less than 1 day old",
                        color=discord.Color.red(),
                        timestamp=discord.utils.utcnow()
                    )
                    await log_channel.send(embed=embed)
        except Exception as e:
            print(f"Error checking bot account: {e}")
    
    async def _handle_new_account(self, member, guild, account_age):
        log_channel = await self._get_log_channel(guild)
        
        if log_channel:
            embed = discord.Embed(
                title="⚠️ New Account Alert",
                description=f"**User:** {member.mention}\n**Account Age:** {account_age} days\n**Created:** {member.created_at.strftime('%Y-%m-%d')}",
                color=discord.Color.yellow(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_footer(text=f"User ID: {member.id}")
            await log_channel.send(embed=embed)
    
    async def _get_log_channel(self, guild):
        config = await self.bot.db.get_guild_config(guild.id)
        if config and config[3]:
            return guild.get_channel(config[3])
        return None
    
    @app_commands.command(name='raidprotection', description='Toggle raid protection on or off')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(status='Enable or disable raid protection')
    @app_commands.choices(status=[
        app_commands.Choice(name='Enable', value='on'),
        app_commands.Choice(name='Disable', value='off')
    ])
    async def toggle_raid_protection(self, interaction: discord.Interaction, status: str):
        enabled = status == 'on'
        await self.bot.db.update_guild_config(interaction.guild.id, raid_protection_enabled=int(enabled))
        
        embed = discord.Embed(
            title="Raid Protection",
            description=f"Raid protection has been {'enabled' if enabled else 'disabled'}",
            color=discord.Color.green() if enabled else discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='setjoinlimit', description='Set the maximum number of joins allowed within a time window')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        limit='Maximum number of joins allowed',
        window='Time window in seconds'
    )
    async def set_join_limit(self, interaction: discord.Interaction, limit: int, window: int = 10):
        await self.bot.db.update_guild_config(
            interaction.guild.id, 
            join_rate_limit=limit,
            join_rate_window=window
        )
        
        embed = discord.Embed(
            title="Join Rate Limit Updated",
            description=f"Maximum joins: **{limit}** per **{window}** seconds",
            color=discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='setaccountage', description='Set minimum account age threshold for new members')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(days='Minimum account age in days')
    async def set_account_age(self, interaction: discord.Interaction, days: int):
        await self.bot.db.update_guild_config(interaction.guild.id, account_age_threshold=days)
        
        embed = discord.Embed(
            title="Account Age Threshold Updated",
            description=f"Will flag accounts younger than **{days}** days",
            color=discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(RaidPrevention(bot))
