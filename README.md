# Headturners Discord Bot

A Discord bot (`ht_discord_bot.py`, built with `discord.py`) that combines a few small utilities into one app:

- `/joke`, `/unhinged`, `/info`, `/hello`, `/test` — assorted slash commands
- `/calendar-invite` — creates a Google Calendar event with attendees (via a service account + Domain-Wide Delegation), and optionally a matching Discord server scheduled event
- `/remind-sms` — schedules a one-time or recurring text reminder, delivered for free via the recipient carrier's email-to-SMS gateway (no SMS provider needed)
- `/list-reminders` / `/cancel-reminder` — view and cancel pending reminders

Reminders are persisted in Firestore (`storage.py`) so they survive container restarts.

## Project structure

```
ht_discord_bot.py      -> main entrypoint: commands, scheduled tasks, event handlers
storage.py              -> Firestore helpers for SMS reminders
calendar_service.py     -> Google Calendar API wrapper (service account + delegation)
sms_reminders.py        -> carrier email-to-SMS gateway sending + validation
Dockerfile              -> container build
docker-compose.yml      -> local run config (env file, volumes, DNS)
requirements.txt        -> Python dependencies
```

## Running it

### 1. Configure environment variables

Copy the variables below into a `.env` file in the project root (never commit this file):

```
APP_ID=
PUBLIC_KEY=
DISCORD_TOKEN=
CHANNEL_ID=

GOOGLE_SERVICE_ACCOUNT_FILE=service-account.json
GOOGLE_CLOUD_PROJECT=
GOOGLE_CALENDAR_ID=primary
CALENDAR_TIMEZONE=America/New_York
GOOGLE_IMPERSONATE_USER=

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
```

- **Discord app**: create one at [discord.com/developers/applications](https://discord.com/developers/applications). Get `APP_ID`, `PUBLIC_KEY`, and `DISCORD_TOKEN` from the Bot tab. Enable the **Message Content** privileged intent. Invite the bot with `bot` + `applications.commands` scopes and at least: Send Messages, View Channels, Embed Links, Read Message History, Manage Events (for Discord scheduled events).
- **Google Calendar**: create a service account in Google Cloud Console, enable the Calendar API, download its JSON key as `service-account.json` in the project root. For attendee invites, set up Domain-Wide Delegation for the service account's Client ID (scope `https://www.googleapis.com/auth/calendar`) in the Workspace admin console, and set `GOOGLE_IMPERSONATE_USER` to a real Workspace account (not an alias).
- **Firestore (SMS reminder storage)**: enable the Firestore API in the same GCP project, create a Native-mode database, and grant the service account from above the `Cloud Datastore User` IAM role. Set `GOOGLE_CLOUD_PROJECT` to that project's id. The free tier (1GiB storage, 50K reads/20K writes per day) covers normal bot usage at no cost.
- **SMS reminders**: `SMTP_USERNAME` must be a real mailbox (not an alias) you can generate a Gmail App Password for (requires 2-Step Verification). No SMS provider account needed — delivery goes through the recipient's carrier email-to-SMS gateway.
- **Timezone**: `/remind-sms` times are compared against the container's local clock. `docker-compose.yml` sets the container's `TZ` from `CALENDAR_TIMEZONE` (defaulting to `America/New_York`) so reminders fire at the wall-clock time you type, not UTC.

### 2. Run with Docker (recommended)

```bash
docker compose up -d --build
docker compose logs -f
```

The compose file mounts `service-account.json` automatically; reminder data lives in Firestore, not a local volume.

### 3. Or run locally with Python

```bash
pip install -r requirements.txt
python ht_discord_bot.py
```

## Troubleshooting

- **"Invalid bot token"**: regenerate the token in the Discord Developer Portal and update `.env`.
- **Calendar invite fails with "forbiddenForServiceAccounts"**: Domain-Wide Delegation isn't set up yet — the event still gets created, just without attendee invites, until `GOOGLE_IMPERSONATE_USER` + delegation is configured.
- **Discord scheduled event not created**: the bot needs the "Manage Events" permission in that server. Permission changes can take a few minutes to propagate on Discord's side after editing a role.
- **SMS reminder doesn't arrive**: confirm the carrier gateway domain in `sms_reminders.py` is current, and that `SMTP_USERNAME`/`SMTP_PASSWORD` are a valid app password for a real (non-alias) mailbox.
