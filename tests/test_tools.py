import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import db
import tools


class ComplaintToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "resolvehub-test.db"
        db.initialize_database(self.db_path)
        self.db_path_patch = patch.object(tools, "DB_PATH", self.db_path)
        self.db_path_patch.start()

    def tearDown(self) -> None:
        self.db_path_patch.stop()
        self.temp_dir.cleanup()

    def test_projector_complaint_saves_one_row_with_real_id(self) -> None:
        result = tools.dispatch_tool(
            tools.TOOL_NAME,
            {
                "complaint_text": "The classroom projector has no power.",
                "category": "Electrical",
                "source": "Streamlit",
            },
        )

        rows = db.list_complaints(db_path=self.db_path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(result["complaint_id"], rows[0]["id"])
        self.assertEqual(result["assigned_department"], "Electrical Maintenance")
        self.assertEqual(result["status"], "Submitted")

    def test_unknown_category_uses_manual_review_fallback(self) -> None:
        result = tools.assign_complaint_department(
            "A sample campus issue without a clear category.",
            "Unrecognized Category",
            "Streamlit",
        )

        row = db.list_complaints(db_path=self.db_path)[0]
        self.assertEqual(result["category"], "General")
        self.assertEqual(result["assigned_department"], "General Administration")
        self.assertIn("Manual Review", result["reason"])
        self.assertEqual(row["category"], "General")
        self.assertEqual(row["status"], "Submitted")

    def test_invalid_complaint_does_not_create_a_row(self) -> None:
        with self.assertRaises(tools.ToolValidationError):
            tools.assign_complaint_department("  ", "Electrical", "Streamlit")
        with self.assertRaises(tools.ToolValidationError):
            tools.assign_complaint_department("x" * 1001, "Electrical", "Streamlit")

        self.assertEqual(db.list_complaints(db_path=self.db_path), [])

    def test_invalid_source_is_rejected(self) -> None:
        with self.assertRaises(tools.ToolValidationError):
            tools.assign_complaint_department("Sample issue", "General", " ")
        with self.assertRaises(tools.ToolValidationError):
            tools.assign_complaint_department("Sample issue", "General", "s" * 65)

        self.assertEqual(db.list_complaints(db_path=self.db_path), [])

    def test_unapproved_tool_is_rejected_before_database_access(self) -> None:
        with patch.object(tools.db, "save_complaint") as save_complaint:
            with self.assertRaises(tools.UnapprovedToolError):
                tools.dispatch_tool("send_email", {})

        save_complaint.assert_not_called()
        self.assertEqual(db.list_complaints(db_path=self.db_path), [])


if __name__ == "__main__":
    unittest.main()
