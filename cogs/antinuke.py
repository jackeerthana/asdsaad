import discord
from discord import app_commands
from discord.ext import commands
import time
from collections import defaultdict

class AntiNuke(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.action_tracker = defaultdict(lambda: defaultdict(list))
    
    def _check_rate_limit(self, guild_id, user_id, action_type, limit, window=60):
        current_time = time.time()
        actions = self.action_tracker[guild_id][f"{user_id}_{action_type}"]
        
        actions = [t for t in actions if current_time - t < window]
        actions.append(current_time)
        self.action_tracker[guild_id][f"{user_id}_{action_type}"] = actions
        
        return len(actions) > limit
    
    async def _handle_threat(self, guild, user, action_type):
        try:
            member = guild.get_member(user.id)
            if member and member != guild.owner:
                is_whitelisted = await self.bot.db.is_whitelisted(guild.id, user.id)
                if not is_whitelisted:
                    await member.ban(reason=f"AntiNuke: Exceeded {action_type} limit")
                    
                    log_channel = await self._get_log_channel(guild)
                    if log_channel:
                        embed = discord.Embed(
                            title="🚨 Security Threat Detected",
                            description=f"**User:** {user.mention} ({user.id})\n**Action:** {action_type}\n**Response:** Banned for exceeding rate limit",
                            color=discord.Color.red(),
                            timestamp=discord.utils.utcnow()
                        )
                        await log_channel.send(embed=embed)
        except Exception as e:
            print(f"Error handling threat: {e}")
    
    async def _get_log_channel(self, guild):
        config = await self.bot.db.get_guild_config(guild.id)
        if config and config[3]:
            return guild.get_channel(config[3])
        return None
    
    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        config = await self.bot.db.get_guild_config(guild.id)
        if not config or not config[1]:
            return
        
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.ban):
            if entry.target.id == user.id:
                if self._check_rate_limit(guild.id, entry.user.id, 'ban', config[8] or 3):
                    await self._handle_threat(guild, entry.user, 'mass banning')
                break
    
    @commands.Cog.listener()
    async def on_member_remove(self, member):
        guild = member.guild
        config = await self.bot.db.get_guild_config(guild.id)
        if not config or not config[1]:
            return
        
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.kick):
            if entry.target.id == member.id:
                if self._check_rate_limit(guild.id, entry.user.id, 'kick', config[7] or 3):
                    await self._handle_threat(guild, entry.user, 'mass kicking')
                break
    
    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        guild = channel.guild
        config = await self.bot.db.get_guild_config(guild.id)
        if not config or not config[1]:
            return
        
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_delete):
            if entry.target.id == channel.id:
                if self._check_rate_limit(guild.id, entry.user.id, 'channel_delete', config[9] or 3):
                    await self._handle_threat(guild, entry.user, 'mass channel deletion')
                break
    
    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        guild = role.guild
        config = await self.bot.db.get_guild_config(guild.id)
        if not config or not config[1]:
            return
        
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.role_delete):
            if entry.target.id == role.id:
                if self._check_rate_limit(guild.id, entry.user.id, 'role_delete', config[10] or 3):
                    await self._handle_threat(guild, entry.user, 'mass role deletion')
                break
    
    @app_commands.command(name='antinuke', description='Toggle antinuke protection on or off')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(status='Enable or disable antinuke protection')
    @app_commands.choices(status=[
        app_commands.Choice(name='Enable', value='on'),
        app_commands.Choice(name='Disable', value='off')
    ])
    async def toggle_antinuke(self, interaction: discord.Interaction, status: str):
        enabled = status == 'on'
        await self.bot.db.update_guild_config(interaction.guild.id, antinuke_enabled=int(enabled))
        
        embed = discord.Embed(
            title="AntiNuke System",
            description=f"AntiNuke protection has been {'enabled' if enabled else 'disabled'}",
            color=discord.Color.green() if enabled else discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='whitelist', description='Add a user to the AntiNuke whitelist')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(member='The member to whitelist')
    async def whitelist_user(self, interaction: discord.Interaction, member: discord.Member):
        await self.bot.db.add_whitelist(interaction.guild.id, member.id)
        embed = discord.Embed(
            title="✅ User Whitelisted",
            description=f"{member.mention} has been added to the whitelist and will bypass AntiNuke protections.",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='unwhitelist', description='Remove a user from the AntiNuke whitelist')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(member='The member to remove from whitelist')
    async def unwhitelist_user(self, interaction: discord.Interaction, member: discord.Member):
        await self.bot.db.remove_whitelist(interaction.guild.id, member.id)
        embed = discord.Embed(
            title="❌ User Removed from Whitelist",
            description=f"{member.mention} has been removed from the whitelist.",
            color=discord.Color.orange()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='setlimit', description='Set rate limits for antinuke protection')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        action_type='The type of action to limit',
        limit='Maximum number of actions per minute'
    )
    @app_commands.choices(action_type=[
        app_commands.Choice(name='Kicks', value='kicks'),
        app_commands.Choice(name='Bans', value='bans'),
        app_commands.Choice(name='Channel Deletes', value='channels'),
        app_commands.Choice(name='Role Deletes', value='roles')
    ])
    async def set_limit(self, interaction: discord.Interaction, action_type: str, limit: int):
        valid_types = {
            'kicks': 'max_kicks_per_minute',
            'bans': 'max_bans_per_minute',
            'channels': 'max_channel_deletes_per_minute',
            'roles': 'max_role_deletes_per_minute'
        }
        
        await self.bot.db.update_guild_config(interaction.guild.id, **{valid_types[action_type]: limit})
        
        embed = discord.Embed(
            title="Limit Updated",
            description=f"Maximum {action_type} per minute set to **{limit}**",
            color=discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(AntiNuke(bot))
