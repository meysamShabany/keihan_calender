"""Toolkit-independent logic of the Keihan Jalali calendar.

Nothing in this module draws anything: it holds the calendar state, the
Persian names and digits, the colour themes and the small helpers that both
the tkinter and the CustomTkinter widgets share.
"""
from __future__ import annotations

import datetime as _dt
import re
import sys
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Tuple, Union

import jdatetime

__all__ = [
    "MONTH_NAMES", "WEEKDAY_NAMES", "WEEKDAY_SHORT", "FIXED_HOLIDAYS",
    "THEMES", "resolve_palette", "to_persian_digits", "to_english_digits",
    "to_jalali", "parse_date", "format_date", "days_in_month",
    "DayCell", "CalendarModel", "RtlText", "pick_font_family",
]

DateLike = Union[jdatetime.date, jdatetime.datetime, _dt.date, _dt.datetime, str, None]

# --------------------------------------------------------------------------- names
MONTH_NAMES: Tuple[str, ...] = (
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
)
WEEKDAY_NAMES: Tuple[str, ...] = (
    "شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه",
)
WEEKDAY_SHORT: Tuple[str, ...] = ("ش", "ی", "د", "س", "چ", "پ", "ج")

#: Official Iranian holidays that fall on a fixed solar date, as (month, day).
#: Lunar holidays move every year, pass them yourself through ``holidays=``.
FIXED_HOLIDAYS = frozenset({
    (1, 1), (1, 2), (1, 3), (1, 4),   # Nowruz
    (1, 12), (1, 13),                 # Islamic Republic day, Sizdah Bedar
    (3, 14), (3, 15),
    (11, 22),
    (12, 29),                         # Oil nationalisation day
})

# --------------------------------------------------------------------------- digits
_FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
_AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"
_TO_FA = str.maketrans("0123456789", _FA_DIGITS)
_TO_EN = str.maketrans(_FA_DIGITS + _AR_DIGITS, "0123456789" * 2)


def to_persian_digits(value) -> str:
    """``"1405/01/02"`` -> ``"۱۴۰۵/۰۱/۰۲"``"""
    return str(value).translate(_TO_FA)


def to_english_digits(value) -> str:
    """``"۱۴۰۵/۰۱/۰۲"`` -> ``"1405/01/02"`` (Arabic-Indic digits too)."""
    return str(value).translate(_TO_EN)


# --------------------------------------------------------------------------- dates
def days_in_month(year: int, month: int) -> int:
    if month <= 6:
        return 31
    if month <= 11:
        return 30
    return 30 if jdatetime.date(year, 1, 1).isleap() else 29


def to_jalali(value: DateLike) -> Optional[jdatetime.date]:
    """Turn any date-ish value into a ``jdatetime.date`` (or ``None``).

    Gregorian ``datetime.date`` objects are converted, strings are parsed
    with :func:`parse_date`.
    """
    if value is None or value == "":
        return None
    if isinstance(value, jdatetime.datetime):
        return value.date()
    if isinstance(value, jdatetime.date):
        return value
    if isinstance(value, _dt.datetime):
        return jdatetime.date.fromgregorian(date=value.date())
    if isinstance(value, _dt.date):
        return jdatetime.date.fromgregorian(date=value)
    if isinstance(value, str):
        return parse_date(value)
    raise TypeError(f"cannot use {value!r} as a Jalali date")


_DATE_RE = re.compile(r"^\s*(\d{3,4})\s*[/\-.\s]\s*(\d{1,2})\s*[/\-.\s]\s*(\d{1,2})")


def parse_date(text: str) -> jdatetime.date:
    """Parse ``1405/1/2``, ``۱۴۰۵-۰۱-۰۲`` or ``1405.01.02`` into a date."""
    match = _DATE_RE.match(to_english_digits(text))
    if not match:
        raise ValueError(f"not a Jalali date: {text!r}")
    year, month, day = (int(g) for g in match.groups())
    return jdatetime.date(year, month, day)


def format_date(value, fmt: str = "%Y/%m/%d", persian_digits: bool = True) -> str:
    """Format a Jalali date/datetime with Persian month and weekday names.

    Supported codes: ``%Y %y %m %d %-m %-d %B %A %H %M %S %%``.
    """
    if value is None:
        return ""
    hour = getattr(value, "hour", 0)
    minute = getattr(value, "minute", 0)
    second = getattr(value, "second", 0)
    codes = {
        "Y": f"{value.year:04d}", "y": f"{value.year % 100:02d}",
        "m": f"{value.month:02d}", "-m": str(value.month),
        "d": f"{value.day:02d}", "-d": str(value.day),
        "B": MONTH_NAMES[value.month - 1], "A": WEEKDAY_NAMES[value.weekday()],
        "H": f"{hour:02d}", "M": f"{minute:02d}", "S": f"{second:02d}", "%": "%",
    }
    text = re.sub(r"%(-?[a-zA-Z%])", lambda m: codes.get(m.group(1), m.group(0)), fmt)
    return to_persian_digits(text) if persian_digits else text


