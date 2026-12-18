"""Backward compatibility for code written against the old single-file version.

    from persian_calender import PersianDatePicker

still works: it is now a :class:`keihan_calendar.JalaliDateEntry` with the
old defaults (Keihan colours, time picker, text like ``۱۸ آذر ۱۴۰۵ - ۱۴:۳۰``)
and ``get()`` still returns that text.  New code should import from
``keihan_calendar`` directly.
"""
from keihan_calendar import JalaliDateEntry

__all__ = ["PersianDatePicker"]


class PersianDatePicker(JalaliDateEntry):
    def __init__(self, master=None, **kwargs):
        kwargs.setdefault("theme", "keihan")
        kwargs.setdefault("show_time", True)
        kwargs.setdefault("date_format", "%-d %B %Y - %H:%M")
        super().__init__(master, **kwargs)

    def get(self) -> str:
        """Formatted text, as the old version returned."""
        return self.get_text()


if __name__ == "__main__":
    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.title("تقویم کیهان")
    root.configure(bg="#F3F5FA", padx=30, pady=30)
    picker = PersianDatePicker(root)
    picker.pack(fill="x")
    tk.Button(root, text="نمایش تاریخ", command=lambda: messagebox.showinfo("تاریخ", picker.get())
              ).pack(pady=20)
    root.mainloop()
