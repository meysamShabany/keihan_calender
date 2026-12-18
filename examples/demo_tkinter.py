"""tkinter demo: a booking form with a date field, a date-time field and an
embedded calendar.  Run from the repository root:

    python examples/demo_tkinter.py
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import jdatetime  # noqa: E402

from keihan_calendar import JalaliCalendar, JalaliDateEntry  # noqa: E402

BG = "#F3F5FA"

root = tk.Tk()
root.title("Keihan Calendar — tkinter")
root.configure(bg=BG)

form = tk.Frame(root, bg=BG)
form.pack(side="right", fill="y", padx=24, pady=24)

result = tk.StringVar(value="")


def show(value):
    result.set(f"انتخاب شد: {value}   (میلادی: {value.togregorian()})")


tk.Label(form, text="تاریخ تولد", bg=BG, anchor="e").pack(fill="x")
birthday = JalaliDateEntry(form, command=show, max_date=jdatetime.date.today())
birthday.pack(fill="x", pady=(4, 16))

tk.Label(form, text="زمان جلسه", bg=BG, anchor="e").pack(fill="x")
meeting = JalaliDateEntry(form, show_time=True, theme="keihan", command=show,
                          min_date=jdatetime.date.today(), date_format="%A %-d %B، ساعت %H:%M")
meeting.pack(fill="x", pady=(4, 16))

tk.Label(form, textvariable=result, bg=BG, fg="#3D63F5", wraplength=260, justify="right"
         ).pack(fill="x", pady=8)

# an embedded calendar that reacts through the virtual event
calendar = JalaliCalendar(root, theme="dark", card=True, outer_bg=BG)
calendar.pack(side="left", padx=24, pady=24)
calendar.bind("<<DateSelected>>", lambda e: show(calendar.get()))

root.mainloop()
