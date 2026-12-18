"""CustomTkinter widgets: :class:`CTkJalaliCalendar` and :class:`CTkJalaliDateEntry`.

They are built from real CTk widgets, so they follow ``ctk.set_appearance_mode``
(light/dark), ``ctk.set_widget_scaling`` and look like the rest of a CTk app.
"""
from __future__ import annotations

import datetime as _dt
import tkinter as tk
from typing import Callable, Optional

import customtkinter as ctk
import jdatetime

from ._popup import IS_WINDOWS, TRANSPARENT_KEY, OutsideClickCloser, place_below
from .core import (FIXED_HOLIDAYS, MONTH_NAMES, WEEKDAY_SHORT, CalendarModel, RtlText,
                   _mix, format_date, pick_font_family, resolve_palette, to_jalali,
                   to_persian_digits)
from .tk_widgets import _CalendarIcon

__all__ = ["CTkJalaliCalendar", "CTkJalaliDateEntry"]


def _theme_colors(theme, accent):
    """Colour dict whose values are ``(light, dark)`` tuples for
    ``theme="system"`` (CTk switches them itself) or plain strings."""
    def derive(p):
        p = dict(p)
        p["today_hover"] = _mix(p["accent_soft"], p["accent"], 0.18)
        p["confirm_off"] = _mix(p["bg"], p["accent"], 0.45)
        return p
    if theme in ("system", "auto"):
        light = derive(resolve_palette("light", accent))
        dark = derive(resolve_palette("dark", accent))
        return {k: (light[k], dark[k]) for k in light}
    return derive(resolve_palette(theme, accent))


class _VirtualEventBind:
    """CTk widgets bind events on an inner canvas; virtual events such as
    ``<<DateSelected>>`` are generated on the widget itself, so bind those
    on the widget."""

    def bind(self, sequence=None, command=None, add=True):
        if sequence and sequence.startswith("<<"):
            return tk.Misc.bind(self, sequence, command, "+")
        return super().bind(sequence, command, add)

    def unbind(self, sequence=None, funcid=None):
        if sequence and sequence.startswith("<<"):
            return tk.Misc.unbind(self, sequence, funcid)
        return super().unbind(sequence, funcid)


class _Popup(ctk.CTkToplevel):
    # CTkToplevel hides and re-shows itself on Windows to colour the title
    # bar; a borderless popup has no title bar and must not flash.
    _deactivate_windows_window_header_manipulation = True


