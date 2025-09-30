import discord
from discord import app_commands
from discord.ext import commands
import time
from datetime import timedelta

class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.mod_action_limit = 50
        self.reset_window = 3600
    
    async def _check_mod_limit(self, guild_id, moderator_id):
        result = await self.bot.db.get_mod_action_count(guild_id, moderator_id)
        current_time = int(time.time())
        
        if result:
            action_count, last_reset = result
            if current_time - last_reset > self.reset_window:
                await self.bot.db.reset_mod_actions(guild_id, moderator_id, current_time)
                return True
            
            if action_count >= self.mod_action_limit:
                return False
        
        await self.bot.db.increment_mod_actions(guild_id, moderator_id, current_time)
        return True
    
    async def _log_action(self, guild_id, moderator_id, target_id, action_type, reason):
        await self.bot.db.log_moderation_action(
            guild_id, moderator_id, target_id, action_type, reason, int(time.time())
        )
    
    @app_commands.command(name='kick', description='Kick a member from the server')
    @app_commands.default_permissions(kick_members=True)
    @app_commands.describe(
        member='The member to kick',
        reason='The reason for kicking'
    )
    async def kick_member(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        if member.id == interaction.user.id:
            await interaction.response.send_message("You cannot kick yourself!", ephemeral=True)
            return
        
        if member.top_role >= interaction.user.top_role:
            await interaction.response.send_message("You cannot kick someone with a higher or equal role!", ephemeral=True)
            return
        
        if not await self._check_mod_limit(interaction.guild.id, interaction.user.id):
            await interaction.response.send_message("⚠️ You have reached your moderation action limit. Please wait before performing more actions.", ephemeral=True)
            return
        
        try:
            await member.kick(reason=f"{reason} | By {interaction.user}")
            await self._log_action(interaction.guild.id, interaction.user.id, member.id, 'kick', reason)
            
            embed = discord.Embed(
                title="👢 Member Kicked",
                description=f"**User:** {member.mention}\n**Moderator:** {interaction.user.mention}\n**Reason:** {reason}",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"Failed to kick member: {e}", ephemeral=True)
    
    @app_commands.command(name='ban', description='Ban a member from the server')
    @app_commands.default_permissions(ban_members=True)
    @app_commands.describe(
        member='The member to ban',
        reason='The reason for banning'
    )
    async def ban_member(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        if member.id == interaction.user.id:
            await interaction.response.send_message("You cannot ban yourself!", ephemeral=True)
            return
        
        if member.top_role >= interaction.user.top_role:
            await interaction.response.send_message("You cannot ban someone with a higher or equal role!", ephemeral=True)
            return
        
        if not await self._check_mod_limit(interaction.guild.id, interaction.user.id):
            await interaction.response.send_message("⚠️ You have reached your moderation action limit. Please wait before performing more actions.", ephemeral=True)
            return
        
        try:
            await member.ban(reason=f"{reason} | By {interaction.user}")
            await self._log_action(interaction.guild.id, interaction.user.id, member.id, 'ban', reason)
            
            embed = discord.Embed(
                title="🔨 Member Banned",
                description=f"**User:** {member.mention}\n**Moderator:** {interaction.user.mention}\n**Reason:** {reason}",
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"Failed to ban member: {e}", ephemeral=True)
    
    @app_commands.command(name='unban', description='Unban a user from the server')
    @app_commands.default_permissions(ban_members=True)
    @app_commands.describe(
        user_id='The ID of the user to unban',
        reason='The reason for unbanning'
    )
    async def unban_member(self, interaction: discord.Interaction, user_id: str, reason: str = "No reason provided"):
        try:
            user = await self.bot.fetch_user(int(user_id))
            await interaction.guild.unban(user, reason=f"{reason} | By {interaction.user}")
            
            embed = discord.Embed(
                title="✅ Member Unbanned",
                description=f"**User:** {user.mention}\n**Moderator:** {interaction.user.mention}\n**Reason:** {reason}",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"Failed to unban user: {e}", ephemeral=True)
    
    @app_commands.command(name='mute', description='Timeout a member for a specified duration')
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(
        member='The member to mute',
        duration='Duration in minutes',
        reason='The reason for muting'
    )
    async def mute_member(self, interaction: discord.Interaction, member: discord.Member, duration: int = 60, reason: str = "No reason provided"):
        if member.id == interaction.user.id:
            await interaction.response.send_message("You cannot mute yourself!", ephemeral=True)
            return
        
        if member.top_role >= interaction.user.top_role:
            await interaction.response.send_message("You cannot mute someone with a higher or equal role!", ephemeral=True)
            return
        
        if not await self._check_mod_limit(interaction.guild.id, interaction.user.id):
            await interaction.response.send_message("⚠️ You have reached your moderation action limit. Please wait before performing more actions.", ephemeral=True)
            return
        
        try:
            await member.timeout(discord.utils.utcnow() + timedelta(minutes=duration), reason=reason)
            await self._log_action(interaction.guild.id, interaction.user.id, member.id, 'mute', reason)
            
            embed = discord.Embed(
                title="🔇 Member Muted",
                description=f"**User:** {member.mention}\n**Duration:** {duration} minutes\n**Moderator:** {interaction.user.mention}\n**Reason:** {reason}",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"Failed to mute member: {e}", ephemeral=True)
    
    @app_commands.command(name='unmute', description='Remove timeout from a member')
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member='The member to unmute')
    async def unmute_member(self, interaction: discord.Interaction, member: discord.Member):
        try:
            await member.timeout(None)
            
            embed = discord.Embed(
                title="🔊 Member Unmuted",
                description=f"**User:** {member.mention}\n**Moderator:** {interaction.user.mention}",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"Failed to unmute member: {e}", ephemeral=True)
    
    @app_commands.command(name='warn', description='Warn a member')
    @app_commands.default_permissions(kick_members=True)
    @app_commands.describe(
        member='The member to warn',
        reason='The reason for warning'
    )
    async def warn_member(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        if not await self._check_mod_limit(interaction.guild.id, interaction.user.id):
            await interaction.response.send_message("⚠️ You have reached your moderation action limit. Please wait before performing more actions.", ephemeral=True)
            return
        
        await self.bot.db.add_warning(interaction.guild.id, member.id, interaction.user.id, reason, int(time.time()))
        await self._log_action(interaction.guild.id, interaction.user.id, member.id, 'warn', reason)
        
        warnings = await self.bot.db.get_warnings(interaction.guild.id, member.id)
        
        embed = discord.Embed(
            title="⚠️ Member Warned",
            description=f"**User:** {member.mention}\n**Moderator:** {interaction.user.mention}\n**Reason:** {reason}\n**Total Warnings:** {len(warnings)}",
            color=discord.Color.gold(),
            timestamp=discord.utils.utcnow()
        )
        await interaction.response.send_message(embed=embed)
        
        try:
            await member.send(f"You have been warned in **{interaction.guild.name}** for: {reason}")
        except:
            pass
    
    @app_commands.command(name='warnings', description='View warnings for a member')
    @app_commands.default_permissions(kick_members=True)
    @app_commands.describe(member='The member to check warnings for')
    async def view_warnings(self, interaction: discord.Interaction, member: discord.Member):
        warnings = await self.bot.db.get_warnings(interaction.guild.id, member.id)
        
        if not warnings:
            await interaction.response.send_message(f"{member.mention} has no warnings.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title=f"⚠️ Warnings for {member.display_name}",
            color=discord.Color.gold()
        )
        
        for i, warning in enumerate(warnings[:10], 1):
            moderator = interaction.guild.get_member(warning[3])
            mod_name = moderator.display_name if moderator else "Unknown"
            timestamp = discord.utils.format_dt(discord.utils.snowflake_time(warning[5] * 1000000000), style='R')
            embed.add_field(
                name=f"Warning #{i}",
                value=f"**Reason:** {warning[4]}\n**Moderator:** {mod_name}\n**Time:** {timestamp}",
                inline=False
            )
        
        embed.set_footer(text=f"Total warnings: {len(warnings)}")
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='purge', description='Delete multiple messages at once')
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(amount='Number of messages to delete (1-100)')
    async def purge_messages(self, interaction: discord.Interaction, amount: int):
        if amount < 1 or amount > 100:
            await interaction.response.send_message("Please specify a number between 1 and 100.", ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            deleted = await interaction.channel.purge(limit=amount)
            
            embed = discord.Embed(
                title="🗑️ Messages Purged",
                description=f"Deleted **{len(deleted)}** messages",
                color=discord.Color.blue()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"Failed to purge messages: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderation(bot))
