"""Reusable business logic shared by the UI and API."""

from __future__ import annotations

import re
from collections.abc import Mapping

import ai
import db
import rag
import tools

MAX_COMPLAINT_LENGTH = 1000
MAX_SOURCE_LENGTH = tools.MAX_SOURCE_LENGTH
DB_PATH = db.DEFAULT_DB_PATH

EMERGENCY_GUIDANCE = (
    "If anyone is in immediate danger, contact local emergency services or college "
    "authorities now. I do not have verified emergency contact details and will not "
    "invent any. This workshop prototype does not notify emergency services or staff."
)
_EMERGENCY_PATTERNS = (
    re.compile(r"\bemergency\b", re.IGNORECASE),
    re.compile(r"\bimmediate danger\b", re.IGNORECASE),
    re.compile(r"\bmedical emergency\b", re.IGNORECASE),
    re.compile(r"\bserious injury\b", re.IGNORECASE),
    re.compile(r"\bsomeone is hurt\b", re.IGNORECASE),
    re.compile(r"\bfire\b", re.IGNORECASE),
    re.compile(r"\bgas leak\b", re.IGNORECASE),
    re.compile(r"\bviolence\b", re.IGNORECASE),
    re.compile(r"\bself[- ]harm\b", re.IGNORECASE),
)
_ALLOWED_CATEGORIES = frozenset(category for _, category, _ in db.DEPARTMENTS)
_ALLOWED_DEPARTMENTS = frozenset(name for name, _, _ in db.DEPARTMENTS)


class BackendError(RuntimeError):
    """Raised when a backend operation cannot be completed safely."""


class BackendValidationError(BackendError):
    """Raised when a backend request contains invalid user input."""


class ClarificationRequiredError(BackendError):
    """Raised when complaint details are not clear enough to route safely."""


class EmergencyRequestError(BackendError):
    """Raised when an emergency should be handled outside this prototype."""


def _validate_complaint_text(complaint_text: str) -> str:
    if not isinstance(complaint_text, str) or not complaint_text.strip():
        raise BackendValidationError("Complaint text must not be empty.")
    if len(complaint_text) > MAX_COMPLAINT_LENGTH:
        raise BackendValidationError(
            "Complaint text must be 1000 characters or fewer."
        )
    return complaint_text.strip()


def _validate_source(source: str) -> str:
    if not isinstance(source, str) or not source.strip():
        raise BackendValidationError("A source label is required.")
    if len(source.strip()) > MAX_SOURCE_LENGTH:
        raise BackendValidationError(
            f"Source label must be {MAX_SOURCE_LENGTH} characters or fewer."
        )
    return source.strip()


def _is_emergency_request(text: str) -> bool:
    return any(pattern.search(text) for pattern in _EMERGENCY_PATTERNS)


def answer_question(question: str) -> dict[str, object]:
    """Answer only with retrieved campus evidence and safe fallback behavior."""
    if not isinstance(question, str) or not question.strip():
        raise BackendValidationError("Question must not be empty.")
    question = question.strip()
    if _is_emergency_request(question):
        return {
            "answer": EMERGENCY_GUIDANCE,
            "sources": [],
            "retrieval_errors": [],
        }

    retrieval = rag.retrieve_relevant_chunks(question)
    if not retrieval.chunks:
        return {
            "answer": ai.UNCONFIRMED_ANSWER,
            "sources": [],
            "retrieval_errors": list(retrieval.errors),
        }

    response = ai.answer_question(question, retrieval.chunks)
    if (
        not isinstance(response, ai.AIResponse)
        or not isinstance(response.text, str)
        or not response.text.strip()
    ):
        return {
            "answer": ai.UNCONFIRMED_ANSWER,
            "sources": [],
            "retrieval_errors": list(retrieval.errors),
        }

    sources = list(dict.fromkeys(chunk.source for chunk in retrieval.chunks))
    return {
        "answer": response.text,
        "sources": sources,
        "retrieval_errors": list(retrieval.errors),
    }


