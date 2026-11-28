"""Modern Dashboard view for BMI Health Tracker."""

from __future__ import annotations

import logging
import tkinter as tk
from datetime import datetime
from tkinter import ttk
from typing import Any, Dict, List, Optional

import bmi_calculator as bc
import database as db
from ui import theme
from ui.widgets import BmiScaleBar, BmiSparkline, Card, ScrollableFrame

logger = logging.getLogger("bmi_app.views.dashboard")


class DashboardView(tk.Frame):
    """Executive dashboard with KPI metrics, WHO visual scale, sparkline, and recent history."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG_MAIN)
        self.app = app
        self._build_ui()

    def _build_ui(self):
        # Use leak-free ScrollableFrame
        self.scroll_frame = ScrollableFrame(self, bg=theme.BG_MAIN)
        self.scroll_frame.pack(fill=tk.BOTH, expand=True)
        content = self.scroll_frame.scroll_content

        # Outer padding wrapper
        wrapper = tk.Frame(content, bg=theme.BG_MAIN, padx=theme.SPACE_XL, pady=theme.SPACE_LG)
        wrapper.pack(fill=tk.BOTH, expand=True)

        # Header: Greeting & Quick Action CTA
        header_row = tk.Frame(wrapper, bg=theme.BG_MAIN)
        header_row.pack(fill=tk.X, pady=(0, theme.SPACE_LG))

        welcome_box = tk.Frame(header_row, bg=theme.BG_MAIN)
        welcome_box.pack(side=tk.LEFT)

        self.welcome_lbl = tk.Label(
            welcome_box,
            text="Welcome back!",
            font=theme.FONT_DISPLAY,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_MAIN
        )
        self.welcome_lbl.pack(anchor="w")

        self.subtitle_lbl = tk.Label(
            welcome_box,
            text="Here is your personal health and BMI tracking summary.",
            font=theme.FONT_BODY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_MAIN
        )
        self.subtitle_lbl.pack(anchor="w", pady=(2, 0))

        # Quick Action Button
        calc_cta_btn = tk.Button(
            header_row,
            text="⚖  Calculate BMI",
            font=theme.FONT_BODY_BOLD,
            bg=theme.TEAL_PRIMARY,
            fg=theme.TEXT_WHITE,
            activebackground=theme.TEAL_HOVER,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=16,
            pady=8,
            cursor="hand2",
            command=lambda: self.app.show_page("calculator")
        )
        calc_cta_btn.pack(side=tk.RIGHT, pady=4)

        # 4 KPI Cards Grid
        self.kpi_grid = tk.Frame(wrapper, bg=theme.BG_MAIN)
        self.kpi_grid.pack(fill=tk.X, pady=(0, theme.SPACE_LG))
        for col in range(4):
            self.kpi_grid.grid_columnconfigure(col, weight=1, uniform="kpi")

        # KPI 1: Latest BMI (Value in neutral white)
        self.card_bmi = self._create_kpi_card(
            self.kpi_grid, 0, "LATEST BMI", "--", "No records yet"
        )
        # KPI 2: Category
        self.card_cat = self._create_kpi_card(
            self.kpi_grid, 1, "BMI CATEGORY", "--", "Pending calculation", is_category=True
        )
        # KPI 3: Latest Weight (Value in neutral white)
        self.card_wt = self._create_kpi_card(
            self.kpi_grid, 2, "LATEST WEIGHT", "-- kg", "No change"
        )
        # KPI 4: Total Records (Value in neutral white)
        self.card_tot = self._create_kpi_card(
            self.kpi_grid, 3, "TOTAL ENTRIES", "0", "Recorded in database"
        )

        # Middle Visual Cards Row (Scale Bar & Sparkline & Healthy Range)
        middle_grid = tk.Frame(wrapper, bg=theme.BG_MAIN)
        middle_grid.pack(fill=tk.X, pady=(0, theme.SPACE_LG))
        middle_grid.grid_columnconfigure(0, weight=6, uniform="mid")
        middle_grid.grid_columnconfigure(1, weight=4, uniform="mid")

        # Visual Card Left: WHO Classification Scale Bar
        scale_card = Card(middle_grid)
        scale_card.grid(row=0, column=0, sticky="nsew", padx=(0, theme.SPACE_MD))

        tk.Label(
            scale_card,
            text="WHO BMI Classification Scale",
            font=theme.FONT_H3,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w")

        tk.Label(
            scale_card,
            text="Visual reference gauge mapping your current BMI against international thresholds:",
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(2, theme.SPACE_MD))

        self.scale_bar = BmiScaleBar(scale_card, height=44)
        self.scale_bar.pack(fill=tk.X, pady=(0, theme.SPACE_SM))

        self.healthy_range_label = tk.Label(
            scale_card,
            text="Healthy weight range guideline: Add your first entry to see personalized range.",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEAL_ACCENT,
            bg=theme.BG_CARD
        )
        self.healthy_range_label.pack(anchor="w", pady=(theme.SPACE_XS, 0))

        # Visual Card Right: Mini Sparkline
        spark_card = Card(middle_grid)
        spark_card.grid(row=0, column=1, sticky="nsew", padx=(theme.SPACE_MD, 0))

        tk.Label(
            spark_card,
            text="Recent Trend Sparkline",
            font=theme.FONT_H3,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w")

        self.spark_subtext = tk.Label(
            spark_card,
            text="Last 10 entries progression",
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        self.spark_subtext.pack(anchor="w", pady=(2, theme.SPACE_SM))

        self.sparkline = BmiSparkline(spark_card, height=52)
        self.sparkline.pack(fill=tk.X, pady=(theme.SPACE_XS, 0))

        # Recent Measurements Card
        recent_card = Card(wrapper)
        recent_card.pack(fill=tk.BOTH, expand=True)

        recent_header = tk.Frame(recent_card, bg=theme.BG_CARD)
        recent_header.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        tk.Label(
            recent_header,
            text="Recent Measurements",
            font=theme.FONT_H3,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(side=tk.LEFT)

        view_all_btn = tk.Button(
            recent_header,
            text="View Full History →",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEAL_ACCENT,
            activebackground=theme.BORDER_COLOR,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            command=lambda: self.app.show_page("history")
        )
        view_all_btn.pack(side=tk.RIGHT)

        # Recent records treeview
        columns = ("created_at", "weight", "height", "bmi", "category")
        self.recent_tree = ttk.Treeview(
            recent_card,
            columns=columns,
            show="headings",
            height=5,
            selectmode="browse",
            style="Custom.Treeview"
        )
        self.recent_tree.heading("created_at", text="Date & Time")
        self.recent_tree.heading("weight", text="Weight (kg)")
        self.recent_tree.heading("height", text="Height (cm)")
        self.recent_tree.heading("bmi", text="BMI Score")
        self.recent_tree.heading("category", text="Category")

        self.recent_tree.column("created_at", width=180, anchor="w")
        self.recent_tree.column("weight", width=110, anchor="center")
        self.recent_tree.column("height", width=110, anchor="center")
        self.recent_tree.column("bmi", width=100, anchor="center")
        self.recent_tree.column("category", width=140, anchor="center")

        self.recent_tree.pack(fill=tk.X, expand=True)
        self.recent_tree.bind("<Double-1>", lambda e: self.app.show_page("history"))

        # Professional empty state container for recent measurements
        self.empty_recent_frame = tk.Frame(recent_card, bg=theme.BG_CARD)

        tk.Label(
            self.empty_recent_frame,
            text="📋",
            font=("Segoe UI", 28),
            bg=theme.BG_CARD
        ).pack(pady=(theme.SPACE_MD, theme.SPACE_XS))

        tk.Label(
            self.empty_recent_frame,
            text="No BMI Measurements Yet",
            font=theme.FONT_H3,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack()

        tk.Label(
            self.empty_recent_frame,
            text="Calculate your first BMI measurement to view summary KPIs, healthy weight guidelines, and your recent check-in history.",
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
            wraplength=480,
            justify="center"
        ).pack(pady=(4, theme.SPACE_MD))

        tk.Button(
            self.empty_recent_frame,
            text="⚖  Calculate BMI Now",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.TEAL_PRIMARY,
            fg=theme.TEXT_WHITE,
            activebackground=theme.TEAL_HOVER,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=14,
            pady=6,
            cursor="hand2",
            command=lambda: self.app.show_page("calculator")
        ).pack(pady=(0, theme.SPACE_MD))

    def _create_kpi_card(
        self,
        parent: tk.Frame,
        col: int,
        title: str,
        initial_val: str,
        initial_sub: str,
        is_category: bool = False
    ) -> Dict[str, Any]:
        """Create a standardized KPI card."""
        card = Card(parent)
        pad_left = theme.SPACE_SM if col > 0 else 0
        pad_right = theme.SPACE_SM if col < 3 else 0
        card.grid(row=0, column=col, sticky="nsew", padx=(pad_left, pad_right))

        tk.Label(
            card,
            text=title,
            font=theme.FONT_TINY_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(anchor="w")

        # Requirement: Non-category KPI numbers must be neutral white
        val_color = theme.TEXT_WHITE if not is_category else theme.INFO_SKY
        val_lbl = tk.Label(
            card,
            text=initial_val,
            font=theme.FONT_H1,
            fg=val_color,
            bg=theme.BG_CARD
        )
        val_lbl.pack(anchor="w", pady=(theme.SPACE_XS, 0))

        sub_lbl = tk.Label(
            card,
            text=initial_sub,
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        sub_lbl.pack(anchor="w", pady=(2, 0))

        return {"card": card, "val_lbl": val_lbl, "sub_lbl": sub_lbl, "is_cat": is_category}

    def refresh(self):
        """Reload user data and refresh all dashboard indicators."""
        username = self.app.current_user
        self.welcome_lbl.config(text=f"Welcome back, {username}!")

        records = db.get_user_history(username, order="DESC")
        stats = db.get_user_stats(username)

        count = len(records)
        self.card_tot["val_lbl"].config(text=str(count))
        self.card_tot["sub_lbl"].config(
            text="Logged in database" if count != 1 else "1 entry recorded"
        )

        if count == 0:
            # Proper empty state
            self.card_bmi["val_lbl"].config(text="--", fg=theme.TEXT_WHITE)
            self.card_bmi["sub_lbl"].config(text="No records yet")

            self.card_cat["val_lbl"].config(text="--", fg=theme.TEXT_MUTED)
            self.card_cat["sub_lbl"].config(text="Pending calculation")

            self.card_wt["val_lbl"].config(text="-- kg", fg=theme.TEXT_WHITE)
            self.card_wt["sub_lbl"].config(text="No measurements")

            self.scale_bar.draw_scale(None)
            self.sparkline.draw_sparkline([])
            self.spark_subtext.config(text="Awaiting first measurement")
            self.healthy_range_label.config(
                text="Healthy weight guideline: Add your first entry to see personalized range."
            )

            # Clear recent tree and display proper empty state card
            for item in self.recent_tree.get_children():
                self.recent_tree.delete(item)
            self.recent_tree.pack_forget()
            self.empty_recent_frame.pack(fill=tk.BOTH, expand=True)

        else:
            latest = records[0]
            latest_bmi = float(latest["bmi"])
            latest_wt = float(latest["weight"])
            latest_ht = float(latest["height"])
            cat = str(latest["category"])
            cat_color = bc.get_category_color(cat)

            # Card 1: Latest BMI (Neutral white value)
            self.card_bmi["val_lbl"].config(text=f"{latest_bmi:.2f}", fg=theme.TEXT_WHITE)
            self.card_bmi["sub_lbl"].config(text=f"Recorded: {latest['created_at'][:10]}")

            # Card 2: Category (Colored badge text)
            self.card_cat["val_lbl"].config(text=cat.upper(), fg=cat_color)
            self.card_cat["sub_lbl"].config(text=f"Threshold: {self._get_threshold_hint(cat)}")

            # Card 3: Latest Weight with single clean delta arrow
            self.card_wt["val_lbl"].config(text=f"{latest_wt:.1f} kg", fg=theme.TEXT_WHITE)
            if count >= 2:
                prev_wt = float(records[1]["weight"])
                delta = latest_wt - prev_wt
                if abs(delta) < 0.05:
                    delta_str = "— 0.0 kg (no change)"
                elif delta > 0:
                    delta_str = f"↑ +{delta:.1f} kg from prev"
                else:
                    delta_str = f"↓ {delta:.1f} kg from prev"
                self.card_wt["sub_lbl"].config(text=delta_str)
            else:
                self.card_wt["sub_lbl"].config(text="Baseline entry (1 recorded)")

            # Scale Bar
            self.scale_bar.draw_scale(latest_bmi)

            # Sparkline (chronological order)
            chrono_records = list(reversed(records[:10]))
            self.sparkline.draw_sparkline(chrono_records)
            if count == 1:
                self.spark_subtext.config(text="1 entry recorded — log 1 more to view trend progression")
            else:
                self.spark_subtext.config(
                    text=f"Last {len(chrono_records)} entries (min: {stats['min_bmi']:.1f}, max: {stats['max_bmi']:.1f})"
                )

            # Healthy Weight Range
            min_wt, max_wt = bc.get_healthy_weight_range(latest_ht)
            self.healthy_range_label.config(
                text=f"Healthy weight range for {latest_ht:.1f} cm: {min_wt:.1f} kg – {max_wt:.1f} kg (BMI 18.5 – 24.9)"
            )

            # Populate recent 5 records
            self.empty_recent_frame.pack_forget()
            self.recent_tree.pack(fill=tk.X, expand=True)
            for item in self.recent_tree.get_children():
                self.recent_tree.delete(item)

            for r in records[:5]:
                self.recent_tree.insert(
                    "",
                    tk.END,
                    values=(
                        r["created_at"],
                        f"{r['weight']:.1f}",
                        f"{r['height']:.1f}",
                        f"{r['bmi']:.2f}",
                        r["category"]
                    )
                )

    def _get_threshold_hint(self, category: str) -> str:
        low = category.lower()
        if "under" in low:
            return "< 18.5"
        elif "normal" in low:
            return "18.5 – 24.9"
        elif "over" in low:
            return "25.0 – 29.9"
        return "≥ 30.0"
