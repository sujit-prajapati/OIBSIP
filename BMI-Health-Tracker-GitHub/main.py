"""BMI Health Tracker — Main Desktop Application Entry Point.

Oasis Infobyte Python Programming Internship – Task 2 (Advanced Tier)
A professional desktop application for multi-user BMI calculation,
historical record management, and visual analytics.
"""

from __future__ import annotations

import logging
import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

import bmi_calculator as bc
import database as db
import graph
from ui import theme
from ui.views import AboutView, AnalyticsView, CalculatorView, DashboardView, HistoryView
from ui.widgets import ManageProfilesDialog

logger = logging.getLogger("bmi_app.main")


class BMITrackerApp(tk.Tk):
    """Main Application Window for BMI Health Tracker."""

    def __init__(self):
        super().__init__()
        self.title("BMI HEALTH TRACKER")
        self.geometry("1120x760")
        self.minsize(980, 660)
        self.configure(bg=theme.BG_MAIN)

        # Install callback exception handler for graceful degradation
        self.report_callback_exception = self._on_callback_exception

        # Apply dark window title bar (Fixes D7)
        theme.apply_dark_title_bar(self)
        self._set_window_icon()

        # Initialize database
        db.create_database()

        # State management
        self.users = db.get_all_users()
        self.current_user = self.users[0] if self.users else "Default User"
        if not self.users:
            db.get_or_create_user(self.current_user)
            self.users = [self.current_user]

        self.active_page_name = "dashboard"
        self.pages: Dict[str, tk.Frame] = {}
        self.nav_items_widgets: Dict[str, Dict[str, Any]] = {}

        # Configure ttk styles
        theme.apply_theme_styles(self)

        # Build application shell
        self._build_header()
        self._build_layout()

        # Register and display initial view
        self.show_page("dashboard")
        logger.info("Application started successfully")

    def _set_window_icon(self):
        """Set programmatic medical cross icon without external file dependency."""
        try:
            icon_img = tk.PhotoImage(width=32, height=32)
            for y in range(32):
                for x in range(32):
                    if (12 <= x <= 19 and 6 <= y <= 25) or (6 <= x <= 25 and 12 <= y <= 19):
                        icon_img.put(theme.TEAL_ACCENT, (x, y))
            self.iconphoto(True, icon_img)
            self._icon_img = icon_img
        except Exception as exc:
            logger.debug("Could not set window icon: %s", exc)

    def _on_callback_exception(self, exc, val, tb):
        """Log unexpected callback errors and display friendly notice without crashing."""
        logger.error("Unhandled Tkinter callback exception: %s: %s", getattr(exc, "__name__", "Exception"), val)
        try:
            messagebox.showerror(
                "Application Notice",
                "An unexpected issue occurred while executing this action.\nDetails have been logged safely to app.log.",
                parent=self
            )
        except Exception:
            pass

    def _get_initials(self, name: str) -> str:
        parts = name.strip().split()
        if not parts:
            return "??"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    def _build_header(self):
        """Build top application bar containing title, subtitle, and user profile controls (Fixes D4)."""
        # Header with minimum 78px height to prevent text clipping at all scaling levels (D4)
        self.header_frame = tk.Frame(self, bg=theme.BG_SIDEBAR, height=78, padx=24, pady=12)
        self.header_frame.pack(side=tk.TOP, fill=tk.X)
        self.header_frame.pack_propagate(False)

        # Brand Title & Subtitle (Left Side)
        brand_frame = tk.Frame(self.header_frame, bg=theme.BG_SIDEBAR)
        brand_frame.pack(side=tk.LEFT, fill=tk.Y)

        title_lbl = tk.Label(
            brand_frame,
            text="⚕  BMI HEALTH TRACKER",
            font=theme.FONT_H1,
            fg=theme.TEAL_ACCENT,
            bg=theme.BG_SIDEBAR
        )
        title_lbl.pack(anchor="w")

        subtitle_lbl = tk.Label(
            brand_frame,
            text="Track your health. Understand your progress.",
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_SIDEBAR
        )
        subtitle_lbl.pack(anchor="w", pady=(2, 0))

        # User Switcher Panel (Right Side)
        user_panel = tk.Frame(self.header_frame, bg=theme.BG_SIDEBAR)
        user_panel.pack(side=tk.RIGHT, fill=tk.Y)

        # Initials Avatar Badge
        self.avatar_lbl = tk.Label(
            user_panel,
            text=self._get_initials(self.current_user),
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_WHITE,
            bg=theme.TEAL_PRIMARY,
            padx=8,
            pady=4,
            relief="flat"
        )
        self.avatar_lbl.pack(side=tk.LEFT, padx=(0, 10))

        user_tag_lbl = tk.Label(
            user_panel,
            text="Profile:",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_SIDEBAR
        )
        user_tag_lbl.pack(side=tk.LEFT, padx=(0, 8))

        self.user_var = tk.StringVar(value=self.current_user)
        self.user_dropdown = ttk.Combobox(
            user_panel,
            textvariable=self.user_var,
            values=self.users,
            state="readonly",
            width=16,
            style="Custom.TCombobox"
        )
        self.user_dropdown.pack(side=tk.LEFT, padx=(0, 10))
        self.user_dropdown.bind("<<ComboboxSelected>>", self._on_user_selected)

        # "+ New Profile" Button
        new_user_btn = tk.Button(
            user_panel,
            text="+ New Profile",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.TEAL_PRIMARY,
            fg=theme.TEXT_WHITE,
            activebackground=theme.TEAL_HOVER,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=10,
            pady=6,
            cursor="hand2",
            command=self._open_new_user_dialog
        )
        new_user_btn.pack(side=tk.LEFT, padx=(0, 6))

        # "Manage Profiles" Button
        manage_btn = tk.Button(
            user_panel,
            text="⚙ Manage",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_MUTED,
            activebackground=theme.BORDER_COLOR,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=8,
            pady=6,
            cursor="hand2",
            command=self._open_manage_profiles_dialog
        )
        manage_btn.pack(side=tk.LEFT)

    def _build_layout(self):
        """Construct the split layout: left navigation sidebar and right content canvas."""
        main_container = tk.Frame(self, bg=theme.BG_MAIN)
        main_container.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Left Sidebar
        self.sidebar_frame = tk.Frame(main_container, bg=theme.BG_SIDEBAR, width=224)
        self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar_frame.pack_propagate(False)

        # Sidebar Header Logo Mark
        sidebar_brand = tk.Frame(self.sidebar_frame, bg=theme.BG_SIDEBAR, padx=18, pady=16)
        sidebar_brand.pack(fill=tk.X)

        tk.Label(
            sidebar_brand,
            text="NAVIGATION",
            font=theme.FONT_TINY_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_SIDEBAR
        ).pack(anchor="w")

        # Navigation Buttons with 3px Teal Accent Indicators
        nav_items = [
            ("dashboard", "📊  Dashboard"),
            ("calculator", "⚖️  BMI Calculator"),
            ("history", "📋  History Records"),
            ("analytics", "📈  Trend Analytics"),
            ("about", "ℹ️  About Application")
        ]

        for page_id, text in nav_items:
            row_frame = tk.Frame(self.sidebar_frame, bg=theme.BG_SIDEBAR)
            row_frame.pack(fill=tk.X, pady=1)

            # 3px accent bar indicator
            accent_bar = tk.Frame(row_frame, bg=theme.BG_SIDEBAR, width=3)
            accent_bar.pack(side=tk.LEFT, fill=tk.Y)

            btn = tk.Button(
                row_frame,
                text=text,
                font=theme.FONT_BODY,
                fg=theme.TEXT_MUTED,
                bg=theme.BG_SIDEBAR,
                activebackground=theme.BG_CARD_LIGHT,
                activeforeground=theme.TEXT_WHITE,
                relief="flat",
                bd=0,
                anchor="w",
                padx=16,
                pady=11,
                cursor="hand2",
                command=lambda p=page_id: self.show_page(p)
            )
            btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            self.nav_items_widgets[page_id] = {
                "row": row_frame,
                "accent": accent_bar,
                "button": btn
            }

        # Bottom Profile Card in Sidebar
        self.sidebar_profile_card = tk.Frame(self.sidebar_frame, bg=theme.BG_CARD, padx=12, pady=12)
        self.sidebar_profile_card.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=16)

        self.sb_profile_name = tk.Label(
            self.sidebar_profile_card,
            text=f"👤 {self.current_user}",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD,
            anchor="w"
        )
        self.sb_profile_name.pack(fill=tk.X)

        self.sb_record_count = tk.Label(
            self.sidebar_profile_card,
            text="0 records logged",
            font=theme.FONT_TINY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
            anchor="w"
        )
        self.sb_record_count.pack(fill=tk.X, pady=(2, 6))

        sb_badge = tk.Label(
            self.sidebar_profile_card,
            text="WHO Standard • Task 2",
            font=theme.FONT_TINY_BOLD,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEAL_ACCENT,
            padx=6,
            pady=2
        )
        sb_badge.pack(anchor="w")

        # Right Content Area
        self.content_container = tk.Frame(main_container, bg=theme.BG_MAIN)
        self.content_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Initialize Page Views
        self.pages["dashboard"] = DashboardView(self.content_container, self)
        self.pages["calculator"] = CalculatorView(self.content_container, self)
        self.pages["history"] = HistoryView(self.content_container, self)
        self.pages["analytics"] = AnalyticsView(self.content_container, self)
        self.pages["about"] = AboutView(self.content_container, self)

    def show_page(self, page_name: str):
        """Bring the requested page view to front and update navigation highlighting with 3px accent bar."""
        if page_name not in self.pages:
            logger.warning("Attempted navigation to unknown page: %s", page_name)
            return

        self.active_page_name = page_name

        # Update button highlights and 3px accent bars
        for name, item in self.nav_items_widgets.items():
            btn = item["button"]
            accent = item["accent"]
            if name == page_name:
                accent.configure(bg=theme.TEAL_PRIMARY)
                btn.configure(
                    bg=theme.BG_CARD_LIGHT,
                    fg=theme.TEAL_ACCENT,
                    font=theme.FONT_BODY_BOLD
                )
            else:
                accent.configure(bg=theme.BG_SIDEBAR)
                btn.configure(
                    bg=theme.BG_SIDEBAR,
                    fg=theme.TEXT_MUTED,
                    font=theme.FONT_BODY
                )

        # Show target page and refresh its data
        for name, page in self.pages.items():
            if name == page_name:
                page.pack(fill=tk.BOTH, expand=True)
                if hasattr(page, "refresh"):
                    page.refresh()
            else:
                page.pack_forget()

        self._refresh_sidebar_profile_card()

    def _refresh_sidebar_profile_card(self):
        """Update profile name and record count on sidebar card."""
        count = db.get_user_record_count(self.current_user)
        self.sb_profile_name.config(text=f"👤 {self.current_user}")
        self.sb_record_count.config(text=f"{count} record{'s' if count != 1 else ''} logged")
        self.avatar_lbl.config(text=self._get_initials(self.current_user))

    def set_current_user(self, username: str):
        """Set active user and refresh all dependent views."""
        clean_user = username.strip()
        if not clean_user:
            return

        self.current_user = clean_user
        self.user_var.set(clean_user)

        # Refresh dropdown values
        self.users = db.get_all_users()
        if clean_user not in self.users:
            self.users.append(clean_user)
        self.user_dropdown["values"] = self.users

        self._refresh_sidebar_profile_card()

        # Notify active page
        current_view = self.pages.get(self.active_page_name)
        if current_view and hasattr(current_view, "refresh"):
            current_view.refresh()

        logger.info("Active user profile switched")

    def _on_user_selected(self, event=None):
        selected = self.user_var.get().strip()
        if selected:
            self.set_current_user(selected)

    def _open_new_user_dialog(self):
        """Open modal dialog to register a new user profile."""
        dialog = tk.Toplevel(self)
        dialog.title("Create New Profile")
        dialog.geometry("380x210")
        dialog.resizable(False, False)
        dialog.configure(bg=theme.BG_CARD)
        dialog.transient(self)
        dialog.grab_set()

        theme.apply_dark_title_bar(dialog)

        x = self.winfo_x() + (self.winfo_width() // 2) - 190
        y = self.winfo_y() + (self.winfo_height() // 2) - 105
        dialog.geometry(f"+{max(0, x)}+{max(0, y)}")

        lbl_title = tk.Label(
            dialog,
            text="Add New Profile",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        )
        lbl_title.pack(anchor="w", padx=24, pady=(20, 4))

        lbl_desc = tk.Label(
            dialog,
            text="Enter username to track individual health records:",
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        lbl_desc.pack(anchor="w", padx=24, pady=(0, 12))

        entry_user = tk.Entry(
            dialog,
            font=theme.FONT_BODY,
            bg=theme.BG_INPUT,
            fg=theme.TEXT_WHITE,
            insertbackground=theme.TEXT_WHITE,
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=theme.BORDER_COLOR,
            highlightcolor=theme.TEAL_ACCENT
        )
        entry_user.pack(fill=tk.X, padx=24, pady=(0, 16))
        entry_user.focus_set()

        btn_box = tk.Frame(dialog, bg=theme.BG_CARD)
        btn_box.pack(fill=tk.X, padx=24, pady=(0, 16))

        def on_save():
            name = entry_user.get().strip()
            if not name:
                messagebox.showwarning("Validation Error", "Username cannot be blank.", parent=dialog)
                return

            res = db.get_or_create_user(name)
            if res:
                self.set_current_user(res[1])
                dialog.destroy()
            else:
                messagebox.showerror("Database Error", "Failed to register new profile in database.", parent=dialog)

        btn_save = tk.Button(
            btn_box,
            text="Create Profile",
            font=theme.FONT_BODY_BOLD,
            bg=theme.TEAL_PRIMARY,
            fg=theme.TEXT_WHITE,
            activebackground=theme.TEAL_HOVER,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=14,
            pady=6,
            cursor="hand2",
            command=on_save
        )
        btn_save.pack(side=tk.RIGHT)

        btn_cancel = tk.Button(
            btn_box,
            text="Cancel",
            font=theme.FONT_BODY,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_MUTED,
            activebackground=theme.BORDER_COLOR,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            command=dialog.destroy
        )
        btn_cancel.pack(side=tk.RIGHT, padx=(0, 8))

    def _open_manage_profiles_dialog(self):
        """Open modal dialog to manage, rename, and delete profiles."""
        ManageProfilesDialog(self, on_profiles_changed=self._on_profiles_reloaded)

    def _on_profiles_reloaded(self):
        """Callback when profiles are renamed or deleted in ManageProfilesDialog."""
        self.users = db.get_all_users()
        if not self.users:
            db.get_or_create_user("Default User")
            self.users = ["Default User"]

        if self.current_user not in self.users:
            self.current_user = self.users[0]

        self.user_var.set(self.current_user)
        self.user_dropdown["values"] = self.users
        self.show_page(self.active_page_name)


def main():
    """Application main entry point."""
    try:
        app = BMITrackerApp()
        app.mainloop()
    except Exception as exc:
        logger.critical("Fatal error in application loop: %s", exc, exc_info=True)
        messagebox.showerror("Fatal Error", f"A fatal error occurred:\n{exc}")


if __name__ == "__main__":
    main()
