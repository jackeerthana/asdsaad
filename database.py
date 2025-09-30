import aiosqlite
import os

class Database:
    def __init__(self, db_path='security_bot.db'):
        self.db_path = db_path
        self.db = None
    
    async def initialize(self):
        self.db = await aiosqlite.connect(self.db_path)
        await self._create_tables()
    
    async def _create_tables(self):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                CREATE TABLE IF NOT EXISTS guild_config (
                    guild_id INTEGER PRIMARY KEY,
                    antinuke_enabled INTEGER DEFAULT 1,
                    raid_protection_enabled INTEGER DEFAULT 1,
                    log_channel_id INTEGER,
                    welcome_channel_id INTEGER,
                    welcome_message TEXT,
                    autorole_id INTEGER,
                    max_kicks_per_minute INTEGER DEFAULT 3,
                    max_bans_per_minute INTEGER DEFAULT 3,
                    max_channel_deletes_per_minute INTEGER DEFAULT 3,
                    max_role_deletes_per_minute INTEGER DEFAULT 3,
                    join_rate_limit INTEGER DEFAULT 10,
                    join_rate_window INTEGER DEFAULT 10,
                    account_age_threshold INTEGER DEFAULT 7
                )
            ''')
            
            await cursor.execute('''
                CREATE TABLE IF NOT EXISTS whitelisted_users (
                    guild_id INTEGER,
                    user_id INTEGER,
                    PRIMARY KEY (guild_id, user_id)
                )
            ''')
            
            await cursor.execute('''
                CREATE TABLE IF NOT EXISTS moderation_actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    moderator_id INTEGER,
                    target_id INTEGER,
                    action_type TEXT,
                    reason TEXT,
                    timestamp INTEGER
                )
            ''')
            
            await cursor.execute('''
                CREATE TABLE IF NOT EXISTS mod_usage_limits (
                    guild_id INTEGER,
                    moderator_id INTEGER,
                    action_count INTEGER DEFAULT 0,
                    last_reset INTEGER,
                    PRIMARY KEY (guild_id, moderator_id)
                )
            ''')
            
            await cursor.execute('''
                CREATE TABLE IF NOT EXISTS warnings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    user_id INTEGER,
                    moderator_id INTEGER,
                    reason TEXT,
                    timestamp INTEGER
                )
            ''')
            
            await self.db.commit()
    
    async def setup_guild(self, guild_id):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                INSERT OR IGNORE INTO guild_config (guild_id) VALUES (?)
            ''', (guild_id,))
            await self.db.commit()
    
    async def get_guild_config(self, guild_id):
        async with self.db.cursor() as cursor:
            await cursor.execute('SELECT * FROM guild_config WHERE guild_id = ?', (guild_id,))
            return await cursor.fetchone()
    
    async def update_guild_config(self, guild_id, **kwargs):
        valid_columns = ['antinuke_enabled', 'raid_protection_enabled', 'log_channel_id', 
                        'welcome_channel_id', 'welcome_message', 'autorole_id',
                        'max_kicks_per_minute', 'max_bans_per_minute', 
                        'max_channel_deletes_per_minute', 'max_role_deletes_per_minute',
                        'join_rate_limit', 'join_rate_window', 'account_age_threshold']
        
        updates = []
        values = []
        for key, value in kwargs.items():
            if key in valid_columns:
                updates.append(f'{key} = ?')
                values.append(value)
        
        if updates:
            values.append(guild_id)
            query = f'UPDATE guild_config SET {", ".join(updates)} WHERE guild_id = ?'
            async with self.db.cursor() as cursor:
                await cursor.execute(query, values)
                await self.db.commit()
    
    async def is_whitelisted(self, guild_id, user_id):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                SELECT 1 FROM whitelisted_users 
                WHERE guild_id = ? AND user_id = ?
            ''', (guild_id, user_id))
            return await cursor.fetchone() is not None
    
    async def add_whitelist(self, guild_id, user_id):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                INSERT OR IGNORE INTO whitelisted_users (guild_id, user_id) 
                VALUES (?, ?)
            ''', (guild_id, user_id))
            await self.db.commit()
    
    async def remove_whitelist(self, guild_id, user_id):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                DELETE FROM whitelisted_users 
                WHERE guild_id = ? AND user_id = ?
            ''', (guild_id, user_id))
            await self.db.commit()
    
    async def log_moderation_action(self, guild_id, moderator_id, target_id, action_type, reason, timestamp):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                INSERT INTO moderation_actions 
                (guild_id, moderator_id, target_id, action_type, reason, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (guild_id, moderator_id, target_id, action_type, reason, timestamp))
            await self.db.commit()
    
    async def get_mod_action_count(self, guild_id, moderator_id):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                SELECT action_count, last_reset FROM mod_usage_limits
                WHERE guild_id = ? AND moderator_id = ?
            ''', (guild_id, moderator_id))
            return await cursor.fetchone()
    
    async def increment_mod_actions(self, guild_id, moderator_id, timestamp):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                INSERT INTO mod_usage_limits (guild_id, moderator_id, action_count, last_reset)
                VALUES (?, ?, 1, ?)
                ON CONFLICT(guild_id, moderator_id) DO UPDATE SET
                action_count = action_count + 1
            ''', (guild_id, moderator_id, timestamp))
            await self.db.commit()
    
    async def reset_mod_actions(self, guild_id, moderator_id, timestamp):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                UPDATE mod_usage_limits 
                SET action_count = 0, last_reset = ?
                WHERE guild_id = ? AND moderator_id = ?
            ''', (timestamp, guild_id, moderator_id))
            await self.db.commit()
    
    async def add_warning(self, guild_id, user_id, moderator_id, reason, timestamp):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                INSERT INTO warnings (guild_id, user_id, moderator_id, reason, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (guild_id, user_id, moderator_id, reason, timestamp))
            await self.db.commit()
    
    async def get_warnings(self, guild_id, user_id):
        async with self.db.cursor() as cursor:
            await cursor.execute('''
                SELECT * FROM warnings 
                WHERE guild_id = ? AND user_id = ?
                ORDER BY timestamp DESC
            ''', (guild_id, user_id))
            return await cursor.fetchall()
    
    async def close(self):
        if self.db:
            await self.db.close()
