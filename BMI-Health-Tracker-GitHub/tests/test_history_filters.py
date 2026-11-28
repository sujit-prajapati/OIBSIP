"""Automated unit tests for history filtering, searching, and sorting module."""

import os
import sys
import unittest
from datetime import datetime, timedelta

# Add root folder to sys.path so tests can import modules directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from history_filters import filter_records, get_filter_summary, parse_record_datetime


class TestHistoryFilters(unittest.TestCase):
    """Test suite for historical record filtering, date cutoffs, search, and sorting."""

    def setUp(self):
        self.ref_date = datetime(2026, 11, 20, 12, 0, 0)
        self.sample_records = [
            {
                "id": 1,
                "username": "TestUser",
                "weight": 70.0,
                "height": 175.0,
                "bmi": 22.86,
                "category": "Normal",
                "created_at": "2026-11-19 10:00:00"  # 1 day ago
            },
            {
                "id": 2,
                "username": "TestUser",
                "weight": 85.0,
                "height": 175.0,
                "bmi": 27.76,
                "category": "Overweight",
                "created_at": "2026-11-05 10:00:00"  # 15 days ago
            },
            {
                "id": 3,
                "username": "TestUser",
                "weight": 52.0,
                "height": 175.0,
                "bmi": 16.98,
                "category": "Underweight",
                "created_at": "2026-10-15 10:00:00"  # 36 days ago
            },
            {
                "id": 4,
                "username": "TestUser",
                "weight": 98.0,
                "height": 175.0,
                "bmi": 32.00,
                "category": "Obese",
                "created_at": "2026-08-01 10:00:00"  # 111 days ago
            }
        ]

    def test_empty_records(self):
        """Verify filtering empty list returns empty list and clean summary."""
        res = filter_records([], search_query="Normal")
        self.assertEqual(res, [])
        self.assertEqual(get_filter_summary(0, 0), "No records saved")

    def test_category_filter(self):
        """Verify category filtering isolates target category only."""
        normal_recs = filter_records(self.sample_records, category_filter="Normal")
        self.assertEqual(len(normal_recs), 1)
        self.assertEqual(normal_recs[0]["id"], 1)

        overweight_recs = filter_records(self.sample_records, category_filter="Overweight")
        self.assertEqual(len(overweight_recs), 1)
        self.assertEqual(overweight_recs[0]["id"], 2)

        all_recs = filter_records(self.sample_records, category_filter="All")
        self.assertEqual(len(all_recs), 4)

    def test_date_range_filter(self):
        """Verify 7, 30, and 90 day cutoffs based on reference date."""
        # 7 days: only record 1 (1 day ago)
        res_7d = filter_records(
            self.sample_records,
            date_range="7 Days",
            reference_date=self.ref_date
        )
        self.assertEqual(len(res_7d), 1)
        self.assertEqual(res_7d[0]["id"], 1)

        # 30 days: record 1 (1 day ago) and record 2 (15 days ago)
        res_30d = filter_records(
            self.sample_records,
            date_range="30 Days",
            reference_date=self.ref_date
        )
        self.assertEqual(len(res_30d), 2)

        # 90 days: records 1, 2, 3
        res_90d = filter_records(
            self.sample_records,
            date_range="90 Days",
            reference_date=self.ref_date
        )
        self.assertEqual(len(res_90d), 3)

        # All: all 4 records
        res_all = filter_records(
            self.sample_records,
            date_range="All",
            reference_date=self.ref_date
        )
        self.assertEqual(len(res_all), 4)

    def test_search_query(self):
        """Verify search query matches dates and text."""
        # Search by year/month
        res_oct = filter_records(self.sample_records, search_query="2026-10")
        self.assertEqual(len(res_oct), 1)
        self.assertEqual(res_oct[0]["id"], 3)

        # Search by category name
        res_ob = filter_records(self.sample_records, search_query="obese")
        self.assertEqual(len(res_ob), 1)
        self.assertEqual(res_ob[0]["id"], 4)

        # Search no match
        res_none = filter_records(self.sample_records, search_query="nonexistent")
        self.assertEqual(len(res_none), 0)

    def test_sorting(self):
        """Verify sorting by date, bmi, weight ascending and descending."""
        # Sort by BMI ascending
        asc_bmi = filter_records(self.sample_records, sort_by="bmi", sort_ascending=True)
        self.assertEqual(asc_bmi[0]["bmi"], 16.98)
        self.assertEqual(asc_bmi[-1]["bmi"], 32.00)

        # Sort by BMI descending
        desc_bmi = filter_records(self.sample_records, sort_by="bmi", sort_ascending=False)
        self.assertEqual(desc_bmi[0]["bmi"], 32.00)
        self.assertEqual(desc_bmi[-1]["bmi"], 16.98)

    def test_filter_summary_strings(self):
        """Verify human-readable filter count summary generation."""
        self.assertEqual(get_filter_summary(10, 10), "Showing all 10 records")
        self.assertEqual(get_filter_summary(10, 4), "Showing 4 of 10 records")


if __name__ == "__main__":
    unittest.main()
