import time
from typing import Optional, Tuple
import pygetwindow as gw
import pyautogui


def find_window_by_title(title_substring: str) -> Optional[gw.Win32Window]:
    """Return first window whose title contains the substring (case-insensitive)."""
    for w in gw.getAllWindows():
        try:
            if title_substring.lower() in w.title.lower():
                return w
        except Exception:
            continue
    return None


def find_exact_window(title_exact: str) -> Optional[gw.Win32Window]:
    """Return first window whose title matches exactly (after strip)."""
    for w in gw.getAllWindows():
        try:
            if w.title.strip() == title_exact:
                return w
        except Exception:
            continue
    return None


def focus_window(window: gw.Win32Window) -> bool:
    try:
        window.activate()
        time.sleep(0.2)
        return True
    except Exception:
        try:
            window.minimize()
            window.maximize()
            time.sleep(0.2)
            return True
        except Exception:
            return False


def get_window_region(window: gw.Win32Window) -> Tuple[int, int, int, int]:
    left, top, right, bottom = window.left, window.top, window.right, window.bottom
    return (left, top, right - left, bottom - top)


def get_active_screen_region() -> Tuple[int, int, int, int]:
    w, h = pyautogui.size()
    return (0, 0, w, h)
