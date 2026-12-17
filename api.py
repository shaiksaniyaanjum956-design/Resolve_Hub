"""FastAPI endpoints backed by shared business logic."""

from __future__ import annotations

from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import ai
import backend
import db

app = FastAPI(title="ResolveHub API")


class ComplaintSubmission(BaseModel):
    complaint_text: str = Field(min_length=1, max_length=backend.MAX_COMPLAINT_LENGTH)
    category: str | None = Field(default=None, min_length=1, max_length=64)


def _serialize_complaint(complaint: Mapping[str, object]) -> dict[str, object]:
    complaint_id = complaint.get("id")
    complaint_text = complaint.get("complaint_text")
    department = complaint.get("assigned_department")
    status = complaint.get("status")
    timestamp = complaint.get("created_at")
    if (
        type(complaint_id) is not int
        or not isinstance(complaint_text, str)
        or not isinstance(department, str)
        or not isinstance(status, str)
        or not isinstance(timestamp, str)
    ):
        raise backend.BackendError("A saved complaint record was invalid.")
    return {
        "complaint_id": complaint_id,
        "summary": backend.summarize_complaint_text(complaint_text),
        "department": department,
        "status": status,
        "timestamp": timestamp,
    }


@app.exception_handler(backend.BackendValidationError)
async def handle_backend_validation(
    _: Request,
    error: backend.BackendValidationError,
) -> JSONResponse:
    del _
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(backend.ClarificationRequiredError)
async def handle_clarification(
    _: Request,
    error: backend.ClarificationRequiredError,
) -> JSONResponse:
    del _
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(backend.EmergencyRequestError)
async def handle_emergency(
    _: Request,
    error: backend.EmergencyRequestError,
) -> JSONResponse:
    del _
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(ai.AIConfigurationError)
async def handle_ai_configuration(
    _request: Request,
    _error: ai.AIConfigurationError,
) -> JSONResponse:
    del _request
    return JSONResponse(status_code=503, content={"detail": str(_error)})


@app.exception_handler(ai.AIRequestRejectedError)
async def handle_ai_request_rejected(
    _request: Request,
    _error: ai.AIRequestRejectedError,
) -> JSONResponse:
    del _request, _error
    return JSONResponse(
        status_code=503,
        content={"detail": ai.AI_REQUEST_REJECTED_MESSAGE},
    )


@app.exception_handler(ai.AIRateLimitError)
async def handle_ai_rate_limit(
    _request: Request,
    _error: ai.AIRateLimitError,
) -> JSONResponse:
    del _request, _error
    return JSONResponse(
        status_code=503,
        content={"detail": ai.AI_RATE_LIMIT_MESSAGE},
    )


@app.exception_handler(ai.AIServiceUnavailableError)
async def handle_ai_unavailable(
    _request: Request,
    _error: ai.AIServiceUnavailableError,
) -> JSONResponse:
    del _request, _error
    return JSONResponse(
        status_code=503,
        content={"detail": ai.AI_UNAVAILABLE_MESSAGE},
    )


@app.exception_handler(ai.MalformedAIResponseError)
async def handle_malformed_ai_response(
    _request: Request,
    _error: ai.MalformedAIResponseError,
) -> JSONResponse:
    del _request, _error
    return JSONResponse(
        status_code=502,
        content={"detail": ai.MALFORMED_RESPONSE_MESSAGE},
    )


@app.exception_handler(db.DatabaseError)
async def handle_database_error(
    _request: Request,
    _error: db.DatabaseError,
) -> JSONResponse:
    del _request, _error
    return JSONResponse(
        status_code=500,
        content={"detail": "A database operation failed."},
    )


@app.exception_handler(backend.BackendError)
async def handle_backend_error(
    _request: Request,
    _error: backend.BackendError,
) -> JSONResponse:
    del _request, _error
    return JSONResponse(
        status_code=500,
        content={"detail": "The request could not be completed safely."},
    )


@app.exception_handler(RequestValidationError)
async def handle_request_validation(
    _request: Request,
    _error: RequestValidationError,
) -> JSONResponse:
    del _request, _error
    return JSONResponse(
        status_code=422,
        content={"detail": "The request fields are invalid."},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return backend.health_status()


@app.post("/complaints/submit")
def submit_complaint(request: ComplaintSubmission) -> dict[str, object]:
    return backend.submit_complaint(
        complaint_text=request.complaint_text,
        category=request.category,
        source="FastAPI",
    )


@app.get("/complaints")
def get_complaints(department: str | None = None) -> list[dict[str, object]]:
    complaints = backend.list_complaints(department=department)
    return [_serialize_complaint(complaint) for complaint in complaints]
