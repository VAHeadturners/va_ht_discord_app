import sqlite3
import os
from datetime import datetime

DB_PATH = os.getenv('DB_PATH', 'bot_data.db')


def get_connection():
    """Open a new sqlite3 connection (caller responsible for closing)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist. Call once at startup."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sms_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT NOT NULL,
            carrier TEXT NOT NULL,
            message TEXT NOT NULL,
            send_at TEXT NOT NULL,
            sent INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    existing_columns = {row[1] for row in conn.execute("PRAGMA table_info(sms_reminders)")}
    if 'carrier' not in existing_columns:
        conn.execute("ALTER TABLE sms_reminders ADD COLUMN carrier TEXT NOT NULL DEFAULT ''")
    if 'recurrence' not in existing_columns:
        conn.execute("ALTER TABLE sms_reminders ADD COLUMN recurrence TEXT NOT NULL DEFAULT 'none'")
    conn.commit()
    conn.close()


def add_reminder(phone: str, carrier: str, message: str, send_at_iso: str, recurrence: str = 'none') -> int:
    """Insert a reminder, return its new row id."""
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO sms_reminders (phone, carrier, message, send_at, recurrence, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (phone, carrier, message, send_at_iso, recurrence, datetime.now().isoformat(timespec='seconds')),
    )
    conn.commit()
    reminder_id = cursor.lastrowid
    conn.close()
    return reminder_id


def get_due_reminders(now_iso: str):
    """Return unsent reminders where send_at <= now_iso."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM sms_reminders WHERE sent = 0 AND send_at <= ?",
        (now_iso,),
    ).fetchall()
    conn.close()
    return rows


def get_pending_reminders():
    """Return all unsent reminders, soonest first."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM sms_reminders WHERE sent = 0 ORDER BY send_at ASC"
    ).fetchall()
    conn.close()
    return rows


def get_reminder(reminder_id: int):
    """Return a single reminder by id, or None if it doesn't exist."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM sms_reminders WHERE id = ?", (reminder_id,)).fetchone()
    conn.close()
    return row


def delete_reminder(reminder_id: int) -> None:
    """Permanently remove a reminder (used to cancel pending or stop recurring ones)."""
    conn = get_connection()
    conn.execute("DELETE FROM sms_reminders WHERE id = ?", (reminder_id,))
    conn.commit()
    conn.close()


def mark_reminder_sent(reminder_id: int) -> None:
    """Set sent=1 for the given reminder id."""
    conn = get_connection()
    conn.execute("UPDATE sms_reminders SET sent = 1 WHERE id = ?", (reminder_id,))
    conn.commit()
    conn.close()


def reschedule_reminder(reminder_id: int, next_send_at_iso: str) -> None:
    """Push a recurring reminder's send_at forward to its next occurrence; stays unsent."""
    conn = get_connection()
    conn.execute("UPDATE sms_reminders SET send_at = ? WHERE id = ?", (next_send_at_iso, reminder_id))
    conn.commit()
    conn.close()
