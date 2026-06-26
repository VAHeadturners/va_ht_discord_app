import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ['https://www.googleapis.com/auth/calendar']
SERVICE_ACCOUNT_FILE = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE')
CALENDAR_ID = os.getenv('GOOGLE_CALENDAR_ID', 'primary')
DEFAULT_TIMEZONE = os.getenv('CALENDAR_TIMEZONE', 'America/New_York')
# Workspace user to impersonate via Domain-Wide Delegation; required for attendee invites.
IMPERSONATE_USER = os.getenv('GOOGLE_IMPERSONATE_USER')


def get_calendar_client():
    """Build and return an authorized Calendar API service object."""
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    if IMPERSONATE_USER:
        creds = creds.with_subject(IMPERSONATE_USER)
    return build('calendar', 'v3', credentials=creds)


def create_event(title: str, attendee_emails: list, start_dt: datetime, duration_minutes: int, description: str = '', location: str = '') -> tuple:
    """Create a calendar event. Returns (event dict, attendees_invited bool).

    Plain service accounts can't invite attendees without Domain-Wide Delegation
    (set GOOGLE_IMPERSONATE_USER once that's configured). Until then, fall back
    to creating the event without attendees rather than failing outright.
    """
    service = get_calendar_client()
    end_dt = start_dt + timedelta(minutes=duration_minutes)
    event_body = {
        'summary': title,
        'description': description,
        'location': location,
        'start': {'dateTime': start_dt.isoformat(), 'timeZone': DEFAULT_TIMEZONE},
        'end': {'dateTime': end_dt.isoformat(), 'timeZone': DEFAULT_TIMEZONE},
        'attendees': [{'email': email} for email in attendee_emails],
    }
    try:
        event = service.events().insert(
            calendarId=CALENDAR_ID, body=event_body, sendUpdates='all'
        ).execute()
        return event, True
    except HttpError as e:
        if e.resp.status == 403 and 'forbiddenForServiceAccounts' in str(e):
            event_body.pop('attendees', None)
            event = service.events().insert(
                calendarId=CALENDAR_ID, body=event_body, sendUpdates='none'
            ).execute()
            return event, False
        raise


def parse_emails(raw: str) -> list:
    """Split comma-separated emails, strip whitespace, basic validation. Raises ValueError on bad entry."""
    emails = [e.strip() for e in raw.split(',') if e.strip()]
    if not emails:
        raise ValueError("at least one attendee email is required")
    for email in emails:
        if '@' not in email or email.startswith('@') or email.endswith('@'):
            raise ValueError(f"'{email}' is not a valid email address")
    return emails


def parse_start_datetime(raw: str) -> datetime:
    """Parse an ISO 8601 string (e.g. 2026-06-25T14:00:00) into a naive datetime."""
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        raise ValueError("expected format YYYY-MM-DDTHH:MM:SS, e.g. 2026-06-25T14:00:00")


def localize(dt: datetime) -> datetime:
    """Attach CALENDAR_TIMEZONE to a naive datetime (for APIs that require tz-aware times)."""
    return dt.replace(tzinfo=ZoneInfo(DEFAULT_TIMEZONE))
