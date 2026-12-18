"""CustomTkinter demo: date fields that follow the light/dark switch.

    pip install customtkinter
    python examples/demo_customtkinter.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk  # noqa: E402
import jdatetime  # noqa: E402

from keihan_calendar import CTkJalaliCalendar, CTkJalaliDateEntry  # noqa: E402

ctk.set_appearance_mode("light")
app = ctk.CTk()
app.title("Keihan Calendar — CustomTkinter")

form = ctk.CTkFrame(app, fg_color="transparent")
form.pack(side="right", fill="y", padx=24, pady=24)

status = ctk.CTkLabel(form, text="", text_color=("#3D63F5", "#7190FF"), wraplength=260, justify="right")


def show(value):
    status.configure(text=f"انتخاب شد: {value}")


ctk.CTkLabel(form, text="تاریخ تحویل", anchor="e").pack(fill="x")
delivery = CTkJalaliDateEntry(form, command=show, min_date=jdatetime.date.today())
delivery.pack(fill="x", pady=(4, 16))

ctk.CTkLabel(form, text="نوبت (با ساعت)", anchor="e").pack(fill="x")
slot = CTkJalaliDateEntry(form, show_time=True, accent="#10B981", command=show,
                          date_format="%-d %B %Y، ساعت %H:%M")
slot.pack(fill="x", pady=(4, 16))

switch = ctk.CTkSwitch(form, text="حالت تیره",
                       command=lambda: ctk.set_appearance_mode("dark" if switch.get() else "light"))
switch.pack(anchor="e", pady=8)
status.pack(fill="x", pady=8)

calendar = CTkJalaliCalendar(app, command=show)
calendar.pack(side="left", padx=24, pady=24)

app.mainloop()
