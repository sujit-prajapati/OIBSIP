"""Automated unit tests for SQLite database operations and multi-user isolation."""

import os
import sys
import tempfile
import unittest

# Add root folder to sys.path so tests can import modules directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import database as db


class TestDatabase(unittest.TestCase):
    """Test suite verifying database creation, schema, migrations, and CRUD operations."""

    def setUp(self):
        """Create an isolated temporary SQLite database file for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_db = os.path.join(self.temp_dir.name, "test_bmi.db")
        db.create_database(self.test_db)

    def tearDown(self):
        """Clean up temporary database artifacts."""
        self.temp_dir.cleanup()

    def test_database_creation(self):
        """Verify database tables and indexes are created properly."""
        self.assertTrue(os.path.exists(self.test_db))
        conn = db.get_connection(self.test_db)
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row["name"] for row in cursor.fetchall()]
        self.assertIn("users", tables)
        self.assertIn("bmi_records", tables)
        conn.close()

    def test_user_creation_and_retrieval(self):
        """Verify user creation and listing."""
        res1 = db.get_or_create_user("Alice", db_name=self.test_db)
        self.assertIsNotNone(res1)
        user_id_1, name_1 = res1
        self.assertEqual(name_1, "Alice")

        res2 = db.get_or_create_user("Bob", db_name=self.test_db)
        self.assertIsNotNone(res2)
        user_id_2, name_2 = res2
        self.assertEqual(name_2, "Bob")
        self.assertNotEqual(user_id_1, user_id_2)

        # Getting existing user should return same ID
        res_existing = db.get_or_create_user("alice", db_name=self.test_db)
        self.assertEqual(res_existing[0], user_id_1)

        users = db.get_all_users(db_name=self.test_db)
        self.assertIn("Alice", users)
        self.assertIn("Bob", users)

    def test_user_creation_blank_rejected(self):
        """Verify blank or whitespace usernames are rejected."""
        res = db.get_or_create_user("   ", db_name=self.test_db)
        self.assertIsNone(res)

    def test_bmi_record_insertion(self):
        """Verify saving a BMI record returns a valid record ID."""
        rec_id = db.save_record(
            username="Charlie",
            weight=70.0,
            height=175.0,
            bmi=22.86,
            category="Normal",
            created_at="2026-11-18 10:00:00",
            db_name=self.test_db
        )
        self.assertIsNotNone(rec_id)
        self.assertTrue(rec_id > 0)

        history = db.get_user_history("Charlie", db_name=self.test_db)
        self.assertEqual(len(history), 1)
        record = history[0]
        self.assertEqual(record["id"], rec_id)
        self.assertEqual(record["username"], "Charlie")
        self.assertEqual(record["weight"], 70.0)
        self.assertEqual(record["height"], 175.0)
        self.assertEqual(record["bmi"], 22.86)
        self.assertEqual(record["category"], "Normal")

    def test_user_specific_history_isolation(self):
        """Verify that user records are strictly separated between users."""
        db.save_record("UserA", 60.0, 160.0, 23.44, "Normal", db_name=self.test_db)
        db.save_record("UserA", 62.0, 160.0, 24.22, "Normal", db_name=self.test_db)
        db.save_record("UserB", 85.0, 180.0, 26.23, "Overweight", db_name=self.test_db)

        history_a = db.get_user_history("UserA", db_name=self.test_db)
        history_b = db.get_user_history("UserB", db_name=self.test_db)

        self.assertEqual(len(history_a), 2)
        self.assertEqual(len(history_b), 1)

        for rec in history_a:
            self.assertEqual(rec["username"], "UserA")
        for rec in history_b:
            self.assertEqual(rec["username"], "UserB")

    def test_record_deletion(self):
        """Verify single record deletion by ID."""
        rec_id = db.save_record("Diana", 65.0, 168.0, 23.03, "Normal", db_name=self.test_db)
        self.assertIsNotNone(rec_id)

        history_before = db.get_user_history("Diana", db_name=self.test_db)
        self.assertEqual(len(history_before), 1)

        deleted = db.delete_record(rec_id, db_name=self.test_db)
        self.assertTrue(deleted)

        history_after = db.get_user_history("Diana", db_name=self.test_db)
        self.assertEqual(len(history_after), 0)

    def test_user_stats(self):
        """Verify calculation of statistical aggregates (count, min, max, avg, change)."""
        db.save_record("Edward", 70.0, 175.0, 22.86, "Normal", created_at="2026-11-10 10:00:00", db_name=self.test_db)
        db.save_record("Edward", 72.0, 175.0, 23.51, "Normal", created_at="2026-11-12 10:00:00", db_name=self.test_db)
        db.save_record("Edward", 68.0, 175.0, 22.20, "Normal", created_at="2026-11-15 10:00:00", db_name=self.test_db)

        stats = db.get_user_stats("Edward", db_name=self.test_db)
        self.assertEqual(stats["total_records"], 3)
        self.assertEqual(stats["min_bmi"], 22.20)
        self.assertEqual(stats["max_bmi"], 23.51)
        self.assertEqual(stats["avg_bmi"], 22.86)
        # Weight change between latest (68.0) and previous (72.0) = -4.0
        self.assertEqual(stats["weight_change"], -4.0)

    def test_canonical_cm_storage_compatibility(self):
        """Verify height is stored consistently in canonical centimeters across unit modes."""
        # Convert 5 ft 6 in -> 167.64 cm
        rec_id = db.save_record(
            username="UnitUser",
            weight=65.0,
            height=167.64,
            bmi=23.13,
            category="Normal",
            db_name=self.test_db
        )
        self.assertIsNotNone(rec_id)

        history = db.get_user_history("UnitUser", db_name=self.test_db)
        self.assertEqual(len(history), 1)
        rec = history[0]
        self.assertEqual(rec["height"], 167.6)
        self.assertEqual(rec["bmi"], 23.13)

    def test_empty_user_history(self):
        """Verify graceful return when user has no records."""
        history = db.get_user_history("NonExistentUser", db_name=self.test_db)
        self.assertEqual(history, [])

        stats = db.get_user_stats("NonExistentUser", db_name=self.test_db)
        self.assertEqual(stats["total_records"], 0)
        self.assertIsNone(stats["latest_record"])

    def test_db_path_anchoring_and_env_override(self):
        """Verify D1: get_db_path returns absolute path and respects BMI_DB_PATH override."""
        default_p = db.get_db_path()
        self.assertTrue(os.path.isabs(default_p))
        self.assertTrue(default_p.endswith("bmi_records.db"))

        custom_p = os.path.join(self.temp_dir.name, "override.db")
        old_env = os.environ.get("BMI_DB_PATH")
        try:
            os.environ["BMI_DB_PATH"] = custom_p
            self.assertEqual(db.get_db_path(), custom_p)
        finally:
            if old_env is not None:
                os.environ["BMI_DB_PATH"] = old_env
            else:
                os.environ.pop("BMI_DB_PATH", None)

    def test_is_recent_duplicate(self):
        """Verify D2: duplicate detection within time window."""
        # Insert initial record
        db.save_record("DupUser", 70.0, 175.0, 22.86, "Normal", db_name=self.test_db)

        # Immediate check with exact same metrics should be duplicate
        self.assertTrue(db.is_recent_duplicate("DupUser", 70.0, 175.0, minutes=10, db_name=self.test_db))

        # Different weight or height is not a duplicate
        self.assertFalse(db.is_recent_duplicate("DupUser", 71.0, 175.0, minutes=10, db_name=self.test_db))
        self.assertFalse(db.is_recent_duplicate("DupUser", 70.0, 176.0, minutes=10, db_name=self.test_db))

        # Different user is not a duplicate
        self.assertFalse(db.is_recent_duplicate("OtherUser", 70.0, 175.0, minutes=10, db_name=self.test_db))

    def test_rename_user(self):
        """Verify profile renaming and record association update."""
        db.save_record("OldName", 65.0, 168.0, 23.03, "Normal", db_name=self.test_db)
        self.assertIn("OldName", db.get_all_users(db_name=self.test_db))

        ok = db.rename_user("OldName", "NewName", db_name=self.test_db)
        self.assertTrue(ok)

        users = db.get_all_users(db_name=self.test_db)
        self.assertIn("NewName", users)
        self.assertNotIn("OldName", users)

        new_history = db.get_user_history("NewName", db_name=self.test_db)
        self.assertEqual(len(new_history), 1)
        self.assertEqual(new_history[0]["username"], "NewName")

    def test_user_record_counts(self):
        """Verify record counts per user."""
        db.save_record("CountUser", 60.0, 160.0, 23.44, "Normal", db_name=self.test_db)
        db.save_record("CountUser", 61.0, 160.0, 23.83, "Normal", db_name=self.test_db)

        self.assertEqual(db.get_user_record_count("CountUser", db_name=self.test_db), 2)
        self.assertEqual(db.get_user_record_count("NoSuchUser", db_name=self.test_db), 0)

        counts = db.get_all_users_with_counts(db_name=self.test_db)
        count_dict = dict(counts)
        self.assertEqual(count_dict["CountUser"], 2)

    def test_delete_records_bulk(self):
        """Verify bulk deletion of records and profile isolation."""
        id1 = db.save_record("BulkUserA", 65.0, 170.0, 22.49, "Normal", db_name=self.test_db)
        id2 = db.save_record("BulkUserA", 66.0, 170.0, 22.84, "Normal", db_name=self.test_db)
        id3 = db.save_record("BulkUserB", 75.0, 175.0, 24.49, "Normal", db_name=self.test_db)

        # Deleting records for BulkUserA while attempting to include id3 (BulkUserB)
        # With username specified, id3 MUST NOT be deleted
        deleted = db.delete_records_bulk([id1, id2, id3], username="BulkUserA", db_name=self.test_db)
        self.assertEqual(deleted, 2)

        history_a = db.get_user_history("BulkUserA", db_name=self.test_db)
        history_b = db.get_user_history("BulkUserB", db_name=self.test_db)
        self.assertEqual(len(history_a), 0)
        self.assertEqual(len(history_b), 1)
        self.assertEqual(history_b[0]["id"], id3)

    def test_delete_all_user_records(self):
        """Verify clearing all records for a user while preserving profile and other users' records."""
        db.save_record("ClearUserA", 60.0, 165.0, 22.04, "Normal", db_name=self.test_db)
        db.save_record("ClearUserA", 61.0, 165.0, 22.41, "Normal", db_name=self.test_db)
        db.save_record("ClearUserB", 80.0, 180.0, 24.69, "Normal", db_name=self.test_db)

        deleted = db.delete_all_user_records("ClearUserA", db_name=self.test_db)
        self.assertEqual(deleted, 2)

        self.assertEqual(len(db.get_user_history("ClearUserA", db_name=self.test_db)), 0)
        # ClearUserB must remain completely intact
        history_b = db.get_user_history("ClearUserB", db_name=self.test_db)
        self.assertEqual(len(history_b), 1)

        # ClearUserA profile should still exist in users table
        self.assertIn("ClearUserA", db.get_all_users(db_name=self.test_db))


if __name__ == "__main__":
    unittest.main()
