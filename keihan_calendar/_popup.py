"""Popup placement and closing logic shared by the tkinter and CTk entries."""
from __future__ import annotations

import sys

IS_WINDOWS = sys.platform.startswith("win")
#: colour made transparent on Windows so popups get real rounded corners
TRANSPARENT_KEY = "#010203"


def place_below(anchor, popup, gap: int = 6) -> None:
    """Put ``popup`` under ``anchor``, right edges aligned (RTL), or above
    it when there is no room below; keep it on the screen."""
    popup.update_idletasks()
    width, height = popup.winfo_reqwidth(), popup.winfo_reqheight()
    screen_w, screen_h = popup.winfo_screenwidth(), popup.winfo_screenheight()
    x = anchor.winfo_rootx() + anchor.winfo_width() - width
    y = anchor.winfo_rooty() + anchor.winfo_height() + gap
    if y + height > screen_h - 8:
        y = anchor.winfo_rooty() - height - gap
    x = max(8, min(x, screen_w - width - 8))
    y = max(8, y)
    popup.geometry(f"+{x}+{y}")


class OutsideClickCloser:
    """Grab the pointer while ``popup`` is open and call ``close`` when the
    user clicks anywhere outside it or presses Escape."""

    def __init__(self, popup, close):
        self.popup = popup
        self.close = close
        popup.bind("<ButtonPress>", self._on_press, add="+")
        popup.bind("<Escape>", lambda e: close(), add="+")

    def _on_press(self, event):
        p = self.popup
        x, y = event.x_root, event.y_root
        inside = (p.winfo_rootx() <= x < p.winfo_rootx() + p.winfo_width() and
                  p.winfo_rooty() <= y < p.winfo_rooty() + p.winfo_height())
        if not inside:
            self.close()
            return "break"
        return None

    def grab(self, focus_widget=None, tries: int = 20):
        """Grab once the window is viewable (an unmapped window cannot)."""
        try:
            self.popup.grab_set()
        except Exception:
            if tries:
                self.popup.after(15, lambda: self.grab(focus_widget, tries - 1))
            return
        # CustomTkinter moves focus to the clicked widget in a bind_all
        # handler that runs after ours, so take focus a moment later
        self.popup.after(30, lambda: self._focus(focus_widget))

    def _focus(self, widget):
        try:
            self.popup.focus_force()
            (widget or self.popup).focus_set()
        except Exception:
            pass

    def release(self):
        try:
            self.popup.grab_release()
        except Exception:
            pass
