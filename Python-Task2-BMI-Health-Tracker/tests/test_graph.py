"""Automated unit tests for Matplotlib graph trend visualization and date axis scaling."""

import os
import sys
import unittest
from datetime import datetime

# Add root folder to sys.path so tests can import modules directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import matplotlib.dates as mdates
from graph import Figure, build_bmi_chart


class TestBMIChart(unittest.TestCase):
    """Test suite verifying graph rendering, date axis scaling, and reference thresholds."""

    def setUp(self):
        self.figure = Figure()

    def test_empty_records_graph(self):
        """Verify empty record list renders clean empty state without crashing."""
        build_bmi_chart(self.figure, [], "EmptyUser")
        self.assertEqual(len(self.figure.axes), 1)
        ax = self.figure.axes[0]
        # X and Y ticks should be disabled in empty state
        self.assertEqual(len(ax.get_xticks()), 0)
        self.assertEqual(len(ax.get_yticks()), 0)

    def test_single_record_date_axis_scaling(self):
        """Verify single record does NOT display artificial multi-year timeline (Requirement 3 & 8)."""
        single_record = [{
            "created_at": "2026-11-18 10:00:00",
            "weight": 65.0,
            "height": 168.0,
            "bmi": 23.03,
            "category": "Normal"
        }]
        build_bmi_chart(self.figure, single_record, "SingleUser")
        self.assertEqual(len(self.figure.axes), 1)
        ax = self.figure.axes[0]

        # Check X-axis limits
        xlim = ax.get_xlim()
        start_dt = mdates.num2date(xlim[0])
        end_dt = mdates.num2date(xlim[1])
        span_days = (end_dt - start_dt).total_seconds() / 86400.0

        # Must span approximately 2 days (±1 day around the measurement), NOT multi-year
        self.assertAlmostEqual(span_days, 2.0, places=1)
        self.assertEqual(len(ax.get_xticks()), 1)

    def test_multiple_records_date_axis_scaling(self):
        """Verify multiple records scale over the actual database timestamp span (Requirement 3 & 8)."""
        multiple_records = [
            {
                "created_at": "2026-11-01 10:00:00",
                "weight": 68.0,
                "height": 168.0,
                "bmi": 24.09,
                "category": "Normal"
            },
            {
                "created_at": "2026-11-08 10:00:00",
                "weight": 66.5,
                "height": 168.0,
                "bmi": 23.56,
                "category": "Normal"
            },
            {
                "created_at": "2026-11-15 10:00:00",
                "weight": 65.0,
                "height": 168.0,
                "bmi": 23.03,
                "category": "Normal"
            }
        ]
        build_bmi_chart(self.figure, multiple_records, "MultiUser")
        self.assertEqual(len(self.figure.axes), 1)
        ax = self.figure.axes[0]

        xlim = ax.get_xlim()
        start_dt = mdates.num2date(xlim[0])
        end_dt = mdates.num2date(xlim[1])
        span_days = (end_dt - start_dt).total_seconds() / 86400.0

        # Measurements span 14 days; with 5% padding on each side, total span should be ~15.4 days
        self.assertTrue(14.0 <= span_days <= 18.0)

    def test_bmi_reference_lines_present(self):
        """Verify horizontal reference lines at BMI 18.5, 25.0, and 30.0 are rendered."""
        records = [{
            "created_at": "2026-11-18 10:00:00",
            "weight": 70.0,
            "height": 175.0,
            "bmi": 22.86,
            "category": "Normal"
        }]
        build_bmi_chart(self.figure, records, "RefUser")
        ax = self.figure.axes[0]

        # Inspect horizontal lines in axes
        lines = [line.get_ydata()[0] for line in ax.get_lines() if len(line.get_ydata()) >= 2 and line.get_ydata()[0] == line.get_ydata()[1]]
        self.assertIn(18.5, lines)
        self.assertIn(25.0, lines)
        self.assertIn(30.0, lines)


if __name__ == "__main__":
    unittest.main()
