"""Synthetic demonstration data generator for BMI Health Tracker.

Generates realistic longitudinal health records for sample profiles without
modifying or deleting any existing user records.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta

import bmi_calculator as bc
import database as db


def populate_demo_data(username: str = "Demo User", count: int = 8, db_path: str | None = None) -> int:
    """Populate sample historical records for a demonstration user profile.

    Args:
        username: Name of the demo user to create/populate.
        count: Number of historical records to generate.
        db_path: Target database path (defaults to database.get_db_path()).

    Returns:
        Number of records successfully inserted.
    """
    target_db = db_path or db.get_db_path()
    db.create_database(target_db)
    db.get_or_create_user(username, db_name=target_db)

    # Base profile: 175 cm height, starting at 78.5 kg and progressing downward to 71.0 kg
    height_cm = 175.0
    weights = [78.5, 77.8, 76.9, 75.5, 74.8, 73.9, 72.4, 71.2][:count]
    if len(weights) < count:
        # Extend with minor variations
        while len(weights) < count:
            weights.append(round(weights[-1] + 0.2, 1))

    now = datetime.now()
    inserted = 0

    for idx, wt in enumerate(weights):
        # Space out entries over the last 60 days
        days_ago = int((count - 1 - idx) * (60.0 / max(1, count - 1)))
        entry_time = now - timedelta(days=days_ago, hours=(idx % 5), minutes=(idx * 7 % 60))
        time_str = entry_time.strftime("%Y-%m-%d %H:%M:%S")

        bmi_val, category = bc.calculate_bmi(wt, height_cm, is_cm=True)

        rec_id = db.save_record(
            username=username,
            weight=wt,
            height=height_cm,
            bmi=bmi_val,
            category=category,
            created_at=time_str,
            db_name=target_db
        )
        if rec_id:
            inserted += 1

    return inserted


def main():
    parser = argparse.ArgumentParser(description="Populate demo records for BMI Health Tracker.")
    parser.add_argument("--user", default="Demo User", help="Profile name for demo entries (default: 'Demo User')")
    parser.add_argument("--count", type=int, default=8, help="Number of records to generate (default: 8)")
    parser.add_argument("--db", default=None, help="Optional database path override")

    args = parser.parse_args()
    added = populate_demo_data(username=args.user, count=args.count, db_path=args.db)
    print(f"Successfully populated {added} demo record(s) for profile '{args.user}'.")


if __name__ == "__main__":
    main()
