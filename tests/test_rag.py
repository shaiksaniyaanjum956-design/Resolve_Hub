import tempfile
import unittest
from pathlib import Path

import rag


class RetrievalTests(unittest.TestCase):
    def test_projector_question_retrieves_department_source(self) -> None:
        result = rag.retrieve_relevant_chunks(
            "Which department handles a classroom projector power failure?"
        )

        self.assertTrue(result.chunks)
        self.assertEqual(result.chunks[0].source, "department_information.txt")

    def test_complaint_procedure_question_retrieves_faq_source(self) -> None:
        result = rag.retrieve_relevant_chunks(
            "What should a student include when submitting a campus maintenance complaint?"
        )

        self.assertTrue(result.chunks)
        self.assertIn("campus_support_faq.txt", {chunk.source for chunk in result.chunks})

    def test_weak_evidence_returns_no_chunks(self) -> None:
        result = rag.retrieve_relevant_chunks("What is my favorite color?")

        self.assertEqual(result.chunks, ())

    def test_loader_uses_allow_list_and_reports_safe_filename_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            (data_dir / "department_information.txt").write_text(
                "Electrical Maintenance handles projector power faults.",
                encoding="utf-8",
            )
            (data_dir / "unapproved.txt").write_text(
                "Unapproved content must not be loaded.",
                encoding="utf-8",
            )

            result = rag.load_approved_documents(data_dir)

        self.assertEqual(
            {chunk.source for chunk in result.chunks},
            {"department_information.txt"},
        )
        self.assertIn(
            "Could not read approved document: sample_campus_complaints.txt.",
            result.errors,
        )
        self.assertTrue(all("unapproved" not in error for error in result.errors))

    def test_chunking_respects_word_count_and_overlap(self) -> None:
        text = " ".join(f"w{index}" for index in range(650))

        chunks = rag.chunk_text(text, "sample.txt", chunk_words=400, overlap_words=50)

        self.assertEqual([len(chunk.text.split()) for chunk in chunks], [400, 300])
        self.assertEqual(chunks[0].text.split()[-50:], chunks[1].text.split()[:50])


if __name__ == "__main__":
    unittest.main()
