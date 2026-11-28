"""Reusable custom Tkinter widgets for BMI Health Tracker.

Includes:
- ScrollableFrame (leak-free mousewheel scrolling with dark scrollbar, D6)
- SegmentedControl (modern pill / tab selector)
- Toast (non-blocking transient notification)
- BmiScaleBar (Canvas-rendered WHO segmented gauge with marker)
- BmiSparkline (Canvas-rendered recent BMI sparkline with delta)
- Card (themed container panel)
- ManageProfilesDialog (profile listing, renaming, safe deletion)
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

import database as db
from ui import theme


class Card(tk.Frame):
    """Themed panel container with dark background and subtle border."""

    def __init__(self, parent, **kwargs):
        kwargs.setdefault("bg", theme.BG_CARD)
        kwargs.setdefault("highlightbackground", theme.BORDER_COLOR)
        kwargs.setdefault("highlightthickness", 1)
        kwargs.setdefault("padx", theme.SPACE_LG)
        kwargs.setdefault("pady", theme.SPACE_LG)
        super().__init__(parent, **kwargs)


class ScrollableFrame(tk.Frame):
    """Reusable scrollable frame with localized mouse-wheel bindings (Fixes D6).

    Binds mousewheel strictly on <Enter> and unbinds on <Leave> to prevent global leaks.
    """

    def __init__(self, parent, bg: str = theme.BG_MAIN, **kwargs):
        super().__init__(parent, bg=bg, **kwargs)
        self.bg = bg

        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, borderwidth=0)
        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
            style="Dark.Vertical.TScrollbar"
        )
        self.scroll_content = tk.Frame(self.canvas, bg=bg)

        # Ensure scroll region adjusts with content size
        self.scroll_content.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self._window_id = self.canvas.create_window((0, 0), window=self.scroll_content, anchor="nw")

        # Stretch inner content width to canvas width
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self._window_id, width=e.width)
        )

        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Localized mousewheel bindings (Fixes D6)
        self.scroll_content.bind("<Enter>", self._bind_mousewheel)
        self.scroll_content.bind("<Leave>", self._unbind_mousewheel)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

    def _bind_mousewheel(self, event=None):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, event=None):
        self.canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        # On Windows, event.delta is typically +/- 120 per notch
        if event.delta:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def scroll_to_top(self):
        """Reset view to top."""
        self.canvas.yview_moveto(0)


class SegmentedControl(tk.Frame):
    """Modern horizontal segmented pill/tab button selector."""

    def __init__(
        self,
        parent,
        options: List[Tuple[str, str]],  # List of (Display_Label, Value_Code)
        initial_value: Optional[str] = None,
        on_change: Optional[Callable[[str], None]] = None,
        **kwargs
    ):
        kwargs.setdefault("bg", theme.BG_CARD_LIGHT)
        kwargs.setdefault("padx", 2)
        kwargs.setdefault("pady", 2)
        super().__init__(parent, **kwargs)

        self.options = options
        self.on_change = on_change
        self.selected_value = initial_value if initial_value is not None else options[0][1]
        self.buttons: Dict[str, tk.Button] = {}

        for label, val in options:
            btn = tk.Button(
                self,
                text=label,
                font=theme.FONT_CAPTION_BOLD,
                relief="flat",
                bd=0,
                padx=12,
                pady=5,
                cursor="hand2",
                command=lambda v=val: self.set_value(v)
            )
            btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=1)
            self.buttons[val] = btn

        self._update_button_visuals()

    def set_value(self, val: str, trigger_callback: bool = True):
        """Set the active option value and refresh visuals."""
        if val != self.selected_value and val in self.buttons:
            self.selected_value = val
            self._update_button_visuals()
            if trigger_callback and self.on_change:
                self.on_change(val)

    def get_value(self) -> str:
        return self.selected_value

    def _update_button_visuals(self):
        for val, btn in self.buttons.items():
            if val == self.selected_value:
                btn.configure(
                    bg=theme.TEAL_PRIMARY,
                    fg=theme.TEXT_WHITE,
                    activebackground=theme.TEAL_HOVER,
                    activeforeground=theme.TEXT_WHITE
                )
            else:
                btn.configure(
                    bg=theme.BG_CARD_LIGHT,
                    fg=theme.TEXT_MUTED,
                    activebackground=theme.BORDER_COLOR,
                    activeforeground=theme.TEXT_WHITE
                )


class Toast(tk.Frame):
    """Non-blocking transient notification banner that auto-hides (Phase 3)."""

    def __init__(self, parent, **kwargs):
        kwargs.setdefault("bg", theme.TEAL_PRIMARY)
        kwargs.setdefault("padx", theme.SPACE_MD)
        kwargs.setdefault("pady", theme.SPACE_SM)
        kwargs.setdefault("highlightbackground", theme.TEAL_ACCENT)
        kwargs.setdefault("highlightthickness", 1)
        super().__init__(parent, **kwargs)

        self.label = tk.Label(
            self,
            text="",
            font=theme.FONT_BODY_BOLD,
            fg=theme.TEXT_WHITE,
            bg=theme.TEAL_PRIMARY
        )
        self.label.pack(side=tk.LEFT, padx=(0, theme.SPACE_SM))
        self._hide_timer = None

    def show(self, message: str, duration_ms: int = 3000):
        """Display toast message and automatically hide after duration_ms."""
        self.label.config(text=message)
        self.place(relx=0.5, rely=0.92, anchor="s")
        self.lift()

        if self._hide_timer is not None:
            self.after_cancel(self._hide_timer)
        self._hide_timer = self.after(duration_ms, self.hide)

    def hide(self):
        """Dismiss toast banner."""
        self.place_forget()
        self._hide_timer = None


class BmiScaleBar(tk.Canvas):
    """Canvas-rendered horizontal WHO category gauge with a pointer marker at current BMI (Phase 3)."""

    def __init__(self, parent, width: int = 400, height: int = 36, **kwargs):
        kwargs.setdefault("bg", theme.BG_CARD)
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(parent, width=width, height=height, **kwargs)
        self.gauge_width = width
        self.gauge_height = height
        self.current_bmi: Optional[float] = None
        self.bind("<Configure>", self._on_resize)
        self.draw_scale(None)

    def _on_resize(self, event):
        if event.width > 20:
            self.gauge_width = event.width
            self.draw_scale(self.current_bmi)

    def draw_scale(self, bmi: Optional[float]):
        """Render segmented WHO gauge and pointer at specified BMI."""
        self.current_bmi = bmi
        self.delete("all")

        w = self.gauge_width
        bar_y = 12
        bar_h = 10
        radius = 4

        # BMI range mapped to gauge: 14.0 to 36.0 (total range = 22.0)
        min_bmi = 14.0
        max_bmi = 36.0
        total_span = max_bmi - min_bmi

        def bmi_to_x(val: float) -> float:
            clamped = max(min_bmi, min(max_bmi, val))
            return ((clamped - min_bmi) / total_span) * (w - 16) + 8

        x18_5 = bmi_to_x(18.5)
        x25_0 = bmi_to_x(25.0)
        x30_0 = bmi_to_x(30.0)

        # Draw segmented segments
        # 1. Underweight (< 18.5)
        self.create_rectangle(8, bar_y, x18_5, bar_y + bar_h, fill=theme.CATEGORY_UNDERWEIGHT, outline="")
        # 2. Normal (18.5 - 24.9)
        self.create_rectangle(x18_5, bar_y, x25_0, bar_y + bar_h, fill=theme.CATEGORY_NORMAL, outline="")
        # 3. Overweight (25.0 - 29.9)
        self.create_rectangle(x25_0, bar_y, x30_0, bar_y + bar_h, fill=theme.CATEGORY_OVERWEIGHT, outline="")
        # 4. Obese (>= 30.0)
        self.create_rectangle(x30_0, bar_y, w - 8, bar_y + bar_h, fill=theme.CATEGORY_OBESE, outline="")

        # Draw threshold tick markers
        for x, label in [(x18_5, "18.5"), (x25_0, "25"), (x30_0, "30")]:
            self.create_line(x, bar_y, x, bar_y + bar_h + 3, fill=theme.BG_CARD, width=1.5)
            self.create_text(x, bar_y + bar_h + 9, text=label, fill=theme.TEXT_MUTED, font=theme.FONT_CAPTION)

        # Draw pointer if BMI is present
        if bmi is not None and bmi > 0:
            px = bmi_to_x(bmi)
            # Upward triangle pointer
            self.create_polygon(
                px, bar_y - 2,
                px - 6, bar_y - 9,
                px + 6, bar_y - 9,
                fill=theme.TEXT_WHITE,
                outline=theme.BG_MAIN,
                width=1
            )


class BmiSparkline(tk.Canvas):
    """Canvas-rendered mini trendline of the last up to 10 BMI records (Phase 3)."""

    def __init__(self, parent, width: int = 180, height: int = 50, **kwargs):
        kwargs.setdefault("bg", theme.BG_CARD)
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(parent, width=width, height=height, **kwargs)
        self.spark_width = width
        self.spark_height = height
        self.bind("<Configure>", self._on_resize)
        self.records: List[Dict[str, Any]] = []

    def _on_resize(self, event):
        if event.width > 20:
            self.spark_width = event.width
            self.draw_sparkline(self.records)

    def draw_sparkline(self, records: List[Dict[str, Any]]):
        """Render smooth sparkline from chronological records."""
        self.records = records
        self.delete("all")

        w = self.spark_width
        h = self.spark_height

        if not records:
            self.create_text(
                w / 2, h / 2,
                text="No measurements recorded yet",
                fill=theme.TEXT_MUTED,
                font=theme.FONT_CAPTION,
                justify="center"
            )
            return

        bmis = [float(r["bmi"]) for r in records[-10:]]

        if len(bmis) == 1:
            self.create_text(
                w / 2, h / 2,
                text="Trend line requires 2+ measurements\nLog your next check-in to track progress",
                fill=theme.TEXT_MUTED,
                font=theme.FONT_CAPTION,
                justify="center"
            )
            return

        min_val = min(bmis)
        max_val = max(bmis)
        val_range = max_val - min_val
        if val_range < 0.2:
            val_range = 1.0  # Avoid flat division by zero

        pad_x = 10
        pad_y = 8
        avail_w = w - (2 * pad_x)
        avail_h = h - (2 * pad_y)

        step_x = avail_w / (len(bmis) - 1)

        points = []
        for i, val in enumerate(bmis):
            x = pad_x + (i * step_x)
            y = h - pad_y - ((val - min_val) / val_range * avail_h)
            points.append((x, y))

        # Draw trend lines
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            self.create_line(x1, y1, x2, y2, fill=theme.TEAL_ACCENT, width=2, capstyle=tk.ROUND)

        # Draw markers
        for x, y in points[:-1]:
            self.create_oval(x - 2, y - 2, x + 2, y + 2, fill=theme.TEAL_ACCENT, outline="")

        # Highlight final point
        last_x, last_y = points[-1]
        self.create_oval(
            last_x - 4, last_y - 4, last_x + 4, last_y + 4,
            fill=theme.TEXT_WHITE, outline=theme.TEAL_PRIMARY, width=2
        )


class ManageProfilesDialog(tk.Toplevel):
    """Modal dialog allowing users to view, create, rename, and safely delete profiles (Phase 3)."""

    def __init__(self, parent, on_profiles_changed: Callable[[], None]):
        super().__init__(parent)
        self.parent = parent
        self.on_profiles_changed = on_profiles_changed

        self.title("Manage Profiles")
        self.geometry("440x480")
        self.minsize(400, 420)
        self.configure(bg=theme.BG_CARD)
        self.transient(parent)
        self.grab_set()

        theme.apply_dark_title_bar(self)
        self._build_ui()
        self._load_profiles()

    def _build_ui(self):
        container = tk.Frame(self, bg=theme.BG_CARD, padx=theme.SPACE_LG, pady=theme.SPACE_LG)
        container.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            container,
            text="Profile Management",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w")

        tk.Label(
            container,
            text="Manage health tracking profiles and their record counts:",
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(2, theme.SPACE_MD))

        # Profile Listbox with Dark Scrollbar
        list_frame = tk.Frame(container, bg=theme.BG_CARD)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, theme.SPACE_MD))

        self.profile_listbox = tk.Listbox(
            list_frame,
            font=theme.FONT_BODY,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_WHITE,
            selectbackground=theme.TEAL_PRIMARY,
            selectforeground=theme.TEXT_WHITE,
            highlightthickness=1,
            highlightbackground=theme.BORDER_COLOR,
            relief="flat",
            bd=0
        )
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.profile_listbox.yview, style="Dark.Vertical.TScrollbar")
        self.profile_listbox.configure(yscrollcommand=scroll.set)

        self.profile_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Action Buttons Row
        btn_row = tk.Frame(container, bg=theme.BG_CARD)
        btn_row.pack(fill=tk.X, pady=(0, theme.SPACE_SM))

        btn_rename = tk.Button(
            btn_row,
            text="✏ Rename Profile",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_WHITE,
            activebackground=theme.BORDER_COLOR,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
            command=self._on_rename_profile
        )
        btn_rename.pack(side=tk.LEFT, padx=(0, theme.SPACE_SM))

        btn_delete = tk.Button(
            btn_row,
            text="🗑 Delete Profile",
            font=theme.FONT_CAPTION_BOLD,
            bg="#991B1B",
            fg=theme.TEXT_WHITE,
            activebackground=theme.DANGER_RED,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
            command=self._on_delete_profile
        )
        btn_delete.pack(side=tk.LEFT)

        # Close button at bottom
        btn_close = tk.Button(
            container,
            text="Done",
            font=theme.FONT_BODY_BOLD,
            bg=theme.TEAL_PRIMARY,
            fg=theme.TEXT_WHITE,
            activebackground=theme.TEAL_HOVER,
            relief="flat",
            pady=6,
            cursor="hand2",
            command=self.destroy
        )
        btn_close.pack(fill=tk.X, pady=(theme.SPACE_SM, 0))

    def _load_profiles(self):
        self.profile_listbox.delete(0, tk.END)
        users_with_counts = db.get_all_users_with_counts()
        self.profiles_data = users_with_counts

        for username, count in users_with_counts:
            count_str = f"{count} record" if count == 1 else f"{count} records"
            self.profile_listbox.insert(tk.END, f"  {username}  ({count_str})")

        if users_with_counts:
            self.profile_listbox.select_set(0)

    def _get_selected_username(self) -> Optional[str]:
        sel = self.profile_listbox.curselection()
        if not sel:
            return None
        idx = sel[0]
        if idx < len(self.profiles_data):
            return self.profiles_data[idx][0]
        return None

    def _on_rename_profile(self):
        old_name = self._get_selected_username()
        if not old_name:
            messagebox.showinfo("Selection Required", "Please select a profile to rename.", parent=self)
            return

        rename_win = tk.Toplevel(self)
        rename_win.title("Rename Profile")
        rename_win.geometry("340x180")
        rename_win.configure(bg=theme.BG_CARD)
        rename_win.transient(self)
        rename_win.grab_set()
        theme.apply_dark_title_bar(rename_win)

        tk.Label(
            rename_win,
            text=f"Rename profile '{old_name}'",
            font=theme.FONT_BODY_BOLD,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w", padx=16, pady=(16, 4))

        entry = tk.Entry(
            rename_win,
            font=theme.FONT_BODY,
            bg=theme.BG_INPUT,
            fg=theme.TEXT_WHITE,
            insertbackground=theme.TEXT_WHITE,
            relief="solid",
            bd=1
        )
        entry.pack(fill=tk.X, padx=16, pady=(4, 16))
        entry.insert(0, old_name)
        entry.focus_set()

        def do_rename():
            new_name = entry.get().strip()
            if not new_name:
                messagebox.showwarning("Validation Error", "Profile name cannot be blank.", parent=rename_win)
                return
            if new_name == old_name:
                rename_win.destroy()
                return

            success = db.rename_user(old_name, new_name)
            if success:
                self._load_profiles()
                self.on_profiles_changed()
                rename_win.destroy()
            else:
                messagebox.showerror("Error", f"Could not rename to '{new_name}'. Name may already exist.", parent=rename_win)

        btn_box = tk.Frame(rename_win, bg=theme.BG_CARD)
        btn_box.pack(fill=tk.X, padx=16)

        tk.Button(
            btn_box,
            text="Save",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.TEAL_PRIMARY,
            fg=theme.TEXT_WHITE,
            relief="flat",
            padx=12,
            pady=4,
            command=do_rename
        ).pack(side=tk.RIGHT)

        tk.Button(
            btn_box,
            text="Cancel",
            font=theme.FONT_CAPTION,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_MUTED,
            relief="flat",
            padx=10,
            pady=4,
            command=rename_win.destroy
        ).pack(side=tk.RIGHT, padx=(0, 6))

    def _on_delete_profile(self):
        username = self._get_selected_username()
        if not username:
            messagebox.showinfo("Selection Required", "Please select a profile to delete.", parent=self)
            return

        all_users = db.get_all_users()
        if len(all_users) <= 1:
            messagebox.showwarning("Action Denied", "Cannot delete the only remaining profile.", parent=self)
            return

        count = db.get_user_record_count(username)
        confirm = messagebox.askyesno(
            "Confirm Profile Deletion",
            f"Are you sure you want to permanently delete profile '{username}'?\n\n"
            f"⚠️ This will permanently remove {count} associated BMI record(s).\n\n"
            "This action cannot be undone.",
            parent=self
        )

        if confirm:
            db.delete_user(username)
            self._load_profiles()
            self.on_profiles_changed()
