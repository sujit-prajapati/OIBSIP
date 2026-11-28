"""Database operations module for BMI Health Tracker.

Handles SQLite connection, schema creation, data migrations,
user management, and BMI calculation record persistence.
"""

from __future__ import annotations

import logging
import os
import sqlite3
from datetime import datetime, timedelta
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Base directory for relative anchoring (D1, D3)
BASE_DIR = Path(__file__).resolve().parent


def get_db_path(custom_path: Optional[str] = None) -> str:
    """Return the absolute path to the SQLite database file.

    Priority:
    1. Explicit custom_path argument
    2. BMI_DB_PATH environment variable override
    3. Default 'bmi_records.db' adjacent to this module file
    """
    if custom_path:
        return str(custom_path)
    env_path = os.environ.get("BMI_DB_PATH")
    if env_path:
        return env_path
    return str(BASE_DIR / "bmi_records.db")


# Default DB path constant (keeps backwards compatibility)
DB_NAME = get_db_path()

# Configure rotating file logging without recording health data or profile names (D3, Rule 6)
logger = logging.getLogger("bmi_app.database")
if not logger.handlers:
    log_file_path = BASE_DIR / "app.log"
    handler = RotatingFileHandler(
        str(log_file_path),
        maxBytes=1_000_000,
        backupCount=2,
        encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def get_connection(db_name: Optional[str] = None) -> sqlite3.Connection:
    """Create and return a configured SQLite connection with foreign keys enabled."""
    target_path = get_db_path(db_name)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_database(db_name: Optional[str] = None) -> bool:
    """Initialize the SQLite database and create necessary tables if they don't exist.

    Handles migration from older schemas gracefully without data loss.
    """
    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()

        # 1. Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL COLLATE NOCASE,
                created_at TEXT NOT NULL
            );
        """)

        # 2. BMI records table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bmi_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT NOT NULL,
                weight REAL NOT NULL,
                height REAL NOT NULL,
                bmi REAL NOT NULL,
                category TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
        """)

        # Migration check: ensure user_id column exists if bmi_records was created previously
        cursor.execute("PRAGMA table_info(bmi_records);")
        columns = [row["name"] for row in cursor.fetchall()]

        if "user_id" not in columns:
            cursor.execute("ALTER TABLE bmi_records ADD COLUMN user_id INTEGER;")

        if "username" not in columns:
            cursor.execute("ALTER TABLE bmi_records ADD COLUMN username TEXT NOT NULL DEFAULT 'Default';")

        # Sync existing distinct usernames into users table
        cursor.execute("""
            INSERT OR IGNORE INTO users (username, created_at)
            SELECT DISTINCT username, MIN(created_at)
            FROM bmi_records
            WHERE username IS NOT NULL AND TRIM(username) != ''
            GROUP BY username;
        """)

        # Backfill user_id where it might be null
        cursor.execute("""
            UPDATE bmi_records
            SET user_id = (
                SELECT u.id FROM users u
                WHERE LOWER(u.username) = LOWER(bmi_records.username)
            )
            WHERE user_id IS NULL;
        """)

        conn.commit()
        conn.close()
        logger.info("Database initialized and schema verified.")
        return True

    except sqlite3.Error as error:
        logger.error("Database initialization error: %s", error)
        return False


def get_or_create_user(username: str, db_name: Optional[str] = None) -> Optional[Tuple[int, str]]:
    """Retrieve existing user ID or create a new user.

    Returns (user_id, clean_username) or None on failure.
    """
    clean_username = username.strip()
    if not clean_username:
        logger.warning("Attempted to get/create user with empty username.")
        return None

    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()

        cursor.execute("SELECT id, username FROM users WHERE LOWER(username) = LOWER(?);", (clean_username,))
        row = cursor.fetchone()

        if row:
            user_id = row["id"]
            matched_username = row["username"]
        else:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                "INSERT INTO users (username, created_at) VALUES (?, ?);",
                (clean_username, now_str)
            )
            conn.commit()
            user_id = cursor.lastrowid
            matched_username = clean_username

        conn.close()
        return user_id, matched_username

    except sqlite3.Error as error:
        logger.error("Error in get_or_create_user: %s", error)
        return None


