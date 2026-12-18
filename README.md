# Keihan Calendar · تقویم کیهان

<div dir="rtl">

تقویم و انتخاب‌گر تاریخ **شمسی (جلالی)** مدرن برای برنامه‌های دسکتاپ پایتون، هم برای **tkinter** و هم برای **CustomTkinter**.
راست‌به‌چپ، با اعداد فارسی، تعطیلات رسمی، انتخاب ساعت، سه تم آماده و پشتیبانی کامل از حالت روشن/تیره در CustomTkinter.

</div>

![CustomTkinter themes](docs/ctk-themes.png)

![Date field with popup, light and dark](docs/ctk-popup.png)

<div dir="rtl">

## ویژگی‌ها

- دو ویجت برای هر کتابخانه: **فیلد تاریخ با پنجرهٔ بازشو** و **تقویم توکار** (داخل فرم)
- چیدمان راست‌به‌چپ واقعی: شنبه سمت راست، «ماه قبل» سمت راست
- اعداد و نام ماه‌ها و روزها فارسی، جمعه‌ها و تعطیلات رسمیِ تاریخ‌ثابت قرمز
- نمای ماه و نمای سال: با کلیک روی عنوان، سریع به ماه یا سال دیگر بروید
- روزهای ماه قبل و بعد کم‌رنگ نمایش داده می‌شوند و قابل انتخاب‌اند
- دکمهٔ «امروز»، محدودهٔ مجاز (`min_date` / `max_date`)، تعطیلات دلخواه
- انتخاب ساعت و دقیقه با دکمهٔ تأیید
- خروجی شیء واقعی تاریخ (`jdatetime.date` یا `jdatetime.datetime`)، با تبدیل یک‌خطی به میلادی
- سه تم آماده: `light`، `dark`، `keihan` (ظاهر اصلی پروژه) + رنگ اصلی دلخواه با `accent`
- در CustomTkinter با `theme="system"` خودکار با `ctk.set_appearance_mode` روشن/تیره می‌شود و با بزرگ‌نمایی (scaling) هماهنگ است
- کار با کیبورد: جهت‌ها، PageUp/PageDown، Home، Enter و Esc
- بستن پنجره با کلیک بیرون از آن یا کلید Esc
- در ویندوز گوشه‌های پنجرهٔ بازشو واقعاً گرد است
- بدون فایل تصویر: همه‌چیز، حتی آیکن تقویم، کشیده می‌شود
- کد قدیمی (`PersianDatePicker`) بدون تغییر کار می‌کند

## نصب

</div>

```bash
# tkinter only
pip install "git+https://github.com/meysamShabany/keihan_calender.git"

# with CustomTkinter
pip install "keihan-calendar[ctk] @ git+https://github.com/meysamShabany/keihan_calender.git"

# Linux: also install the Persian text fix (see below)
pip install "keihan-calendar[all] @ git+https://github.com/meysamShabany/keihan_calender.git"
```

<div dir="rtl">

یا مخزن را کلون کنید و پوشهٔ `keihan_calendar` را کنار برنامه‌تان بگذارید؛ تنها وابستگی اجباری `jdatetime` است.

