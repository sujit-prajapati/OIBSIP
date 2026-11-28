"""Matplotlib visualization module for BMI Health Tracker.

Generates sleek, dark-themed BMI trend charts embedded directly inside Tkinter
using FigureCanvasTkAgg without opening external popup windows.
"""

from __future__ import annotations

import logging
import os
import tempfile
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

# Set writable MPLCONFIGDIR to avoid permission warnings on Windows
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "matplotlib_cache"))

import matplotlib
# Use Agg backend for safe embedding inside Tkinter without GUI backend conflicts
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

logger = logging.getLogger("bmi_app.graph")

# Design Palette for Dark Modern Aesthetic
BG_COLOR = "#0F172A"       # Deep slate navy (matches app background)
CARD_BG = "#1E293B"        # Slate 800 (card background)
TEXT_COLOR = "#F8FAFC"     # Slate 50
SUBTEXT_COLOR = "#94A3B8"  # Slate 400
GRID_COLOR = "#334155"     # Slate 700
TREND_LINE_COLOR = "#06B6D4"  # Vibrant Cyan/Teal
MARKER_COLOR = "#38BDF8"      # Sky Blue
REF_UNDERWEIGHT = "#38BDF8"   # 18.5 threshold
REF_NORMAL = "#10B981"        # 25.0 threshold
REF_OVERWEIGHT = "#F59E0B"    # 25.0 - 29.9
REF_OBESE = "#EF4444"         # 30.0 threshold


