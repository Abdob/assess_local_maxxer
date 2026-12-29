"""Five-field cron expressions."""
from datetime import timedelta

FIELDS = (("minute", 0, 59), ("hour", 0, 23), ("day of month", 1, 31), ("month", 1, 12), ("day of week", 0, 7))


def _parse_field(text, name, low, high):
    values = set()
    for part in text.split(","):
        span, _, step = part.partition("/")
        step = int(step) if step else 1
        if span == "*":
            first, last = low, high
        elif "-" in span:
            first, last = (int(x) for x in span.split("-"))
        else:
            first = last = int(span)
        if step < 1 or not low <= first <= last <= high:
            raise ValueError(f"bad {name} field: {text!r}")
        values.update(range(first, last, step) if last > first else [first])
    return values


class Cron:
    def __init__(self, expression):
        parts = expression.split()
        if len(parts) != 5:
            raise ValueError("a cron expression has five fields")
        minutes, hours, days, months, weekdays = (
            _parse_field(text, *field) for text, field in zip(parts, FIELDS))
        self.minutes, self.hours, self.days, self.months = minutes, hours, days, months
        self.weekdays = {d % 7 for d in weekdays}
        self.any_day = parts[2] == "*"
        self.any_weekday = parts[4] == "*"

    def _day_matches(self, t):
        day = t.day in self.days
        weekday = t.weekday() in self.weekdays
        if self.any_day:
            return self.any_weekday or weekday
        if self.any_weekday:
            return day
        return day and weekday

    def next_after(self, t):
        t = t.replace(second=0, microsecond=0) + timedelta(minutes=1)
        limit = t + timedelta(days=5 * 366)
        while t < limit:
            if t.month not in self.months:
                t = (t.replace(day=1, hour=0, minute=0) + timedelta(days=32)).replace(day=1)
            elif not self._day_matches(t):
                t = t.replace(hour=0, minute=0) + timedelta(days=1)
            elif t.hour not in self.hours:
                t += timedelta(hours=1)
            elif t.minute not in self.minutes:
                t += timedelta(minutes=1)
            else:
                return t
        raise ValueError("the expression never matches")