برای ظاهر بهتر فونت [وزیرمتن](https://github.com/rastikerdar/vazirmatn) را نصب کنید. ویجت‌ها خودشان به ترتیب دنبال `Vazirmatn`، `Vazir`، `IRANSansX`، `IRANSans`، `Shabnam`، `Sahel`، `Segoe UI` و `Tahoma` می‌گردند. با `font_family="..."` می‌توانید فونت را خودتان تعیین کنید.

## شروع سریع: CustomTkinter

</div>

```python
import customtkinter as ctk
from keihan_calendar import CTkJalaliDateEntry

ctk.set_appearance_mode("system")      # the calendar follows this
app = ctk.CTk()

def on_pick(value):                    # value is a jdatetime.date
    print(value, value.togregorian())

entry = CTkJalaliDateEntry(app, command=on_pick, width=260)
entry.pack(padx=30, pady=30)

app.mainloop()
```

<div dir="rtl">

## شروع سریع: tkinter

</div>

```python
import tkinter as tk
from keihan_calendar import JalaliDateEntry

root = tk.Tk()
entry = JalaliDateEntry(root, theme="light", command=lambda d: print(d))
entry.pack(padx=30, pady=30)
root.mainloop()
```

![tkinter themes and views](docs/tk-themes.png)

<div dir="rtl">

## گرفتن مقدار انتخاب‌شده

دو راه دارید: تابع `command` که هنگام انتخاب صدا زده می‌شود، یا خواندن مقدار در هر زمان:

</div>

```python
entry.get()          # jdatetime.date (or jdatetime.datetime with show_time=True), or None
entry.get_date()     # always a jdatetime.date or None
entry.get_text()     # the text shown in the field, e.g. "۱۴۰۵/۰۹/۱۸"

entry.set_date("1405/09/18")              # string, Persian or English digits
entry.set_date(jdatetime.date(1405, 9, 18))
entry.set_date(datetime.date(2026, 12, 9)) # Gregorian dates are converted
entry.clear()

entry.open()
entry.close()
```

<div dir="rtl">

تبدیل به میلادی برای ذخیره در دیتابیس:

</div>

```python
d = entry.get_date()
if d is not None:
    gregorian = d.togregorian()           # datetime.date(2026, 12, 9)
    iso = gregorian.isoformat()           # "2026-12-09", safe for SQLite / Django / APIs
```

<div dir="rtl">

### رویداد `<<DateSelected>>`

اگر به‌جای `command` با رویداد کار می‌کنید:

</div>

```python
entry.bind("<<DateSelected>>", lambda event: print(entry.get()))
```

<div dir="rtl">

## تقویم توکار

اگر تقویم باید همیشه در صفحه دیده شود (مثلاً کنار جدول نوبت‌ها)، از تقویم توکار استفاده کنید:

</div>

```python
from keihan_calendar import CTkJalaliCalendar   # or JalaliCalendar for tkinter

cal = CTkJalaliCalendar(app, command=lambda d: load_appointments(d))
cal.pack(side="left", padx=20, pady=20)

cal.get()                    # selected date
cal.set_date("1405/01/01")
cal.show_month(1405, 7)      # show a month without selecting
```

<div dir="rtl">

در نسخهٔ tkinter با `card=True` تقویم به‌شکل کارت با گوشهٔ گرد کشیده می‌شود؛ رنگ پس‌زمینهٔ اطرافش را با `outer_bg` بدهید.

## انتخاب ساعت

</div>

```python
entry = CTkJalaliDateEntry(app, show_time=True, minute_step=15,
                           date_format="%A %-d %B، ساعت %H:%M")
# entry.get() -> jdatetime.datetime(1405, 9, 18, 14, 30)
```

<div dir="rtl">

با `show_time=True` زیر تقویم ساعت و دقیقه اضافه می‌شود و انتخاب با دکمهٔ «تأیید» (یا Enter) نهایی می‌شود. روی ساعت و دقیقه چرخ موس هم کار می‌کند.

## تم و رنگ

</div>

```python
CTkJalaliDateEntry(app, theme="system")             # follows ctk light/dark (CTk default)
CTkJalaliDateEntry(app, theme="keihan")             # the original deep-navy look
JalaliDateEntry(root, theme="dark", accent="#10B981")  # any accent colour

# full control: override any key of the light theme (or the dark one with "dark": True)
JalaliCalendar(root, theme={"dark": True, "accent": "#F59E0B", "holiday": "#EF4444"})

cal.set_theme("dark")        # tkinter widgets can switch theme at runtime
```

<div dir="rtl">

کلیدهای رنگ: `bg`، `surface`، `hover`، `border`، `text`، `muted`، `faded`، `disabled`، `accent`، `accent_hover`، `on_accent`، `accent_soft`، `holiday`.
با دادن `accent`، رنگ‌های وابسته (hover، پس‌زمینهٔ «امروز» و رنگ متن روی دکمه) خودکار ساخته می‌شوند.

## محدودهٔ مجاز و تعطیلات

</div>

```python
import jdatetime

today = jdatetime.date.today()
JalaliDateEntry(root, min_date=today)                         # no past dates
JalaliDateEntry(root, max_date=today)                         # e.g. birth date
JalaliDateEntry(root, min_date="1405/01/01", max_date="1405/12/29")

# holidays: (month, day) for every year, exact dates, or a function
JalaliCalendar(root, holidays=[(1, 1), (1, 2), jdatetime.date(1405, 3, 7)])
JalaliCalendar(root, holidays=lambda d: d in my_holiday_set)
JalaliCalendar(root, holidays=None, weekend=(5, 6))           # Thursday + Friday as weekend
```

<div dir="rtl">

به‌طور پیش‌فرض جمعه‌ها و تعطیلات رسمیِ تاریخ‌ثابت (نوروز، ۱۲ و ۱۳ فروردین، ۱۴ و ۱۵ خرداد، ۲۲ بهمن، ۲۹ اسفند) قرمزند. تعطیلات قمری هر سال جابه‌جا می‌شوند؛ آن‌ها را از منبع خودتان با `holidays=` بدهید.
اندیس روزها از ۰ (شنبه) تا ۶ (جمعه) است.

## قالب نمایش تاریخ

`date_format` تعیین می‌کند متن داخل فیلد چه شکلی باشد (با `persian_digits=False` اعداد انگلیسی می‌شوند):

| کد | معنی | نمونه |
|---|---|---|
| `%Y` | سال چهاررقمی | ۱۴۰۵ |
| `%y` | سال دورقمی | ۰۵ |
| `%m` / `%-m` | ماه با صفر / بدون صفر | ۰۹ / ۹ |
| `%d` / `%-d` | روز با صفر / بدون صفر | ۰۸ / ۸ |
| `%B` | نام ماه | آذر |
| `%A` | نام روز هفته | چهارشنبه |
| `%H` `%M` `%S` | ساعت، دقیقه، ثانیه | ۱۴:۳۰ |

همین قالب‌بندی جداگانه هم در دسترس است:

</div>

```python
from keihan_calendar import format_date, parse_date, to_jalali, to_persian_digits

format_date(jdatetime.date(1405, 9, 18), "%A %-d %B %Y")   # "چهارشنبه ۱۸ آذر ۱۴۰۵"
parse_date("۱۴۰۵/۹/۱۸")                                     # jdatetime.date(1405, 9, 18)
to_jalali(datetime.date.today())                             # Gregorian -> Jalali
```

<div dir="rtl">

## مثال کاربردی: فرم ثبت با ذخیره در دیتابیس

</div>

```python
import sqlite3
import customtkinter as ctk
import jdatetime
from keihan_calendar import CTkJalaliDateEntry

db = sqlite3.connect("app.db")
db.execute("CREATE TABLE IF NOT EXISTS visits (name TEXT, visit_date TEXT)")

app = ctk.CTk()
name = ctk.CTkEntry(app, placeholder_text="نام", justify="right")
name.pack(padx=20, pady=(20, 8), fill="x")
visit = CTkJalaliDateEntry(app, min_date=jdatetime.date.today())
visit.pack(padx=20, pady=8, fill="x")

def save():
    d = visit.get_date()
    if d is None:
        return
    db.execute("INSERT INTO visits VALUES (?, ?)", (name.get(), d.togregorian().isoformat()))
    db.commit()
    visit.clear()

ctk.CTkButton(app, text="ثبت", command=save).pack(padx=20, pady=20)
app.mainloop()
```

<div dir="rtl">

خواندن دوباره از دیتابیس: `visit.set_date(datetime.date.fromisoformat(row[1]))`.

## مرجع پارامترها

پارامترهای مشترک هر چهار ویجت:

| پارامتر | پیش‌فرض | توضیح |
|---|---|---|
| `date` | `None` | تاریخ اولیه (شمسی، میلادی یا رشته) |
| `command` | `None` | تابعی که با مقدار انتخاب‌شده صدا زده می‌شود |
| `theme` | `"light"` در tkinter، `"system"` در CTk | `light`، `dark`، `keihan`، `system` (فقط CTk) یا یک dict |
| `accent` | `None` | رنگ اصلی دلخواه، مثل `"#10B981"` |
| `min_date` / `max_date` | `None` | محدودهٔ مجاز |
| `holidays` | تعطیلات رسمی ثابت | فهرست `(ماه، روز)`، تاریخ‌ها، تابع یا `None` |
| `show_time` | `False` | انتخاب ساعت و دقیقه |
| `font_family` / `font_size` | خودکار / `11` در tkinter و `13` در CTk | فونت |
| `rtl_fix` | `None` (خودکار) | اصلاح حروف فارسی در لینوکس (پایین‌تر را ببینید) |

فقط تقویم (`JalaliCalendar`، `CTkJalaliCalendar`):

| پارامتر | پیش‌فرض | توضیح |
|---|---|---|
| `cell_size` | `40` | اندازهٔ هر خانهٔ روز (کل تقویم با آن بزرگ/کوچک می‌شود) |
| `weekend` | `(6,)` | روزهای تعطیل هفته، ۰ = شنبه |
| `show_adjacent_days` | `True` | نمایش روزهای ماه قبل/بعد |
| `show_today_button` | `True` | دکمهٔ «امروز» |
| `require_confirm` | `False` | انتخاب فقط با دکمهٔ «تأیید» نهایی شود |
| `time` / `minute_step` | ساعت فعلی / `5` | ساعت اولیه `(ساعت، دقیقه)` و گام دقیقه |
| `today_text` / `confirm_text` | «امروز» / «تأیید» | متن دکمه‌ها |
| `card`, `card_radius`, `outer_bg` | فقط tkinter | کارت گرد و رنگ پس‌زمینهٔ اطراف |
| `corner_radius`, `border_width` | فقط CTk | گردی گوشه و ضخامت حاشیه |

فقط فیلد تاریخ (`JalaliDateEntry`، `CTkJalaliDateEntry`):

| پارامتر | پیش‌فرض | توضیح |
|---|---|---|
| `date_format` | `"%Y/%m/%d"` (با ساعت: `"%Y/%m/%d  %H:%M"`) | قالب متن فیلد |
| `persian_digits` | `True` | اعداد فارسی در فیلد |
| `placeholder` | «انتخاب تاریخ» | متن فیلد خالی |
| `width` / `height` | `240` / `40` | اندازهٔ فیلد |
| `calendar_options` | `None` | dict از پارامترهای تقویمِ بازشو، مثل `{"cell_size": 44}` |

متدها:

| ویجت | متدها |
|---|---|
| همه | `get()`، `get_date()`، `set_date(value)` |
| تقویم‌ها | `get_datetime()`، `set_time(h, m)`، `show_month(y, m)`، `selected` |
| فیلدها | `get_text()`، `clear()`، `open()`، `close()`، `toggle()`، `is_open()` |
| فقط tkinter | `set_theme(theme, accent=None)` |

## لینوکس و حروف فارسی

Tk 8.6 در لینوکس حروف فارسی را جدا از هم و برعکس نشان می‌دهد (در ویندوز و مک این مشکل نیست). اگر دو بستهٔ زیر نصب باشند، ویجت‌ها در لینوکس متن خودشان را خودکار اصلاح می‌کنند:

</div>

```bash
pip install arabic-reshaper python-bidi
```

<div dir="rtl">

با `rtl_fix=True` یا `rtl_fix=False` می‌توانید این رفتار را دستی روشن یا خاموش کنید. برای برچسب‌های خودِ برنامه‌تان هم می‌توانید از همین ابزار استفاده کنید:

</div>

```python
from keihan_calendar.core import RtlText
fa = RtlText()                 # does nothing on Windows / macOS
tk.Label(root, text=fa("نام و نام خانوادگی"))
```

<div dir="rtl">

## کد قدیمی

برنامه‌هایی که با نسخهٔ قبلی نوشته شده‌اند بدون تغییر کار می‌کنند:

</div>

```python
from persian_calender import PersianDatePicker

picker = PersianDatePicker(root)   # Keihan theme, with time, like before
picker.get()                       # "۱۸ آذر ۱۴۰۵ - ۱۴:۳۰" (text, as before)
picker.get_date()                  # new: the real date object
```

<div dir="rtl">

## اجرای نمونه‌ها و تست‌ها

</div>

```bash
python examples/demo_tkinter.py
python examples/demo_customtkinter.py     # needs customtkinter

pip install pytest
python -m pytest tests
```

<div dir="rtl">

## ساختار پروژه

</div>

```
keihan_calendar/
    core.py          # calendar logic, Persian names/digits, themes, formatting (no GUI)
    tk_widgets.py    # JalaliCalendar, JalaliDateEntry (tkinter, canvas-drawn)
    ctk_widgets.py   # CTkJalaliCalendar, CTkJalaliDateEntry (CustomTkinter)
    _popup.py        # popup placement, outside-click / Esc closing
persian_calender.py  # backward-compatible PersianDatePicker
examples/            # runnable demos
tests/               # pytest tests for the core logic
docs/                # screenshots
```

<div dir="rtl">

## تغییرات نسخهٔ ۲

بازنویسی کامل با ظاهر جدید، پشتیبانی از CustomTkinter، و رفع این مشکلات نسخهٔ قبل:

- پنجرهٔ تقویم بدون انتخاب تاریخ بسته نمی‌شد و برنامه گیر می‌کرد؛ حالا Esc و کلیک بیرون آن را می‌بندند
- از بار دوم به بعد قفل (grab) پنجره فعال نمی‌شد
- نام ماه در خروجی انگلیسی بود (`Azar`) چون از `strftime("%B")` استفاده می‌شد
- ترتیب روزها چپ‌به‌راست بود (شنبه سمت چپ)
- تقویم همیشه گوشهٔ بالای صفحه باز می‌شد، نه زیر فیلد
- پررنگی «امروز» بعد از عوض کردن ماه روی خانهٔ دیگری باقی می‌ماند
- انتخاب روز دیگر، رنگ «امروز» را پاک می‌کرد
- خروجی فقط متن بود؛ حالا شیء تاریخ برمی‌گردد
- وابستگی `persian_tools` حذف شد

</div>
