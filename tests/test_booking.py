import re
from datetime import datetime

import pytest

from app.booking import (
    IST,
    BookingError,
    book_viewing,
    mask_phone,
    validate_datetime,
    validate_phone,
)

# A fixed "now" (Tuesday 1 Dec 2026, noon) so tests give the same result every day.
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=IST)
VALID_SLOT = "2026-12-03T11:00"  # Thursday 11 am


# ---------- phone ----------

@pytest.mark.parametrize("raw", ["+91 98765 43210", "098765-43210", "919876543210", "9876543210"])
def test_phone_normalises(raw):
    assert validate_phone(raw) == "9876543210"


@pytest.mark.parametrize("raw", ["98765", "5876543210", "98765abcde", ""])
def test_phone_rejects_invalid(raw):
    with pytest.raises(BookingError):
        validate_phone(raw)


def test_mask_phone():
    assert mask_phone("9876543210") == "******3210"


# ---------- date and time ----------

def test_datetime_accepts_valid_slot():
    assert validate_datetime(VALID_SLOT, NOW) == datetime(2026, 12, 3, 11, 0, tzinfo=IST)


def test_datetime_accepts_space_separator():
    assert validate_datetime("2026-12-03 11:00", NOW).hour == 11


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ("2026-11-30T11:00", "passed"),     # in the past
        ("2027-03-01T11:00", "60 days"),    # too far ahead
        ("2026-12-06T11:00", "Sundays"),    # Sunday
        ("2026-12-03T08:00", "10:00"),      # before opening
        ("next friday", "like"),            # not a date at all
    ],
)
def test_datetime_rejects(raw, message):
    with pytest.raises(BookingError, match=message):
        validate_datetime(raw, NOW)


# ---------- booking (database) ----------

def add_listing(conn, listing_id="PL-001"):
    conn.execute(
        "INSERT INTO listings (id, title, locality, price_inr, bhk) VALUES (%s, %s, %s, %s, %s)",
        (listing_id, "2 BHK Apartment in Baner", "Baner", 12_800_000, 2),
    )
    conn.commit()


@pytest.mark.integration
def test_book_viewing_creates_row(db_conn):
    add_listing(db_conn)
    result = book_viewing(db_conn, "PL-001", "Asha", "+91 98765 43210", VALID_SLOT, now=NOW)

    assert re.fullmatch(r"VW-[A-Z0-9]{6}", result.confirmation_id)
    assert result.already_existed is False
    phone = db_conn.execute("SELECT buyer_phone FROM viewings").fetchone()[0]
    assert phone == "9876543210"  # stored normalised


@pytest.mark.integration
def test_duplicate_booking_returns_same_id(db_conn):
    add_listing(db_conn)
    first = book_viewing(db_conn, "PL-001", "Asha", "9876543210", VALID_SLOT, now=NOW)
    second = book_viewing(db_conn, "PL-001", "Asha", "098765-43210", VALID_SLOT, now=NOW)

    assert second.confirmation_id == first.confirmation_id
    assert second.already_existed is True
    assert db_conn.execute("SELECT count(*) FROM viewings").fetchone()[0] == 1


@pytest.mark.integration
def test_book_viewing_unknown_listing_raises(db_conn):
    with pytest.raises(BookingError, match="does not exist"):
        book_viewing(db_conn, "PL-999", "Asha", "9876543210", VALID_SLOT, now=NOW)


@pytest.mark.integration
def test_invalid_input_saves_nothing(db_conn):
    add_listing(db_conn)
    with pytest.raises(BookingError):
        book_viewing(db_conn, "PL-001", "Asha", "12345", VALID_SLOT, now=NOW)
    assert db_conn.execute("SELECT count(*) FROM viewings").fetchone()[0] == 0