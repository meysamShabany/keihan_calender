"""Plain tkinter widgets: :class:`JalaliCalendar` and :class:`JalaliDateEntry`.

Everything is drawn on one ``tk.Canvas`` so the calendar gets rounded
cells, hover effects and the same look on every platform and ttk theme.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from typing import Callable, Optional

import jdatetime

from ._popup import IS_WINDOWS, TRANSPARENT_KEY, OutsideClickCloser, place_below
from .core import (FIXED_HOLIDAYS, MONTH_NAMES, WEEKDAY_SHORT, CalendarModel,
                   RtlText, _mix, format_date, pick_font_family, resolve_palette,
                   to_jalali, to_persian_digits)

__all__ = ["JalaliCalendar", "JalaliDateEntry"]


def _parent_bg(widget, fallback: str) -> str:
    try:
        return widget.cget("bg")
    except Exception:
        try:
            from tkinter import ttk
            return ttk.Style(widget).lookup("TFrame", "background") or fallback
        except Exception:
            return fallback


class JalaliCalendar(tk.Frame):
    """An embeddable Jalali (Shamsi) month calendar.

    ``command(value)`` is called when the user picks a day (or presses the
    confirm button when ``require_confirm=True``).  ``value`` is a
    ``jdatetime.date``, or a ``jdatetime.datetime`` when ``show_time=True``.
    The virtual event ``<<DateSelected>>`` is generated at the same time.
    """

    def __init__(self, master=None, *, date=None, command: Optional[Callable] = None,
                 theme="light", accent: Optional[str] = None,
                 font_family: Optional[str] = None, font_size: int = 11,
                 cell_size: int = 40, min_date=None, max_date=None,
                 holidays=FIXED_HOLIDAYS, weekend=(6,),
                 show_adjacent_days: bool = True, show_today_button: bool = True,
                 show_time: bool = False, time=(None, None), minute_step: int = 5,
                 require_confirm: bool = False, confirm_text: str = "تأیید",
                 today_text: str = "امروز", rtl_fix: Optional[bool] = None,
                 card: bool = False, card_radius: int = 14, outer_bg: Optional[str] = None,
                 **kwargs):
        self.palette = resolve_palette(theme, accent)
        self._outer_bg = outer_bg or self.palette["bg"]
        kwargs.setdefault("bg", self._outer_bg)
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(master, **kwargs)

        self.command = command
        self.model = CalendarModel(date, min_date, max_date, holidays, weekend)
        self.show_adjacent_days = show_adjacent_days
        self.show_today_button = show_today_button
        self.show_time = show_time
        self.require_confirm = require_confirm
        self.minute_step = max(1, int(minute_step))
        self.confirm_text, self.today_text = confirm_text, today_text
        self._card, self._card_radius = card, card_radius
        now = jdatetime.datetime.now()
        hour, minute = time
        if isinstance(date, (jdatetime.datetime,)) or hasattr(date, "hour"):
            hour, minute = date.hour, date.minute
        self._hour = now.hour if hour is None else int(hour)
        self._minute = 0 if minute is None else int(minute)
        self._t = RtlText(rtl_fix, self)

        family = pick_font_family(self, font_family)
        s = cell_size / 40
        self._s = s
        self._f_title = tkfont.Font(self, family=family, size=font_size + 2, weight="bold")
        self._f_day = tkfont.Font(self, family=family, size=font_size)
        self._f_day_b = tkfont.Font(self, family=family, size=font_size, weight="bold")
        self._f_small = tkfont.Font(self, family=family, size=max(8, font_size - 2))
        self._f_btn = tkfont.Font(self, family=family, size=max(8, font_size - 1), weight="bold")

        self._cell = cell_size
        self._pad = round(14 * s)
        self._header_h = round(46 * s)
        self._week_h = round(30 * s)
        self._time_h = round(48 * s) if show_time else 0
        self._footer_h = round(52 * s) if (show_today_button or require_confirm) else round(6 * s)
        self._W = self._pad * 2 + 7 * cell_size
        self._H = (self._pad + self._header_h + self._week_h + 6 * cell_size
                   + self._time_h + self._footer_h + round(4 * s))

        self.canvas = tk.Canvas(self, width=self._W, height=self._H, bd=0,
                                highlightthickness=0, bg=self._outer_bg, takefocus=1)
        self.canvas.pack()
        self._hits = []
        self._hover = None
        c = self.canvas
        c.bind("<Motion>", self._on_motion)
        c.bind("<Leave>", self._on_leave)
        c.bind("<Button-1>", self._on_click)
        c.bind("<MouseWheel>", self._on_wheel)
        c.bind("<Button-4>", lambda e: self._on_wheel(e, 1))
        c.bind("<Button-5>", lambda e: self._on_wheel(e, -1))
        for key, fn in (("<Left>", lambda: self._move(1)), ("<Right>", lambda: self._move(-1)),
                        ("<Up>", lambda: self._move(-7)), ("<Down>", lambda: self._move(7)),
                        ("<Prior>", lambda: self._nav(-1)), ("<Next>", lambda: self._nav(1)),
                        ("<Home>", self._today), ("<Return>", self._confirm),
                        ("<KP_Enter>", self._confirm)):
            c.bind(key, lambda e, f=fn: (f(), "break")[1])
        self._render()

    # ================================================================ public API
    def get_date(self) -> Optional[jdatetime.date]:
        return self.model.selected

    def get_datetime(self) -> Optional[jdatetime.datetime]:
        d = self.model.selected
        if d is None:
            return None
        return jdatetime.datetime(d.year, d.month, d.day, self._hour, self._minute)

    def get(self):
        """The selected value: a date, or a datetime when ``show_time``."""
        return self.get_datetime() if self.show_time else self.get_date()

    @property
    def selected(self):
        return self.get()

    def set_date(self, value) -> None:
        """Select ``value`` (Jalali or Gregorian date/datetime, string, None)."""
        if hasattr(value, "hour"):
            self._hour, self._minute = value.hour, value.minute
        self.model.select(value, force=True)
        if value is None:
            self.model.go_today()
        self.model.view = "days"
        self._render()

    def set_time(self, hour: int, minute: int) -> None:
        self._hour, self._minute = int(hour) % 24, int(minute) % 60
        self._render()

    def show_month(self, year: int, month: int) -> None:
        self.model.show(year, month)
        self.model.view = "days"
        self._render()

    def set_theme(self, theme="light", accent: Optional[str] = None) -> None:
        self.palette = resolve_palette(theme, accent)
        if not self._card:
            self._outer_bg = self.palette["bg"]
            self.configure(bg=self._outer_bg)
            self.canvas.configure(bg=self._outer_bg)
        self._render()

    # ================================================================ drawing
    def _rrect(self, x1, y1, x2, y2, r, **kw):
        r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
        pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
               x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
               x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
               x1, y1 + r, x1, y1]
        kw.setdefault("outline", "")
        return self.canvas.create_polygon(pts, smooth=True, **kw)

    def _chevron(self, cx, cy, direction, size, color, width=2.0):
        s = size
        if direction == "left":
            pts = (cx + s / 2, cy - s, cx - s / 2, cy, cx + s / 2, cy + s)
        elif direction == "right":
            pts = (cx - s / 2, cy - s, cx + s / 2, cy, cx - s / 2, cy + s)
        elif direction == "up":
            pts = (cx - s, cy + s / 2, cx, cy - s / 2, cx + s, cy + s / 2)
        else:
            pts = (cx - s, cy - s / 2, cx, cy + s / 2, cx + s, cy - s / 2)
        self.canvas.create_line(*pts, fill=color, width=width * self._s,
                                capstyle="round", joinstyle="round")

    def _hit(self, x1, y1, x2, y2, key, action=None, wheel=None):
        self._hits.append((x1, y1, x2, y2, key, action, wheel))

    def _render(self):
        c, p, s = self.canvas, self.palette, self._s
        c.delete("all")
        self._hits = []
        if self._card:
            self._rrect(0, 0, self._W - 1, self._H - 1, self._card_radius * s,
                        fill=p["border"])
            self._rrect(1, 1, self._W - 2, self._H - 2, (self._card_radius - 1) * s,
                        fill=p["bg"])
        y = self._pad
        self._draw_header(y)
        y += self._header_h
        body_h = self._week_h + 6 * self._cell
        if self.model.view == "days":
            self._draw_days(y)
        else:
            self._draw_picker(y, body_h)
        y += body_h
        if self.show_time:
            self._draw_time(y)
            y += self._time_h
        if self.show_today_button or self.require_confirm:
            self._draw_footer(y)

    def _draw_header(self, y):
        c, p, s, W = self.canvas, self.palette, self._s, self._W
        cy = y + self._header_h / 2 - 4 * s
        title = self._t(self.model.title())
        clickable = self.model.view != "years"
        tw = self._f_title.measure(title)
        if clickable and self._hover == "title":
            self._rrect(W / 2 - tw / 2 - 12 * s, cy - 16 * s, W / 2 + tw / 2 + 12 * s,
                        cy + 16 * s, 9 * s, fill=p["hover"])
        c.create_text(W / 2, cy, text=title, font=self._f_title, fill=p["text"])
        if clickable:
            self._hit(W / 2 - tw / 2 - 12 * s, cy - 16 * s, W / 2 + tw / 2 + 12 * s,
                      cy + 16 * s, "title", self._on_title)
        # RTL: "previous" sits on the right and points right
        for key, cx, direction, delta in (("prev", W - self._pad - 16 * s, "right", -1),
                                          ("next", self._pad + 16 * s, "left", 1)):
            if self._hover == key:
                c.create_oval(cx - 16 * s, cy - 16 * s, cx + 16 * s, cy + 16 * s,
                              fill=p["hover"], outline="")
            self._chevron(cx, cy, direction, 5.5 * s, p["text"])
            self._hit(cx - 17 * s, cy - 17 * s, cx + 17 * s, cy + 17 * s, key,
                      lambda d=delta: self._nav(d))

    def _col_x(self, index, size):
        """Left x of logical column ``index`` (0 = Saturday on the right)."""
        return self._W - self._pad - (index + 1) * size

    def _draw_days(self, y):
        c, p, s, cell = self.canvas, self.palette, self._s, self._cell
        for i, name in enumerate(WEEKDAY_SHORT):
            x = self._col_x(i, cell) + cell / 2
            color = p["holiday"] if i in self.model.weekend else p["muted"]
            c.create_text(x, y + self._week_h / 2, text=self._t(name),
                          font=self._f_small, fill=color)
        top = y + self._week_h
        inset = 3 * s
        today_hover = _mix(p["accent_soft"], p["accent"], 0.18)
        for r, row in enumerate(self.model.month_grid()):
            for i, cell_info in enumerate(row):
                if not cell_info.in_month and not self.show_adjacent_days:
                    continue
                x0, y0 = self._col_x(i, cell), top + r * cell
                key = ("day", cell_info.date)
                hover = self._hover == key
                fill, fg, font = None, p["text"], self._f_day
                if cell_info.is_disabled:
                    fg = p["disabled"]
                elif cell_info.is_selected:
                    fill = p["accent_hover"] if hover else p["accent"]
                    fg, font = p["on_accent"], self._f_day_b
                else:
                    if not cell_info.in_month:
                        fg = p["faded"]
                    elif cell_info.is_holiday:
                        fg = p["holiday"]
                    if cell_info.is_today:
                        fill = today_hover if hover else p["accent_soft"]
                        fg, font = p["accent"], self._f_day_b
                    elif hover:
                        fill = p["hover"]
                if fill:
                    self._rrect(x0 + inset, y0 + inset, x0 + cell - inset, y0 + cell - inset,
                                (cell - 2 * inset) * 0.34, fill=fill)
                c.create_text(x0 + cell / 2, y0 + cell / 2 + 1, text=cell_info.text,
                              font=font, fill=fg)
                if not cell_info.is_disabled:
                    self._hit(x0, y0, x0 + cell, y0 + cell, key,
                              lambda d=cell_info.date: self._pick(d))
        self._hit(self._pad, y, self._W - self._pad, top + 6 * cell, "grid",
                  None, wheel=lambda d: self._nav(-d))

    def _draw_picker(self, y, height):
        c, p, s, m = self.canvas, self.palette, self._s, self.model
        gw = (self._W - 2 * self._pad) / 3
        gh = height / 4
        sel, today = m.selected, m.today
        if m.view == "months":
            items = []
            for month in range(1, 13):
                items.append((month, MONTH_NAMES[month - 1],
                              bool(sel and sel.year == m.year and sel.month == month),
                              today.year == m.year and today.month == month,
                              m.is_month_disabled(m.year, month)))
        else:
            items = [(year, to_persian_digits(year), bool(sel and sel.year == year),
                      today.year == year, m.is_year_disabled(year))
                     for year in m.years_block()]
        inset = 4 * s
        for k, (value, label, active, current, disabled) in enumerate(items):
            r, col = divmod(k, 3)
            x0, y0 = self._W - self._pad - (col + 1) * gw, y + r * gh
            key = ("pick", value)
            hover = self._hover == key and not disabled
            fill, fg, font = None, p["text"], self._f_day
            if disabled:
                fg = p["disabled"]
            elif active:
                fill = p["accent_hover"] if hover else p["accent"]
                fg, font = p["on_accent"], self._f_day_b
            elif current:
                fill = _mix(p["accent_soft"], p["accent"], 0.18) if hover else p["accent_soft"]
                fg, font = p["accent"], self._f_day_b
            elif hover:
                fill = p["hover"]
            if fill:
                self._rrect(x0 + inset, y0 + inset, x0 + gw - inset, y0 + gh - inset,
                            12 * s, fill=fill)
            c.create_text(x0 + gw / 2, y0 + gh / 2, text=self._t(label), font=font, fill=fg)
            if not disabled:
                self._hit(x0, y0, x0 + gw, y0 + gh, key, lambda v=value: self._on_pick_item(v))
        self._hit(self._pad, y, self._W - self._pad, y + height, "grid", None,
                  wheel=lambda d: self._nav(-d))

    def _spinner(self, x, cy, value, key, step):
        c, p, s = self.canvas, self.palette, self._s
        w, h = 68 * s, 34 * s
        self._rrect(x, cy - h / 2, x + w, cy + h / 2, 9 * s, fill=p["surface"])
        c.create_text(x + w - 22 * s, cy + 1, text=to_persian_digits(f"{value:02d}"),
                      font=self._f_day_b, fill=p["text"])
        for part, y1, y2, direction, delta in (("up", cy - h / 2, cy, "up", 1),
                                               ("down", cy, cy + h / 2, "down", -1)):
            k = (key, part)
            if self._hover == k:
                self._rrect(x + 3 * s, y1 + 3 * s, x + 28 * s, y2 - 2 * s, 6 * s, fill=p["hover"])
            self._chevron(x + 15.5 * s, (y1 + y2) / 2 + (2 if part == "up" else -2) * s,
                          direction, 4 * s, p["muted"], width=1.8)
            self._hit(x, y1, x + 30 * s, y2, k, lambda d=delta: step(d), wheel=step)
        self._hit(x + 30 * s, cy - h / 2, x + w, cy + h / 2, (key, "value"), None, wheel=step)
        return w

    def _draw_time(self, y):
        c, p, s = self.canvas, self.palette, self._s
        cy = y + self._time_h / 2
        c.create_text(self._W - self._pad - 4 * s, cy, anchor="e", text=self._t("ساعت"),
                      font=self._f_day, fill=p["muted"])
        x = self._pad
        w = self._spinner(x, cy, self._hour, "hour", self._step_hour)
        c.create_text(x + w + 9 * s, cy, text=":", font=self._f_title, fill=p["muted"])
        self._spinner(x + w + 18 * s, cy, self._minute, "minute", self._step_minute)

    def _draw_footer(self, y):
        c, p, s, W = self.canvas, self.palette, self._s, self._W
        c.create_line(self._pad, y, W - self._pad, y, fill=p["border"])
        cy = y + self._footer_h / 2 + 1 * s
        h = 32 * s
        if self.show_today_button:
            text = self._t(self.today_text)
            w = self._f_btn.measure(text) + 28 * s
            x2 = W - self._pad
            if self._hover == "today":
                self._rrect(x2 - w, cy - h / 2, x2, cy + h / 2, 9 * s, fill=p["hover"])
            c.create_text(x2 - w / 2, cy, text=text, font=self._f_btn, fill=p["accent"])
            self._hit(x2 - w, cy - h / 2, x2, cy + h / 2, "today", self._today)
        if self.require_confirm:
            text = self._t(self.confirm_text)
            w = self._f_btn.measure(text) + 40 * s
            x1 = self._pad
            ready = self.model.selected is not None
            fill = p["accent_hover"] if (self._hover == "confirm" and ready) else p["accent"]
            if not ready:
                fill = _mix(p["bg"], p["accent"], 0.45)
            self._rrect(x1, cy - h / 2, x1 + w, cy + h / 2, 9 * s, fill=fill)
            c.create_text(x1 + w / 2, cy, text=text, font=self._f_btn, fill=p["on_accent"])
            self._hit(x1, cy - h / 2, x1 + w, cy + h / 2, "confirm", self._confirm)

    # ================================================================ events
    def _find(self, x, y, need="action"):
        for x1, y1, x2, y2, key, action, wheel in self._hits:
            if x1 <= x < x2 and y1 <= y < y2:
                if need == "action" and action is None:
                    continue
                if need == "wheel" and wheel is None:
                    continue
                return key, action, wheel
        return None, None, None

    def _on_motion(self, event):
        key, _, _ = self._find(event.x, event.y)
        if key != self._hover:
            self._hover = key
            self.canvas.configure(cursor="hand2" if key is not None else "")
            self._render()

    def _on_leave(self, _event):
        if self._hover is not None:
            self._hover = None
            self.canvas.configure(cursor="")
            self._render()

    def _on_click(self, event):
        self.canvas.focus_set()
        _, action, _ = self._find(event.x, event.y)
        if action:
            action()

    def _on_wheel(self, event, direction=None):
        if direction is None:
            direction = 1 if event.delta > 0 else -1
        # spinners are drawn after the grid, so look for the last match first
        for x1, y1, x2, y2, key, action, wheel in reversed(self._hits):
            if wheel and x1 <= event.x < x2 and y1 <= event.y < y2:
                wheel(direction)
                return "break"
        return None

    def _nav(self, delta):
        self.model.shift(delta)
        self._render()

    def _on_title(self):
        self.model.set_view("months" if self.model.view == "days" else "years")
        self._hover = None
        self._render()

    def _on_pick_item(self, value):
        if self.model.view == "months":
            self.model.show(self.model.year, value)
            self.model.set_view("days")
        else:
            self.model.year = value
            self.model.set_view("months")
        self._hover = None
        self._render()

    def _pick(self, d):
        if not self.model.select(d):
            return
        self._render()
        if not self.require_confirm:
            self._emit()

    def _move(self, days):
        import datetime as _dt
        base = self.model.selected or self.model.today
        target = base + _dt.timedelta(days=days)
        if self.model.select(target):
            self.model.view = "days"
            self._render()

    def _today(self):
        self.model.go_today()
        if not self.model.is_disabled(self.model.today):
            self._pick(self.model.today)
        else:
            self._render()

    def _confirm(self):
        if self.model.selected is not None:
            self._emit()

    def _step_hour(self, delta):
        self._hour = (self._hour + delta) % 24
        self._render()

    def _step_minute(self, delta):
        step = self.minute_step
        self._minute = ((self._minute // step) * step + delta * step) % 60
        self._render()

    def _emit(self):
        value = self.get()
        self.event_generate("<<DateSelected>>")
        if self.command:
            self.command(value)


class _CalendarIcon:
    """Small calendar glyph drawn with canvas lines (no image files)."""

    @staticmethod
    def draw(canvas, cx, cy, size, color, s=1.0):
        w, h = size, size * 0.92
        x1, y1, x2, y2 = cx - w / 2, cy - h / 2 + 1 * s, cx + w / 2, cy + h / 2
        lw = 1.6 * s
        r = 3 * s
        canvas.create_line(x1 + r, y1, x2 - r, y1, fill=color, width=lw)
        canvas.create_line(x1 + r, y2, x2 - r, y2, fill=color, width=lw)
        canvas.create_line(x1, y1 + r, x1, y2 - r, fill=color, width=lw)
        canvas.create_line(x2, y1 + r, x2, y2 - r, fill=color, width=lw)
        for (ax, ay, bx, by) in ((x1, y1 + r, x1 + r, y1), (x2 - r, y1, x2, y1 + r),
                                 (x2, y2 - r, x2 - r, y2), (x1 + r, y2, x1, y2 - r)):
            canvas.create_line(ax, ay, bx, by, fill=color, width=lw, capstyle="round")
        bar = y1 + h * 0.3
        canvas.create_line(x1, bar, x2, bar, fill=color, width=lw)
        for fx in (0.3, 0.7):
            px = x1 + w * fx
            canvas.create_line(px, y1 - 2.5 * s, px, y1 + 2.5 * s, fill=color, width=lw,
                               capstyle="round")
        d = 1.3 * s
        for fx in (0.3, 0.5, 0.7):
            for fy in (0.55, 0.78):
                px, py = x1 + w * fx, y1 + h * fy
                canvas.create_oval(px - d, py - d, px + d, py + d, fill=color, outline="")


class JalaliDateEntry(tk.Frame):
    """A date field that opens a :class:`JalaliCalendar` popup.

    The field is read-only; the user picks the date from the calendar.
    ``get()`` returns a ``jdatetime.date`` (or ``jdatetime.datetime`` with
    ``show_time=True``) and ``get_text()`` the formatted text.
    """

    def __init__(self, master=None, *, date=None, command: Optional[Callable] = None,
                 theme="light", accent: Optional[str] = None,
                 date_format: Optional[str] = None, persian_digits: bool = True,
                 placeholder: str = "انتخاب تاریخ", show_time: bool = False,
                 minute_step: int = 5,
                 width: int = 240, height: int = 40, font_family: Optional[str] = None,
                 font_size: int = 11, min_date=None, max_date=None,
                 holidays=FIXED_HOLIDAYS, rtl_fix: Optional[bool] = None,
                 outer_bg: Optional[str] = None, calendar_options: Optional[dict] = None,
                 **kwargs):
        self.palette = resolve_palette(theme, accent)
        self._outer_bg = outer_bg or _parent_bg(master, self.palette["bg"])
        kwargs.setdefault("bg", self._outer_bg)
        super().__init__(master, **kwargs)
        self.command = command
        self.show_time = show_time
        self.minute_step = minute_step
        self.date_format = date_format or ("%Y/%m/%d  %H:%M" if show_time else "%Y/%m/%d")
        self.persian_digits = persian_digits
        self.placeholder = placeholder
        self._theme, self._accent = theme, accent
        self._t = RtlText(rtl_fix, self)
        self._rtl_fix = rtl_fix
        self._font = tkfont.Font(self, family=pick_font_family(self, font_family), size=font_size)
        self._font_family, self._font_size = font_family, font_size
        self._limits = dict(min_date=min_date, max_date=max_date, holidays=holidays)
        self._calendar_options = calendar_options or {}
        self._value = None
        self._popup = None
        self._calendar = None
        self._closer = None
        self._hover = False
        self._width, self._height = width, height

        self.canvas = tk.Canvas(self, width=width, height=height, bd=0, highlightthickness=0,
                                bg=self._outer_bg, takefocus=1, cursor="hand2")
        self.canvas.pack(fill="x", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._draw())
        self.canvas.bind("<Button-1>", lambda e: self.toggle())
        self.canvas.bind("<Enter>", lambda e: self._set_hover(True))
        self.canvas.bind("<Leave>", lambda e: self._set_hover(False))
        for key in ("<Return>", "<space>", "<Down>", "<KP_Enter>"):
            self.canvas.bind(key, lambda e: (self.open(), "break")[1])
        self.canvas.bind("<FocusIn>", lambda e: self._draw())
        self.canvas.bind("<FocusOut>", lambda e: self._draw())
        if date is not None:
            self.set_date(date)
        self._draw()

    # ---------------------------------------------------------------- public
    def get(self):
        return self._value

    def get_date(self) -> Optional[jdatetime.date]:
        return to_jalali(self._value)

    def get_text(self) -> str:
        return format_date(self._value, self.date_format, self.persian_digits) if self._value else ""

    def set_date(self, value) -> None:
        d = to_jalali(value)
        if d is None:
            self._value = None
        elif self.show_time:
            h, m = (value.hour, value.minute) if hasattr(value, "hour") else (0, 0)
            self._value = jdatetime.datetime(d.year, d.month, d.day, h, m)
        else:
            self._value = d
        self._draw()

    def clear(self) -> None:
        self.set_date(None)

    def is_open(self) -> bool:
        return bool(self._popup and self._popup.winfo_exists() and self._popup.winfo_viewable())

    def toggle(self) -> None:
        self.close() if self.is_open() else self.open()

    def open(self) -> None:
        if self._popup is None or not self._popup.winfo_exists():
            self._build_popup()
        cal = self._calendar
        cal.set_date(self._value)
        place_below(self.canvas, self._popup)
        self._popup.deiconify()
        self._popup.lift()
        self._closer.grab(cal.canvas)
        self._draw()

    def close(self) -> None:
        if self._popup and self._popup.winfo_exists():
            self._closer.release()
            self._popup.withdraw()
        self._draw()
        try:
            self.canvas.focus_set()
        except tk.TclError:
            pass

    def set_theme(self, theme="light", accent: Optional[str] = None) -> None:
        self._theme, self._accent = theme, accent
        self.palette = resolve_palette(theme, accent)
        if self._popup and self._popup.winfo_exists():
            self._popup.destroy()
            self._popup = None
        self._draw()

    # ---------------------------------------------------------------- internals
    def _build_popup(self):
        top = tk.Toplevel(self)
        top.withdraw()
        top.overrideredirect(True)
        try:
            top.transient(self.winfo_toplevel())
        except tk.TclError:
            pass
        options = dict(theme=self._theme, accent=self._accent, command=self._on_pick,
                       show_time=self.show_time, require_confirm=self.show_time,
                       minute_step=self.minute_step,
                       font_family=self._font_family, font_size=self._font_size,
                       rtl_fix=self._rtl_fix, **self._limits)
        options.update(self._calendar_options)
        if IS_WINDOWS:
            top.configure(bg=TRANSPARENT_KEY)
            top.wm_attributes("-transparentcolor", TRANSPARENT_KEY)
            cal = JalaliCalendar(top, card=True, outer_bg=TRANSPARENT_KEY, **options)
            cal.pack()
        else:
            top.configure(bg=self.palette["border"])
            cal = JalaliCalendar(top, **options)
            cal.pack(padx=1, pady=1)
        self._popup, self._calendar = top, cal
        self._closer = OutsideClickCloser(top, self.close)

    def _on_pick(self, value):
        self._value = value
        self.close()
        self.event_generate("<<DateSelected>>")
        if self.command:
            self.command(value)

    def _set_hover(self, value):
        self._hover = value
        self._draw()

    def _draw(self):
        c, p = self.canvas, self.palette
        w = max(c.winfo_width(), 2) if c.winfo_width() > 2 else self._width
        h = self._height
        s = h / 40
        c.delete("all")
        active = self.is_open() or self.focus_get() is c
        border = p["accent"] if active else (p["muted"] if self._hover else p["border"])
        JalaliCalendar._rrect(self, 0, 0, w - 1, h - 1, 10 * s, fill=border)
        JalaliCalendar._rrect(self, 1.5, 1.5, w - 2.5, h - 2.5, 9 * s, fill=p["bg"])
        _CalendarIcon.draw(c, 22 * s, h / 2, 16 * s, p["accent"] if active else p["muted"], s)
        text = self.get_text()
        if text:
            c.create_text(w - 14 * s, h / 2 + 1, anchor="e", text=self._t(text),
                          font=self._font, fill=p["text"])
        else:
            c.create_text(w - 14 * s, h / 2 + 1, anchor="e", text=self._t(self.placeholder),
                          font=self._font, fill=p["muted"])
