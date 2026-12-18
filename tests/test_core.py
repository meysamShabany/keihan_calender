import datetime

import jdatetime
import pytest

from keihan_calendar.core import (CalendarModel, days_in_month, format_date, parse_date,
                                  resolve_palette, to_english_digits, to_jalali,
                                  to_persian_digits)


def test_digits_round_trip():
    assert to_persian_digits("1405/01/02") == "۱۴۰۵/۰۱/۰۲"
    assert to_english_digits("۱۴۰۵/۰۱/۰۲") == "1405/01/02"
    assert to_english_digits("٤٥") == "45"


def test_days_in_month_and_leap_year():
    assert days_in_month(1404, 1) == 31
    assert days_in_month(1404, 7) == 30
    assert days_in_month(1403, 12) == 30   # 1403 is a leap year
    assert days_in_month(1404, 12) == 29


def test_to_jalali_accepts_many_types():
    j = jdatetime.date(1405, 1, 1)
    assert to_jalali(j) == j
    assert to_jalali(datetime.date(2026, 3, 21)) == j
    assert to_jalali(datetime.datetime(2026, 3, 21, 10, 0)) == j
    assert to_jalali("۱۴۰۵/۱/۱") == j
    assert to_jalali(None) is None


@pytest.mark.parametrize("text", ["1405/01/15", "۱۴۰۵-۰۱-۱۵", "1405.1.15", "1405 1 15"])
def test_parse_date(text):
    assert parse_date(text) == jdatetime.date(1405, 1, 15)


def test_parse_date_rejects_garbage():
    with pytest.raises(ValueError):
        parse_date("hello")


def test_format_date():
    d = jdatetime.datetime(1405, 9, 18, 14, 5)
    assert format_date(d, "%Y/%m/%d %H:%M") == "۱۴۰۵/۰۹/۱۸ ۱۴:۰۵"
    assert format_date(d, "%-d %B %Y", persian_digits=False) == "18 آذر 1405"
    assert format_date(d, "%A") == "چهارشنبه"      # 2026-12-09 is a Wednesday


def test_month_grid_starts_on_saturday_and_marks_flags():
    model = CalendarModel(selected=jdatetime.date(1405, 1, 10), today=jdatetime.date(1405, 1, 5))
    grid = model.month_grid()
    assert len(grid) == 6 and all(len(r) == 7 for r in grid)
    assert all(row[0].date.weekday() == 0 for row in grid)      # column 0 = Saturday
    cells = {c.date: c for row in grid for c in row}
    assert cells[jdatetime.date(1405, 1, 10)].is_selected
    assert cells[jdatetime.date(1405, 1, 5)].is_today
    assert cells[jdatetime.date(1405, 1, 1)].is_holiday          # Nowruz
    assert cells[jdatetime.date(1405, 1, 13)].is_holiday         # Sizdah Bedar
    assert not cells[jdatetime.date(1405, 2, 1)].in_month         # next month shown faded


def test_fridays_are_holidays_and_custom_holidays():
    model = CalendarModel(holidays=[jdatetime.date(1405, 2, 2)])
    friday = jdatetime.date(1405, 1, 7)
    assert friday.weekday() == 6 and model.is_holiday(friday)
    assert model.is_holiday(jdatetime.date(1405, 2, 2))
    assert not model.is_holiday(jdatetime.date(1405, 1, 1))      # defaults replaced


def test_min_max_dates():
    model = CalendarModel(min_date=jdatetime.date(1405, 1, 10), max_date=jdatetime.date(1405, 2, 5))
    assert model.is_disabled(jdatetime.date(1405, 1, 9))
    assert not model.select(jdatetime.date(1405, 3, 1))
    assert model.select(jdatetime.date(1405, 1, 20))
    assert model.is_month_disabled(1405, 3)
    assert not model.is_month_disabled(1405, 2)
    assert model.is_year_disabled(1406)


def test_navigation_wraps_years():
    model = CalendarModel(selected=jdatetime.date(1405, 12, 1))
    model.shift_month(1)
    assert (model.year, model.month) == (1406, 1)
    model.shift_month(-2)
    assert (model.year, model.month) == (1405, 11)
    model.set_view("years")
    model.shift(1)
    assert model.year == 1417
    assert model.years_block() == list(range(1416, 1428))


def test_palette_accent_override():
    p = resolve_palette("dark", accent="#10B981")
    assert p["accent"] == "#10B981"
    assert p["accent_soft"] != resolve_palette("dark")["accent_soft"]
    with pytest.raises(ValueError):
        resolve_palette("nope")
