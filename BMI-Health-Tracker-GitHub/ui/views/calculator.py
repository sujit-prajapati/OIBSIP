"""BMI Calculator View with two-step save, inline validation, and multi-unit inputs."""

from __future__ import annotations

import logging
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk
from typing import Any, Dict, Optional, Tuple

import bmi_calculator as bc
import database as db
from ui import theme
from ui.widgets import Card, ScrollableFrame, SegmentedControl, Toast

logger = logging.getLogger("bmi_app.views.calculator")


class CalculatorView(tk.Frame):
    """Modern BMI Calculator with two-step workflow (Calculate -> Save), inline error handling, and unit conversions."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG_MAIN)
        self.app = app

        # Unit selection states
        self.weight_unit = "kg"
        self.height_unit = bc.UNIT_CM

        # Current calculation cache for two-step save flow (Fixes D2)
        self.pending_record: Optional[Dict[str, Any]] = None

        self._build_ui()

    def _build_ui(self):
        self.scroll_frame = ScrollableFrame(self, bg=theme.BG_MAIN)
        self.scroll_frame.pack(fill=tk.BOTH, expand=True)
        content = self.scroll_frame.scroll_content

        wrapper = tk.Frame(content, bg=theme.BG_MAIN, padx=theme.SPACE_XL, pady=theme.SPACE_LG)
        wrapper.pack(fill=tk.BOTH, expand=True)

        # Header Title
        header_frame = tk.Frame(wrapper, bg=theme.BG_MAIN)
        header_frame.pack(fill=tk.X, pady=(0, theme.SPACE_LG))

        tk.Label(
            header_frame,
            text="BMI Calculator",
            font=theme.FONT_DISPLAY,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_MAIN
        ).pack(anchor="w")

        tk.Label(
            header_frame,
            text="Enter weight and height to compute Body Mass Index, WHO classification, and healthy weight range.",
            font=theme.FONT_BODY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_MAIN
        ).pack(anchor="w", pady=(2, 0))

        # Main 2-Column Grid
        grid_frame = tk.Frame(wrapper, bg=theme.BG_MAIN)
        grid_frame.pack(fill=tk.BOTH, expand=True)
        grid_frame.grid_columnconfigure(0, weight=1, uniform="calc_cols")
        grid_frame.grid_columnconfigure(1, weight=1, uniform="calc_cols")

        # ----------------------------------------------------------------------
        # LEFT COLUMN: MEASUREMENT INPUT FORM
        # ----------------------------------------------------------------------
        form_card = Card(grid_frame)
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, theme.SPACE_MD))

        tk.Label(
            form_card,
            text="Measurement Inputs",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(0, theme.SPACE_MD))

        # Active Profile display
        lbl_u = tk.Label(
            form_card,
            text="Target Profile",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        lbl_u.pack(anchor="w")

        self.user_display_lbl = tk.Label(
            form_card,
            text=f"👤  {self.app.current_user}",
            font=theme.FONT_BODY_BOLD,
            fg=theme.TEAL_ACCENT,
            bg=theme.BG_CARD_LIGHT,
            padx=12,
            pady=7,
            anchor="w"
        )
        self.user_display_lbl.pack(fill=tk.X, pady=(4, theme.SPACE_MD))

        # Weight Section: Selector + Input + Inline error (D9)
        wt_header = tk.Frame(form_card, bg=theme.BG_CARD)
        wt_header.pack(fill=tk.X)

        self.weight_field_lbl = tk.Label(
            wt_header,
            text="Weight (kg)",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        self.weight_field_lbl.pack(side=tk.LEFT)

        self.weight_unit_ctrl = SegmentedControl(
            wt_header,
            options=[("Kilograms (kg)", "kg"), ("Pounds (lb)", "lb")],
            initial_value="kg",
            on_change=self._on_weight_unit_changed
        )
        self.weight_unit_ctrl.pack(side=tk.RIGHT)

        self.weight_entry = tk.Entry(
            form_card,
            font=theme.FONT_BODY_BOLD,
            bg=theme.BG_INPUT,
            fg=theme.TEXT_WHITE,
            insertbackground=theme.TEXT_WHITE,
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=theme.BORDER_COLOR,
            highlightcolor=theme.TEAL_ACCENT
        )
        self.weight_entry.pack(fill=tk.X, pady=(4, 2))

        self.weight_guide_lbl = tk.Label(
            form_card,
            text="Standard adult range: 20 kg – 300 kg (e.g., 68.5)",
            font=theme.FONT_TINY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        self.weight_guide_lbl.pack(anchor="w")

        # Inline error label for weight (D9)
        self.weight_error_lbl = tk.Label(
            form_card,
            text="",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.DANGER_RED,
            bg=theme.BG_CARD
        )

        # Height Section: Selector + Dynamic Inputs + Inline error (D9)
        ht_header = tk.Frame(form_card, bg=theme.BG_CARD)
        ht_header.pack(fill=tk.X, pady=(theme.SPACE_MD, 0))

        tk.Label(
            ht_header,
            text="Height Mode",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(side=tk.LEFT)

        self.height_unit_ctrl = SegmentedControl(
            ht_header,
            options=[
                ("cm", bc.UNIT_CM),
                ("in", bc.UNIT_IN),
                ("ft + in", bc.UNIT_FT_IN)
            ],
            initial_value=bc.UNIT_CM,
            on_change=self._on_height_unit_changed
        )
        self.height_unit_ctrl.pack(side=tk.RIGHT)

        # Dynamic Height Input Container
        self.height_input_container = tk.Frame(form_card, bg=theme.BG_CARD)
        self.height_input_container.pack(fill=tk.X, pady=(4, 2))

        # Single Height Frame (for cm and in)
        self.single_height_frame = tk.Frame(self.height_input_container, bg=theme.BG_CARD)
        self.single_height_lbl = tk.Label(
            self.single_height_frame,
            text="Height (centimeters — cm)",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        self.single_height_lbl.pack(anchor="w")

        self.single_height_entry = tk.Entry(
            self.single_height_frame,
            font=theme.FONT_BODY_BOLD,
            bg=theme.BG_INPUT,
            fg=theme.TEXT_WHITE,
            insertbackground=theme.TEXT_WHITE,
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=theme.BORDER_COLOR,
            highlightcolor=theme.TEAL_ACCENT
        )
        self.single_height_entry.pack(fill=tk.X, pady=(2, 2))

        self.single_height_guide = tk.Label(
            self.single_height_frame,
            text="Standard adult range: 40 cm – 300 cm (e.g., 170.0)",
            font=theme.FONT_TINY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        self.single_height_guide.pack(anchor="w")

        # Dual Height Frame (for ft + in)
        self.dual_height_frame = tk.Frame(self.height_input_container, bg=theme.BG_CARD)
        dual_row = tk.Frame(self.dual_height_frame, bg=theme.BG_CARD)
        dual_row.pack(fill=tk.X)
        dual_row.grid_columnconfigure(0, weight=1, uniform="dual")
        dual_row.grid_columnconfigure(1, weight=1, uniform="dual")

        col_ft = tk.Frame(dual_row, bg=theme.BG_CARD)
        col_ft.grid(row=0, column=0, sticky="nsew", padx=(0, theme.SPACE_XS))
        tk.Label(col_ft, text="Feet (ft)", font=theme.FONT_CAPTION_BOLD, fg=theme.TEXT_MUTED, bg=theme.BG_CARD).pack(anchor="w")
        self.feet_entry = tk.Entry(
            col_ft,
            font=theme.FONT_BODY_BOLD,
            bg=theme.BG_INPUT,
            fg=theme.TEXT_WHITE,
            insertbackground=theme.TEXT_WHITE,
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=theme.BORDER_COLOR,
            highlightcolor=theme.TEAL_ACCENT
        )
        self.feet_entry.pack(fill=tk.X, pady=(2, 2))

        col_in = tk.Frame(dual_row, bg=theme.BG_CARD)
        col_in.grid(row=0, column=1, sticky="nsew", padx=(theme.SPACE_XS, 0))
        tk.Label(col_in, text="Inches (in)", font=theme.FONT_CAPTION_BOLD, fg=theme.TEXT_MUTED, bg=theme.BG_CARD).pack(anchor="w")
        self.inches_entry = tk.Entry(
            col_in,
            font=theme.FONT_BODY_BOLD,
            bg=theme.BG_INPUT,
            fg=theme.TEXT_WHITE,
            insertbackground=theme.TEXT_WHITE,
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=theme.BORDER_COLOR,
            highlightcolor=theme.TEAL_ACCENT
        )
        self.inches_entry.pack(fill=tk.X, pady=(2, 2))

        self.dual_height_guide = tk.Label(
            self.dual_height_frame,
            text="Feet: whole number (e.g. 5)  •  Inches: 0 to <12 (e.g. 7.5)",
            font=theme.FONT_TINY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        self.dual_height_guide.pack(anchor="w")

        # Initially pack single height field (default is cm)
        self.single_height_frame.pack(fill=tk.X)

        # Inline error label for height (D9)
        self.height_error_lbl = tk.Label(
            form_card,
            text="",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.DANGER_RED,
            bg=theme.BG_CARD
        )

        # Live Converted Height Preview Card
        self.preview_card = tk.Frame(
            form_card,
            bg=theme.BG_CARD_LIGHT,
            padx=12,
            pady=8,
            highlightbackground=theme.BORDER_COLOR,
            highlightthickness=1
        )
        self.preview_card.pack(fill=tk.X, pady=(theme.SPACE_MD, theme.SPACE_MD))

        self.preview_lbl = tk.Label(
            self.preview_card,
            text="Preview: Enter height to view automatic unit conversions",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEAL_ACCENT,
            bg=theme.BG_CARD_LIGHT,
            wraplength=340,
            justify="left",
            anchor="w"
        )
        self.preview_lbl.pack(anchor="w")

        # Action Buttons Row (Calculate + Clear)
        btn_box = tk.Frame(form_card, bg=theme.BG_CARD)
        btn_box.pack(fill=tk.X, pady=(0, theme.SPACE_SM))

        self.calc_btn = tk.Button(
            btn_box,
            text="⚖  Calculate BMI",
            font=theme.FONT_BODY_BOLD,
            bg=theme.TEAL_PRIMARY,
            fg=theme.TEXT_WHITE,
            activebackground=theme.TEAL_HOVER,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=16,
            pady=10,
            cursor="hand2",
            command=self.perform_calculation
        )
        self.calc_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, theme.SPACE_SM))

        self.clear_btn = tk.Button(
            btn_box,
            text="Clear",
            font=theme.FONT_BODY,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_MUTED,
            activebackground=theme.BORDER_COLOR,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=14,
            pady=10,
            cursor="hand2",
            command=self.clear_inputs
        )
        self.clear_btn.pack(side=tk.RIGHT)

        # Keybindings for live preview & enter navigation
        self.weight_entry.bind("<KeyRelease>", self._on_input_changed)
        self.single_height_entry.bind("<KeyRelease>", self._on_input_changed)
        self.feet_entry.bind("<KeyRelease>", self._on_input_changed)
        self.inches_entry.bind("<KeyRelease>", self._on_input_changed)

        self.weight_entry.bind("<Return>", lambda e: self._focus_height_entry())
        self.single_height_entry.bind("<Return>", lambda e: self.perform_calculation())
        self.feet_entry.bind("<Return>", lambda e: self.inches_entry.focus_set())
        self.inches_entry.bind("<Return>", lambda e: self.perform_calculation())

        # ----------------------------------------------------------------------
        # RIGHT COLUMN: CALCULATION RESULTS & GUIDANCE
        # ----------------------------------------------------------------------
        self.result_card = Card(grid_frame)
        self.result_card.grid(row=0, column=1, sticky="nsew", padx=(theme.SPACE_MD, 0))

        # State A: Empty Placeholder
        self.empty_result_frame = tk.Frame(self.result_card, bg=theme.BG_CARD)
        self.empty_result_frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(self.empty_result_frame, text="💡", font=("Segoe UI", 36), bg=theme.BG_CARD).pack(pady=(40, 10))

        tk.Label(
            self.empty_result_frame,
            text="Awaiting Measurement Input",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack()

        tk.Label(
            self.empty_result_frame,
            text="Fill in your weight and height on the left and click 'Calculate BMI' to preview your official WHO score, category classification, and healthy weight recommendation.",
            font=theme.FONT_BODY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
            wraplength=360,
            justify="center"
        ).pack(pady=(8, 0))

        # State B: Populated Result View
        self.active_result_frame = tk.Frame(self.result_card, bg=theme.BG_CARD)

        tk.Label(
            self.active_result_frame,
            text="Calculation Summary",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(0, theme.SPACE_SM))

        # Score Row: Big number + Category badge + Timestamp
        score_row = tk.Frame(self.active_result_frame, bg=theme.BG_CARD)
        score_row.pack(fill=tk.X, pady=(0, theme.SPACE_SM))

        self.bmi_number_lbl = tk.Label(
            score_row,
            text="23.03",
            font=("Segoe UI", 36, "bold"),
            fg=theme.SUCCESS_GREEN,
            bg=theme.BG_CARD
        )
        self.bmi_number_lbl.pack(side=tk.LEFT)

        score_sub_frame = tk.Frame(score_row, bg=theme.BG_CARD, padx=14)
        score_sub_frame.pack(side=tk.LEFT, fill=tk.Y)

        self.cat_badge_lbl = tk.Label(
            score_sub_frame,
            text="NORMAL WEIGHT",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_WHITE,
            bg=theme.SUCCESS_GREEN,
            padx=10,
            pady=4
        )
        self.cat_badge_lbl.pack(anchor="w", pady=(4, 2))

        self.calc_timestamp_lbl = tk.Label(
            score_sub_frame,
            text="Calculated: Just now",
            font=theme.FONT_TINY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        self.calc_timestamp_lbl.pack(anchor="w")

        # Metric breakdown card
        breakdown_box = tk.Frame(self.active_result_frame, bg=theme.BG_CARD_LIGHT, padx=14, pady=10)
        breakdown_box.pack(fill=tk.X, pady=(theme.SPACE_XS, theme.SPACE_MD))

        self.metrics_detail_lbl = tk.Label(
            breakdown_box,
            text="Weight: 65.0 kg  |  Height: 168.0 cm (1.68 m) / 5 ft 6.1 in",
            font=theme.FONT_BODY,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD_LIGHT
        )
        self.metrics_detail_lbl.pack(anchor="w")

        self.healthy_range_lbl = tk.Label(
            breakdown_box,
            text="Healthy weight range for this height: 52.2 kg – 70.3 kg",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEAL_ACCENT,
            bg=theme.BG_CARD_LIGHT
        )
        self.healthy_range_lbl.pack(anchor="w", pady=(3, 0))

        # Informational Guidance
        tk.Label(
            self.active_result_frame,
            text="Personalized Informational Guidance",
            font=theme.FONT_BODY_BOLD,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        ).pack(anchor="w", pady=(theme.SPACE_XS, 2))

        self.advice_lbl = tk.Label(
            self.active_result_frame,
            text="",
            font=theme.FONT_BODY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
            wraplength=380,
            justify="left"
        )
        self.advice_lbl.pack(anchor="w", pady=(0, theme.SPACE_SM))

        # Screening Advisory Note
        screening_box = tk.Frame(self.active_result_frame, bg=theme.BG_CARD)
        screening_box.pack(fill=tk.X, pady=(0, theme.SPACE_SM))
        tk.Label(
            screening_box,
            text="ℹ  BMI is intended for adults (18+). It is a screening tool, not a medical diagnosis.",
            font=theme.FONT_TINY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
            wraplength=380,
            justify="left"
        ).pack(anchor="w")

        # Two-step save button (Fixes D2)
        save_box = tk.Frame(self.active_result_frame, bg=theme.BG_CARD)
        save_box.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        self.save_btn = tk.Button(
            save_box,
            text="💾  Save to History",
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
            command=self.save_to_history
        )
        self.save_btn.pack(side=tk.LEFT)

        self.save_status_lbl = tk.Label(
            save_box,
            text="Not saved yet — click above to store in database.",
            font=theme.FONT_CAPTION,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
            padx=10
        )
        self.save_status_lbl.pack(side=tk.LEFT)

        # Health Disclaimer Banner
        disc_box = tk.Frame(self.active_result_frame, bg="#1E2A3A", padx=12, pady=8, highlightbackground="#38BDF8", highlightthickness=1)
        disc_box.pack(fill=tk.X, side=tk.BOTTOM)

        tk.Label(
            disc_box,
            text="⚠️ Health Disclaimer",
            font=theme.FONT_TINY_BOLD,
            fg="#93C5FD",
            bg="#1E2A3A"
        ).pack(anchor="w")

        tk.Label(
            disc_box,
            text=bc.HEALTH_DISCLAIMER,
            font=theme.FONT_TINY,
            fg="#CBD5E1",
            bg="#1E2A3A",
            wraplength=360,
            justify="left"
        ).pack(anchor="w", pady=(2, 0))

        # Toast notification for save events
        self.toast = Toast(self)

    # --------------------------------------------------------------------------
    # Unit switching & input handling
    # --------------------------------------------------------------------------
    def _on_weight_unit_changed(self, unit_code: str):
        self.weight_unit = unit_code
        if unit_code == "lb":
            self.weight_field_lbl.config(text="Weight (lb)")
            self.weight_guide_lbl.config(text="Standard adult range: 44 lb – 660 lb (e.g., 150.0)")
        else:
            self.weight_field_lbl.config(text="Weight (kg)")
            self.weight_guide_lbl.config(text="Standard adult range: 20 kg – 300 kg (e.g., 68.5)")
        self._on_input_changed()

    def _on_height_unit_changed(self, unit_code: str):
        self.height_unit = unit_code
        if unit_code == bc.UNIT_CM:
            self.dual_height_frame.pack_forget()
            self.single_height_lbl.config(text="Height (centimeters — cm)")
            self.single_height_guide.config(text="Standard adult range: 40 cm – 300 cm (e.g., 170.0)")
            self.single_height_frame.pack(fill=tk.X)
            self.single_height_entry.focus_set()

        elif unit_code == bc.UNIT_IN:
            self.dual_height_frame.pack_forget()
            self.single_height_lbl.config(text="Height (inches — in)")
            self.single_height_guide.config(text="Standard adult range: 16 in – 118 in (e.g., 66.5)")
            self.single_height_frame.pack(fill=tk.X)
            self.single_height_entry.focus_set()

        elif unit_code == bc.UNIT_FT_IN:
            self.single_height_frame.pack_forget()
            self.dual_height_frame.pack(fill=tk.X)
            self.feet_entry.focus_set()

        self._on_input_changed()

    def _focus_height_entry(self):
        if self.height_unit == bc.UNIT_FT_IN:
            self.feet_entry.focus_set()
        else:
            self.single_height_entry.focus_set()

    def _on_input_changed(self, event=None):
        """Reset validation errors, update conversion preview, and enable save."""
        self._clear_inline_errors()
        self._update_live_preview()

        # If user modifies input after calculation, re-enable save button
        if self.pending_record:
            self.save_btn.config(
                text="💾  Save to History",
                state="normal",
                bg=theme.TEAL_PRIMARY
            )
            self.save_status_lbl.config(
                text="Measurement modified — recalculate and save.",
                fg=theme.TEXT_MUTED
            )

    def _update_live_preview(self):
        code = self.height_unit
        try:
            if code == bc.UNIT_FT_IN:
                ft_str = self.feet_entry.get().strip()
                in_str = self.inches_entry.get().strip()
                if not ft_str and not in_str:
                    self.preview_lbl.config(text="Preview: Enter feet & inches to view conversions")
                    return
                cm_val = bc.convert_to_cm(ft_str or "0", unit=code, inches_val=in_str or "0")
            else:
                h_str = self.single_height_entry.get().strip()
                if not h_str:
                    self.preview_lbl.config(text="Preview: Enter height to view conversions")
                    return
                cm_val = bc.convert_to_cm(h_str, unit=code)

            all_conv = bc.convert_cm_to_all(cm_val)
            self.preview_lbl.config(text=f"Preview: {all_conv['preview_text']}")
        except Exception:
            self.preview_lbl.config(text="Preview: Enter valid height digits for unit conversion preview")

    def _clear_inline_errors(self):
        """Remove red borders and hide inline error labels (Fixes D9)."""
        self.weight_entry.config(highlightbackground=theme.BORDER_COLOR, highlightcolor=theme.TEAL_ACCENT)
        self.single_height_entry.config(highlightbackground=theme.BORDER_COLOR, highlightcolor=theme.TEAL_ACCENT)
        self.feet_entry.config(highlightbackground=theme.BORDER_COLOR, highlightcolor=theme.TEAL_ACCENT)
        self.inches_entry.config(highlightbackground=theme.BORDER_COLOR, highlightcolor=theme.TEAL_ACCENT)

        self.weight_error_lbl.pack_forget()
        self.height_error_lbl.pack_forget()

    # --------------------------------------------------------------------------
    # Two-step calculation and persistence (Fixes D2, D9)
    # --------------------------------------------------------------------------
    def perform_calculation(self, auto_save: bool = False, show_popup: bool = False):
        """Validate inputs and calculate BMI. By default does NOT save to DB (Fixes D2).

        Args:
            auto_save: If True, immediately saves to database (backward-compat for headless tests).
            show_popup: Whether to show popup dialogs on error (legacy compat).
        """
        self._clear_inline_errors()
        username = self.app.current_user
        weight_str = self.weight_entry.get().strip()
        code = self.height_unit

        if code == bc.UNIT_FT_IN:
            height_val = self.feet_entry.get().strip()
            inches_val = self.inches_entry.get().strip()
        else:
            height_val = self.single_height_entry.get().strip()
            inches_val = None

        # Inline validation (Fixes D9)
        has_error = False
        try:
            clean_user, weight_kg, height_cm = bc.validate_inputs(
                username=username,
                weight_val=weight_str,
                height_val=height_val,
                unit=code,
                inches_val=inches_val,
                weight_unit=self.weight_unit
            )
        except bc.ValidationError as err:
            err_msg = str(err)
            has_error = True
            # Route error to appropriate input field
            if "weight" in err_msg.lower():
                self.weight_entry.config(highlightbackground=theme.DANGER_RED, highlightcolor=theme.DANGER_RED)
                self.weight_error_lbl.config(text=f"⚠️ {err_msg}")
                self.weight_error_lbl.pack(anchor="w", pady=(2, 0))
                self.weight_entry.focus_set()
            else:
                if code == bc.UNIT_FT_IN:
                    self.feet_entry.config(highlightbackground=theme.DANGER_RED, highlightcolor=theme.DANGER_RED)
                    self.inches_entry.config(highlightbackground=theme.DANGER_RED, highlightcolor=theme.DANGER_RED)
                else:
                    self.single_height_entry.config(highlightbackground=theme.DANGER_RED, highlightcolor=theme.DANGER_RED)
                self.height_error_lbl.config(text=f"⚠️ {err_msg}")
                self.height_error_lbl.pack(anchor="w", pady=(2, 0))
                self._focus_height_entry()

            if show_popup:
                messagebox.showwarning("Validation Error", err_msg, parent=self)
            return
        except Exception as exc:
            logger.error("Unexpected error in validation: %s", exc)
            if show_popup:
                messagebox.showerror("Validation Error", str(exc), parent=self)
            return

        # Calculate BMI
        try:
            bmi_val, category = bc.calculate_bmi(weight_kg, height_cm, is_cm=True)
        except Exception as calc_err:
            logger.error("Calculation failure: %s", calc_err)
            return

        cat_color = bc.get_category_color(category)
        min_wt, max_wt = bc.get_healthy_weight_range(height_cm, weight_unit=self.weight_unit)
        advice_text = bc.get_health_advice(category)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Populate active result frame
        self.empty_result_frame.pack_forget()
        self.active_result_frame.pack(fill=tk.BOTH, expand=True)

        self.bmi_number_lbl.config(text=f"{bmi_val:.2f}", fg=cat_color)
        self.cat_badge_lbl.config(text=category.upper(), bg=cat_color)
        self.calc_timestamp_lbl.config(text=f"Calculated: {now_str}")

        conv_dict = bc.convert_cm_to_all(height_cm)
        wt_unit_suffix = self.weight_unit
        display_wt = weight_kg if self.weight_unit == "kg" else bc.convert_kg_to_lb(weight_kg)

        self.metrics_detail_lbl.config(
            text=(
                f"Weight: {display_wt:.1f} {wt_unit_suffix}  |  "
                f"Height: {height_cm:.1f} cm ({height_cm/100:.2f} m)  /  "
                f"{conv_dict['feet']} ft {conv_dict['inches']:.1f} in"
            )
        )
        self.healthy_range_lbl.config(
            text=f"Healthy weight range for {height_cm:.1f} cm: {min_wt:.1f} {wt_unit_suffix} – {max_wt:.1f} {wt_unit_suffix}"
        )
        self.advice_lbl.config(text=advice_text)

        # Cache pending record for two-step save
        self.pending_record = {
            "username": clean_user,
            "weight": weight_kg,
            "height": height_cm,
            "bmi": bmi_val,
            "category": category
        }

        self.save_btn.config(
            text="💾  Save to History",
            state="normal",
            bg=theme.TEAL_PRIMARY
        )
        self.save_status_lbl.config(
            text="Ready to save. Click 'Save to History' to log this record.",
            fg=theme.TEXT_MUTED
        )

        logger.info("BMI calculated and displayed in preview")

        if auto_save:
            self.save_to_history(skip_prompt=True)

    def save_to_history(self, skip_prompt: bool = False):
        """Save currently calculated BMI record to SQLite database with duplicate guard (Fixes D2)."""
        if not self.pending_record:
            return

        # Prevent accidental rapid double-clicks while save is processing
        if getattr(self, "_is_saving", False):
            return
        self._is_saving = True
        self.save_btn.config(state="disabled")
        self.update_idletasks()

        rec = self.pending_record
        user = rec["username"]
        wt = rec["weight"]
        ht = rec["height"]
        bmi = rec["bmi"]
        cat = rec["category"]

        try:
            # Duplicate check (within 10 minutes)
            if not skip_prompt and db.is_recent_duplicate(user, wt, ht, minutes=10):
                confirm = messagebox.askyesno(
                    "Duplicate Measurement Warning",
                    f"An identical measurement ({wt:.1f} kg, {ht:.1f} cm, BMI {bmi:.2f}) was already recorded "
                    f"within the last 10 minutes for profile '{user}'.\n\n"
                    "Do you want to save it as another entry anyway, or cancel?",
                    parent=self
                )
                if not confirm:
                    # User chose to cancel saving duplicate
                    self.save_btn.config(state="normal")
                    self.save_status_lbl.config(
                        text="Duplicate save canceled by user.",
                        fg=theme.TEXT_MUTED
                    )
                    return

            # Save record
            rec_id = db.save_record(
                username=user,
                weight=wt,
                height=ht,
                bmi=bmi,
                category=cat
            )

            if rec_id:
                logger.info("Record saved to history")
                self.toast.show("✓ Record successfully saved to history!")
                self.save_btn.config(
                    text="✓  Saved to History",
                    state="disabled",
                    bg=theme.BG_CARD_LIGHT
                )
                self.save_status_lbl.config(
                    text="✓ Saved to database.",
                    fg=theme.SUCCESS_GREEN
                )
                # Refresh dashboard and analytics views
                if "dashboard" in self.app.pages and hasattr(self.app.pages["dashboard"], "refresh"):
                    self.app.pages["dashboard"].refresh()
                if "analytics" in self.app.pages and hasattr(self.app.pages["analytics"], "refresh"):
                    self.app.pages["analytics"].refresh()
                if hasattr(self.app, "_refresh_sidebar_profile_card"):
                    self.app._refresh_sidebar_profile_card()
            else:
                self.save_btn.config(state="normal")
                messagebox.showerror(
                    "Save Failed",
                    "Could not save the record to the database. Please try again.",
                    parent=self
                )
        finally:
            self._is_saving = False

    def clear_inputs(self):
        """Reset inputs, clear error states, and restore empty placeholder view."""
        self._clear_inline_errors()
        self.weight_entry.delete(0, tk.END)
        self.single_height_entry.delete(0, tk.END)
        self.feet_entry.delete(0, tk.END)
        self.inches_entry.delete(0, tk.END)
        self.preview_lbl.config(text="Preview: Enter height to view automatic unit conversions")

        self.pending_record = None
        self.active_result_frame.pack_forget()
        self.empty_result_frame.pack(fill=tk.BOTH, expand=True)
        self.weight_entry.focus_set()

    def refresh(self):
        """Refresh active user display."""
        self.user_display_lbl.config(text=f"👤  {self.app.current_user}")
