"""UI Views package for BMI Health Tracker."""

from ui.views.about import AboutView
from ui.views.analytics import AnalyticsView
from ui.views.calculator import CalculatorView
from ui.views.dashboard import DashboardView
from ui.views.history import HistoryView

__all__ = [
    "DashboardView",
    "CalculatorView",
    "HistoryView",
    "AnalyticsView",
    "AboutView",
]
