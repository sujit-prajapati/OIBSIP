"""History records view with rich filtering, search, multi-selection, and CSV export."""

from __future__ import annotations

import csv
import logging
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from typing import Any, Dict, List, Optional, Set

import bmi_calculator as bc
import database as db
import history_filters as hf
from ui import theme
from ui.widgets import Card, SegmentedControl, Toast

logger = logging.getLogger("bmi_app.views.history")


class HistoryView(tk.Frame):
    """Tabular record view with bulk checkboxes, Select All, instant search, filters, multi-delete, and CSV export."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG_MAIN)
        self.app = app

        # Filter states
        self.active_category: Optional[str] = None
        self.active_days: Optional[int] = None
        self.display_unit = bc.UNIT_CM
        self.sort_by = "created_at"
        self.sort_ascending = False

        self.all_records: List[Dict[str, Any]] = []
        self.filtered_records: List[Dict[str, Any]] = []

        # Selection state: stores record IDs currently selected
        self.selected_record_ids: Set[int] = set()

        self._build_ui()

    def _build_ui(self):
        wrapper = tk.Frame(self, bg=theme.BG_MAIN, padx=theme.SPACE_XL, pady=theme.SPACE_LG)
        wrapper.pack(fill=tk.BOTH, expand=True)

        # ----------------------------------------------------------------------
        # Header Row: Title & Top Action Toolbar
        # ----------------------------------------------------------------------
        header_frame = tk.Frame(wrapper, bg=theme.BG_MAIN)
        header_frame.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        title_box = tk.Frame(header_frame, bg=theme.BG_MAIN)
        title_box.pack(side=tk.LEFT)

        self.title_lbl = tk.Label(
            title_box,
            text="BMI History Records",
            font=theme.FONT_DISPLAY,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_MAIN
        )
        self.title_lbl.pack(anchor="w")

        self.subtitle_lbl = tk.Label(
            title_box,
            text="Review, filter, manage, or export historical measurements.",
            font=theme.FONT_BODY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_MAIN
        )
        self.subtitle_lbl.pack(anchor="w", pady=(2, 0))

        # Top Toolbar Actions
        toolbar = tk.Frame(header_frame, bg=theme.BG_MAIN)
        toolbar.pack(side=tk.RIGHT)

        # 1. Export CSV
        export_btn = tk.Button(
            toolbar,
            text="📥  Export CSV",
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
            command=self.export_csv
        )
        export_btn.pack(side=tk.LEFT, padx=(0, theme.SPACE_SM))

        # 2. Delete Selected (Enabled only when records are selected)
        self.delete_selected_btn = tk.Button(
            toolbar,
            text="🗑  Delete Selected",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_MUTED,
            activebackground=theme.DANGER_RED,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=12,
            pady=7,
            cursor="hand2",
            state="disabled",
            command=self.delete_selected_records
        )
        self.delete_selected_btn.pack(side=tk.LEFT, padx=(0, theme.SPACE_SM))

        # 3. Delete All Records for Current User
        self.delete_all_btn = tk.Button(
            toolbar,
            text="⚠️  Delete All",
            font=theme.FONT_CAPTION_BOLD,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.DANGER_RED,
            activebackground=theme.DANGER_RED,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=12,
            pady=7,
            cursor="hand2",
            state="disabled",
            command=self.delete_all_records
        )
        self.delete_all_btn.pack(side=tk.LEFT)

        # ----------------------------------------------------------------------
        # FILTER CONTROLS BAR (Search, Category, Days, Unit Toggle)
        # ----------------------------------------------------------------------
        filter_card = Card(wrapper, pady=theme.SPACE_MD)
        filter_card.pack(fill=tk.X, pady=(0, theme.SPACE_MD))

        filter_row1 = tk.Frame(filter_card, bg=theme.BG_CARD)
        filter_row1.pack(fill=tk.X)

        # 1. Search Box
        search_box = tk.Frame(filter_row1, bg=theme.BG_CARD)
        search_box.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, theme.SPACE_MD))

        tk.Label(
            search_box,
            text="🔍 Search entries:",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(anchor="w")

        self.search_entry = tk.Entry(
            search_box,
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
        self.search_entry.pack(fill=tk.X, pady=(2, 0))
        self.search_entry.bind("<KeyRelease>", lambda e: self._apply_filters())

        # 2. Category Dropdown
        cat_box = tk.Frame(filter_row1, bg=theme.BG_CARD)
        cat_box.pack(side=tk.LEFT, padx=(0, theme.SPACE_MD))

        tk.Label(
            cat_box,
            text="Category:",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(anchor="w")

        self.category_var = tk.StringVar(value="All Categories")
        self.category_dropdown = ttk.Combobox(
            cat_box,
            textvariable=self.category_var,
            values=["All Categories", "Underweight", "Normal", "Overweight", "Obese"],
            state="readonly",
            width=16,
            style="Custom.TCombobox"
        )
        self.category_dropdown.pack(pady=(2, 0))
        self.category_dropdown.bind("<<ComboboxSelected>>", lambda e: self._on_category_changed())

        # 3. Date Range Segmented Control
        range_box = tk.Frame(filter_row1, bg=theme.BG_CARD)
        range_box.pack(side=tk.LEFT, padx=(0, theme.SPACE_MD))

        tk.Label(
            range_box,
            text="Date Span:",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(anchor="w")

        self.range_ctrl = SegmentedControl(
            range_box,
            options=[("All", "all"), ("7d", "7"), ("30d", "30"), ("90d", "90")],
            initial_value="all",
            on_change=self._on_range_changed
        )
        self.range_ctrl.pack(pady=(2, 0))

        # 4. Display Height Unit Segmented Control
        unit_box = tk.Frame(filter_row1, bg=theme.BG_CARD)
        unit_box.pack(side=tk.LEFT)

        tk.Label(
            unit_box,
            text="Height Unit:",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        ).pack(anchor="w")

        self.unit_ctrl = SegmentedControl(
            unit_box,
            options=[("cm", bc.UNIT_CM), ("in", bc.UNIT_IN), ("ft+in", bc.UNIT_FT_IN)],
            initial_value=bc.UNIT_CM,
            on_change=self._on_unit_changed
        )
        self.unit_ctrl.pack(pady=(2, 0))

        # ----------------------------------------------------------------------
        # Filter & Selection Status Bar (Summary, Select All, Deselect, Counter)
        # ----------------------------------------------------------------------
        status_row = tk.Frame(filter_card, bg=theme.BG_CARD)
        status_row.pack(fill=tk.X, pady=(theme.SPACE_SM, 0))

        # Left status: Record count summary
        self.filter_summary_lbl = tk.Label(
            status_row,
            text="Showing all records",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEAL_ACCENT,
            bg=theme.BG_CARD
        )
        self.filter_summary_lbl.pack(side=tk.LEFT)

        tk.Label(
            status_row,
            text="•",
            font=theme.FONT_CAPTION,
            fg=theme.BORDER_COLOR,
            bg=theme.BG_CARD,
            padx=8
        ).pack(side=tk.LEFT)

        # Selection count badge
        self.selection_status_lbl = tk.Label(
            status_row,
            text="0 selected",
            font=theme.FONT_CAPTION_BOLD,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD
        )
        self.selection_status_lbl.pack(side=tk.LEFT)

        # Deselect all shortcut button (visible when > 0 selected)
        self.deselect_btn = tk.Button(
            status_row,
            text="(Deselect All)",
            font=theme.FONT_TINY,
            bg=theme.BG_CARD,
            fg=theme.TEXT_MUTED,
            activebackground=theme.BG_CARD_LIGHT,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self.deselect_all
        )
        # packed conditionally when selections exist

        # Right status: Select all button and reset filters
        reset_filter_btn = tk.Button(
            status_row,
            text="↺ Reset Filters",
            font=theme.FONT_TINY_BOLD,
            bg=theme.BG_CARD,
            fg=theme.TEXT_MUTED,
            activebackground=theme.BG_CARD_LIGHT,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self.reset_filters
        )
        reset_filter_btn.pack(side=tk.RIGHT)

        self.select_all_toolbar_btn = tk.Button(
            status_row,
            text="☐ Select All Filtered",
            font=theme.FONT_TINY_BOLD,
            bg=theme.BG_CARD_LIGHT,
            fg=theme.TEXT_WHITE,
            activebackground=theme.BORDER_COLOR,
            activeforeground=theme.TEXT_WHITE,
            relief="flat",
            bd=0,
            padx=8,
            pady=2,
            cursor="hand2",
            command=self.toggle_select_all
        )
        self.select_all_toolbar_btn.pack(side=tk.RIGHT, padx=(0, theme.SPACE_MD))

        # ----------------------------------------------------------------------
        # TABLE CARD (Treeview with checkbox column, zebra striping, headers)
        # ----------------------------------------------------------------------
        self.table_card = Card(wrapper)
        self.table_card.pack(fill=tk.BOTH, expand=True)

        columns = ("chk", "id", "created_at", "weight", "height", "bmi", "category")
        self.tree = ttk.Treeview(
            self.table_card,
            columns=columns,
            show="headings",
            selectmode="extended",
            style="Custom.Treeview"
        )

        # Configure sortable headings and Select All checkbox column
        self.tree.heading("chk", text="☐", command=self.toggle_select_all)
        self.tree.heading("id", text="# ID ⬍", command=lambda: self._sort_by_column("id"))
        self.tree.heading("created_at", text="Date & Time ⬍", command=lambda: self._sort_by_column("created_at"))
        self.tree.heading("weight", text="Weight (kg) ⬍", command=lambda: self._sort_by_column("weight"))
        self.tree.heading("height", text="Height ⬍", command=lambda: self._sort_by_column("height"))
        self.tree.heading("bmi", text="BMI Score ⬍", command=lambda: self._sort_by_column("bmi"))
        self.tree.heading("category", text="Category ⬍", command=lambda: self._sort_by_column("category"))

        self.tree.column("chk", width=46, minwidth=46, anchor="center", stretch=False)
        self.tree.column("id", width=55, minwidth=45, anchor="center")
        self.tree.column("created_at", width=170, minwidth=140, anchor="w")
        self.tree.column("weight", width=105, minwidth=90, anchor="center")
        self.tree.column("height", width=130, minwidth=110, anchor="center")
        self.tree.column("bmi", width=95, minwidth=85, anchor="center")
        self.tree.column("category", width=130, minwidth=110, anchor="center")

        # Zebra striping tags
        self.tree.tag_configure("odd_row", background=theme.BG_CARD)
        self.tree.tag_configure("even_row", background=theme.BG_CARD_LIGHT)

        v_scroll = ttk.Scrollbar(
            self.table_card,
            orient="vertical",
            command=self.tree.yview,
            style="Dark.Vertical.TScrollbar"
        )
        self.tree.configure(yscrollcommand=v_scroll.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Bind row and checkbox click events
        self.tree.bind("<ButtonRelease-1>", self._on_tree_click)
        self.tree.bind("<space>", self._on_tree_space)

        # Empty state container
        self.empty_container = tk.Frame(self.table_card, bg=theme.BG_CARD)

        self.empty_icon_lbl = tk.Label(
            self.empty_container,
            text="📋",
            font=("Segoe UI", 34),
            bg=theme.BG_CARD
        )
        self.empty_icon_lbl.pack(pady=(0, 6))

        self.empty_title_lbl = tk.Label(
            self.empty_container,
            text="No Historical Records",
            font=theme.FONT_H2,
            fg=theme.TEXT_WHITE,
            bg=theme.BG_CARD
        )
        self.empty_title_lbl.pack()

        self.empty_desc_lbl = tk.Label(
            self.empty_container,
            text="Calculate your first BMI measurement to build your health history.",
            font=theme.FONT_BODY,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
            wraplength=420,
            justify="center"
        )
        self.empty_desc_lbl.pack(pady=(4, 12))

        self.empty_action_btn = tk.Button(
            self.empty_container,
            text="⚖  Calculate BMI Now",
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
            command=lambda: self.app.show_page("calculator")
        )
        self.empty_action_btn.pack()

        self.toast = Toast(self)

    # --------------------------------------------------------------------------
    # Checkbox & Selection Handlers
    # --------------------------------------------------------------------------
    def _on_tree_click(self, event):
        """Handle mouse clicks on the table, toggling row checkbox selection."""
        region = self.tree.identify_region(event.x, event.y)
        if region not in ("cell", "tree"):
            return

        item_id = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        if not item_id:
            return

        try:
            rec_id = int(item_id)
        except ValueError:
            return

        # If user clicks the checkbox column (#1) or anywhere on the row
        if col == "#1":
            self._toggle_single_record(rec_id)
        else:
            # When clicking a row, also sync checkbox toggle if desired
            self._toggle_single_record(rec_id)

    def _on_tree_space(self, event):
        """Toggle checkbox selection for the currently focused row via Spacebar."""
        item_id = self.tree.focus()
        if not item_id:
            return
        try:
            rec_id = int(item_id)
            self._toggle_single_record(rec_id)
        except ValueError:
            pass

    def _toggle_single_record(self, rec_id: int):
        """Toggle an individual record's selection state."""
        if rec_id in self.selected_record_ids:
            self.selected_record_ids.remove(rec_id)
        else:
            self.selected_record_ids.add(rec_id)

        self._update_row_checkbox(rec_id)
        self._update_selection_ui()

    def _update_row_checkbox(self, rec_id: int):
        """Update the checkbox symbol in a specific row without full table redraw."""
        item_id = str(rec_id)
        if self.tree.exists(item_id):
            vals = list(self.tree.item(item_id, "values"))
            if vals:
                vals[0] = "☑" if rec_id in self.selected_record_ids else "☐"
                self.tree.item(item_id, values=vals)

    def toggle_select_all(self):
        """Toggle selection for all currently displayed/filtered records."""
        if not self.filtered_records:
            return

        displayed_ids = {r["id"] for r in self.filtered_records}
        # If all displayed records are already selected -> deselect them
        if displayed_ids.issubset(self.selected_record_ids):
            self.selected_record_ids.difference_update(displayed_ids)
        else:
            # Select all displayed records
            self.selected_record_ids.update(displayed_ids)

        self._render_tree_items()
        self._update_selection_ui()

    def deselect_all(self):
        """Deselect all selected records."""
        self.selected_record_ids.clear()
        self._render_tree_items()
        self._update_selection_ui()

    def _update_selection_ui(self):
        """Refresh selection counter, header checkbox icon, and action button states."""
        sel_count = len(self.selected_record_ids)
        displayed_ids = {r["id"] for r in self.filtered_records}
        displayed_sel_count = len(self.selected_record_ids.intersection(displayed_ids))

        # 1. Update selection label
        if sel_count == 0:
            self.selection_status_lbl.config(
                text="0 selected",
                fg=theme.TEXT_MUTED
            )
            self.deselect_btn.pack_forget()
        else:
            self.selection_status_lbl.config(
                text=f"{sel_count} selected",
                fg=theme.TEAL_ACCENT
            )
            self.deselect_btn.pack(side=tk.LEFT, padx=(4, 0))

        # 2. Update table header checkbox
        all_displayed_selected = (
            len(displayed_ids) > 0 and displayed_ids.issubset(self.selected_record_ids)
        )
        header_symbol = "☑" if all_displayed_selected else "☐"
        self.tree.heading("chk", text=header_symbol)
        toolbar_text = "☑ Deselect All Filtered" if all_displayed_selected else "☐ Select All Filtered"
        self.select_all_toolbar_btn.config(
            text=toolbar_text
        )

        # 3. Update Delete Selected Button
        if sel_count > 0:
            self.delete_selected_btn.config(
                text=f"🗑  Delete Selected ({sel_count})",
                state="normal",
                bg="#991B1B",
                fg=theme.TEXT_WHITE
            )
        else:
            self.delete_selected_btn.config(
                text="🗑  Delete Selected",
                state="disabled",
                bg=theme.BG_CARD_LIGHT,
                fg=theme.TEXT_MUTED
            )

        # 4. Update Delete All Button
        if len(self.all_records) > 0:
            self.delete_all_btn.config(
                state="normal",
                fg=theme.DANGER_RED
            )
        else:
            self.delete_all_btn.config(
                state="disabled",
                fg=theme.TEXT_MUTED
            )

    # --------------------------------------------------------------------------
    # Filter and Sort Handlers
    # --------------------------------------------------------------------------
    def _on_category_changed(self):
        val = self.category_var.get()
        self.active_category = None if val == "All Categories" else val
        self._apply_filters()

    def _on_range_changed(self, range_val: str):
        if range_val == "all":
            self.active_days = None
        else:
            self.active_days = int(range_val)
        self._apply_filters()

    def _on_unit_changed(self, unit_val: str):
        self.display_unit = unit_val
        self._render_tree_items()

    def _sort_by_column(self, col: str):
        if self.sort_by == col:
            self.sort_ascending = not self.sort_ascending
        else:
            self.sort_by = col
            self.sort_ascending = True
        self._apply_filters()

    def reset_filters(self):
        self.search_entry.delete(0, tk.END)
        self.category_var.set("All Categories")
        self.active_category = None
        self.active_days = None
        self.range_ctrl.set_value("all", trigger_callback=False)
        self.sort_by = "created_at"
        self.sort_ascending = False
        self._apply_filters()

    def _apply_filters(self):
        query = self.search_entry.get().strip()
        self.filtered_records = hf.filter_records(
            records=self.all_records,
            category=self.active_category,
            days=self.active_days,
            query=query,
            sort_by=self.sort_by,
            ascending=self.sort_ascending
        )

        summary_text = hf.get_filter_summary(
            len(self.filtered_records),
            len(self.all_records),
            category=self.active_category,
            days=self.active_days
        )
        self.filter_summary_lbl.config(text=summary_text)

        # Prune selection IDs that no longer exist in all_records
        existing_ids = {r["id"] for r in self.all_records}
        self.selected_record_ids.intersection_update(existing_ids)

        self._render_tree_items()
        self._update_selection_ui()

    def _render_tree_items(self):
        # Update height column header with active unit
        if self.display_unit == bc.UNIT_IN:
            unit_header = "Height (in) ⬍"
        elif self.display_unit == bc.UNIT_FT_IN:
            unit_header = "Height (ft+in) ⬍"
        else:
            unit_header = "Height (cm) ⬍"
        self.tree.heading("height", text=unit_header)

        # Clear existing rows
        for item in self.tree.get_children():
            self.tree.delete(item)

        if not self.filtered_records:
            # Handle empty states
            self._show_empty_state()
        else:
            self.empty_container.place_forget()
            for idx, r in enumerate(self.filtered_records):
                row_tag = "even_row" if idx % 2 == 0 else "odd_row"
                height_display = bc.format_height_for_display(r["height"], self.display_unit)
                chk_symbol = "☑" if r["id"] in self.selected_record_ids else "☐"

                self.tree.insert(
                    "",
                    tk.END,
                    iid=str(r["id"]),
                    tags=(row_tag,),
                    values=(
                        chk_symbol,
                        r["id"],
                        r["created_at"],
                        f"{r['weight']:.1f}",
                        height_display,
                        f"{r['bmi']:.2f}",
                        r["category"]
                    )
                )

    def _show_empty_state(self):
        """Display appropriate empty state based on whether records exist in DB or filters caused 0 matches."""
        if not self.all_records:
            # 0 records logged for user
            self.empty_icon_lbl.config(text="📋")
            self.empty_title_lbl.config(text="No History Records Yet")
            self.empty_desc_lbl.config(
                text=f"No measurements recorded yet for profile '{self.app.current_user}'.\n"
                     "Use the BMI Calculator to log your first health check-in!"
            )
            self.empty_action_btn.config(
                text="⚖  Calculate BMI Now",
                command=lambda: self.app.show_page("calculator")
            )
        else:
            # Records exist, but 0 match active filters
            self.empty_icon_lbl.config(text="🔍")
            self.empty_title_lbl.config(text="No Records Match Filters")
            self.empty_desc_lbl.config(
                text="No records match your active search keyword, category, or timeframe.\n"
                     "Try clearing search terms or resetting filters."
            )
            self.empty_action_btn.config(
                text="↺  Reset All Filters",
                command=self.reset_filters
            )
        self.empty_container.place(relx=0.5, rely=0.5, anchor="center")

    def refresh(self):
        """Reload user records from SQLite database and update views."""
        username = self.app.current_user
        self.title_lbl.config(text=f"BMI History — {username}")

        self.all_records = db.get_user_history(username, order="DESC")
        self.subtitle_lbl.config(
            text=f"Total records logged for this profile: {len(self.all_records)}"
        )
        self._apply_filters()

    # --------------------------------------------------------------------------
    # Record Actions (Delete Selected, Delete All, Export CSV)
    # --------------------------------------------------------------------------
    def delete_selected_records(self):
        """Delete all selected records for the active profile after confirmation."""
        # Use selected_record_ids, falling back to tree selection for backward-compat
        target_ids = list(self.selected_record_ids)
        if not target_ids:
            tree_sel = self.tree.selection()
            if tree_sel:
                target_ids = [int(i) for i in tree_sel if i.isdigit()]

        if not target_ids:
            messagebox.showinfo(
                "No Records Selected",
                "Please select one or more records using the checkboxes to delete.",
                parent=self
            )
            return

        username = self.app.current_user
        count = len(target_ids)

        confirm = messagebox.askyesno(
            "Confirm Record Deletion",
            f"Are you sure you want to permanently delete {count} selected record(s) "
            f"for profile '{username}'?\n\n"
            "This action cannot be undone.",
            parent=self
        )
        if not confirm:
            return

        deleted_count = db.delete_records_bulk(
            record_ids=target_ids,
            username=username
        )

        self.selected_record_ids.clear()
        self.toast.show(f"✓ Deleted {deleted_count} record(s).")
        self.refresh()

        # Refresh all connected views
        if "dashboard" in self.app.pages and hasattr(self.app.pages["dashboard"], "refresh"):
            self.app.pages["dashboard"].refresh()
        if "analytics" in self.app.pages and hasattr(self.app.pages["analytics"], "refresh"):
            self.app.pages["analytics"].refresh()
        if hasattr(self.app, "_refresh_sidebar_profile_card"):
            self.app._refresh_sidebar_profile_card()

    def delete_all_records(self):
        """Clear all records belonging to the currently active profile after explicit confirmation."""
        username = self.app.current_user
        total_count = len(self.all_records)

        if total_count == 0:
            messagebox.showinfo(
                "No Records to Delete",
                f"Profile '{username}' has no records to delete.",
                parent=self
            )
            return

        confirm = messagebox.askyesno(
            "⚠️ Danger: Delete All Records",
            f"Are you sure you want to permanently delete ALL {total_count} records for profile '{username}'?\n\n"
            "This will completely erase the history for this user.\n"
            "Other user profiles will NOT be affected.\n\n"
            "This action cannot be undone.",
            parent=self
        )
        if not confirm:
            return

        deleted_count = db.delete_all_user_records(username=username)

        self.selected_record_ids.clear()
        self.toast.show(f"✓ Cleared all {deleted_count} record(s) for {username}.")
        self.refresh()

        # Refresh all connected views
        if "dashboard" in self.app.pages and hasattr(self.app.pages["dashboard"], "refresh"):
            self.app.pages["dashboard"].refresh()
        if "analytics" in self.app.pages and hasattr(self.app.pages["analytics"], "refresh"):
            self.app.pages["analytics"].refresh()
        if hasattr(self.app, "_refresh_sidebar_profile_card"):
            self.app._refresh_sidebar_profile_card()

    def export_csv(self):
        """Export currently filtered records to a user-specified CSV file."""
        username = self.app.current_user
        if not self.filtered_records:
            messagebox.showinfo(
                "Export CSV",
                "No records exist matching current filters to export.",
                parent=self
            )
            return

        default_filename = f"BMI_History_{username}_{datetime.now().strftime('%Y%m%d')}.csv"
        file_path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile=default_filename,
            title="Export Filtered BMI History to CSV"
        )
        if not file_path:
            return

        try:
            with open(file_path, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Record ID", "Username", "Timestamp", "Weight (kg)",
                    "Height (cm)", "Height (ft+in)", "BMI", "Category"
                ])
                for r in self.filtered_records:
                    ft_in_str = bc.format_height_for_display(r["height"], bc.UNIT_FT_IN)
                    writer.writerow([
                        r["id"],
                        r["username"],
                        r["created_at"],
                        f"{r['weight']:.2f}",
                        f"{r['height']:.2f}",
                        ft_in_str,
                        f"{r['bmi']:.2f}",
                        r["category"]
                    ])

            logger.info("Exported records to CSV successfully")
            self.toast.show(f"✓ Exported {len(self.filtered_records)} records to CSV!")
        except Exception as err:
            logger.error("Failed to export CSV: %s", err)
            messagebox.showerror("Export Failed", f"Could not write CSV file:\n{err}", parent=self)
