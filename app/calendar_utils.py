from datetime import date, datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import holidays

VALDIVIA_TZ = ZoneInfo("America/Santiago")


def local_now():
    return datetime.now(VALDIVIA_TZ).replace(tzinfo=None)


@lru_cache(maxsize=8)
def chile_holidays(year):
    calendar = holidays.country_holidays(
        "CL", subdiv="LR", years=[year], language="es"
    )
    return {holiday_date: str(name) for holiday_date, name in calendar.items()}


def public_holiday(day: date):
    return chile_holidays(day.year).get(day)


def time_to_minutes(value):
    if hasattr(value, "total_seconds"):
        return int(value.total_seconds() // 60)
    return value.hour * 60 + value.minute