def get_all_users(db_name: Optional[str] = None) -> List[str]:
    """Retrieve a sorted list of all registered usernames."""
    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()
        cursor.execute("SELECT username FROM users ORDER BY username COLLATE NOCASE ASC;")
        rows = cursor.fetchall()
        conn.close()
        return [row["username"] for row in rows]
    except sqlite3.Error as error:
        logger.error("Error retrieving user list: %s", error)
        return []


def get_all_users_with_counts(db_name: Optional[str] = None) -> List[Tuple[str, int]]:
    """Retrieve all usernames alongside their total historical record count."""
    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.username, COUNT(r.id) as record_count
            FROM users u
            LEFT JOIN bmi_records r ON LOWER(u.username) = LOWER(r.username)
            GROUP BY u.id, u.username
            ORDER BY u.username COLLATE NOCASE ASC;
        """)
        rows = cursor.fetchall()
        conn.close()
        return [(row["username"], row["record_count"]) for row in rows]
    except sqlite3.Error as error:
        logger.error("Error retrieving user counts: %s", error)
        return []


def get_user_record_count(username: str, db_name: Optional[str] = None) -> int:
    """Return the total number of records logged for a specific username."""
    clean_username = username.strip()
    if not clean_username:
        return 0
    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM bmi_records WHERE LOWER(username) = LOWER(?);",
            (clean_username,)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count
    except sqlite3.Error as error:
        logger.error("Error retrieving user record count: %s", error)
        return 0


def rename_user(old_username: str, new_username: str, db_name: Optional[str] = None) -> bool:
    """Rename a user profile and safely update all linked historical records.

    Returns True if renamed successfully, False if new name exists or fails.
    """
    old_clean = old_username.strip()
    new_clean = new_username.strip()
    if not old_clean or not new_clean:
        return False
    if old_clean.lower() == new_clean.lower():
        # Case adjustment only
        pass

    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()

        # Check if new name exists (other than old name)
        cursor.execute(
            "SELECT id FROM users WHERE LOWER(username) = LOWER(?) AND LOWER(username) != LOWER(?);",
            (new_clean, old_clean)
        )
        if cursor.fetchone():
            conn.close()
            return False

        # Update users table
        cursor.execute(
            "UPDATE users SET username = ? WHERE LOWER(username) = LOWER(?);",
            (new_clean, old_clean)
        )
        # Update bmi_records table
        cursor.execute(
            "UPDATE bmi_records SET username = ? WHERE LOWER(username) = LOWER(?);",
            (new_clean, old_clean)
        )
        conn.commit()
        conn.close()
        logger.info("User profile renamed successfully.")
        return True
    except sqlite3.Error as error:
        logger.error("Error renaming user: %s", error)
        return False


def delete_user(username: str, db_name: Optional[str] = None) -> bool:
    """Delete a user and all their associated BMI records."""
    clean_username = username.strip()
    if not clean_username:
        return False

    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE LOWER(username) = LOWER(?);", (clean_username,))
        cursor.execute("DELETE FROM bmi_records WHERE LOWER(username) = LOWER(?);", (clean_username,))
        conn.commit()
        conn.close()
        logger.info("User profile and associated records deleted.")
        return True
    except sqlite3.Error as error:
        logger.error("Error deleting user: %s", error)
        return False


def is_recent_duplicate(
    username: str,
    weight: float,
    height: float,
    minutes: int = 10,
    db_name: Optional[str] = None
) -> bool:
    """Check if an identical measurement (weight & height) was recorded in the last N minutes.

    Used by D2 two-step flow to prevent rapid duplicate records.
    """
    clean_username = username.strip()
    if not clean_username:
        return False

    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT weight, height, created_at
            FROM bmi_records
            WHERE LOWER(username) = LOWER(?)
            ORDER BY datetime(created_at) DESC, id DESC
            LIMIT 1;
        """, (clean_username,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return False

        last_weight = float(row["weight"])
        raw_height = float(row["height"])
        last_height = raw_height * 100.0 if raw_height < 3.0 else raw_height
        target_height = height * 100.0 if height < 3.0 else height

        # Check values equivalence
        weight_matches = abs(last_weight - weight) < 0.05
        height_matches = abs(last_height - target_height) < 0.1

        if not (weight_matches and height_matches):
            return False

        # Check timestamp threshold
        created_str = str(row["created_at"])
        dt = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(created_str, fmt)
                break
            except ValueError:
                continue

        if dt is None:
            return False

        return datetime.now() - dt < timedelta(minutes=minutes)

    except (sqlite3.Error, ValueError) as error:
        logger.error("Error checking recent duplicate: %s", error)
        return False


def save_record(
    username: str,
    weight: float,
    height: float,
    bmi: float,
    category: str,
    created_at: Optional[str] = None,
    db_name: Optional[str] = None
) -> Optional[int]:
    """Save a BMI calculation record to SQLite database.

    Args:
        username: Name of the user.
        weight: Weight in kg.
        height: Height in cm (or meters if stored as such, converted appropriately).
        bmi: Calculated BMI value.
        category: Classified BMI category string.
        created_at: Timestamp string (YYYY-MM-DD HH:MM:SS), defaults to now.
        db_name: Target database filename or path.

    Returns:
        The newly inserted record ID (int), or None on failure.
    """
    clean_username = username.strip()
    if not clean_username:
        logger.error("Cannot save record without a valid username.")
        return None

    target_path = get_db_path(db_name)
    user_info = get_or_create_user(clean_username, db_name=target_path)
    user_id = user_info[0] if user_info else None

    timestamp = created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO bmi_records (user_id, username, weight, height, bmi, category, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (
            user_id,
            clean_username,
            float(weight),
            float(height),
            float(bmi),
            str(category),
            timestamp
        ))

        conn.commit()
        record_id = cursor.lastrowid
        conn.close()
        logger.info("Saved BMI record ID %s.", record_id)
        return record_id

    except sqlite3.Error as error:
        logger.error("Database error while saving record: %s", error)
        return None


def get_user_history(
    username: str,
    db_name: Optional[str] = None,
    order: str = "DESC"
) -> List[Dict[str, Any]]:
    """Retrieve all historical BMI records for a specific username.

    Args:
        username: Target user.
        db_name: Target database filename or path.
        order: Sort order by created_at ("DESC" or "ASC").

    Returns:
        List of record dictionaries sorted by date.
    """
    clean_username = username.strip()
    if not clean_username:
        return []

    sort_order = "ASC" if order.upper() == "ASC" else "DESC"
    target_path = get_db_path(db_name)

    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()

        cursor.execute(f"""
            SELECT id, user_id, username, weight, height, bmi, category, created_at
            FROM bmi_records
            WHERE LOWER(username) = LOWER(?)
            ORDER BY datetime(created_at) {sort_order}, id {sort_order};
        """, (clean_username,))

        rows = cursor.fetchall()
        conn.close()

        records = []
        for row in rows:
            raw_height = float(row["height"])
            height_cm = round(raw_height * 100, 1) if raw_height < 3.0 else round(raw_height, 1)

            records.append({
                "id": row["id"],
                "user_id": row["user_id"],
                "username": row["username"],
                "weight": round(float(row["weight"]), 2),
                "height": height_cm,
                "raw_height": raw_height,
                "bmi": round(float(row["bmi"]), 2),
                "category": row["category"],
                "created_at": row["created_at"]
            })
        return records

    except sqlite3.Error as error:
        logger.error("Error retrieving history: %s", error)
        return []


def delete_record(record_id: int, username: Optional[str] = None, db_name: Optional[str] = None) -> bool:
    """Delete an individual BMI record by its ID, optionally scoped to a user."""
    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()
        if username:
            cursor.execute(
                "DELETE FROM bmi_records WHERE id = ? AND username = ?;",
                (int(record_id), username.strip())
            )
        else:
            cursor.execute("DELETE FROM bmi_records WHERE id = ?;", (int(record_id),))
        conn.commit()
        rows_affected = cursor.rowcount
        conn.close()
        logger.info("Deleted BMI record ID %s.", record_id)
        return rows_affected > 0
    except (sqlite3.Error, ValueError) as error:
        logger.error("Error deleting record: %s", error)
        return False


def delete_records_bulk(
    record_ids: List[int],
    username: Optional[str] = None,
    db_name: Optional[str] = None
) -> int:
    """Delete multiple BMI records by ID in a single transaction, scoped to a user if provided.

    Args:
        record_ids: List of record primary key IDs to delete.
        username: If provided, guarantees only records belonging to this user are deleted.
        db_name: Target database path.

    Returns:
        Number of records deleted.
    """
    if not record_ids:
        return 0

    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()
        int_ids = [int(i) for i in record_ids]
        placeholders = ",".join("?" for _ in int_ids)

        if username:
            query = f"DELETE FROM bmi_records WHERE id IN ({placeholders}) AND username = ?;"
            cursor.execute(query, (*int_ids, username.strip()))
        else:
            query = f"DELETE FROM bmi_records WHERE id IN ({placeholders});"
            cursor.execute(query, int_ids)

        conn.commit()
        rows_affected = cursor.rowcount
        conn.close()
        logger.info("Bulk deleted %d BMI record(s).", rows_affected)
        return rows_affected
    except (sqlite3.Error, ValueError) as error:
        logger.error("Error during bulk delete: %s", error)
        return 0


def delete_all_user_records(
    username: str,
    db_name: Optional[str] = None
) -> int:
    """Delete all BMI records belonging strictly to a specific user.

    Does NOT remove the user profile from the users table.

    Args:
        username: Profile whose records will be cleared.
        db_name: Target database path.

    Returns:
        Number of records deleted.
    """
    clean_user = username.strip()
    if not clean_user:
        return 0

    target_path = get_db_path(db_name)
    try:
        conn = get_connection(target_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM bmi_records WHERE username = ?;", (clean_user,))
        conn.commit()
        rows_affected = cursor.rowcount
        conn.close()
        logger.info("Cleared all %d record(s) for user.", rows_affected)
        return rows_affected
    except sqlite3.Error as error:
        logger.error("Error clearing user records: %s", error)
        return 0


def get_user_stats(username: str, db_name: Optional[str] = None) -> Dict[str, Any]:
    """Calculate summary statistics for a user's BMI history.

    Returns dict with keys:
        total_records, latest_record, previous_record,
        min_bmi, max_bmi, avg_bmi, weight_change
    """
    records = get_user_history(username, db_name=db_name, order="ASC")
    if not records:
        return {
            "total_records": 0,
            "latest_record": None,
            "previous_record": None,
            "min_bmi": None,
            "max_bmi": None,
            "avg_bmi": None,
            "weight_change": None
        }

    bmis = [r["bmi"] for r in records]
    latest = records[-1]
    previous = records[-2] if len(records) > 1 else None
    weight_change = round(latest["weight"] - previous["weight"], 2) if previous else 0.0

    return {
        "total_records": len(records),
        "latest_record": latest,
        "previous_record": previous,
        "min_bmi": min(bmis),
        "max_bmi": max(bmis),
        "avg_bmi": round(sum(bmis) / len(bmis), 2),
        "weight_change": weight_change
    }
