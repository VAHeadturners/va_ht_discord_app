import discord
import asyncio
from discord import app_commands
from discord.ext import commands, tasks
import requests
import random
import os
from dotenv import load_dotenv
from datetime import time, datetime
import logging

# Load environment variables from .env file
load_dotenv()

# Bot setup with necessary intents
intents = discord.Intents.default()
intents.message_content = True  # Required for message content access
bot = commands.Bot(command_prefix='!', intents=intents)
GUILD_ID = 1408128181008863343  # Replace with your guild/server ID
guild = discord.Object(id=GUILD_ID)

# Configuration - Get from environment variables for security
CHANNEL_ID = int(os.getenv('CHANNEL_ID'))  # Your Discord channel ID
MORNING_TIME = time(hour=int(os.getenv('MORNING_HOUR')), minute=int(os.getenv('MORNING_MINUTE')))  # 8:00 AM daily

# List of good morning messages (you can customize these)
MORNING_MESSAGES = [
    "Good morning everyone! ☀️ Hope you have a wonderful day ahead!",
    "Rise and shine! 🌅 It's a beautiful morning to start fresh!",
    "Morning, amazing people! ✨ Ready to make today awesome?",
    "Good morning! 🌞 Remember, today is full of possibilities!",
    "Wake up and be awesome! 💫 Good morning to everyone!",
    "Good morning! 🌸 May your day be as bright as your smile!",
    "Morning sunshine! 🌻 Hope your coffee is strong and your day is great!",
    "Good morning! 🎉 Time to seize the day and make it count!"
]



# Setup logging to a file
logging.basicConfig(
    filename='bot_command_logs.txt',
    encoding='utf-8',
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)
def log_command(ctx, message_content):
    channel_name = ctx.channel.name if hasattr(ctx.channel, "name") else str(ctx.channel.id)
    user = ctx.author
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_msg = (f'[{timestamp}] Channel: {channel_name} (ID: {ctx.channel.id}) '
               f'User: {user} (ID: {user.id}) Command: {message_content}')
    logging.info(log_msg)
#########################################################################
# Scheduled task to send morning messages
#########################################################################

@tasks.loop(time=MORNING_TIME)
async def morning_message():
    """Scheduled task that runs daily at the specified time"""
    channel = bot.get_channel(CHANNEL_ID)

    if not channel:
        print(f"Could not find channel with ID {CHANNEL_ID}")
        return

    # Select a random morning message
    message = random.choice(MORNING_MESSAGES)

    # Get a random joke from the API
    joke = get_random_joke()

    # Create an attractive embed message
    embed = discord.Embed(
        title='🌅 Good Morning!',
        description=message,
        color=0x5865F2  # Discord's blurple color
    )

    # Add joke if API call was successful
    if joke:
        embed.add_field(
            name='😄 Here\'s a joke to start your day:',
            value=joke,
            inline=False
        )

    # Add a nice footer
    embed.set_footer(text="Have a fantastic day! 🌟")

    try:
        await channel.send(embed=embed)
        log_command(ctx, ctx.message.content)
        print(f"Morning message sent to {channel.name}")
    except Exception as e:
        print(f"Error sending morning message: {e}")

def get_random_joke():
    """Fetch a random joke from the Official Joke API"""
    try:
        response = requests.get('https://official-joke-api.appspot.com/random_joke', timeout=5)

        if response.status_code == 200:
            data = response.json()
            # Combine setup and punchline for a complete joke
            return f"{data['setup']}\n{data['punchline']}"
        else:
            print(f"Joke API returned status code: {response.status_code}")
            return get_fallback_joke()

    except requests.exceptions.RequestException as e:
        print(f"Error fetching joke: {e}")
        return get_fallback_joke()

def get_fallback_joke():
    """Return a fallback joke if the API fails"""
    fallback_jokes = [
        "Why did the coffee file a police report? It got mugged! ☕",
        "Why don't scientists trust atoms? Because they make up everything!",
        "What do you call a fake noodle? An impasta! 🍝",
        "Why did the scarecrow win an award? He was outstanding in his field!",
        "What do you call a bear with no teeth? A gummy bear! 🐻"
    ]
    return random.choice(fallback_jokes)

