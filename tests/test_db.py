import tempfile
import unittest
from pathlib import Path

import db


class DatabaseRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        db.initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_connections_enable_foreign_keys(self) -> None:
        with db.get_connection(self.db_path) as connection:
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_initialization_seeds_departments_once(self) -> None:
        db.initialize_database(self.db_path)
        with db.get_connection(self.db_path) as connection:
            rows = connection.execute("SELECT name FROM departments").fetchall()
        self.assertEqual(len(rows), len(db.DEPARTMENTS))

    def test_invalid_complaint_is_not_saved(self) -> None:
        with self.assertRaises(ValueError):
            db.save_complaint("", "Electrical", "Electrical Maintenance", "Sample reason", db_path=self.db_path)
        self.assertEqual(db.list_complaints(db_path=self.db_path), [])

    def test_complaint_can_be_saved_and_filtered_by_exact_department(self) -> None:
        complaint_id = db.save_complaint(
            "The classroom projector has no power.",
            "Electrical",
            "Electrical Maintenance",
            "The sample guide routes equipment power faults to this department.",
            db_path=self.db_path,
        )

        matches = db.list_complaints("Electrical Maintenance", db_path=self.db_path)
        non_matches = db.list_complaints("Maintenance", db_path=self.db_path)

        self.assertEqual(matches[0]["id"], complaint_id)
        self.assertEqual(matches[0]["status"], "Submitted")
        self.assertEqual(non_matches, [])

    def test_chat_messages_are_grouped_by_session(self) -> None:
        db.save_chat_message("session-a", "user", "Question", db_path=self.db_path)
        db.save_chat_message("session-b", "assistant", "Other session", db_path=self.db_path)

        messages = db.list_chat_messages("session-a", db_path=self.db_path)

        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["content"], "Question")


if __name__ == "__main__":
    unittest.main()