# --------------------------------------------------------------------------- themes
THEMES: Dict[str, Dict[str, str]] = {
    "light": {
        "bg": "#FFFFFF", "surface": "#F3F5FA", "hover": "#EBEFF8",
        "border": "#E1E6EF", "text": "#1A2033", "muted": "#7B849C",
        "faded": "#C3C9D6", "disabled": "#D3D8E2",
        "accent": "#3D63F5", "accent_hover": "#2E52DD", "on_accent": "#FFFFFF",
        "accent_soft": "#E8EDFF", "holiday": "#E5484D",
    },
    "dark": {
        "bg": "#141A28", "surface": "#1B2335", "hover": "#252F45",
        "border": "#2A3450", "text": "#E7EBF5", "muted": "#8A93AA",
        "faded": "#434C66", "disabled": "#343D55",
        "accent": "#5B7CFA", "accent_hover": "#7190FF", "on_accent": "#FFFFFF",
        "accent_soft": "#222F57", "holiday": "#FF6B78",
    },
    # the original look of the project, refreshed: deep space navy + sky blue
    "keihan": {
        "bg": "#070B1F", "surface": "#0E1633", "hover": "#16224A",
        "border": "#1C2A5A", "text": "#E0F2FE", "muted": "#7FA3C7",
        "faded": "#2D3D6B", "disabled": "#24315A",
        "accent": "#38BDF8", "accent_hover": "#5ECBFA", "on_accent": "#04111F",
        "accent_soft": "#0D3352", "holiday": "#FB7185",
    },
}


def _hex_to_rgb(color: str) -> Tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def _mix(c1: str, c2: str, amount: float) -> str:
    """Mix ``amount`` of ``c2`` into ``c1`` (both ``#RRGGBB``)."""
    a, b = _hex_to_rgb(c1), _hex_to_rgb(c2)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def resolve_palette(theme: Union[str, Dict[str, str]] = "light",
                    accent: Optional[str] = None) -> Dict[str, str]:
    """Return a complete colour dict for ``theme`` with an optional accent.

    ``theme`` is a name from :data:`THEMES` or a dict that overrides some
    keys of the light theme.
    """
    if isinstance(theme, dict):
        base = dict(THEMES["dark" if theme.get("dark") else "light"])
        base.update({k: v for k, v in theme.items() if k != "dark"})
    else:
        if theme not in THEMES:
            raise ValueError(f"unknown theme {theme!r}; use one of {sorted(THEMES)}")
        base = dict(THEMES[theme])
    if accent:
        dark_bg = sum(_hex_to_rgb(base["bg"])) < 382
        base["accent"] = accent
        base["accent_hover"] = _mix(accent, "#FFFFFF" if dark_bg else "#000000", 0.12)
        base["accent_soft"] = _mix(base["bg"], accent, 0.22 if dark_bg else 0.12)
        r, g, b = _hex_to_rgb(accent)
        base["on_accent"] = "#FFFFFF" if (0.299 * r + 0.587 * g + 0.114 * b) < 170 else "#0B1020"
    return base


# --------------------------------------------------------------------------- model
@dataclass(frozen=True)
class DayCell:
    date: jdatetime.date
    in_month: bool
    is_today: bool
    is_selected: bool
    is_holiday: bool
    is_disabled: bool

    @property
    def text(self) -> str:
        return to_persian_digits(self.date.day)


HolidaySpec = Union[Iterable, Callable[[jdatetime.date], bool], None]


