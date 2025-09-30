import discord
from discord import app_commands
from discord.ext import commands

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.Cog.listener()
    async def on_member_join(self, member):
        config = await self.bot.db.get_guild_config(member.guild.id)
        
        if config and config[4]:
            welcome_channel = member.guild.get_channel(config[4])
            
            if welcome_channel:
                message = config[5] if config[5] else f"Welcome {member.mention} to **{member.guild.name}**! 👋"
                
                message = message.replace('{user}', member.mention)
                message = message.replace('{server}', member.guild.name)
                message = message.replace('{member_count}', str(member.guild.member_count))
                
                embed = discord.Embed(
                    title="Welcome!",
                    description=message,
                    color=discord.Color.blue(),
                    timestamp=discord.utils.utcnow()
                )
                embed.set_thumbnail(url=member.display_avatar.url)
                embed.set_footer(text=f"Member #{member.guild.member_count}")
                
                try:
                    await welcome_channel.send(embed=embed)
                except Exception as e:
                    print(f"Failed to send welcome message: {e}")
    
    @app_commands.command(name='setwelcome', description='Set the channel for welcome messages')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(channel='The channel where welcome messages will be sent')
    async def set_welcome_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        await self.bot.db.update_guild_config(interaction.guild.id, welcome_channel_id=channel.id)
        
        embed = discord.Embed(
            title="✅ Welcome Channel Set",
            description=f"Welcome messages will be sent to {channel.mention}",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='setwelcomemsg', description='Customize the welcome message')
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(message='The welcome message (use {user}, {server}, {member_count})')
    async def set_welcome_message(self, interaction: discord.Interaction, message: str):
        await self.bot.db.update_guild_config(interaction.guild.id, welcome_message=message)
        
        embed = discord.Embed(
            title="✅ Welcome Message Set",
            description="Preview:",
            color=discord.Color.green()
        )
        
        preview = message.replace('{user}', interaction.user.mention)
        preview = preview.replace('{server}', interaction.guild.name)
        preview = preview.replace('{member_count}', str(interaction.guild.member_count))
        
        embed.add_field(name="Message", value=preview, inline=False)
        embed.add_field(
            name="Variables",
            value="`{user}` - mentions the user\n`{server}` - server name\n`{member_count}` - member count",
            inline=False
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='removewelcome', description='Disable welcome messages')
    @app_commands.default_permissions(administrator=True)
    async def remove_welcome(self, interaction: discord.Interaction):
        await self.bot.db.update_guild_config(interaction.guild.id, welcome_channel_id=None, welcome_message=None)
        
        embed = discord.Embed(
            title="❌ Welcome System Disabled",
            description="Welcome messages have been disabled",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
