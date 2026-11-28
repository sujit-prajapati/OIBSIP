"""About view displaying project background, technology stack, WHO formula, and disclaimer."""

from __future__ import annotations

import tkinter as tk
from typing import Any

import bmi_calculator as bc
from ui import theme
from ui.widgets import Card, ScrollableFrame


class AboutView(tk.Frame):
    """About view with project overview, real technology stack, WHO classification table, and disclaimer."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG_MAIN)
        self.app = app
        self._build_ui()

    def _build_ui(self):
        self.scroll_frame = ScrollableFrame(self, bg=theme.BG_MAIN)
        self.scroll_frame.pack(fill=tk.BOTH, expand=True)
        content = self.scroll_frame.scroll_content

        wrapper = tk.Frame(content, bg=theme.BG_MAIN, padx=theme.SPACE_XL, pady=theme.SPACE_LG)
        wrapper.pack(fill=tk.BOTH, expand=True)

        # Header Title
        tk.Label(
            wrapper,
            text="About BMI Health Tracker",
            font=theme.FONT_DISPLAY,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_MAIN
        ).pack(anchor="w")

        tk.Label(
            wrapper,
            text="Oasis Infobyte Internship – Python Programming Task 2 (Advanced Tier)",
            font=theme.FONT_BODY,
            fg=theme.TEAL_ACCENT,
            bg=theme.BG_MAIN
        ).pack(anchor="w", pady=(2, theme.SPACE_LG))

        # ----------------------------------------------------------------------
        # 1. Health & Medical Disclaimer Card (Section 7)
        # ----------------------------------------------------------------------
        disc_card = tk.Frame(
            wrapper,
            bg="#1E2A3A",
            padx=theme.SPACE_LG,
            pady=theme.SPACE_LG,
            highlightbackground="#38BDF8",
            highlightthickness=1
        )
        disc_card.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        tk.Label(
            disc_card,
            text="⚠️ Official Health & Medical Disclaimer",
            font=theme.FONT_H3,
            fg="#38BDF8",
            bg="#1E2A3A"
        ).pack(anchor="w", pady=(0, 6))

        tk.Label(
            disc_card,
            text=bc.HEALTH_DISCLAIMER,
            font=theme.FONT_BODY,
            fg="#F1F5F9",
            bg="#1E2A3A",
            wraplength=680,
            justify="left"
        ).pack(anchor="w")

        # ----------------------------------------------------------------------
        # 2. Project Overview & Architecture
        # ----------------------------------------------------------------------
        sec1 = Card(wrapper)
        sec1.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        tk.Label(
            sec1,
            text="📌 Project Overview & Purpose",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(0, 6))

        tk.Label(
            sec1,
            text=(
                "BMI Health Tracker is a production-quality desktop wellness application designed to help users "
                "calculate Body Mass Index (BMI), classify physical health categories according to World Health Organization (WHO) "
                "standards, maintain longitudinal health records for multiple profiles, and visualize health trends over time.\n\n"
                "Engineered with a modular architecture featuring multi-unit height and weight inputs (kg, lb, cm, in, ft+in), "
                "live conversion preview, two-step save workflow with duplicate protection, SQLite persistence with canonical centimeter storage, "
                "and embedded Matplotlib trend visualization."
            ),
            font=theme.FONT_BODY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
            wraplength=680,
            justify="left"
        ).pack(anchor="w")

        # ----------------------------------------------------------------------
        # 3. Technology Stack Card (Real Stack — Pillow removed)
        # ----------------------------------------------------------------------
        sec2 = Card(wrapper)
        sec2.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        tk.Label(
            sec2,
            text="🛠️ Technology Stack & Dependencies",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(0, 8))

        techs = [
            ("Python 3.12+", "Core runtime, mathematical algorithms, and object-oriented application structure."),
            ("Tkinter / ttk", "Native high-performance desktop GUI widgets with custom modern dark theme."),
            ("SQLite3", "ACID-compliant relational database with canonical centimeter persistence and multi-user isolation."),
            ("Matplotlib", "FigureCanvasTkAgg embedded visualization for historical health trends and threshold zones."),
            ("unittest", "Automated test suite verifying mathematical calculations, validation bounds, contrast, and database integrity.")
        ]

        for name, desc in techs:
            row = tk.Frame(sec2, bg=theme.BG_CARD)
            row.pack(fill=tk.X, pady=3)
            tk.Label(row, text=f"•  {name}:", font=theme.FONT_CAPTION_BOLD, fg=theme.TEXT_WHITE, bg=theme.BG_CARD, width=16, anchor="w").pack(side=tk.LEFT)
            tk.Label(row, text=desc, font=theme.FONT_BODY, fg=theme.TEXT_MUTED, bg=theme.BG_CARD, anchor="w").pack(side=tk.LEFT)

        # ----------------------------------------------------------------------
        # 4. Scientific Formulation Card
        # ----------------------------------------------------------------------
        sec3 = Card(wrapper)
        sec3.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        tk.Label(
            sec3,
            text="📐 BMI Mathematical Formulation & Units",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(0, 6))

        formula_box = tk.Frame(sec3, bg=theme.BG_CARD_LIGHT, padx=16, pady=12)
        formula_box.pack(fill=tk.X, pady=(4, 10))

        tk.Label(
            formula_box,
            text="BMI = Weight (kg)  ÷  [ Height (m) ]²",
            font=theme.FONT_H3,
            fg=theme.TEAL_ACCENT,
            bg=theme.BG_CARD_LIGHT
        ).pack(anchor="w")

        tk.Label(
            formula_box,
            text=(
                "Unit Conversions:\n"
                "• Centimeters: Height (m) = Height (cm) ÷ 100\n"
                "• Inches: Height (m) = [ Height (in) × 2.54 ] ÷ 100\n"
                "• Feet + Inches: Height (m) = [ (Feet × 12 + Inches) × 2.54 ] ÷ 100\n"
                "• Pounds to kg: Weight (kg) = Weight (lb) ÷ 2.20462"
            ),
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD_LIGHT,
            justify="left"
        ).pack(anchor="w", pady=(6, 0))

        # WHO Categories Table
        tk.Label(sec3, text="World Health Organization (WHO) Categories:", font=theme.FONT_BODY_BOLD, fg=theme.TEXT_WHITE, bg=theme.BG_CARD).pack(anchor="w", pady=(6, 6))

        cats = [
            ("Underweight", "< 18.5", theme.CATEGORY_UNDERWEIGHT, "Increased risk of nutritional deficiency and osteoporosis"),
            ("Normal Weight", "18.5 – 24.9", theme.CATEGORY_NORMAL, "Lowest risk of cardiovascular disease and metabolic illness"),
            ("Overweight", "25.0 – 29.9", theme.CATEGORY_OVERWEIGHT, "Moderate risk; lifestyle and dietary adjustments recommended"),
            ("Obese", "≥ 30.0", theme.CATEGORY_OBESE, "High risk of hypertension, diabetes, and cardiovascular conditions")
        ]

        for cat, rng, col, risk in cats:
            row = tk.Frame(sec3, bg=theme.BG_CARD)
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=f"■ {cat}", font=theme.FONT_BODY_BOLD, fg=col, bg=theme.BG_CARD, width=16, anchor="w").pack(side=tk.LEFT)
            tk.Label(row, text=rng, font=theme.FONT_BODY_BOLD, fg=theme.TEXT_WHITE, bg=theme.BG_CARD, width=14, anchor="w").pack(side=tk.LEFT)
            tk.Label(row, text=risk, font=theme.FONT_CAPTION, fg=theme.TEXT_MUTED, bg=theme.BG_CARD).pack(side=tk.LEFT)

        # ----------------------------------------------------------------------
        # 5. Developer & Internship Information Card
        # ----------------------------------------------------------------------
        sec4 = Card(wrapper)
        sec4.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        tk.Label(
            sec4,
            text="👤 Developer & Internship Information",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(0, 6))

        credits = [
            ("Internship Program", "Oasis Infobyte Internship (OIBSIP)"),
            ("Domain", "Python Programming"),
            ("Task Assigned", "Task 2 – BMI Calculator (Advanced Tier)"),
            ("Developer Credit", "Sujit Prajapati / Oasis Infobyte Intern"),
            ("Application Version", "1.1.0 (Advanced Tier Multi-Unit Polish)")
        ]

        for k, v in credits:
            r = tk.Frame(sec4, bg=theme.BG_CARD)
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text=f"{k}:", font=theme.FONT_CAPTION_BOLD, fg=theme.TEXT_WHITE, bg=theme.BG_CARD, width=22, anchor="w").pack(side=tk.LEFT)
            tk.Label(r, text=v, font=theme.FONT_BODY, fg=theme.TEAL_ACCENT if k == "Application Version" else theme.TEXT_MUTED, bg=theme.BG_CARD).pack(side=tk.LEFT)

    def refresh(self):
        """No dynamic data reload needed on About page."""
        pass
