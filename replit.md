# Discord Security Bot

## Overview
A comprehensive Discord bot built for server security and management. The bot provides robust protection against raids, nukes, and malicious behavior while offering complete moderation tools, autorole functionality, and welcome message systems.

## Current State
The bot is fully implemented with the following features:
- ✅ AntiNuke protection system
- ✅ Raid prevention with join rate limiting
- ✅ Bot account detection and filtering
- ✅ Complete moderation suite (kick, ban, mute, warn, purge)
- ✅ Moderation usage limits to prevent abuse
- ✅ AutoRole system for new members
- ✅ Welcome message system with customization
- ✅ Comprehensive event logging
- ✅ Music system with Lavalink integration
- ✅ SQLite database for persistent storage

## Project Architecture

### Core Files
- `main.py` - Bot initialization and cog loading
- `database.py` - Database management and queries

### Cogs (Feature Modules)
- `cogs/antinuke.py` - Protection against mass deletions, bans, kicks
- `cogs/raid_prevention.py` - Join rate limiting and account verification
- `cogs/moderation.py` - Moderation commands and usage tracking
- `cogs/autorole.py` - Automatic role assignment
- `cogs/welcome.py` - Welcome message system
- `cogs/logging.py` - Event logging and audit trail
- `cogs/music.py` - Music playback with Lavalink

### Database Schema
- `guild_config` - Server-specific configuration
- `whitelisted_users` - Bypass antinuke protections
- `moderation_actions` - Action history and audit log
- `mod_usage_limits` - Track moderator action counts
- `warnings` - User warning system

## Setup Instructions

1. **Discord Bot Token**: Add your Discord bot token to Secrets as `DISCORD_TOKEN`

2. **Bot Permissions**: Your bot needs these permissions:
   - Kick Members
   - Ban Members
   - Moderate Members (Timeout)
   - Manage Roles
   - Manage Channels
   - View Audit Log
   - Send Messages
   - Embed Links
   - Read Message History

3. **Required Intents**: Enable these in Discord Developer Portal:
   - Server Members Intent
   - Message Content Intent

## Command Reference

All commands are slash commands. Type `/` in Discord to see the full list with auto-complete and descriptions.

### Security Commands
- `/antinuke` - Toggle antinuke protection on or off
- `/whitelist` - Add a user to the AntiNuke whitelist
- `/unwhitelist` - Remove a user from the AntiNuke whitelist
- `/setlimit` - Set rate limits for antinuke protection (kicks/bans/channels/roles)
- `/raidprotection` - Toggle raid protection on or off
- `/setjoinlimit` - Set the maximum number of joins allowed within a time window
- `/setaccountage` - Set minimum account age threshold for new members

### Moderation Commands
- `/kick` - Kick a member from the server
- `/ban` - Ban a member from the server
- `/unban` - Unban a user from the server
- `/mute` - Timeout a member for a specified duration
- `/unmute` - Remove timeout from a member
- `/warn` - Warn a member
- `/warnings` - View warnings for a member
- `/purge` - Delete multiple messages at once (1-100)

### Configuration Commands
- `/setlog` - Set the channel for security and moderation logs
- `/removelog` - Disable event logging
- `/setwelcome` - Set the channel for welcome messages
- `/setwelcomemsg` - Customize the welcome message
- `/removewelcome` - Disable welcome messages
- `/setautorole` - Set a role to be automatically assigned to new members
- `/removeautorole` - Disable automatic role assignment

### Music Commands
- `/play` - Play a song or add it to the queue
- `/pause` - Pause the current song
- `/resume` - Resume the paused song
- `/stop` - Stop the music and clear the queue
- `/skip` - Skip the current song
- `/queue` - View the current music queue
- `/nowplaying` - Show the currently playing song
- `/volume` - Set the player volume (1-100)

## Recent Changes
- 2025-09-30: Added music playback features with Lavalink integration
  - 8 music commands for full playback control
  - Queue management system
  - Now playing and volume controls
  - Configured for localhost:2333 Lavalink server
- 2025-09-30: Converted all commands to Discord slash commands
  - All commands now use Discord's native slash command interface
  - Commands appear in Discord's auto-complete menu with descriptions
  - Improved user experience with command choices and parameter hints
- 2025-09-30: Initial bot creation with all core security features
- Complete antinuke system with configurable rate limits
- Raid prevention with bot detection and account age checking
- Full moderation suite with usage tracking
- Event logging system for audit trails
