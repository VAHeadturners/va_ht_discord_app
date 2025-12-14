# Discord Morning Bot Setup Guide

## Prerequisites
- Python 3.8 or higher
- A Discord account
- Basic knowledge of Python (helpful but not required)

## Step 1: Discord Bot Setup
1. Go to https://discord.com/developers/applications
2. Click "New Application" and give it a name
3. Go to the "Bot" tab and click "Add Bot"
4. Copy the bot token (keep this secret!)
5. Enable the following bot permissions:
   - Send Messages
   - Use Slash Commands
   - Read Message History
   - Embed Links

## Step 2: Invite Bot to Your Server
1. Go to the "OAuth2" → "URL Generator" tab
2. Select "bot" scope
3. Select the permissions mentioned above
4. Copy the generated URL and open it in your browser
5. Select your Discord server and authorize the bot

## Step 3: Get Channel ID
1. In Discord, go to User Settings → Advanced
2. Enable "Developer Mode"
3. Right-click on the channel where you want morning messages
4. Click "Copy Channel ID"

## Step 4: Install Python Dependencies
```bash
pip install -r requirements.txt
```

## Step 5: Configure Environment Variables
1. Copy `.env.template` to `.env`
2. Fill in your bot token and channel ID
3. Save the file

## Step 6: Run Your Bot
```bash
python discord_morning_bot.py
```

## Customization
- Edit the `MORNING_MESSAGES` list to add your own messages
- Change `MORNING_TIME` to set when messages are sent
- Add more commands by following the existing patterns

## Troubleshooting
- **Bot doesn't respond**: Check permissions and make sure it's online
- **"Channel not found"**: Verify the channel ID is correct
- **Login failed**: Check your bot token in the .env file
- **Import errors**: Make sure you installed requirements.txt

## Commands
- `!joke` - Get a random joke
- `!morning` - Get a good morning message
- `!info` - Display bot information

Enjoy your new Discord morning bot! 🌅🤖
