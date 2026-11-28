"""Design tokens, typography scales, color palettes, and ttk style configurations.

Adheres strictly to WCAG AA contrast (minimum 4.5:1 for body text, 3:1 for large text).
Provides dark title bar integration for Windows 10/11.
"""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk
from typing import Tuple

# ==============================================================================
# COLOR TOKENS (Slate Navy & Emerald / Teal Theme)
# ==============================================================================
BG_MAIN = "#0F172A"        # Deep Slate 900
BG_SIDEBAR = "#090D16"     # Darker Navy 950
BG_CARD = "#1E293B"        # Slate 800
BG_CARD_LIGHT = "#27354A"  # Slate 750 (elevated panels, table headers)
BG_INPUT = "#1E293B"       # Dark entry input
BORDER_COLOR = "#334155"   # Slate 700 (subtle container border)
BORDER_FOCUS = "#14B8A6"   # Teal 500 (focused entry border)

# Typography Colors (Checked against WCAG AA >= 4.5:1 on dark surfaces)
TEXT_WHITE = "#F8FAFC"     # Slate 50 (primary text, 13.98:1 contrast on BG_CARD)
TEXT_MUTED = "#94A3B8"     # Slate 400 (secondary text, 5.71:1 contrast on BG_CARD)
TEXT_SUBTLE = "#94A3B8"    # Elevated from low contrast to 5.71:1 (Fixes D8)

# Interactive / Button Colors
TEAL_PRIMARY = "#0F766E"   # Teal 700 (5.23:1 contrast with white text, Fixes D8)
TEAL_HOVER = "#115E59"     # Teal 800 (darker hover state)
TEAL_ACCENT = "#14B8A6"    # Teal 500 (vibrant accents and active indicators)

# Semantic Category Colors (World Health Organization standard ranges)
CATEGORY_UNDERWEIGHT = "#38BDF8"  # Sky Blue (< 18.5)
CATEGORY_NORMAL = "#10B981"       # Emerald Green (18.5 - 24.9)
CATEGORY_OVERWEIGHT = "#F59E0B"   # Warm Amber (25.0 - 29.9)
CATEGORY_OBESE = "#EF4444"        # Crimson Red (>= 30.0)

# Alert & Status Colors
DANGER_RED = "#EF4444"
DANGER_BG = "#450A0A"
DANGER_BORDER = "#B91C1C"
SUCCESS_GREEN = "#10B981"
WARNING_AMBER = "#F59E0B"
INFO_SKY = "#38BDF8"

# ==============================================================================
# TYPOGRAPHY SCALE (Minimum font size 9 pt everywhere, Fixes D8)
# ==============================================================================
FONT_FAMILY = "Segoe UI"
FONT_DISPLAY = ("Segoe UI", 24, "bold")
FONT_H1 = ("Segoe UI", 20, "bold")
FONT_H2 = ("Segoe UI", 14, "bold")
FONT_H3 = ("Segoe UI", 12, "bold")
FONT_BODY_BOLD = ("Segoe UI", 10, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_CAPTION_BOLD = ("Segoe UI", 9, "bold")
FONT_CAPTION = ("Segoe UI", 9)
FONT_TINY_BOLD = ("Segoe UI", 9, "bold")
FONT_TINY = ("Segoe UI", 9)

# ==============================================================================
# SPACING TOKENS (Grid & padding consistency)
# ==============================================================================
SPACE_XS = 4
SPACE_SM = 8
SPACE_MD = 12
SPACE_LG = 16
SPACE_XL = 24


def apply_theme_styles(root: tk.Tk) -> ttk.Style:
    """Configure ttk theme and custom widget styles for a cohesive dark aesthetic.

    Fixes:
    - D5: Readonly combobox styling and dropdown listbox dark colors.
    - D6: Custom flat dark scrollbar style.
    """
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    # 1. Custom Treeview for historical records table
    style.configure(
        "Custom.Treeview",
        background=BG_CARD,
        foreground=TEXT_WHITE,
        fieldbackground=BG_CARD,
        borderwidth=0,
        rowheight=32,
        font=FONT_BODY
    )
    style.configure(
        "Custom.Treeview.Heading",
        background=BG_CARD_LIGHT,
        foreground=TEXT_WHITE,
        font=FONT_BODY_BOLD,
        borderwidth=1,
        relief="flat"
    )
    style.map(
        "Custom.Treeview",
        background=[("selected", TEAL_PRIMARY)],
        foreground=[("selected", TEXT_WHITE)]
    )
    style.map(
        "Custom.Treeview.Heading",
        background=[("active", TEAL_HOVER)]
    )

    # 2. Custom Combobox (Fixes D5)
    style.configure(
        "Custom.TCombobox",
        background=BG_CARD_LIGHT,
        foreground=TEXT_WHITE,
        fieldbackground=BG_CARD_LIGHT,
        darkcolor=BORDER_COLOR,
        lightcolor=BORDER_COLOR,
        arrowcolor=TEXT_WHITE,
        bordercolor=BORDER_COLOR,
        padding=4
    )
    style.map(
        "Custom.TCombobox",
        fieldbackground=[("readonly", BG_CARD_LIGHT), ("disabled", BG_MAIN)],
        background=[("readonly", BG_CARD_LIGHT), ("active", TEAL_HOVER)],
        foreground=[("readonly", TEXT_WHITE), ("disabled", TEXT_MUTED)],
        selectbackground=[("readonly", TEAL_PRIMARY)],
        selectforeground=[("readonly", TEXT_WHITE)]
    )

    # Dark listbox for combobox popup dropdowns (Fixes D5)
    root.option_add("*TCombobox*Listbox.background", BG_CARD_LIGHT)
    root.option_add("*TCombobox*Listbox.foreground", TEXT_WHITE)
    root.option_add("*TCombobox*Listbox.selectBackground", TEAL_PRIMARY)
    root.option_add("*TCombobox*Listbox.selectForeground", TEXT_WHITE)
    root.option_add("*TCombobox*Listbox.borderwidth", 1)
    root.option_add("*TCombobox*Listbox.relief", "flat")

    # 3. Custom Dark Scrollbar (Fixes D6)
    style.configure(
        "Dark.Vertical.TScrollbar",
        background=BORDER_COLOR,
        troughcolor=BG_MAIN,
        bordercolor=BG_MAIN,
        arrowcolor=TEXT_MUTED,
        relief="flat"
    )
    style.map(
        "Dark.Vertical.TScrollbar",
        background=[("active", TEAL_PRIMARY), ("pressed", TEAL_HOVER)]
    )

    return style


def apply_dark_title_bar(window: tk.Tk) -> bool:
    """Request Windows 10/11 immersive dark mode on the window title bar (Fixes D7).

    Returns True if successfully applied, False on failure or unsupported platform.
    """
    if sys.platform != "win32":
        return False

    try:
        import ctypes
        from ctypes import c_int, byref, sizeof

        # Force window visibility to get a valid HWND
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        if not hwnd:
            hwnd = window.winfo_id()

        # DWMWA_USE_IMMERSIVE_DARK_MODE: 20 (Windows 11 / Windows 10 build 19041+)
        # Fallback attribute: 19 (older Windows 10 builds)
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        DWMWA_USE_IMMERSIVE_DARK_MODE_BEFORE_20H1 = 19
        value = c_int(1)

        result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd,
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            byref(value),
            sizeof(value)
        )
        if result != 0:
            result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_USE_IMMERSIVE_DARK_MODE_BEFORE_20H1,
                byref(value),
                sizeof(value)
            )
        return result == 0
    except Exception:
        return False
