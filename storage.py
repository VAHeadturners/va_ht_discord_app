import os
from datetime import datetime

from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from google.oauth2 import service_account

SERVICE_ACCOUNT_FILE = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE')
PROJECT_ID = os.getenv('GOOGLE_CLOUD_PROJECT')
SCOPES = ['https://www.googleapis.com/auth/datastore']

COLLECTION = 'sms_reminders'
COUNTER_COLLECTION = 'counters'
COUNTER_DOC = 'sms_reminders'

_client = None


def get_client() -> firestore.Client:
    """Lazily build and cache the Firestore client."""
    global _client
    if _client is None:
        creds = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_FILE, scopes=SCOPES
        )
        _client = firestore.Client(project=PROJECT_ID or creds.project_id, credentials=creds)
    return _client


def init_db():
    """No-op: Firestore is schemaless. Kept so callers don't need to change."""
    pass


def _next_id() -> int:
    """Atomically allocate the next integer reminder id (Firestore has no AUTOINCREMENT)."""
    client = get_client()
    counter_ref = client.collection(COUNTER_COLLECTION).document(COUNTER_DOC)

    @firestore.transactional
    def increment(transaction):
        snapshot = counter_ref.get(transaction=transaction)
        next_id = (snapshot.get('next_id') if snapshot.exists else 0) + 1
        transaction.set(counter_ref, {'next_id': next_id})
        return next_id

    return increment(client.transaction())


def add_reminder(phone: str, carrier: str, message: str, send_at_iso: str, recurrence: str = 'none') -> int:
    """Insert a reminder, return its new row id."""
    client = get_client()
    reminder_id = _next_id()
    client.collection(COLLECTION).document(str(reminder_id)).set({
        'id': reminder_id,
        'phone': phone,
        'carrier': carrier,
        'message': message,
        'send_at': send_at_iso,
        'sent': False,
        'recurrence': recurrence,
        'created_at': datetime.now().isoformat(timespec='seconds'),
    })
    return reminder_id


def get_due_reminders(now_iso: str):
    """Return unsent reminders where send_at <= now_iso."""
    client = get_client()
    docs = (
        client.collection(COLLECTION)
        .where(filter=FieldFilter('sent', '==', False))
        .where(filter=FieldFilter('send_at', '<=', now_iso))
        .stream()
    )
    return [doc.to_dict() for doc in docs]


def get_pending_reminders():
    """Return all unsent reminders, soonest first."""
    client = get_client()
    docs = (
        client.collection(COLLECTION)
        .where(filter=FieldFilter('sent', '==', False))
        .order_by('send_at')
        .stream()
    )
    return [doc.to_dict() for doc in docs]


def get_reminder(reminder_id: int):
    """Return a single reminder by id, or None if it doesn't exist."""
    doc = get_client().collection(COLLECTION).document(str(reminder_id)).get()
    return doc.to_dict() if doc.exists else None


def delete_reminder(reminder_id: int) -> None:
    """Permanently remove a reminder (used to cancel pending or stop recurring ones)."""
    get_client().collection(COLLECTION).document(str(reminder_id)).delete()


def mark_reminder_sent(reminder_id: int) -> None:
    """Set sent=True for the given reminder id."""
    get_client().collection(COLLECTION).document(str(reminder_id)).update({'sent': True})


def reschedule_reminder(reminder_id: int, next_send_at_iso: str) -> None:
    """Push a recurring reminder's send_at forward to its next occurrence; stays unsent."""
    get_client().collection(COLLECTION).document(str(reminder_id)).update({'send_at': next_send_at_iso})
