import discord
import asyncio
from discord import app_commands
from discord.ext import commands, tasks
import requests
import random
import os
from dotenv import load_dotenv
from datetime import time, datetime, timedelta
import logging

import storage
import calendar_service
import sms_reminders

# Load environment variables from .env file
load_dotenv()

storage.init_db()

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

# Poll for due SMS reminders every minute and send them via the carrier's email-to-SMS gateway
@tasks.loop(minutes=1)
async def check_sms_reminders():
    """Poll SQLite every minute for due, unsent reminders and send them."""
    now_iso = datetime.now().isoformat(timespec='seconds')
    due = storage.get_due_reminders(now_iso)
    for row in due:
        try:
            sms_reminders.send_sms(row['phone'], row['message'], row['carrier'])
        except Exception as e:
            print(f"Failed to send SMS reminder {row['id']}: {e}")
            continue
        if row['recurrence'] in sms_reminders.RECURRENCE_INTERVALS:
            storage.reschedule_reminder(row['id'], sms_reminders.next_occurrence(row['send_at'], row['recurrence']))
        else:
            storage.mark_reminder_sent(row['id'])

@check_sms_reminders.before_loop
async def before_check_sms_reminders():
    """Ensure bot is ready before starting the scheduled task"""
    await bot.wait_until_ready()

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

# Create a Google Calendar event with attendees
@bot.tree.command(
    name="calendar-invite",
    description="Create a Google Calendar event. start format: YYYY-MM-DDTHH:MM:SS (local time)"
)
@app_commands.describe(
    title="Event title",
    attendees="Comma-separated attendee emails",
    start="Start datetime, e.g. 2026-06-25T14:00:00",
    duration_minutes="Event length in minutes",
    description="Optional description to include in the invite email",
    location="Optional location, shown on both the calendar invite and the Discord event"
)
async def calendar_invite_command(
    interaction: discord.Interaction,
    title: str,
    attendees: str,
    start: str,
    duration_minutes: int,
    description: str = "",
    location: str = ""
):
    await interaction.response.defer(ephemeral=True)
    try:
        emails = calendar_service.parse_emails(attendees)
        start_dt = calendar_service.parse_start_datetime(start)
    except ValueError as e:
        await interaction.followup.send(f"Invalid input: {e}", ephemeral=True)
        return
    try:
        event, attendees_invited = calendar_service.create_event(title, emails, start_dt, duration_minutes, description, location)
    except Exception as e:
        print(f"Calendar API error: {e}")
        await interaction.followup.send("Failed to create calendar event. Please check the details and try again.", ephemeral=True)
        return
    response_lines = []
    if attendees_invited:
        response_lines.append(f"Event created: {event.get('htmlLink')}")
    else:
        response_lines.append(
            f"Event created, but attendees were NOT invited (service account needs Domain-Wide Delegation): {event.get('htmlLink')}"
        )

    if interaction.guild is not None:
        try:
            start_tz = calendar_service.localize(start_dt)
            end_tz = calendar_service.localize(start_dt + timedelta(minutes=duration_minutes))
            await interaction.guild.create_scheduled_event(
                name=title,
                description=description or title,
                start_time=start_tz,
                end_time=end_tz,
                entity_type=discord.EntityType.external,
                location=(location or event.get('htmlLink') or 'See Google Calendar')[:100],
                privacy_level=discord.PrivacyLevel.guild_only,
            )
            response_lines.append("Discord server event created too — members can RSVP in Discord.")
        except discord.Forbidden as e:
            bot_member = interaction.guild.me
            print(f"Discord scheduled event Forbidden: {e}. Bot permissions in guild: {bot_member.guild_permissions}")
            response_lines.append('(Couldn\'t create a Discord server event — bot needs the "Manage Events" permission.)')
        except Exception as e:
            print(f"Discord scheduled event error: {e}")
            response_lines.append("(Couldn't create a Discord server event.)")

    await interaction.followup.send("\n".join(response_lines))

# Schedule an SMS reminder to be sent at a future time
CARRIER_CHOICES = [
    app_commands.Choice(name="AT&T", value="att"),
    app_commands.Choice(name="T-Mobile", value="tmobile"),
    app_commands.Choice(name="Verizon", value="verizon"),
    app_commands.Choice(name="Sprint", value="sprint"),
    app_commands.Choice(name="Boost Mobile", value="boost"),
    app_commands.Choice(name="Cricket", value="cricket"),
    app_commands.Choice(name="US Cellular", value="uscellular"),
    app_commands.Choice(name="Metro by T-Mobile", value="metro"),
    app_commands.Choice(name="Google Fi", value="googlefi"),
]


