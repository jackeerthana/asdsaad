import discord
from discord import app_commands
from discord.ext import commands

class Logging(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    async def _get_log_channel(self, guild):
        config = await self.bot.db.get_guild_config(guild.id)
        if config and config[3]:
            return guild.get_channel(config[3])
        return None
    
    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot:
            return
        
        log_channel = await self._get_log_channel(message.guild)
        if log_channel:
            embed = discord.Embed(
                title="🗑️ Message Deleted",
                description=f"**Author:** {message.author.mention}\n**Channel:** {message.channel.mention}",
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )
            
            if message.content:
                embed.add_field(name="Content", value=message.content[:1024], inline=False)
            
            embed.set_footer(text=f"User ID: {message.author.id}")
            await log_channel.send(embed=embed)
    
    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot or before.content == after.content:
            return
        
        log_channel = await self._get_log_channel(before.guild)
        if log_channel:
            embed = discord.Embed(
                title="📝 Message Edited",
                description=f"**Author:** {before.author.mention}\n**Channel:** {before.channel.mention}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            
            if before.content:
                embed.add_field(name="Before", value=before.content[:512], inline=False)
            if after.content:
                embed.add_field(name="After", value=after.content[:512], inline=False)
            
            embed.set_footer(text=f"User ID: {before.author.id}")
            await log_channel.send(embed=embed)
    
    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        if before.nick != after.nick:
            log_channel = await self._get_log_channel(before.guild)
            if log_channel:
                embed = discord.Embed(
                    title="✏️ Nickname Changed",
                    description=f"**User:** {after.mention}",
                    color=discord.Color.blue(),
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(name="Before", value=before.nick or before.name, inline=True)
                embed.add_field(name="After", value=after.nick or after.name, inline=True)
                await log_channel.send(embed=embed)
        
        if before.roles != after.roles:
            log_channel = await self._get_log_channel(before.guild)
            if log_channel:
                added_roles = [role for role in after.roles if role not in before.roles]
                removed_roles = [role for role in before.roles if role not in after.roles]
                
                if added_roles or removed_roles:
                    embed = discord.Embed(
                        title="👥 Member Roles Updated",
                        description=f"**User:** {after.mention}",
                        color=discord.Color.green() if added_roles else discord.Color.orange(),
                        timestamp=discord.utils.utcnow()
                    )
                    
                    if added_roles:
                        embed.add_field(
                            name="Roles Added",
                            value=", ".join([role.mention for role in added_roles]),
                            inline=False
                        )
                    
                    if removed_roles:
                        embed.add_field(
                            name="Roles Removed",
                            value=", ".join([role.mention for role in removed_roles]),
                            inline=False
                        )
                    
                    await log_channel.send(embed=embed)
    
    @app_commands.command(name='setlog', description='Set the channel for security and moderation logs')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(channel='The channel where logs will be sent')
    async def set_log_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        await self.bot.db.update_guild_config(interaction.guild.id, log_channel_id=channel.id)
        
        embed = discord.Embed(
            title="✅ Log Channel Set",
            description=f"Security and moderation logs will be sent to {channel.mention}",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='removelog', description='Disable event logging')
    @app_commands.default_permissions(administrator=True)
    async def remove_log_channel(self, interaction: discord.Interaction):
        await self.bot.db.update_guild_config(interaction.guild.id, log_channel_id=None)
        
        embed = discord.Embed(
            title="❌ Logging Disabled",
            description="Event logging has been disabled",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Logging(bot))
