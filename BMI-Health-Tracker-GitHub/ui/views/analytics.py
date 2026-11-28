"""Analytics and visual trend view for BMI Health Tracker."""

from __future__ import annotations

import logging
import os
import tempfile
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, ttk
from typing import Any, Dict, List, Optional

# Set writable MPLCONFIGDIR to avoid permission warnings on Windows
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "matplotlib_cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import database as db
import history_filters as hf
from ui import theme
from ui.widgets import Card, SegmentedControl, Toast

logger = logging.getLogger("bmi_app.views.analytics")


class AnalyticsView(tk.Frame):
    """Trend analytics view with embedded Matplotlib line chart, range filters, metric toggle, and PNG export."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG_MAIN)
        self.app = app

        self.time_range = "all"      # "30d", "90d", "all"
        self.active_metric = "bmi"   # "bmi" or "weight"
        self.records: List[Dict[str, Any]] = []

        self._build_ui()

    def _build_ui(self):
        wrapper = tk.Frame(self, bg=theme.BG_MAIN, padx=theme.SPACE_XL, pady=theme.SPACE_LG)
        wrapper.pack(fill=tk.BOTH, expand=True)

        # Header bar
        header_frame = tk.Frame(wrapper, bg=theme.BG_MAIN)
        header_frame.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        title_box = tk.Frame(header_frame, bg=theme.BG_MAIN)
        title_box.pack(side=tk.LEFT)

        self.title_lbl = tk.Label(
            title_box,
            text="BMI Trend Analytics",
            font=theme.FONT_DISPLAY,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_MAIN
        )
        self.title_lbl.pack(anchor="w")

        self.subtitle_lbl = tk.Label(
            title_box,
            text="Longitudinal visual tracking and statistical analysis of your measurements.",
            font=theme.FONT_BODY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_MAIN
        )
        self.subtitle_lbl.pack(anchor="w", pady=(2, 0))

        # Export PNG Action Button
        export_btn = tk.Button(
            header_frame,
            text="📥  Export Chart (PNG)",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_WHITE,
            activebackground=theme.BORDER_COLOR,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=12,
            pady=7,
            cursor="hand2",
            command=self.export_chart_png
        )
        export_btn.pack(side=tk.RIGHT)

        # Controls & Filter Bar (Range + Metric Toggle)
        controls_card = Card(wrapper, pady=theme.SPACE_SM)
        controls_card.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        ctrl_row = tk.Frame(controls_card, bg=theme.BG_CARD)
        ctrl_row.pack(fill=tk.X)

        # Time range control
        tk.Label(
            ctrl_row,
            text="Timeframe:",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(side=tk.LEFT, padx=(0, theme.SPACE_SM))

        self.range_ctrl = SegmentedControl(
            ctrl_row,
            options=[("Last 30 Days", "30d"), ("Last 90 Days", "90d"), ("All Time", "all")],
            initial_value="all",
            on_change=self._on_range_changed
        )
        self.range_ctrl.pack(side=tk.LEFT, padx=(0, theme.SPACE_XL))

        # Metric toggle control
        tk.Label(
            ctrl_row,
            text="Visual Metric:",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(side=tk.LEFT, padx=(0, theme.SPACE_SM))

        self.metric_ctrl = SegmentedControl(
            ctrl_row,
            options=[("BMI Trend", "bmi"), ("Weight Trend (kg)", "weight")],
            initial_value="bmi",
            on_change=self._on_metric_changed
        )
        self.metric_ctrl.pack(side=tk.LEFT)

        # Statistical Summary Indicators Row (4 KPI pills)
        stats_card = Card(wrapper, pady=theme.SPACE_SM)
        stats_card.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        stats_grid = tk.Frame(stats_card, bg=theme.BG_CARD)
        stats_grid.pack(fill=tk.X)
        for col in range(5):
            stats_grid.grid_columnconfigure(col, weight=1, uniform="stat_col")

        self.stat_count_lbl = self._create_stat_cell(stats_grid, 0, "ENTRIES", "0", theme.TEXT_WHITE)
        self.stat_min_lbl = self._create_stat_cell(stats_grid, 1, "MINIMUM", "--", theme.INFO_SKY)
        self.stat_avg_lbl = self._create_stat_cell(stats_grid, 2, "AVERAGE", "--", theme.SUCCESS_GREEN)
        self.stat_max_lbl = self._create_stat_cell(stats_grid, 3, "MAXIMUM", "--", theme.WARNING_AMBER)
        self.stat_delta_lbl = self._create_stat_cell(stats_grid, 4, "NET CHANGE", "0.0", theme.TEAL_ACCENT)

        # Embedded Matplotlib Chart Canvas
        chart_card = Card(wrapper, padx=6, pady=6)
        chart_card.pack(fill=tk.BOTH, expand=True)

        self.fig = Figure(figsize=(8.0, 4.2), dpi=100)
        self.fig.patch.set_facecolor(theme.BG_CARD)

        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_card)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.configure(bg=theme.BG_CARD, highlightthickness=0)
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

        # Footnote
        self.footnote_lbl = tk.Label(
            wrapper,
            text="WHO standard thresholds: Underweight (<18.5) • Normal (18.5–24.9) • Overweight (25–29.9) • Obese (≥30)",
            font=theme.FONT_TINY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_MAIN
        )
        self.footnote_lbl.pack(anchor="w", pady=(theme.SPACE_XS, 0))

        self.toast = Toast(self)

    def _create_stat_cell(self, parent: tk.Frame, col: int, label: str, init_val: str, color: str) -> tk.Label:
        box = tk.Frame(parent, bg=theme.BG_CARD)
        box.grid(row=0, column=col, sticky="nsew", padx=4)

        tk.Label(box, text=label, font=theme.FONT_TINY_BOLD, fg=theme.TEXT_MUTED, bg=theme.BG_CARD).pack(anchor="w")
        val_lbl = tk.Label(box, text=init_val, font=theme.FONT_BODY_BOLD, fg=color, bg=theme.BG_CARD)
        val_lbl.pack(anchor="w", pady=(2, 0))
        return val_lbl

    def _on_range_changed(self, range_val: str):
        self.time_range = range_val
        self.refresh()

    def _on_metric_changed(self, metric_val: str):
        self.active_metric = metric_val
        if metric_val == "weight":
            self.footnote_lbl.config(text="Weight trend tracked in kilograms (kg) across database records.")
        else:
            self.footnote_lbl.config(
                text="WHO standard thresholds: Underweight (<18.5) • Normal (18.5–24.9) • Overweight (25–29.9) • Obese (≥30)"
            )
        self.refresh()

    def refresh(self):
        """Update analytics chart and statistics with latest records."""
        username = self.app.current_user
        metric_title = "BMI" if self.active_metric == "bmi" else "Weight (kg)"
        self.title_lbl.config(text=f"{metric_title} Trend Analytics — {username}")

        # Fetch records
        days = None
        if self.time_range == "30d":
            days = 30
        elif self.time_range == "90d":
            days = 90

        raw_records = db.get_user_history(username, order="ASC")
        if days is not None:
            cutoff = datetime.now() - timedelta(days=days)
            filtered = []
            for r in raw_records:
                try:
                    dt = datetime.strptime(str(r["created_at"])[:19], "%Y-%m-%d %H:%M:%S")
                    if dt >= cutoff:
                        filtered.append(r)
                except Exception:
                    filtered.append(r)
            self.records = filtered
        else:
            self.records = raw_records

        self._update_stats_summary()
        self._render_chart(username)

    def _update_stats_summary(self):
        total = len(self.records)
        self.stat_count_lbl.config(text=str(total))

        if total == 0:
            self.stat_min_lbl.config(text="--")
            self.stat_avg_lbl.config(text="--")
            self.stat_max_lbl.config(text="--")
            self.stat_delta_lbl.config(text="0.0")
            return

        values = [float(r[self.active_metric]) for r in self.records]
        min_v = min(values)
        avg_v = sum(values) / len(values)
        max_v = max(values)
        delta = values[-1] - values[0]

        unit_str = "" if self.active_metric == "bmi" else " kg"
        self.stat_min_lbl.config(text=f"{min_v:.2f}{unit_str}")
        self.stat_avg_lbl.config(text=f"{avg_v:.2f}{unit_str}")
        self.stat_max_lbl.config(text=f"{max_v:.2f}{unit_str}")

        if len(values) == 1:
            self.stat_delta_lbl.config(text="Baseline (1 entry)")
        else:
            delta_sign = "+" if delta > 0 else ""
            self.stat_delta_lbl.config(text=f"{delta_sign}{delta:.2f}{unit_str}")

    def _render_chart(self, username: str):
        self.fig.clear()
        self.fig.patch.set_facecolor(theme.BG_CARD)

        ax = self.fig.add_subplot(111)
        ax.set_facecolor(theme.BG_CARD)

        for spine in ax.spines.values():
            spine.set_color(theme.BORDER_COLOR)
            spine.set_linewidth(1.0)

        # Empty state (0 records)
        if not self.records:
            metric_name = "BMI" if self.active_metric == "bmi" else "Weight"
            ax.text(
                0.5, 0.5,
                f"No {metric_name} records recorded in this timeframe for '{username}'.\n\n"
                "Record entries in the BMI Calculator to view progress trends!",
                ha="center", va="center",
                color=theme.TEXT_MUTED,
                fontsize=11,
                linespacing=1.6,
                transform=ax.transAxes
            )
            ax.set_xticks([])
            ax.set_yticks([])
            self.fig.tight_layout(pad=1.5)
            self.canvas.draw()
            return

        # Insufficient data for trend line (< 2 records)
        if len(self.records) == 1:
            r = self.records[0]
            metric_name = "BMI" if self.active_metric == "bmi" else "weight"
            unit_suffix = "" if self.active_metric == "bmi" else " kg"
            val = float(r[self.active_metric])
            created_str = str(r.get("created_at", "")).strip() or "recently"
            ax.text(
                0.5, 0.5,
                f"More measurements required for trend analysis.\n\n"
                f"Only 1 {metric_name} entry is currently recorded for '{username}' ({val:.2f}{unit_suffix} on {created_str}).\n"
                f"At least 2 measurements over time are required to plot a trend progression.\n\n"
                f"Log your next check-in in the BMI Calculator to track your longitudinal progress!",
                ha="center", va="center",
                color=theme.TEXT_MUTED,
                fontsize=11,
                linespacing=1.6,
                transform=ax.transAxes
            )
            ax.set_xticks([])
            ax.set_yticks([])
            self.fig.tight_layout(pad=1.5)
            self.canvas.draw()
            return

        # Parse dates and values (2+ records)
        dates: List[datetime] = []
        vals: List[float] = []

        for r in self.records:
            created_str = str(r.get("created_at", "")).strip()
            dt = None
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
                try:
                    dt = datetime.strptime(created_str, fmt)
                    break
                except ValueError:
                    continue
            if dt is None:
                dt = datetime.now()

            dates.append(dt)
            vals.append(float(r[self.active_metric]))

        # Reference thresholds (for BMI mode)
        if self.active_metric == "bmi":
            ax.axhline(18.5, color=theme.CATEGORY_UNDERWEIGHT, linestyle="--", linewidth=1.1, alpha=0.75, label="Underweight (<18.5)")
            ax.axhline(25.0, color=theme.CATEGORY_NORMAL, linestyle="--", linewidth=1.1, alpha=0.75, label="Normal Limit (25.0)")
            ax.axhline(30.0, color=theme.CATEGORY_OBESE, linestyle="--", linewidth=1.1, alpha=0.75, label="Obese (≥30.0)")

            min_y = min(14.0, min(vals) - 2.0)
            max_y = max(36.0, max(vals) + 3.0)
            ax.set_ylim(min_y, max_y)
            ax.axhspan(min_y, 18.5, color=theme.CATEGORY_UNDERWEIGHT, alpha=0.06)
            ax.axhspan(18.5, 25.0, color=theme.CATEGORY_NORMAL, alpha=0.08)
            ax.axhspan(25.0, 30.0, color=theme.CATEGORY_OVERWEIGHT, alpha=0.06)
            ax.axhspan(30.0, max_y, color=theme.CATEGORY_OBESE, alpha=0.06)
        else:
            min_y = min(vals) - 5.0
            max_y = max(vals) + 5.0
            ax.set_ylim(min_y, max_y)

        # Plot data points
        line_color = theme.TEAL_ACCENT if self.active_metric == "bmi" else theme.INFO_SKY

        if len(dates) == 1:
            # Single record fix: frame tightly around single date (±1 day)
            s_date = dates[0]
            s_val = vals[0]
            ax.scatter([s_date], [s_val], color=line_color, s=120, edgecolors="#FFFFFF", linewidth=2.0, zorder=5)
            unit_suffix = "" if self.active_metric == "bmi" else " kg"
            ax.annotate(
                f"{s_val:.2f}{unit_suffix}",
                (s_date, s_val),
                textcoords="offset points",
                xytext=(0, 14),
                ha="center",
                color=theme.TEXT_WHITE,
                fontsize=9.5,
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", fc=theme.BG_MAIN, ec=line_color, lw=1)
            )
            ax.set_xlim(s_date - timedelta(days=1), s_date + timedelta(days=1))
            ax.set_xticks([s_date])
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y\n%H:%M"))
        else:
            # Multiple records
            ax.plot(
                dates, vals,
                color=line_color,
                linewidth=2.4,
                marker="o",
                markersize=6,
                markerfacecolor=theme.INFO_SKY,
                markeredgecolor="#FFFFFF",
                markeredgewidth=1.2,
                zorder=4,
                label="Measured Progression"
            )

            # Latest annotation
            latest_date = dates[-1]
            latest_val = vals[-1]
            unit_suffix = "" if self.active_metric == "bmi" else " kg"
            ax.annotate(
                f"Latest: {latest_val:.2f}{unit_suffix}",
                (latest_date, latest_val),
                textcoords="offset points",
                xytext=(10, 8),
                ha="left",
                color=theme.TEXT_WHITE,
                fontsize=9,
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", fc=theme.BG_MAIN, ec=line_color, lw=1)
            )

            start_d = min(dates)
            end_d = max(dates)
            span_s = (end_d - start_d).total_seconds()
            if span_s <= 0:
                ax.set_xlim(start_d - timedelta(days=1), end_d + timedelta(days=1))
                ax.set_xticks([start_d])
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y\n%H:%M"))
            else:
                padding = timedelta(seconds=max(span_s * 0.05, 43200))
                ax.set_xlim(start_d - padding, end_d + padding)
                if span_s > 86400 * 180:
                    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
                elif span_s > 86400 * 2:
                    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y"))
                else:
                    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %H:%M"))
                self.fig.autofmt_xdate(rotation=20, ha="right")

        # Formatting
        y_label = "Body Mass Index (BMI)" if self.active_metric == "bmi" else "Body Weight (kg)"
        ax.set_ylabel(y_label, color=theme.TEXT_WHITE, fontsize=10, labelpad=8, fontweight="bold")
        ax.set_xlabel("Measurement Timeline", color=theme.TEXT_WHITE, fontsize=10, labelpad=8, fontweight="bold")
        ax.tick_params(colors=theme.TEXT_MUTED, labelsize=9)
        ax.grid(True, linestyle=":", color=theme.BORDER_COLOR, alpha=0.7, zorder=1)

        if self.active_metric == "bmi":
            leg = ax.legend(loc="upper right", facecolor=theme.BG_MAIN, edgecolor=theme.BORDER_COLOR, labelcolor=theme.TEXT_WHITE, fontsize=8)
            leg.get_frame().set_linewidth(0.8)

        self.fig.tight_layout(pad=1.8)
        self.canvas.draw()

    def export_chart_png(self):
        """Export the currently displayed Matplotlib chart to a user-selected PNG file."""
        username = self.app.current_user
        metric_str = "BMI" if self.active_metric == "bmi" else "Weight"
        default_filename = f"BMI_Chart_{metric_str}_{username}_{datetime.now().strftime('%Y%m%d')}.png"

        file_path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".png",
            filetypes=[("PNG Image Files", "*.png"), ("All Files", "*.*")],
            initialfile=default_filename,
            title="Export Trend Chart to PNG"
        )
        if not file_path:
            return

        try:
            self.fig.savefig(
                file_path,
                dpi=150,
                facecolor=self.fig.get_facecolor(),
                bbox_inches="tight"
            )
            logger.info("Exported chart image to PNG successfully")
            self.toast.show("✓ Chart successfully exported as PNG!")
        except Exception as err:
            logger.error("Failed to export chart image: %s", err)
            messagebox.showerror("Export Failed", f"Could not write PNG file:\n{err}", parent=self)
