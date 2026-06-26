import os
import re
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText

SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USERNAME = os.getenv('SMTP_USERNAME')
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')

US_PHONE_PATTERN = re.compile(r'^\d{10}$')

# US/Canada carrier email-to-SMS gateway domains
CARRIER_GATEWAYS = {
    'att': 'txt.att.net',
    'tmobile': 'tmomail.net',
    'verizon': 'vtext.com',
    'sprint': 'messaging.sprintpcs.com',
    'boost': 'sms.myboostmobile.com',
    'cricket': 'sms.cricketwireless.net',
    'uscellular': 'email.uscc.net',
    'metro': 'mymetropcs.com',
    'googlefi': 'msg.fi.google.com',
}


def send_sms(to_phone: str, message: str, carrier: str) -> None:
    """Send a text via the carrier's email-to-SMS gateway over SMTP."""
    domain = CARRIER_GATEWAYS[carrier]
    digits = re.sub(r'\D', '', to_phone)[-10:]
    to_address = f"{digits}@{domain}"

    email_msg = MIMEText(message)
    email_msg['From'] = SMTP_USERNAME
    email_msg['To'] = to_address
    email_msg['Subject'] = ''

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(SMTP_USERNAME, [to_address], email_msg.as_string())


def normalize_us_phone(phone: str) -> str:
    """Strip formatting characters (hyphens, spaces, parens) down to bare digits."""
    return re.sub(r'\D', '', phone)


def is_valid_us_phone(phone: str) -> bool:
    """Lightweight US phone check: exactly 10 digits (area code + number), no country code."""
    return bool(US_PHONE_PATTERN.match(phone))


def parse_send_at(raw: str) -> str:
    """Parse an ISO 8601 string and return a normalized ISO string for storage."""
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        raise ValueError("expected format YYYY-MM-DDTHH:MM:SS, e.g. 2026-06-25T09:00:00")
    return parsed.isoformat(timespec='seconds')


RECURRENCE_INTERVALS = {
    'daily': timedelta(days=1),
    'weekly': timedelta(weeks=1),
}


def next_occurrence(send_at_iso: str, recurrence: str) -> str:
    """Advance a reminder's send_at by its recurrence interval."""
    interval = RECURRENCE_INTERVALS[recurrence]
    return (datetime.fromisoformat(send_at_iso) + interval).isoformat(timespec='seconds')