class CalendarModel:
    """State of one calendar: shown month, view, selection and limits.

    Columns of :meth:`month_grid` are in logical order (index 0 = Saturday);
    the widgets draw index 0 on the right because Persian reads right to left.
    """

    VIEWS = ("days", "months", "years")

    def __init__(self, selected: DateLike = None, min_date: DateLike = None,
                 max_date: DateLike = None, holidays: HolidaySpec = FIXED_HOLIDAYS,
                 weekend: Iterable[int] = (6,), today: DateLike = None):
        self.today = to_jalali(today) or jdatetime.date.today()
        self.min_date = to_jalali(min_date)
        self.max_date = to_jalali(max_date)
        self.weekend = frozenset(weekend)
        self.set_holidays(holidays)
        self.selected: Optional[jdatetime.date] = None
        self.view = "days"
        anchor = self.today
        if self.min_date and anchor < self.min_date:
            anchor = self.min_date
        if self.max_date and anchor > self.max_date:
            anchor = self.max_date
        self.year, self.month = anchor.year, anchor.month
        if selected is not None:
            self.select(selected, force=True)

    # -- holidays ----------------------------------------------------------
    def set_holidays(self, holidays: HolidaySpec) -> None:
        self._holiday_fn: Optional[Callable] = None
        self._holiday_md = set()
        self._holiday_dates = set()
        if holidays is None:
            return
        if callable(holidays):
            self._holiday_fn = holidays
            return
        for item in holidays:
            if isinstance(item, tuple):
                self._holiday_md.add((int(item[0]), int(item[1])))
            else:
                self._holiday_dates.add(to_jalali(item))

    def is_holiday(self, d: jdatetime.date) -> bool:
        if d.weekday() in self.weekend:
            return True
        if (d.month, d.day) in self._holiday_md or d in self._holiday_dates:
            return True
        return bool(self._holiday_fn and self._holiday_fn(d))

    # -- limits ------------------------------------------------------------
    def is_disabled(self, d: jdatetime.date) -> bool:
        return bool((self.min_date and d < self.min_date) or
                    (self.max_date and d > self.max_date))

    def is_month_disabled(self, year: int, month: int) -> bool:
        first = jdatetime.date(year, month, 1)
        last = jdatetime.date(year, month, days_in_month(year, month))
        return bool((self.min_date and last < self.min_date) or
                    (self.max_date and first > self.max_date))

    def is_year_disabled(self, year: int) -> bool:
        return bool((self.min_date and year < self.min_date.year) or
                    (self.max_date and year > self.max_date.year))

    # -- navigation --------------------------------------------------------
    def shift_month(self, delta: int) -> None:
        index = self.year * 12 + (self.month - 1) + delta
        self.year, self.month = divmod(index, 12)
        self.month += 1

    def shift_year(self, delta: int) -> None:
        self.year += delta

    def show(self, year: int, month: int) -> None:
        self.year, self.month = int(year), int(month)

    def set_view(self, view: str) -> None:
        if view not in self.VIEWS:
            raise ValueError(view)
        self.view = view

    def go_today(self) -> None:
        self.year, self.month, self.view = self.today.year, self.today.month, "days"

    def years_block(self) -> List[int]:
        start = self.year - (self.year % 12)
        return list(range(start, start + 12))

    # -- selection ---------------------------------------------------------
    def select(self, value: DateLike, force: bool = False) -> bool:
        d = to_jalali(value)
        if d is None:
            self.selected = None
            return True
        if self.is_disabled(d) and not force:
            return False
        self.selected = d
        self.year, self.month = d.year, d.month
        return True

    # -- data for the widgets ----------------------------------------------
    def title(self) -> str:
        if self.view == "days":
            return f"{MONTH_NAMES[self.month - 1]} {to_persian_digits(self.year)}"
        if self.view == "months":
            return to_persian_digits(self.year)
        block = self.years_block()
        return f"{to_persian_digits(block[0])} تا {to_persian_digits(block[-1])}"

    def month_grid(self) -> List[List[DayCell]]:
        first = jdatetime.date(self.year, self.month, 1)
        start = first - _dt.timedelta(days=first.weekday())
        rows: List[List[DayCell]] = []
        for r in range(6):
            row = []
            for c in range(7):
                d = start + _dt.timedelta(days=r * 7 + c)
                row.append(DayCell(
                    date=d, in_month=(d.month == self.month),
                    is_today=(d == self.today), is_selected=(d == self.selected),
                    is_holiday=self.is_holiday(d), is_disabled=self.is_disabled(d),
                ))
            rows.append(row)
        return rows

    def shift(self, delta: int) -> None:
        """Arrow buttons: move by one page of the current view."""
        if self.view == "days":
            self.shift_month(delta)
        elif self.view == "months":
            self.shift_year(delta)
        else:
            self.shift_year(12 * delta)


# --------------------------------------------------------------------------- text
class RtlText:
    """Fix Persian text for Tk builds that do not shape Arabic script.

    Tk 8.6 on Linux/X11 draws Persian letters unjoined and left to right.
    When ``arabic-reshaper`` and ``python-bidi`` are installed this helper
    reshapes the text there; on Windows and macOS Tk shapes text itself, so
    it does nothing.  ``enabled`` forces it on or off.
    """

    def __init__(self, enabled: Optional[bool] = None, widget=None):
        if enabled is None:
            try:
                system = widget.tk.call("tk", "windowingsystem") if widget else None
            except Exception:  # pragma: no cover - no display
                system = None
            enabled = system == "x11" if system else sys.platform.startswith("linux")
        self.enabled = False
        if enabled:
            try:
                import arabic_reshaper  # noqa: F401
                from bidi.algorithm import get_display  # noqa: F401
            except ImportError:
                return
            self._reshape = arabic_reshaper.reshape
            self._display = get_display
            self.enabled = True

    def __call__(self, text: str) -> str:
        if not self.enabled or not text:
            return text
        return self._display(self._reshape(text))


PREFERRED_FONTS = ("Vazirmatn", "Vazir", "IRANSansX", "IRANSans", "Shabnam",
                   "Sahel", "Segoe UI", "Tahoma", "DejaVu Sans")
_font_cache: Dict[str, str] = {}


def pick_font_family(widget, preferred: Optional[str] = None) -> str:
    """First installed family of ``preferred`` + :data:`PREFERRED_FONTS`."""
    if preferred:
        return preferred
    if "auto" in _font_cache:
        return _font_cache["auto"]
    from tkinter import font as tkfont
    families = set(tkfont.families(widget))
    for name in PREFERRED_FONTS:
        if name in families:
            _font_cache["auto"] = name
            return name
    _font_cache["auto"] = "TkDefaultFont"
    return "TkDefaultFont"
