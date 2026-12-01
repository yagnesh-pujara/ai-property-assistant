"""Book a site visit: validate the buyer's details, then save the request."""
import re
import secrets
import string
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import psycopg

IST = ZoneInfo("Asia/Kolkata")
MAX_DAYS_AHEAD = 60
OPENING, CLOSING = time(10, 0), time(18, 0)  # from viewing-policy.md
SUNDAY = 6  # Monday is 0
PHONE_RE = re.compile(r"[6-9]\d{9}")
ID_ALPHABET = string.ascii_uppercase + string.digits


class BookingError(ValueError):
    """A problem the buyer can fix. The message is safe to show them."""


@dataclass
class BookingResult:
    confirmation_id: str
    listing_id: str
    preferred_at: datetime
    already_existed: bool


def validate_phone(raw: str) -> str:
    """'+91 98765-43210' -> '9876543210'."""
    digits = re.sub(r"[\s\-()]", "", raw)
    if digits.startswith("+91"):
        digits = digits[3:]
    elif len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if not PHONE_RE.fullmatch(digits):
        raise BookingError("Please share a valid 10-digit Indian mobile number.")
    return digits


def validate_datetime(raw: str, now: datetime) -> datetime:
    """Parse an ISO date-time and check it fits the agency's visit policy."""
    try:
        when = datetime.fromisoformat(raw.strip())
    except ValueError:
        raise BookingError("Please give the date and time like 2026-12-15 11:00.") from None
    if when.tzinfo is None:
        when = when.replace(tzinfo=IST)
    when = when.astimezone(IST)
    if when <= now:
        raise BookingError("That time has already passed. Please pick a future date.")
    if when > now + timedelta(days=MAX_DAYS_AHEAD):
        raise BookingError(f"Visits can be booked up to {MAX_DAYS_AHEAD} days ahead.")
    if when.weekday() == SUNDAY:
        raise BookingError("We don't schedule visits on Sundays.")
    if not OPENING <= when.time() <= CLOSING:
        raise BookingError("Visits are between 10:00 am and 6:00 pm.")
    return when


def mask_phone(phone: str) -> str:
    """'9876543210' -> '******3210' (for logs and admin screens)."""
    return "*" * (len(phone) - 4) + phone[-4:]


def new_confirmation_id() -> str:
    return "VW-" + "".join(secrets.choice(ID_ALPHABET) for _ in range(6))


def book_viewing(
    conn: psycopg.Connection,
    listing_id: str,
    buyer_name: str,
    buyer_phone: str,
    preferred_datetime: str,
    now: datetime | None = None,
) -> BookingResult:
    now = now or datetime.now(IST)
    name = buyer_name.strip()
    if not name:
        raise BookingError("Please share your name.")
    phone = validate_phone(buyer_phone)
    when = validate_datetime(preferred_datetime, now)

    exists = conn.execute("SELECT 1 FROM listings WHERE id = %s", (listing_id,)).fetchone()
    if exists is None:
        raise BookingError(f"Listing {listing_id} does not exist.")

    row = conn.execute(
        "INSERT INTO viewings (confirmation_id, listing_id, buyer_name, buyer_phone, preferred_at) "
        "VALUES (%s, %s, %s, %s, %s) "
        "ON CONFLICT (listing_id, buyer_phone, preferred_at) DO NOTHING "
        "RETURNING confirmation_id",
        (new_confirmation_id(), listing_id, name, phone, when),
    ).fetchone()
    conn.commit()
    if row is not None:
        return BookingResult(row[0], listing_id, when, already_existed=False)

    # Same buyer, same flat, same time: return the booking we already have.
    existing = conn.execute(
        "SELECT confirmation_id FROM viewings "
        "WHERE listing_id = %s AND buyer_phone = %s AND preferred_at = %s",
        (listing_id, phone, when),
    ).fetchone()
    return BookingResult(existing[0], listing_id, when, already_existed=True)