def get_unhinged_joke():
    try:
        response = requests.get(
            'https://v2.jokeapi.dev/joke/Dark?type=single,twopart',
            timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            if data["type"] == "twopart":
                return f"{data['setup']}\n{data['delivery']}"
            else:
                return data["joke"]
    except Exception:
        return None
    return "Couldn't fetch an unhinged joke right now!"

UNHINGED_JOKES = [
    # Hundreds or thousands of wild, weird, or edgy jokes…
    "The early bird gets the worm, but the second mouse gets the cheese.",
    "If life gives you lemons, wait for it to also give you sugar and water.",
    "I'm on a whiskey diet. I've lost three days already.",
    "If at first you don't succeed, skydiving isn't for you.",
    "I’m not arguing, I’m just explaining why I’m right.",
    "Light travels faster than sound, which is why some people appear bright until you hear them speak.",
    # ... Add more 
]


#########################################################################
# The following commands are to be used with the '/' prefix
#########################################################################
# Test command to verify bot is working
@bot.tree.command(name="test", description="test command")
async def joke_command(interaction: discord.Interaction):
    statement = "Test command successful!"
    await interaction.response.send_message(statement)

# Send info about the bot to the server
@bot.tree.command(name="info", description="Get information about the bot")
async def info_command(interaction: discord.Interaction):
    embed = discord.Embed(title="Bot Info", description="I'm a friendly morning bot.", color=0x00ff00)
    await interaction.response.send_message(embed=embed)

# Send a good morning message
@bot.tree.command(name="morning", description="Get a good morning message")
async def morning_command(interaction: discord.Interaction):
    message = random.choice(MORNING_MESSAGES)
    await interaction.response.send_message(message)

# Random joke command from Official Joke API
@bot.tree.command(name="joke", description="Random joke command")
async def joke_command(interaction: discord.Interaction):
    joke = get_random_joke()
    await interaction.response.send_message(f"😄 {joke}")

# Unhinged joke command from JokeAPI
@bot.tree.command(name="unhinged", description="Get a truly unhinged joke from the internet")
async def unhinged_command(interaction: discord.Interaction):
    joke = get_unhinged_joke()
    if not joke:
        joke = "Why did the bot cross the road? To escape the API errors!"
    await interaction.response.send_message(f"🤪 {joke}")

# Simple hello command to test command registration sync
@bot.tree.command(name="hello", description="Say hello")
async def hello(interaction: discord.Interaction):
    await interaction.response.send_message("Hello, @everyone!")


#########################################################################
# The following commands are to be used with the '!' prefix, no slash popup
#########################################################################
@bot.command()
async def joke(ctx):
    """Manual command to get a random joke"""
    await ctx.message.delete()  # Deletes the command message
    log_command(ctx, ctx.message.content)
    joke = get_random_joke()
    await ctx.send(f'😄 {joke}')

@bot.command()
async def morning(ctx):
    """Manual command to send a good morning message"""
    await ctx.message.delete()  # Deletes the command message
    log_command(ctx, ctx.message.content)
    message = random.choice(MORNING_MESSAGES)
    await ctx.send(message)

@bot.command()
async def info(ctx):
    """Display bot information"""
    await ctx.message.delete()
    log_command(ctx, ctx.message.content)
    embed = discord.Embed(
        title="🤖 Morning Bot Info",
        description="I'm a friendly bot that sends good morning messages and jokes!",
        color=0x00ff00
    )
    embed.add_field(name="Commands", value="!joke - Get a random joke\n!morning - Get a good morning message", inline=False)
    embed.add_field(name="Schedule", value=f"I send morning messages daily at {MORNING_TIME.strftime('%H:%M')}", inline=False)
    await ctx.send(embed=embed)

@morning_message.before_loop
async def before_morning_message():
    """Ensure bot is ready before starting the scheduled task"""
    await bot.wait_until_ready()

##################################################################
# Error handling
##################################################################
@bot.event
async def on_ready():
    synced = await bot.tree.sync()
    print(f"Synced {len(synced)} commands globally.")

@bot.event
async def on_ready():
    """Event triggered when bot successfully connects to Discord"""
    print(f'{bot.user} is now online and ready!')
    print(f'Bot is in {len(bot.guilds)} servers')

    # If GUILD_ID is set, sync commands to that guild only (for faster updates during development)
    if GUILD_ID:
        # Sync commands (register slash commands globally)
        guild_synced = await bot.tree.sync(guild=guild)
        print(f"Synced {len(guild_synced)} commands to the current server")
        synced = await bot.tree.sync()
        
    else:
        # Sync commands (register slash commands globally)
        synced = await bot.tree.sync()
    
    print(f"Synced {len(synced)} commands globally.")
    print(synced)
    print("Commands synced!")

    # Start the morning message task
    if not morning_message.is_running():
        morning_message.start()
        print("Morning message task started!")

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors gracefully"""
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("Sorry, I don't recognize that command. Try selecting a slash command from the list.")
    else:
        print(f"Error: {error}")
        await ctx.send("Oops! Something went wrong. Please try again later.")

# Run the bot using the token from environment variable
if __name__ == "__main__":
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("Error: DISCORD_TOKEN not found in environment variables!")
        print("Make sure you have a .env file with your bot token.")
        exit(1)

    try:
        bot.run(token)
    except discord.LoginFailure:
        print("Error: Invalid bot token. Please check your DISCORD_TOKEN in the .env file.")
    except Exception as e:
        print(f"Error starting bot: {e}")
