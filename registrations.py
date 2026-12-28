import csv
from collections import defaultdict
from datetime import datetime, timedelta


def normalize_email(raw: str) -> str:
    return (raw or "").strip().lower()


def parse_ts(raw: str) -> datetime:
    return datetime.fromisoformat(raw.strip())


def load_registrations(path: str) -> set[str]:
    registered = set()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            email = normalize_email(row["email"])
            if email:
                registered.add(email)
    return registered


def load_sessions(path: str) -> dict[str, tuple[datetime, datetime]]:
    windows: dict[str, tuple[datetime, datetime]] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            session = row["session"].strip()
            start = parse_ts(row["start"])
            windows[session] = (start - timedelta(minutes=15), start + timedelta(minutes=10))
    return windows


def evaluate_event(reg_path: str, sessions_path: str, checkins_path: str):
    registered_emails = load_registrations(reg_path)
    windows = load_sessions(sessions_path)

    unregistered_checkin_rows = 0
    attended_by_user: dict[str, set[str]] = defaultdict(set)
    attendees_by_session: dict[str, set[str]] = {s: set() for s in windows}

    with open(checkins_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            email = normalize_email(row["email"])
            session = row["session"].strip()
            checkin_at = parse_ts(row["checked_in_at"])

            if email not in registered_emails:
                unregistered_checkin_rows += 1
                continue

            if session not in windows:
                continue

            earliest, latest = windows[session]
            if earliest <= checkin_at <= latest:
                attended_by_user[email].add(session)
                attendees_by_session[session].add(email)

    unique_registered_count = len(registered_emails)

    max_attendance = max((len(users) for users in attendees_by_session.values()), default=0)
    top_sessions = sorted(
        session for session, users in attendees_by_session.items() if len(users) == max_attendance
    )

    certificate_earners = [
        email for email, sessions in attended_by_user.items() if len(sessions) >= 4
    ]

    return {
        "q1_unique_registered": unique_registered_count,
        "q1_unregistered_checkins": unregistered_checkin_rows,
        "q2_top_sessions": top_sessions,
        "q2_highest_attendance": max_attendance,
        "q3_certificate_count": len(certificate_earners),
        "attended_by_user": dict(attended_by_user),
        "certificate_earners": sorted(certificate_earners),
    }


if __name__ == "__main__":
    summary = evaluate_event("registrations.csv", "sessions.csv", "checkins.csv")
    print(f"1. Unique registered people: {summary['q1_unique_registered']}")
    print(f"   Check-in rows from unregistered people: {summary['q1_unregistered_checkins']}")
    print(f"2. Highest attendance session(s): {summary['q2_top_sessions']} ({summary['q2_highest_attendance']})")
    print(f"3. People who earned a certificate: {summary['q3_certificate_count']}")