class CTkJalaliCalendar(_VirtualEventBind, ctk.CTkFrame):
    """An embeddable Jalali (Shamsi) calendar made of CustomTkinter widgets.

    ``theme="system"`` follows ``ctk.set_appearance_mode``; ``"light"``,
    ``"dark"`` and ``"keihan"`` force a palette.  ``command(value)`` gets a
    ``jdatetime.date`` (``jdatetime.datetime`` when ``show_time=True``).
    """

    def __init__(self, master, *, date=None, command: Optional[Callable] = None,
                 theme="system", accent: Optional[str] = None,
                 font_family: Optional[str] = None, font_size: int = 13,
                 cell_size: int = 40, min_date=None, max_date=None,
                 holidays=FIXED_HOLIDAYS, weekend=(6,),
                 show_adjacent_days: bool = True, show_today_button: bool = True,
                 show_time: bool = False, time=(None, None), minute_step: int = 5,
                 require_confirm: bool = False, confirm_text: str = "تأیید",
                 today_text: str = "امروز", rtl_fix: Optional[bool] = None,
                 corner_radius: int = 16, border_width: int = 1, **kwargs):
        self.colors = _theme_colors(theme, accent)
        kwargs.setdefault("fg_color", self.colors["bg"])
        kwargs.setdefault("border_color", self.colors["border"])
        super().__init__(master, corner_radius=corner_radius, border_width=border_width, **kwargs)

        self.command = command
        self.model = CalendarModel(date, min_date, max_date, holidays, weekend)
        self.show_adjacent_days = show_adjacent_days
        self.show_time = show_time
        self.require_confirm = require_confirm
        self.minute_step = max(1, int(minute_step))
        hour, minute = time
        if hasattr(date, "hour"):
            hour, minute = date.hour, date.minute
        self._hour = jdatetime.datetime.now().hour if hour is None else int(hour)
        self._minute = 0 if minute is None else int(minute)
        self._t = RtlText(rtl_fix, self)

        family = pick_font_family(self, font_family)
        self._f_title = ctk.CTkFont(family=family, size=font_size + 3, weight="bold")
        self._f_day = ctk.CTkFont(family=family, size=font_size)
        self._f_day_b = ctk.CTkFont(family=family, size=font_size, weight="bold")
        self._f_small = ctk.CTkFont(family=family, size=max(9, font_size - 2))
        self._f_btn = ctk.CTkFont(family=family, size=max(9, font_size - 1), weight="bold")
        self._f_arrow = ctk.CTkFont(family=family, size=font_size + 9)
        self._cell = cell_size
        col = self.colors
        pad = 14 + border_width

        # ---------------------------------------------------------- header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=pad, pady=(pad - 2, 2))
        header.grid_columnconfigure(1, weight=1)
        arrow = dict(width=34, height=34, corner_radius=17, fg_color="transparent",
                     hover_color=col["hover"], text_color=col["text"], font=self._f_arrow)
        self.next_button = ctk.CTkButton(header, text="‹", command=lambda: self._nav(1), **arrow)
        self.prev_button = ctk.CTkButton(header, text="›", command=lambda: self._nav(-1), **arrow)
        self.title_button = ctk.CTkButton(
            header, text="", height=34, corner_radius=10, fg_color="transparent",
            hover_color=col["hover"], text_color=col["text"], font=self._f_title,
            command=self._on_title)
        self.next_button.grid(row=0, column=0)
        self.title_button.grid(row=0, column=1)
        self.prev_button.grid(row=0, column=2)

        # ---------------------------------------------------------- days
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, padx=pad, pady=0)
        self._body = body
        self.days_frame = ctk.CTkFrame(body, fg_color="transparent")
        self.days_frame.grid(row=0, column=0)
        for i, name in enumerate(WEEKDAY_SHORT):
            ctk.CTkLabel(self.days_frame, text=self._t(name), width=cell_size, height=28,
                         font=self._f_small,
                         text_color=col["holiday"] if i in self.model.weekend else col["muted"]
                         ).grid(row=0, column=6 - i)
        self._cells = []
        self._cell_state = {}
        for r in range(6):
            row = []
            for i in range(7):
                b = ctk.CTkButton(self.days_frame, text="", width=cell_size - 4,
                                  height=cell_size - 4, corner_radius=int(cell_size * 0.32),
                                  border_spacing=0, font=self._f_day,
                                  text_color_disabled=col["disabled"],
                                  command=lambda r=r, i=i: self._on_cell(r, i))
                b.grid(row=r + 1, column=6 - i, padx=2, pady=2)
                self._bind_wheel(b, lambda d: self._nav(-d))
                row.append(b)
            self._cells.append(row)

        # ---------------------------------------------------------- months / years
        self.picker_frame = ctk.CTkFrame(body, fg_color="transparent")
        body_h = 28 + 6 * cell_size
        pitch_w, pitch_h = 7 * cell_size / 3, body_h / 4
        self._items = []
        self._item_state = {}
        for k in range(12):
            r, c = divmod(k, 3)
            b = ctk.CTkButton(self.picker_frame, text="", width=int(pitch_w - 8),
                              height=int(pitch_h - 8), corner_radius=12, font=self._f_day,
                              text_color_disabled=col["disabled"],
                              command=lambda k=k: self._on_item(k))
            b.grid(row=r, column=2 - c, padx=4, pady=4)
            self._bind_wheel(b, lambda d: self._nav(-d))
            self._items.append(b)

        row_index = 2
        # ---------------------------------------------------------- time
        if show_time:
            time_row = ctk.CTkFrame(self, fg_color="transparent")
            time_row.grid(row=row_index, column=0, sticky="ew", padx=pad, pady=(8, 0))
            time_row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(time_row, text=self._t("ساعت"), font=self._f_day,
                         text_color=col["muted"]).grid(row=0, column=2, sticky="e", padx=(0, 4))
            spin = ctk.CTkFrame(time_row, fg_color="transparent")
            spin.grid(row=0, column=0, sticky="w")
            self._hour_label = self._spinner(spin, 0, self._step_hour)
            ctk.CTkLabel(spin, text=":", width=12, font=self._f_title,
                         text_color=col["muted"]).grid(row=0, column=1)
            self._minute_label = self._spinner(spin, 2, self._step_minute)
            row_index += 1

        # ---------------------------------------------------------- footer
        self.confirm_button = None
        self.today_button = None
        if show_today_button or require_confirm:
            ctk.CTkFrame(self, height=1, fg_color=col["border"]).grid(
                row=row_index, column=0, sticky="ew", padx=pad, pady=(10, 0))
            footer = ctk.CTkFrame(self, fg_color="transparent")
            footer.grid(row=row_index + 1, column=0, sticky="ew", padx=pad, pady=(8, pad - 2))
            footer.grid_columnconfigure(1, weight=1)
            if show_today_button:
                self.today_button = ctk.CTkButton(
                    footer, text=self._t(today_text), width=70, height=32, corner_radius=10,
                    fg_color="transparent", hover_color=col["hover"],
                    text_color=col["accent"], font=self._f_btn, command=self._today)
                self.today_button.grid(row=0, column=2, sticky="e")
            if require_confirm:
                self.confirm_button = ctk.CTkButton(
                    footer, text=self._t(confirm_text), width=84, height=32, corner_radius=10,
                    fg_color=col["accent"], hover_color=col["accent_hover"],
                    text_color=col["on_accent"], text_color_disabled=col["on_accent"],
                    font=self._f_btn, command=self._confirm)
                self.confirm_button.grid(row=0, column=0, sticky="w")
        else:
            ctk.CTkFrame(self, height=pad - 4, fg_color="transparent").grid(row=row_index, column=0)

        self._bind_wheel(self.days_frame, lambda d: self._nav(-d))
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
        return self.get_datetime() if self.show_time else self.get_date()

    @property
    def selected(self):
        return self.get()

    def set_date(self, value) -> None:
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

    def bind_keys(self, widget) -> None:
        """Arrow keys / PageUp / PageDown / Home / Enter on ``widget``."""
        for key, fn in (("<Left>", lambda: self._move(1)), ("<Right>", lambda: self._move(-1)),
                        ("<Up>", lambda: self._move(-7)), ("<Down>", lambda: self._move(7)),
                        ("<Prior>", lambda: self._nav(-1)), ("<Next>", lambda: self._nav(1)),
                        ("<Home>", self._today), ("<Return>", self._confirm),
                        ("<KP_Enter>", self._confirm)):
            widget.bind(key, lambda e, f=fn: (f(), "break")[1], add="+")

    # ================================================================ building
    def _spinner(self, parent, column, step):
        col = self.colors
        box = ctk.CTkFrame(parent, fg_color=col["surface"], corner_radius=10)
        box.grid(row=0, column=column)
        small = dict(width=26, height=30, corner_radius=8, fg_color="transparent",
                     hover_color=col["hover"], text_color=col["muted"], font=self._f_title)
        ctk.CTkButton(box, text="−", command=lambda: step(-1), **small).grid(row=0, column=0, padx=(2, 0), pady=2)
        label = ctk.CTkLabel(box, text="", width=30, font=self._f_day_b, text_color=col["text"])
        label.grid(row=0, column=1)
        ctk.CTkButton(box, text="+", command=lambda: step(1), **small).grid(row=0, column=2, padx=(0, 2), pady=2)
        self._bind_wheel(label, step)
        self._bind_wheel(box, step)
        return label

    @staticmethod
    def _bind_wheel(widget, fn):
        widget.bind("<MouseWheel>", lambda e: (fn(1 if e.delta > 0 else -1), "break")[1], add="+")
        widget.bind("<Button-4>", lambda e: (fn(1), "break")[1], add="+")
        widget.bind("<Button-5>", lambda e: (fn(-1), "break")[1], add="+")

    # ================================================================ rendering
    def _render(self):
        m, col = self.model, self.colors
        self.title_button.configure(text=self._t(m.title()), hover=m.view != "years")
        if m.view == "days":
            self.picker_frame.grid_remove()
            self.days_frame.grid(row=0, column=0)
            self._render_days()
        else:
            self.days_frame.grid_remove()
            self.picker_frame.grid(row=0, column=0)
            self._render_items()
        if self.show_time:
            self._hour_label.configure(text=to_persian_digits(f"{self._hour:02d}"))
            self._minute_label.configure(text=to_persian_digits(f"{self._minute:02d}"))
        if self.confirm_button is not None:
            ready = m.selected is not None
            self.confirm_button.configure(
                state="normal" if ready else "disabled",
                fg_color=col["accent"] if ready else col["confirm_off"])

    def _style(self, *, text, active, current, muted_text, holiday, disabled, hidden=False):
        col = self.colors
        if hidden:
            return (("text", ""), ("fg_color", "transparent"), ("hover", False),
                    ("state", "disabled"), ("font", "day"))
        fg, hover, tc, font = "transparent", col["hover"], col["text"], "day"
        if disabled:
            return (("text", text), ("fg_color", "transparent"), ("hover", False),
                    ("state", "disabled"), ("font", "day"))
        if active:
            fg, hover, tc, font = col["accent"], col["accent_hover"], col["on_accent"], "bold"
        elif current:
            fg, hover, tc, font = col["accent_soft"], col["today_hover"], col["accent"], "bold"
        elif muted_text:
            tc = col["faded"]
        elif holiday:
            tc = col["holiday"]
        return (("text", text), ("fg_color", fg), ("hover_color", hover), ("hover", True),
                ("text_color", tc), ("state", "normal"), ("font", font))

    def _apply(self, button, cache, key, style):
        if cache.get(key) == style:
            return
        cache[key] = style
        options = dict(style)
        options["font"] = self._f_day_b if options["font"] == "bold" else self._f_day
        button.configure(**options)

    def _render_days(self):
        self._grid = self.model.month_grid()
        for r, row in enumerate(self._grid):
            for i, cell in enumerate(row):
                hidden = not cell.in_month and not self.show_adjacent_days
                style = self._style(text=cell.text, active=cell.is_selected,
                                    current=cell.is_today, muted_text=not cell.in_month,
                                    holiday=cell.is_holiday, disabled=cell.is_disabled,
                                    hidden=hidden)
                self._apply(self._cells[r][i], self._cell_state, (r, i), style)

    def _render_items(self):
        m = self.model
        sel, today = m.selected, m.today
        if m.view == "months":
            self._item_values = list(range(1, 13))
            for k, month in enumerate(self._item_values):
                style = self._style(
                    text=self._t(MONTH_NAMES[month - 1]),
                    active=bool(sel and sel.year == m.year and sel.month == month),
                    current=today.year == m.year and today.month == month,
                    muted_text=False, holiday=False,
                    disabled=m.is_month_disabled(m.year, month))
                self._apply(self._items[k], self._item_state, k, style)
        else:
            self._item_values = m.years_block()
            for k, year in enumerate(self._item_values):
                style = self._style(
                    text=to_persian_digits(year), active=bool(sel and sel.year == year),
                    current=today.year == year, muted_text=False, holiday=False,
                    disabled=m.is_year_disabled(year))
                self._apply(self._items[k], self._item_state, k, style)

    # ================================================================ events
    def _nav(self, delta):
        self.model.shift(delta)
        self._render()

    def _on_title(self):
        if self.model.view == "years":
            return
        self.model.set_view("months" if self.model.view == "days" else "years")
        self._render()

    def _on_item(self, k):
        value = self._item_values[k]
        if self.model.view == "months":
            self.model.show(self.model.year, value)
            self.model.set_view("days")
        else:
            self.model.year = value
            self.model.set_view("months")
        self._render()

    def _on_cell(self, r, i):
        self._pick(self._grid[r][i].date)

    def _pick(self, d):
        if not self.model.select(d):
            return
        self._render()
        if not self.require_confirm:
            self._emit()

    def _move(self, days):
        base = self.model.selected or self.model.today
        if self.model.select(base + _dt.timedelta(days=days)):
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


