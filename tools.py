"""The single allow-listed complaint assignment tool."""

from __future__ import annotations

from collections.abc import Mapping

import db

TOOL_NAME = "assign_complaint_department"
MAX_COMPLAINT_LENGTH = 1000
MAX_SOURCE_LENGTH = 64
MAX_CATEGORY_LENGTH = 64
MANUAL_REVIEW_DEPARTMENT = "General Administration"

DB_PATH = db.DEFAULT_DB_PATH

CATEGORY_TO_DEPARTMENT = {
    category: name for name, category, _description in db.DEPARTMENTS
}


class ToolError(RuntimeError):
    """Raised when a tool request cannot be safely processed."""


class ToolValidationError(ToolError):
    """Raised when complaint tool arguments are invalid."""


class UnapprovedToolError(ToolError):
    """Raised when a caller attempts to invoke an unapproved tool."""


def assign_complaint_department(
    complaint_text: str,
    category: str,
    source: str,
) -> dict[str, object]:
    """Save one synthetic complaint and return its confirmed sample assignment."""
    if not isinstance(complaint_text, str) or not complaint_text.strip():
        raise ToolValidationError("Complaint text must not be empty.")
    if len(complaint_text) > MAX_COMPLAINT_LENGTH:
        raise ToolValidationError("Complaint text must be 1000 characters or fewer.")
    if not isinstance(source, str) or not source.strip():
        raise ToolValidationError("A source label is required.")
    if len(source.strip()) > MAX_SOURCE_LENGTH:
        raise ToolValidationError("Source label must be 64 characters or fewer.")
    if not isinstance(category, str) or not category.strip():
        raise ToolValidationError("A complaint category is required.")
    if len(category.strip()) > MAX_CATEGORY_LENGTH:
        raise ToolValidationError("Category must be 64 characters or fewer.")

    requested_category = category.strip()
    if requested_category in CATEGORY_TO_DEPARTMENT:
        resolved_category = requested_category
        assigned_department = CATEGORY_TO_DEPARTMENT[requested_category]
        reason = (
            f"The configured sample mapping routes {resolved_category} requests "
            f"to {assigned_department}."
        )
    else:
        resolved_category = "General"
        assigned_department = MANUAL_REVIEW_DEPARTMENT
        reason = (
            "The category was uncertain or unsupported; the configured Manual Review "
            "fallback is General Administration."
        )

    complaint_id = db.save_complaint(
        complaint_text=complaint_text.strip(),
        category=resolved_category,
        assigned_department=assigned_department,
        assignment_reason=reason,
        status="Submitted",
        db_path=DB_PATH,
    )
    return {
        "complaint_id": complaint_id,
        "category": resolved_category,
        "assigned_department": assigned_department,
        "status": "Submitted",
        "reason": reason,
    }


def dispatch_tool(
    tool_name: str,
    arguments: object,
) -> dict[str, object]:
    """Dispatch only the approved tool, rejecting unknown names before any DB access."""
    if tool_name != TOOL_NAME:
        raise UnapprovedToolError("The requested action is not approved.")
    if not isinstance(arguments, Mapping):
        raise ToolValidationError("The complaint assignment arguments are invalid.")

    expected_arguments = {"complaint_text", "category", "source"}
    if set(arguments) != expected_arguments:
        raise ToolValidationError("The complaint assignment arguments are invalid.")

    complaint_text = arguments["complaint_text"]
    category = arguments["category"]
    source = arguments["source"]
    if not all(isinstance(value, str) for value in (complaint_text, category, source)):
        raise ToolValidationError("The complaint assignment arguments are invalid.")

    return assign_complaint_department(
        complaint_text=complaint_text,
        category=category,
        source=source,
    )
