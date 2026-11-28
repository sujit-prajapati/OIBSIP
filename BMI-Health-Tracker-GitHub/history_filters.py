"""History filtering, searching, and sorting module for BMI Health Tracker.

Provides pure, decoupled filtering logic for historical records:
- Text search across date and category
- Category chip filtering
- Date range filtering (7, 30, 90 days, All)
- Column-based sorting (ascending / descending)
- Record count summary generation
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional


def parse_record_datetime(created_str: str) -> Optional[datetime]:
    """Parse a timestamp string from the database into a datetime object."""
    clean_str = str(created_str).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(clean_str, fmt)
        except ValueError:
            continue
    return None


def filter_records(
    records: List[Dict[str, Any]],
    search_query: str = "",
    category_filter: str = "All",
    date_range: str = "All",
    sort_by: str = "created_at",
    sort_ascending: bool = False,
    reference_date: Optional[datetime] = None,
    category: Optional[str] = None,
    days: Optional[int] = None,
    query: Optional[str] = None,
    ascending: Optional[bool] = None
) -> List[Dict[str, Any]]:
    """Filter and sort historical BMI records according to active filter criteria."""
    if not records:
        return []

    # Handle aliases
    if category is not None:
        category_filter = category
    if days is not None:
        date_range = f"{days} Days"
    if query is not None:
        search_query = query
    if ascending is not None:
        sort_ascending = ascending

    now = reference_date or datetime.now()
    clean_search = search_query.strip().lower()
    clean_cat = category_filter.strip().lower()
    clean_range = date_range.strip().lower()

    # 1. Determine days cutoff
    days_cutoff: Optional[int] = None
    if "7" in clean_range:
        days_cutoff = 7
    elif "30" in clean_range:
        days_cutoff = 30
    elif "90" in clean_range:
        days_cutoff = 90

    cutoff_dt = now - timedelta(days=days_cutoff) if days_cutoff is not None else None

    filtered: List[Dict[str, Any]] = []

    for r in records:
        # Category filter
        rec_cat = str(r.get("category", "")).strip()
        if clean_cat != "all" and rec_cat.lower() != clean_cat:
            continue

        # Date range filter
        created_str = str(r.get("created_at", ""))
        rec_dt = parse_record_datetime(created_str)

        if cutoff_dt is not None:
            if rec_dt is None or rec_dt < cutoff_dt:
                continue

        # Text search (searches date, category, weight, height, bmi)
        if clean_search:
            match_str = (
                f"{created_str} {rec_cat} "
                f"{r.get('weight', '')} {r.get('height', '')} {r.get('bmi', '')}"
            ).lower()
            if clean_search not in match_str:
                continue

        filtered.append(r)

    # 2. Sorting
    def sort_key(item: Dict[str, Any]):
        val = item.get(sort_by)
        if sort_by == "created_at":
            dt = parse_record_datetime(str(val))
            return dt if dt is not None else datetime.min
        if val is None:
            return 0
        if isinstance(val, (int, float)):
            return val
        return str(val).lower()

    filtered.sort(key=sort_key, reverse=not sort_ascending)
    return filtered


def get_filter_summary(
    arg1: int,
    arg2: int,
    category: Optional[str] = None,
    days: Optional[int] = None
) -> str:
    """Generate a clean display summary for record count status."""
    # Tolerate both (total, filtered) and (filtered, total)
    smaller = min(arg1, arg2)
    larger = max(arg1, arg2)
    if larger == 0:
        return "No records saved"
    if smaller == larger:
        return f"Showing all {larger} records"
    return f"Showing {smaller} of {larger} records"
