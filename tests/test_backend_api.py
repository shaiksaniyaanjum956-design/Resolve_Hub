import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import ai
import api
import backend
import db
import tools
from rag import DocumentChunk, RetrievalResult


class BackendApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "resolvehub-test.db"
        self.backend_db_patch = patch.object(backend, "DB_PATH", self.db_path)
        self.tool_db_patch = patch.object(tools, "DB_PATH", self.db_path)
        self.backend_db_patch.start()
        self.tool_db_patch.start()
        db.initialize_database(self.db_path)
        self.client = TestClient(api.app)

    def tearDown(self) -> None:
        self.tool_db_patch.stop()
        self.backend_db_patch.stop()
        self.temp_dir.cleanup()

    def test_health_response_matches_contract(self) -> None:
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "service": "ResolveHub API"},
        )

    def test_submit_and_list_share_the_saved_complaint(self) -> None:
        response = self.client.post(
            "/complaints/submit",
            json={
                "complaint_text": "The classroom projector has no power.",
                "category": "Electrical",
            },
        )

        self.assertEqual(response.status_code, 200)
        submitted = response.json()
        self.assertGreater(submitted["complaint_id"], 0)
        self.assertEqual(submitted["assigned_department"], "Electrical Maintenance")
        self.assertEqual(submitted["status"], "Submitted")

        history = self.client.get("/complaints?department=Electrical%20Maintenance")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()[0]["complaint_id"], submitted["complaint_id"])
        self.assertEqual(history.json()[0]["department"], "Electrical Maintenance")

    def test_invalid_complaint_returns_422_without_saving(self) -> None:
        response = self.client.post(
            "/complaints/submit",
            json={"complaint_text": "   ", "category": "Electrical"},
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(db.list_complaints(db_path=self.db_path), [])

    def test_emergency_is_directed_outside_the_prototype(self) -> None:
        response = self.client.post(
            "/complaints/submit",
            json={
                "complaint_text": "There is a fire and someone is hurt.",
                "category": "Electrical",
            },
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn("local emergency services", response.json()["detail"])
        self.assertEqual(db.list_complaints(db_path=self.db_path), [])

    def test_database_error_response_does_not_expose_internal_details(self) -> None:
        with patch.object(
            backend.db,
            "initialize_database",
            side_effect=db.DatabaseError("private database path"),
        ):
            response = self.client.get("/complaints")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json(), {"detail": "A database operation failed."})
        self.assertNotIn("private database path", response.text)

    def test_missing_key_response_is_safe_for_ai_classification(self) -> None:
        retrieval = RetrievalResult(
            chunks=(
                DocumentChunk(
                    text="Electrical Maintenance handles projector power faults.",
                    source="department_information.txt",
                ),
            )
        )
        with (
            patch.object(backend.rag, "retrieve_relevant_chunks", return_value=retrieval),
            patch.object(
                backend.ai,
                "generate_response",
                side_effect=ai.AIConfigurationError(ai.MISSING_API_KEY_MESSAGE),
            ),
        ):
            response = self.client.post(
                "/complaints/submit",
                json={"complaint_text": "A classroom projector has no power."},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], ai.MISSING_API_KEY_MESSAGE)
        self.assertNotIn("GEMINI_API_KEY", response.text)
        self.assertEqual(db.list_complaints(db_path=self.db_path), [])

    def test_rejected_ai_configuration_uses_safe_configuration_message(self) -> None:
        retrieval = RetrievalResult(
            chunks=(
                DocumentChunk(
                    text="Electrical Maintenance handles projector power faults.",
                    source="department_information.txt",
                ),
            )
        )
        with (
            patch.object(backend.rag, "retrieve_relevant_chunks", return_value=retrieval),
            patch.object(
                backend.ai,
                "generate_response",
                side_effect=ai.AIRequestRejectedError("private upstream details"),
            ),
        ):
            response = self.client.post(
                "/complaints/submit",
                json={"complaint_text": "A classroom projector has no power."},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"],
            ai.AI_REQUEST_REJECTED_MESSAGE,
        )
        self.assertNotIn("private", response.text)

    def test_ai_outage_and_malformed_output_use_safe_api_errors(self) -> None:
        retrieval = RetrievalResult(
            chunks=(
                DocumentChunk(
                    text="Electrical Maintenance handles projector power faults.",
                    source="department_information.txt",
                ),
            )
        )
        cases = (
            (
                ai.AIServiceUnavailableError("private upstream details"),
                503,
                ai.AI_UNAVAILABLE_MESSAGE,
            ),
            (
                ai.MalformedAIResponseError("private model output"),
                502,
                ai.MALFORMED_RESPONSE_MESSAGE,
            ),
        )
        for error, status_code, safe_message in cases:
            with self.subTest(status_code=status_code):
                with (
                    patch.object(
                        backend.rag,
                        "retrieve_relevant_chunks",
                        return_value=retrieval,
                    ),
                    patch.object(
                        backend.ai,
                        "generate_response",
                        side_effect=error,
                    ),
                ):
                    response = self.client.post(
                        "/complaints/submit",
                        json={
                            "complaint_text": "A classroom projector has no power."
                        },
                    )

                self.assertEqual(response.status_code, status_code)
                self.assertEqual(response.json()["detail"], safe_message)
                self.assertNotIn("private", response.text)

    def test_ai_rate_limit_uses_safe_quota_message(self) -> None:
        retrieval = RetrievalResult(
            chunks=(
                DocumentChunk(
                    text="Electrical Maintenance handles projector power faults.",
                    source="department_information.txt",
                ),
            )
        )
        with (
            patch.object(backend.rag, "retrieve_relevant_chunks", return_value=retrieval),
            patch.object(
                backend.ai,
                "generate_response",
                side_effect=ai.AIRateLimitError("private upstream details"),
            ),
        ):
            response = self.client.post(
                "/complaints/submit",
                json={"complaint_text": "A classroom projector has no power."},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], ai.AI_RATE_LIMIT_MESSAGE)
        self.assertNotIn("private", response.text)

    def test_category_suggestion_is_validated_and_original_text_is_saved(self) -> None:
        retrieval = RetrievalResult(
            chunks=(
                DocumentChunk(
                    text="Electrical Maintenance handles projector power faults.",
                    source="department_information.txt",
                ),
            )
        )
        tool_call = ai.ApprovedToolCall(
            name=ai.TOOL_NAME,
            arguments={
                "complaint_text": "A changed model summary.",
                "category": "Electrical",
                "source": "Gemini",
            },
        )
        with (
            patch.object(backend.rag, "retrieve_relevant_chunks", return_value=retrieval),
            patch.object(
                backend.ai,
                "generate_response",
                return_value=ai.AIResponse(tool_call=tool_call),
            ),
        ):
            response = self.client.post(
                "/complaints/submit",
                json={"complaint_text": "A classroom projector has no power."},
            )

        self.assertEqual(response.status_code, 200)
        saved = db.list_complaints(db_path=self.db_path)
        self.assertEqual(
            saved[0]["complaint_text"],
            "A classroom projector has no power.",
        )
        self.assertEqual(response.json()["category"], "Electrical")

    def test_emergency_chat_guidance_does_not_require_gemini(self) -> None:
        with patch.object(backend.ai, "answer_question") as answer_question:
            response = backend.answer_question("There is an immediate danger.")

        self.assertIn("local emergency services", response["answer"])
        answer_question.assert_not_called()


if __name__ == "__main__":
    unittest.main()