class CTkJalaliDateEntry(_VirtualEventBind, ctk.CTkFrame):
    """A CustomTkinter date field that opens a :class:`CTkJalaliCalendar`."""

    def __init__(self, master, *, date=None, command: Optional[Callable] = None,
                 theme="system", accent: Optional[str] = None,
                 date_format: Optional[str] = None, persian_digits: bool = True,
                 placeholder: str = "انتخاب تاریخ", show_time: bool = False,
                 minute_step: int = 5,
                 width: int = 240, height: int = 40, corner_radius: int = 10,
                 font_family: Optional[str] = None, font_size: int = 13,
                 min_date=None, max_date=None, holidays=FIXED_HOLIDAYS,
                 rtl_fix: Optional[bool] = None, calendar_options: Optional[dict] = None,
                 **kwargs):
        self.colors = _theme_colors(theme, accent)
        kwargs.setdefault("fg_color", self.colors["bg"])
        kwargs.setdefault("border_color", self.colors["border"])
        super().__init__(master, width=width, height=height, corner_radius=corner_radius,
                         border_width=1, **kwargs)
        self.grid_propagate(False)
        self.pack_propagate(False)
        self.command = command
        self.show_time = show_time
        self.minute_step = minute_step
        self.date_format = date_format or ("%Y/%m/%d  %H:%M" if show_time else "%Y/%m/%d")
        self.persian_digits = persian_digits
        self.placeholder = placeholder
        self._theme, self._accent, self._rtl_fix = theme, accent, rtl_fix
        self._t = RtlText(rtl_fix, self)
        self._font = ctk.CTkFont(family=pick_font_family(self, font_family), size=font_size)
        self._font_family, self._font_size = font_family, font_size
        self._limits = dict(min_date=min_date, max_date=max_date, holidays=holidays)
        self._calendar_options = calendar_options or {}
        self._value = None
        self._popup = None
        self._calendar = None
        self._closer = None
        self._hover = False

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._icon = tk.Canvas(self, width=28, height=28, highlightthickness=0, bd=0, cursor="hand2")
        self._icon.grid(row=0, column=0, padx=(10, 0))
        self._label = ctk.CTkLabel(self, text="", anchor="e", font=self._font, cursor="hand2")
        self._label.grid(row=0, column=1, sticky="ew", padx=(6, 12))
        for w in (self, self._label):
            w.bind("<Button-1>", lambda e: self.toggle())
            w.bind("<Enter>", lambda e: self._set_hover(True))
            w.bind("<Leave>", lambda e: self._set_hover(False))
        self._icon.bind("<Button-1>", lambda e: self.toggle())
        self._icon.bind("<Enter>", lambda e: self._set_hover(True))
        if date is not None:
            self.set_date(date)
        self._refresh()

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
        self._refresh()

    def clear(self) -> None:
        self.set_date(None)

    def is_open(self) -> bool:
        return bool(self._popup and self._popup.winfo_exists() and self._popup.winfo_viewable())

    def toggle(self) -> None:
        self.close() if self.is_open() else self.open()

    def open(self) -> None:
        if self._popup is None or not self._popup.winfo_exists():
            self._build_popup()
        self._calendar.set_date(self._value)
        place_below(self, self._popup)
        self._popup.deiconify()
        self._popup.lift()
        self._closer.grab(self._calendar)
        self._refresh()

    def close(self) -> None:
        if self._popup and self._popup.winfo_exists():
            self._closer.release()
            self._popup.withdraw()
        self._refresh()

    # ---------------------------------------------------------------- internals
    def _build_popup(self):
        top = _Popup(self)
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
            top.configure(fg_color=TRANSPARENT_KEY)
            top.wm_attributes("-transparentcolor", TRANSPARENT_KEY)
            cal = CTkJalaliCalendar(top, bg_color=TRANSPARENT_KEY, **options)
            cal.pack()
        else:
            top.configure(fg_color=self.colors["border"])
            cal = CTkJalaliCalendar(top, corner_radius=0, border_width=0, **options)
            cal.pack(padx=1, pady=1)
        cal.bind_keys(top)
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
        self._refresh()

    def _refresh(self):
        col = self.colors
        active = self.is_open()
        border = col["accent"] if active else (col["muted"] if self._hover else col["border"])
        self.configure(border_color=border)
        text = self.get_text()
        self._label.configure(text=self._t(text or self.placeholder),
                              text_color=col["text"] if text else col["muted"])
        self._draw_icon()

    def _draw_icon(self):
        c = self._icon
        size = self._apply_widget_scaling(28)
        s = size / 28
        c.configure(width=size, height=size, bg=self._apply_appearance_mode(self._fg_color))
        c.delete("all")
        color = self._apply_appearance_mode(self.colors["accent"] if self.is_open()
                                            else self.colors["muted"])
        _CalendarIcon.draw(c, size / 2, size / 2, 17 * s, color, s)

    def _set_appearance_mode(self, mode_string):
        super()._set_appearance_mode(mode_string)
        if hasattr(self, "_icon"):
            self._draw_icon()

    def _set_scaling(self, *args, **kwargs):
        super()._set_scaling(*args, **kwargs)
        if hasattr(self, "_icon"):
            self._draw_icon()
