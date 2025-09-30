import discord
from discord import app_commands
from discord.ext import commands

class AutoRole(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.Cog.listener()
    async def on_member_join(self, member):
        if member.bot:
            return
        
        config = await self.bot.db.get_guild_config(member.guild.id)
        
        if config and config[6]:
            role = member.guild.get_role(config[6])
            
            if role:
                try:
                    await member.add_roles(role, reason="AutoRole")
                    
                    log_channel = await self._get_log_channel(member.guild)
                    if log_channel:
                        embed = discord.Embed(
                            title="✅ AutoRole Applied",
                            description=f"**User:** {member.mention}\n**Role:** {role.mention}",
                            color=discord.Color.green(),
                            timestamp=discord.utils.utcnow()
                        )
                        await log_channel.send(embed=embed)
                except Exception as e:
                    print(f"Failed to assign autorole: {e}")
    
    async def _get_log_channel(self, guild):
        config = await self.bot.db.get_guild_config(guild.id)
        if config and config[3]:
            return guild.get_channel(config[3])
        return None
    
    @app_commands.command(name='setautorole', description='Set a role to be automatically assigned to new members')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(role='The role to automatically assign')
    async def set_autorole(self, interaction: discord.Interaction, role: discord.Role):
        await self.bot.db.update_guild_config(interaction.guild.id, autorole_id=role.id)
        
        embed = discord.Embed(
            title="✅ AutoRole Set",
            description=f"New members will automatically receive the {role.mention} role",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='removeautorole', description='Disable automatic role assignment')
    @app_commands.default_permissions(administrator=True)
    async def remove_autorole(self, interaction: discord.Interaction):
        await self.bot.db.update_guild_config(interaction.guild.id, autorole_id=None)
        
        embed = discord.Embed(
            title="❌ AutoRole Removed",
            description="AutoRole has been disabled",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(AutoRole(bot))