def _validate_assignment_result(result: object) -> dict[str, object]:
    if not isinstance(result, Mapping):
        raise BackendError("The complaint assignment result was invalid.")

    complaint_id = result.get("complaint_id")
    category = result.get("category")
    department = result.get("assigned_department")
    status = result.get("status")
    reason = result.get("reason")
    if (
        type(complaint_id) is not int
        or complaint_id < 1
        or not isinstance(category, str)
        or category not in _ALLOWED_CATEGORIES
        or not isinstance(department, str)
        or department not in _ALLOWED_DEPARTMENTS
        or not isinstance(status, str)
        or status != "Submitted"
        or not isinstance(reason, str)
        or not reason.strip()
    ):
        raise BackendError("The complaint assignment result was invalid.")

    return {
        "complaint_id": complaint_id,
        "category": category,
        "assigned_department": department,
        "status": status,
        "reason": reason,
    }


def _assign_complaint(
    complaint_text: str,
    category: str,
    source: str,
) -> dict[str, object]:
    db.initialize_database(DB_PATH)
    try:
        result = tools.dispatch_tool(
            tools.TOOL_NAME,
            {
                "complaint_text": complaint_text,
                "category": category,
                "source": source,
            },
        )
    except tools.ToolValidationError as error:
        raise BackendValidationError(str(error)) from None
    except tools.ToolError:
        raise BackendError("The complaint could not be routed safely.") from None
    return _validate_assignment_result(result)


def submit_complaint(
    complaint_text: str,
    category: str | None = None,
    *,
    source: str = "Streamlit",
) -> dict[str, object]:
    """Validate, classify if needed, and save one synthetic complaint."""
    complaint_text = _validate_complaint_text(complaint_text)
    source = _validate_source(source)
    if category is not None and (
        not isinstance(category, str) or category not in _ALLOWED_CATEGORIES
    ):
        raise BackendValidationError("The complaint category is invalid.")
    if _is_emergency_request(complaint_text):
        raise EmergencyRequestError(EMERGENCY_GUIDANCE)

    if category is None:
        retrieval = rag.retrieve_relevant_chunks(complaint_text)
        if not retrieval.chunks:
            raise ClarificationRequiredError(
                "Please choose a configured category or clarify the campus issue."
            )
        response = ai.generate_response(complaint_text, retrieval.chunks)
        if not isinstance(response, ai.AIResponse):
            raise BackendError("The complaint could not be classified safely.")
        if response.tool_call is None:
            raise ClarificationRequiredError(
                "Please choose a configured category or clarify the campus issue."
            )
        validated_call = ai.validate_tool_call(
            response.tool_call.name,
            response.tool_call.arguments,
        )
        category = validated_call.arguments["category"]

    return _assign_complaint(complaint_text, category, source)


def list_complaints(
    department: str | None = None,
) -> list[dict[str, object]]:
    """Return saved complaints, optionally filtered by an exact department."""
    if department is not None and (
        not isinstance(department, str) or department not in _ALLOWED_DEPARTMENTS
    ):
        raise BackendValidationError("The department filter is invalid.")
    db.initialize_database(DB_PATH)
    return db.list_complaints(department=department, db_path=DB_PATH)


def save_chat_message(session_id: str, role: str, content: str) -> int:
    """Persist one validated chat message."""
    db.initialize_database(DB_PATH)
    try:
        return db.save_chat_message(
            session_id=session_id,
            role=role,
            content=content,
            db_path=DB_PATH,
        )
    except ValueError as error:
        raise BackendValidationError(str(error)) from None


def health_status() -> dict[str, str]:
    """Return a static health response without exposing configuration."""
    return {"status": "ok", "service": "ResolveHub API"}


def summarize_complaint_text(text: str, max_length: int = 160) -> str:
    """Return a whitespace-normalized, bounded complaint summary."""
    if not isinstance(text, str):
        raise BackendValidationError("Complaint text must be text.")
    normalized = " ".join(text.split())
    if len(normalized) <= max_length:
        return normalized
    return normalized[: max_length - 3].rstrip() + "..."