def build_bmi_chart(
    fig: Figure,
    records: List[Dict[str, Any]],
    username: str
) -> None:
    """Populate a Matplotlib Figure with the user's BMI trend line and reference zones.

    Accurately scales the date axis:
    - 0 records: displays a clean informational empty state.
    - 1 record: displays a single point without artificial multi-year timelines.
    - Multiple records: displays a properly scaled date range based on actual timestamps.

    Args:
        fig: Target Matplotlib Figure.
        records: List of record dictionaries.
        username: Display name of the active user.
    """
    fig.clear()
    fig.patch.set_facecolor(CARD_BG)

    ax = fig.add_subplot(111)
    ax.set_facecolor(CARD_BG)

    # Clean styling for chart spines
    for spine in ax.spines.values():
        spine.set_color(GRID_COLOR)
        spine.set_linewidth(1.0)

    # Empty state handling
    if not records:
        ax.text(
            0.5, 0.5,
            f"No historical records found for '{username}'.\n\n"
            "Go to BMI Calculator to record your first measurement!",
            ha="center", va="center",
            color=SUBTEXT_COLOR,
            fontsize=12,
            fontweight="medium",
            linespacing=1.6,
            transform=ax.transAxes
        )
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"BMI Health Trend — {username}", color=TEXT_COLOR, fontsize=13, pad=15, fontweight="bold")
        fig.tight_layout(pad=2.0)
        return

    # Extract and parse chronological data based on actual database timestamps
    sorted_records = sorted(records, key=lambda r: str(r.get("created_at", "")))

    dates: List[datetime] = []
    bmis: List[float] = []
    weights: List[float] = []

    for r in sorted_records:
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
        bmis.append(float(r["bmi"]))
        weights.append(float(r.get("weight", 0.0)))

    # Plot Reference Category Thresholds (Horizontal dashed lines)
    ax.axhline(18.5, color=REF_UNDERWEIGHT, linestyle="--", linewidth=1.2, alpha=0.75, label="Underweight (< 18.5)")
    ax.axhline(25.0, color=REF_NORMAL, linestyle="--", linewidth=1.2, alpha=0.75, label="Normal Limit (25.0)")
    ax.axhline(30.0, color=REF_OBESE, linestyle="--", linewidth=1.2, alpha=0.75, label="Obese (≥ 30.0)")

    # Color background zones softly
    min_y = min(14.0, min(bmis) - 2.0)
    max_y = max(36.0, max(bmis) + 3.0)

    ax.axhspan(min_y, 18.5, color=REF_UNDERWEIGHT, alpha=0.06)
    ax.axhspan(18.5, 25.0, color=REF_NORMAL, alpha=0.08)
    ax.axhspan(25.0, 30.0, color=REF_OVERWEIGHT, alpha=0.06)
    ax.axhspan(30.0, max_y, color=REF_OBESE, alpha=0.06)

    # Plot data points
    if len(dates) == 1:
        # EXACT FIX FOR SINGLE RECORD:
        # Avoid artificial multi-year timeline by explicitly framing x-axis tightly around the single date
        single_date = dates[0]
        single_bmi = bmis[0]
        single_weight = weights[0]

        ax.scatter(
            [single_date], [single_bmi],
            color=TREND_LINE_COLOR,
            s=130,
            edgecolors="#FFFFFF",
            linewidth=2.0,
            zorder=5,
            label="BMI Entry"
        )
        ax.annotate(
            f"BMI: {single_bmi:.2f}\n({single_weight:.1f} kg)",
            (single_date, single_bmi),
            textcoords="offset points",
            xytext=(0, 14),
            ha="center",
            color=TEXT_COLOR,
            fontsize=9.5,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.4", fc=BG_COLOR, ec=TREND_LINE_COLOR, lw=1)
        )

        # Frame tightly around the single date (±1 day) so no multi-year timeline appears
        ax.set_xlim(single_date - timedelta(days=1), single_date + timedelta(days=1))
        ax.set_xticks([single_date])
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y\n%H:%M"))

    else:
        # MULTIPLE RECORDS:
        # Connect actual data points with a clean progression line
        ax.plot(
            dates, bmis,
            color=TREND_LINE_COLOR,
            linewidth=2.5,
            marker="o",
            markersize=6.5,
            markerfacecolor=MARKER_COLOR,
            markeredgecolor="#FFFFFF",
            markeredgewidth=1.2,
            zorder=4,
            label="BMI Progress"
        )

        # Annotate latest value
        latest_date = dates[-1]
        latest_bmi = bmis[-1]
        latest_weight = weights[-1]
        ax.annotate(
            f"Latest: {latest_bmi:.2f}\n({latest_weight:.1f} kg)",
            (latest_date, latest_bmi),
            textcoords="offset points",
            xytext=(10, 10),
            ha="left",
            color=TEXT_COLOR,
            fontsize=9,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.4", fc=BG_COLOR, ec=TREND_LINE_COLOR, lw=1)
        )

        # Calculate exact timeline bounds
        start_date = min(dates)
        end_date = max(dates)
        span_seconds = (end_date - start_date).total_seconds()

        if span_seconds <= 0:
            # All measurements happened at the exact same timestamp
            ax.set_xlim(start_date - timedelta(days=1), end_date + timedelta(days=1))
            ax.set_xticks([start_date])
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y\n%H:%M"))
        else:
            # Add reasonable padding (5% on each side, at least 12 hours)
            padding = timedelta(seconds=max(span_seconds * 0.05, 43200))
            ax.set_xlim(start_date - padding, end_date + padding)

            # Choose best date formatting based on timespan
            if span_seconds > 86400 * 180:  # > 6 months
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
            elif span_seconds > 86400 * 2:   # > 2 days
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y"))
            else:                            # Within 48 hours
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %H:%M"))

            fig.autofmt_xdate(rotation=20, ha="right")

    # Formatting Y-Axis & Labels
    ax.set_ylim(min_y, max_y)
    ax.set_ylabel("Body Mass Index (BMI)", color=TEXT_COLOR, fontsize=10.5, labelpad=10, fontweight="bold")
    ax.set_xlabel("Measurement Date", color=TEXT_COLOR, fontsize=10.5, labelpad=10, fontweight="bold")
    ax.set_title(f"BMI Health Trend Over Time — {username}", color=TEXT_COLOR, fontsize=13, pad=14, fontweight="bold")

    ax.tick_params(colors=SUBTEXT_COLOR, labelsize=9)
    ax.grid(True, linestyle=":", color=GRID_COLOR, alpha=0.7, zorder=1)

    # Legend
    legend = ax.legend(
        loc="upper right",
        facecolor=BG_COLOR,
        edgecolor=GRID_COLOR,
        labelcolor=TEXT_COLOR,
        fontsize=8.5,
        framealpha=0.9
    )
    legend.get_frame().set_linewidth(0.8)

    fig.tight_layout(pad=1.8)


class TrendChartWidget:
    """Tkinter wrapper for Matplotlib FigureCanvasTkAgg with clean redraw capabilities."""

    def __init__(self, parent_frame, width: float = 7.0, height: float = 4.2, dpi: int = 100):
        self.figure = Figure(figsize=(width, height), dpi=dpi)
        self.figure.patch.set_facecolor(CARD_BG)
        self.canvas = FigureCanvasTkAgg(self.figure, master=parent_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.configure(bg=CARD_BG, highlightthickness=0)

    def pack(self, **kwargs):
        self.canvas_widget.pack(**kwargs)

    def grid(self, **kwargs):
        self.canvas_widget.grid(**kwargs)

    def update_chart(self, records: List[Dict[str, Any]], username: str) -> None:
        """Update and redraw the embedded chart with fresh records."""
        try:
            build_bmi_chart(self.figure, records, username)
            self.canvas.draw()
        except Exception as err:
            logger.error("Failed to render trend chart: %s", err)
