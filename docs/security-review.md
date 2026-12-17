# Security and reliability review

Review date: 2026-12-17

## Findings addressed

- Implemented the shared backend and FastAPI health, complaint submission, and complaint-list endpoints. Errors are mapped to safe HTTP responses, and unexpected database details are not returned to clients.
- Corrected the Streamlit future-import typo that prevented application startup.
- Added isolated development/test dependencies in `requirements-dev.txt` and documented test setup.
- Added explicit emergency guidance in the system prompt and deterministic backend handling. Emergency reports are not submitted as routine complaints; users are directed to local emergency services or college authorities without invented contact details.
- Documented remaining prototype limitations in this file and the README.

## Verified controls

- `.gitignore` covers `.env`, SQLite database files, virtual environments, caches, and Streamlit secrets.
- SQL values use `?` placeholders.
- `assign_complaint_department` is the only declared and dispatched tool/action.
- Tool names, arguments, AI responses, complaint text, and categories are validated.
- User messages and retrieved excerpts are explicitly treated as untrusted data. No `eval`, `exec`, model-generated shell command, or model-generated SQL execution is used.
- UI and API wording does not claim that staff accepted, were notified about, monitored, or resolved a complaint.

## Residual risks and limitations

- This is a local workshop prototype. The API has no authentication or authorization and is unsafe to expose publicly.
- Gemini requests include user prompts and retrieved excerpts. Use synthetic/public content only and review the configured provider's data-handling terms before deployment.
- Emergency detection uses a limited keyword set; it may miss indirect or unfamiliar descriptions. The guidance is informational and does not contact emergency services or staff. Users must contact local emergency services or college authorities directly.
- SQLite is not a production durability, access-control, or backup solution. Streamlit Community Cloud may discard local database files during redeployment.
- AI-generated answers and category suggestions can still be incorrect despite retrieval grounding and strict output validation. Human review is required before any operational use.
- Full runtime acceptance should be repeated in a configured environment before deployment. Tests intentionally do not call the live Gemini service.