@bot.tree.command(
    name="remind-sms",
    description="Schedule an SMS reminder. send_at format: YYYY-MM-DDTHH:MM:SS (local server time)"
)
@app_commands.describe(
    message="Message text to send",
    send_at="When to send, e.g. 2026-06-25T09:00:00",
    phone="Recipient phone number, 10 digits, e.g. 5551234567",
    carrier="Recipient's mobile carrier",
    recurrence="Repeat this reminder (optional, defaults to one-time)",
    phone2="Additional recipient phone number (optional)",
    carrier2="Additional recipient's carrier (optional)",
    phone3="Additional recipient phone number (optional)",
    carrier3="Additional recipient's carrier (optional)",
    phone4="Additional recipient phone number (optional)",
    carrier4="Additional recipient's carrier (optional)",
    phone5="Additional recipient phone number (optional)",
    carrier5="Additional recipient's carrier (optional)",
)
@app_commands.choices(
    carrier=CARRIER_CHOICES,
    carrier2=CARRIER_CHOICES,
    carrier3=CARRIER_CHOICES,
    carrier4=CARRIER_CHOICES,
    carrier5=CARRIER_CHOICES,
    recurrence=[
        app_commands.Choice(name="One-time", value="none"),
        app_commands.Choice(name="Daily", value="daily"),
        app_commands.Choice(name="Weekly", value="weekly"),
    ],
)
async def remind_sms_command(
    interaction: discord.Interaction,
    message: str,
    send_at: str,
    phone: str,
    carrier: app_commands.Choice[str],
    recurrence: app_commands.Choice[str] = None,
    phone2: str = None,
    carrier2: app_commands.Choice[str] = None,
    phone3: str = None,
    carrier3: app_commands.Choice[str] = None,
    phone4: str = None,
    carrier4: app_commands.Choice[str] = None,
    phone5: str = None,
    carrier5: app_commands.Choice[str] = None,
):
    slots = [
        (phone, carrier),
        (phone2, carrier2),
        (phone3, carrier3),
        (phone4, carrier4),
        (phone5, carrier5),
    ]
    recipients = []
    for slot_phone, slot_carrier in slots:
        if slot_phone is None and slot_carrier is None:
            continue
        if slot_phone is None or slot_carrier is None:
            await interaction.response.send_message(
                "Each recipient needs both a phone number and a carrier — one of the pairs is missing one.",
                ephemeral=True,
            )
            return
        normalized_phone = sms_reminders.normalize_us_phone(slot_phone)
        if not sms_reminders.is_valid_us_phone(normalized_phone):
            await interaction.response.send_message(
                f"'{slot_phone}' is not a valid 10-digit US phone number.", ephemeral=True
            )
            return
        recipients.append((normalized_phone, slot_carrier.value))

    try:
        send_at_iso = sms_reminders.parse_send_at(send_at)
    except ValueError as e:
        await interaction.response.send_message(f"Invalid date/time: {e}", ephemeral=True)
        return

    recurrence_value = recurrence.value if recurrence else "none"
    for slot_phone, slot_carrier_value in recipients:
        storage.add_reminder(slot_phone, slot_carrier_value, message, send_at_iso, recurrence_value)
    recurrence_note = f" (repeating {recurrence_value})" if recurrence_value != "none" else ""
    await interaction.response.send_message(
        f"Reminder scheduled for {send_at_iso} to {len(recipients)} recipient(s){recurrence_note}.", ephemeral=True
    )

# List all pending (not yet sent) SMS reminders
@bot.tree.command(name="list-reminders", description="List all pending SMS reminders")
async def list_reminders_command(interaction: discord.Interaction):
    pending = storage.get_pending_reminders()
    if not pending:
        await interaction.response.send_message("No pending reminders.", ephemeral=True)
        return
    lines = []
    for row in pending:
        recurrence_note = f" [repeats {row['recurrence']}]" if row['recurrence'] != "none" else ""
        lines.append(f"`#{row['id']}` {row['send_at']} → {row['phone']} ({row['carrier']}){recurrence_note}: {row['message']}")
    await interaction.response.send_message("\n".join(lines)[:2000], ephemeral=True)

# Cancel a pending SMS reminder by id (shown via /list-reminders)
@bot.tree.command(name="cancel-reminder", description="Cancel a pending SMS reminder by id")
@app_commands.describe(reminder_id="The reminder id shown in /list-reminders")
async def cancel_reminder_command(interaction: discord.Interaction, reminder_id: int):
    row = storage.get_reminder(reminder_id)
    if row is None or row['sent']:
        await interaction.response.send_message(f"No pending reminder with id #{reminder_id}.", ephemeral=True)
        return
    storage.delete_reminder(reminder_id)
    await interaction.response.send_message(f"Cancelled reminder #{reminder_id}.", ephemeral=True)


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

    # Start the SMS reminder check task
    if not check_sms_reminders.is_running():
        check_sms_reminders.start()
        print("SMS reminder check task started!")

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
