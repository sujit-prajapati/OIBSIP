"""Automated UI smoke tests for BMITrackerApp and view integration."""

import os
import sys
import tempfile
import unittest

# Ensure root folder is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import database as db
from main import BMITrackerApp


class TestUISmoke(unittest.TestCase):
    """Headless Tkinter smoke test verifying application lifecycle, views, and navigation."""

    def setUp(self):
        """Set up isolated test database and withdrawn Tkinter application instance."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_db = os.path.join(self.temp_dir.name, "smoke_test.db")
        self.old_db_env = os.environ.get("BMI_DB_PATH")
        os.environ["BMI_DB_PATH"] = self.test_db

        db.create_database(self.test_db)

        # Launch app withdrawn so no desktop window interrupts user
        self.app = BMITrackerApp()
        self.app.withdraw()

    def tearDown(self):
        """Destroy Tkinter root and clean up temporary environment."""
        try:
            self.app.destroy()
        except Exception:
            pass

        if self.old_db_env is not None:
            os.environ["BMI_DB_PATH"] = self.old_db_env
        else:
            os.environ.pop("BMI_DB_PATH", None)

        self.temp_dir.cleanup()

    def test_app_init_and_views_present(self):
        """Verify all 5 required pages exist and are initialized."""
        required_pages = ["dashboard", "calculator", "history", "analytics", "about"]
        for page_name in required_pages:
            self.assertIn(page_name, self.app.pages)
            self.assertIsNotNone(self.app.pages[page_name])

    def test_page_switching(self):
        """Verify seamless navigation across all 5 views."""
        required_pages = ["dashboard", "calculator", "history", "analytics", "about"]
        for page_name in required_pages:
            self.app.show_page(page_name)
            self.assertEqual(self.app.active_page_name, page_name)
            # Active page should be packed in container
            self.assertEqual(self.app.pages[page_name].winfo_manager(), "pack")

    def test_profile_switching(self):
        """Verify profile creation and switching updates application state."""
        self.app.set_current_user("TestPilot")
        self.assertEqual(self.app.current_user, "TestPilot")
        self.assertIn("TestPilot", self.app.users)
        self.assertEqual(self.app.sb_profile_name.cget("text"), "👤 TestPilot")

    def test_calculator_two_step_flow_fixes_d2(self):
        """Verify D2: Calculate displays preview without saving; Save button creates exactly 1 record."""
        self.app.set_current_user("FlowUser")
        calc_view = self.app.pages["calculator"]
        self.app.show_page("calculator")

        # Initial records must be 0
        records_before = db.get_user_history("FlowUser", db_name=self.test_db)
        self.assertEqual(len(records_before), 0)

        # Populate inputs
        calc_view.weight_entry.delete(0, "end")
        calc_view.weight_entry.insert(0, "65.0")
        calc_view.single_height_entry.delete(0, "end")
        calc_view.single_height_entry.insert(0, "168.0")

        # Step 1: Calculate (MUST NOT SAVE TO DB)
        calc_view.perform_calculation(auto_save=False)
        self.assertIsNotNone(calc_view.pending_record)
        self.assertAlmostEqual(calc_view.pending_record["bmi"], 23.03, places=2)

        records_after_calc = db.get_user_history("FlowUser", db_name=self.test_db)
        self.assertEqual(len(records_after_calc), 0, "Calculation alone must NOT write to database (Fixes D2)")

        # Step 2: Save to history
        calc_view.save_to_history(skip_prompt=True)
        records_after_save = db.get_user_history("FlowUser", db_name=self.test_db)
        self.assertEqual(len(records_after_save), 1, "Save must create exactly one record in database")

        # Step 3: Duplicate check
        is_dup = db.is_recent_duplicate("FlowUser", 65.0, 168.0, minutes=10, db_name=self.test_db)
        self.assertTrue(is_dup, "Identical subsequent save must be detected as duplicate within 10 minutes")

    def test_history_view_refresh_and_search(self):
        """Verify history table displays saved records and updates on search."""
        # Insert test records
        db.save_record("HistUser", 70.0, 175.0, 22.86, "Normal", db_name=self.test_db)
        db.save_record("HistUser", 95.0, 175.0, 31.02, "Obese", db_name=self.test_db)

        self.app.set_current_user("HistUser")
        hist_view = self.app.pages["history"]
        self.app.show_page("history")

        self.assertEqual(len(hist_view.all_records), 2)
        self.assertEqual(len(hist_view.filtered_records), 2)

        # Filter by category
        hist_view.category_var.set("Normal")
        hist_view._on_category_changed()
        self.assertEqual(len(hist_view.filtered_records), 1)
        self.assertEqual(hist_view.filtered_records[0]["category"], "Normal")

        # Reset filter
        hist_view.reset_filters()
        self.assertEqual(len(hist_view.filtered_records), 2)

    def test_history_bulk_selection_and_select_all(self):
        """Verify bulk selection, Select All toggle, independent toggling, and button state."""
        r1 = db.save_record("SelectUser", 65.0, 170.0, 22.49, "Normal", db_name=self.test_db)
        r2 = db.save_record("SelectUser", 68.0, 170.0, 23.53, "Normal", db_name=self.test_db)
        r3 = db.save_record("SelectUser", 72.0, 170.0, 24.91, "Normal", db_name=self.test_db)

        self.app.set_current_user("SelectUser")
        hist_view = self.app.pages["history"]
        self.app.show_page("history")

        # Initial state: 0 selected, delete button disabled
        self.assertEqual(len(hist_view.selected_record_ids), 0)
        self.assertEqual(str(hist_view.delete_selected_btn.cget("state")), "disabled")

        # 1. Select All
        hist_view.toggle_select_all()
        self.assertEqual(len(hist_view.selected_record_ids), 3)
        self.assertIn(r1, hist_view.selected_record_ids)
        self.assertIn(r2, hist_view.selected_record_ids)
        self.assertIn(r3, hist_view.selected_record_ids)
        self.assertEqual(str(hist_view.delete_selected_btn.cget("state")), "normal")
        self.assertEqual(hist_view.tree.heading("chk")["text"], "☑")

        # 2. Deselect a single record independently
        hist_view._toggle_single_record(r2)
        self.assertEqual(len(hist_view.selected_record_ids), 2)
        self.assertNotIn(r2, hist_view.selected_record_ids)
        self.assertEqual(hist_view.tree.heading("chk")["text"], "☐")

        # 3. Deselect All
        hist_view.deselect_all()
        self.assertEqual(len(hist_view.selected_record_ids), 0)
        self.assertEqual(str(hist_view.delete_selected_btn.cget("state")), "disabled")

    def test_history_filtered_select_all(self):
        """Verify Select All selects only records displayed by active filter."""
        r1 = db.save_record("FilterUser", 65.0, 170.0, 22.49, "Normal", db_name=self.test_db)
        r2 = db.save_record("FilterUser", 68.0, 170.0, 23.53, "Normal", db_name=self.test_db)
        r3 = db.save_record("FilterUser", 95.0, 170.0, 32.87, "Obese", db_name=self.test_db)

        self.app.set_current_user("FilterUser")
        hist_view = self.app.pages["history"]
        self.app.show_page("history")

        # Filter by Normal
        hist_view.category_var.set("Normal")
        hist_view._on_category_changed()
        self.assertEqual(len(hist_view.filtered_records), 2)

        # Select All while filtered to Normal
        hist_view.toggle_select_all()
        self.assertEqual(len(hist_view.selected_record_ids), 2)
        self.assertIn(r1, hist_view.selected_record_ids)
        self.assertIn(r2, hist_view.selected_record_ids)
        self.assertNotIn(r3, hist_view.selected_record_ids)

    def test_history_delete_all_isolation(self):
        """Verify Delete All clears active profile records while isolating other profiles."""
        db.save_record("IsoUserA", 60.0, 160.0, 23.44, "Normal", db_name=self.test_db)
        db.save_record("IsoUserA", 62.0, 160.0, 24.22, "Normal", db_name=self.test_db)
        db.save_record("IsoUserB", 75.0, 175.0, 24.49, "Normal", db_name=self.test_db)

        self.app.set_current_user("IsoUserA")
        hist_view = self.app.pages["history"]
        self.app.show_page("history")

        # Mock confirmation dialog to True
        from unittest.mock import patch
        with patch("tkinter.messagebox.askyesno", return_value=True):
            hist_view.delete_all_records()

        # IsoUserA should have 0 records
        self.assertEqual(len(db.get_user_history("IsoUserA", db_name=self.test_db)), 0)
        # IsoUserB should still have 1 record
        self.assertEqual(len(db.get_user_history("IsoUserB", db_name=self.test_db)), 1)
        # Table and selection reset
        self.assertEqual(len(hist_view.selected_record_ids), 0)
        self.assertEqual(len(hist_view.all_records), 0)

    def test_dashboard_single_record_and_empty_state(self):
        """Verify dashboard empty state (0 records) vs single record baseline behavior."""
        dash_view = self.app.pages["dashboard"]

        # 0 records: empty state card visible, recent table hidden
        self.app.set_current_user("ZeroUser")
        dash_view.refresh()
        self.assertEqual(dash_view.empty_recent_frame.winfo_manager(), "pack")
        self.assertEqual(dash_view.recent_tree.winfo_manager(), "")
        self.assertEqual(dash_view.spark_subtext.cget("text"), "Awaiting first measurement")

        # 1 record: recent table visible, empty state forgotten, sparkline message shows guidance
        db.save_record("SingleRecUser", 68.0, 172.0, 22.98, "Normal", db_name=self.test_db)
        self.app.set_current_user("SingleRecUser")
        dash_view.refresh()
        self.assertEqual(dash_view.empty_recent_frame.winfo_manager(), "")
        self.assertEqual(dash_view.recent_tree.winfo_manager(), "pack")
        self.assertEqual(dash_view.card_wt["sub_lbl"].cget("text"), "Baseline entry (1 recorded)")
        self.assertIn("1 entry recorded", dash_view.spark_subtext.cget("text"))

    def test_analytics_fewer_than_two_records_message(self):
        """Verify trend analytics displays informative text when records < 2."""
        analytics_view = self.app.pages["analytics"]

        # Case A: 0 records
        self.app.set_current_user("ZeroAnalyticsUser")
        analytics_view.refresh()
        self.assertEqual(analytics_view.stat_delta_lbl.cget("text"), "0.0")
        texts_0 = [t.get_text() for t in analytics_view.fig.axes[0].texts]
        self.assertTrue(any("No BMI records recorded in this timeframe" in t for t in texts_0))
        self.assertEqual(len(analytics_view.fig.axes[0].lines), 0)

        # Case B: 1 record
        db.save_record("OneTrendUser", 72.0, 175.0, 23.51, "Normal", db_name=self.test_db)
        self.app.set_current_user("OneTrendUser")
        analytics_view.refresh()
        self.assertEqual(analytics_view.stat_delta_lbl.cget("text"), "Baseline (1 entry)")
        texts_1 = [t.get_text() for t in analytics_view.fig.axes[0].texts]
        self.assertTrue(any("More measurements required for trend analysis" in t for t in texts_1))
        self.assertEqual(len(analytics_view.fig.axes[0].lines), 0)

        # Case C: 2 records (trend line plotted)
        db.save_record("OneTrendUser", 71.0, 175.0, 23.18, "Normal", db_name=self.test_db)
        analytics_view.refresh()
        self.assertEqual(analytics_view.stat_delta_lbl.cget("text"), "-0.33")
        self.assertGreaterEqual(len(analytics_view.fig.axes[0].lines), 1)

    def test_about_developer_credit(self):
        """Verify AboutView developer credit displays Sujit Prajapati consistently."""
        about_view = self.app.pages["about"]

        def collect_texts(widget):
            texts = []
            if hasattr(widget, "cget"):
                try:
                    txt = widget.cget("text")
                    if txt:
                        texts.append(txt)
                except Exception:
                    pass
            for child in widget.winfo_children():
                texts.extend(collect_texts(child))
            return texts

        all_texts = collect_texts(about_view)
        self.assertIn("Sujit Prajapati / Oasis Infobyte Intern", all_texts)
        self.assertNotIn("Sujit Kumar / Oasis Infobyte Intern", all_texts)


if __name__ == "__main__":
    unittest.main()
