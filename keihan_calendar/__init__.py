"""Keihan Calendar — a modern Jalali (Shamsi) date picker for tkinter and
CustomTkinter.

    from keihan_calendar import JalaliDateEntry              # tkinter
    from keihan_calendar import CTkJalaliDateEntry           # customtkinter
"""
from .core import (FIXED_HOLIDAYS, MONTH_NAMES, THEMES, WEEKDAY_NAMES, WEEKDAY_SHORT,
                   CalendarModel, format_date, parse_date, resolve_palette,
                   to_english_digits, to_jalali, to_persian_digits)
from .tk_widgets import JalaliCalendar, JalaliDateEntry

__version__ = "2.0.0"

__all__ = [
    "JalaliCalendar", "JalaliDateEntry", "CTkJalaliCalendar", "CTkJalaliDateEntry",
    "CalendarModel", "THEMES", "FIXED_HOLIDAYS", "MONTH_NAMES", "WEEKDAY_NAMES",
    "WEEKDAY_SHORT", "format_date", "parse_date", "resolve_palette", "to_jalali",
    "to_persian_digits", "to_english_digits",
]


def __getattr__(name):
    # customtkinter is optional: import its widgets only when asked for
    if name in ("CTkJalaliCalendar", "CTkJalaliDateEntry"):
        from . import ctk_widgets
        return getattr(ctk_widgets, name)
    raise AttributeError(f"module 'keihan_calendar' has no attribute {name!r}")
