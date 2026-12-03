"""Regulatory clocks. All arithmetic is done on tz-aware datetimes; display in IST and UTC.

CERT-In: 6 h from noticing the incident (CERT-In Directions 28 Apr 2022, direction (i)).
DPDP:    72 h from becoming aware of the breach for the detailed Board report (DPDP Rules 2025, r.7(2)(b)).
A naive timestamp is interpreted as IST (the project's canonical zone).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30), "IST")
UTC = timezone.utc


def parse_ts(ts: str | datetime) -> datetime:
    dt = ts if isinstance(ts, datetime) else datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    return dt.replace(tzinfo=IST) if dt.tzinfo is None else dt


def fmt(dt: datetime, tz: timezone = IST) -> str:
    d = dt.astimezone(tz)
    return d.strftime("%Y-%m-%d %H:%M:%S ") + ("IST" if tz is IST else "UTC")


@dataclass(frozen=True)
class Clock:
    label: str
    start: datetime
    hours: int

    @property
    def deadline(self) -> datetime:
        return self.start + timedelta(hours=self.hours)

    def remaining(self, now: str | datetime | None = None) -> timedelta:
        n = parse_ts(now) if now is not None else datetime.now(UTC)
        return self.deadline - n

    def remaining_str(self, now: str | datetime | None = None) -> str:
        r = self.remaining(now)
        secs = int(abs(r.total_seconds()))
        hms = f"{secs // 3600:02d}:{secs % 3600 // 60:02d}:{secs % 60:02d}"
        return f"{hms} left" if r.total_seconds() >= 0 else f"{hms} OVERDUE"

    def as_dict(self, now: str | datetime | None = None) -> dict:
        return {
            "label": self.label,
            "hours": self.hours,
            "start_ist": fmt(self.start), "start_utc": fmt(self.start, UTC),
            "deadline_ist": fmt(self.deadline), "deadline_utc": fmt(self.deadline, UTC),
            "deadline_iso": self.deadline.isoformat(),
            "remaining_seconds": int(self.remaining(now).total_seconds()),
            "remaining": self.remaining_str(now),
        }


def certin_clock(detected_at: str | datetime) -> Clock:
    return Clock("CERT-In 6h", parse_ts(detected_at), 6)


def dpdp_clock(aware_at: str | datetime) -> Clock:
    return Clock("DPDP Board detailed report 72h", parse_ts(aware_at), 72)
