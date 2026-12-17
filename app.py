
"""Streamlit user interface for ResolveHub."""
from __future__ import annotations

import uuid
from pathlib import Path

from dotenv import load_dotenv

# --------------------------------------------------
# 1. LOAD ENVIRONMENT VARIABLES FIRST
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=False)

# --------------------------------------------------
# 2. IMPORT STREAMLIT
# --------------------------------------------------

import streamlit as st

st.set_page_config(
    page_title="ResolveHub | Campus Connect",
    page_icon="🎓",
    layout="wide",
)

# --------------------------------------------------
# 3. IMPORT PROJECT MODULES
# --------------------------------------------------

import ai
import backend
import db
import tools

# --------------------------------------------------
# 4. SESSION STATE
# --------------------------------------------------

st.session_state.setdefault(
    "session_id",
    uuid.uuid4().hex
)

st.session_state.setdefault(
    "chat_messages",
    []
)

st.session_state.setdefault(
    "complaint_submission_result",
    None
)

# --------------------------------------------------
# 5. APPLICATION HEADER
# --------------------------------------------------

st.title("ResolveHub")

st.info(
    "Workshop demo only. Use synthetic or public information. "
    "Do not enter names, addresses, phone numbers, student IDs, "
    "passwords, or other sensitive details. Complaints are sample "
    "records and are not sent to campus staff."
)

page = st.sidebar.selectbox(
    "Choose a page",
    [
        "Campus Connect Chat",
        "Submit a Complaint",
        "Request History",
        "Department Overview",
    ],
    key="page",
)

# --------------------------------------------------
# 6. SAVE CHAT MESSAGE
# --------------------------------------------------

def _save_chat_message(role: str, content: str) -> bool:
    try:
        backend.save_chat_message(
            st.session_state["session_id"],
            role,
            content,
        )

    except db.DatabaseError:
        st.error(
            "Unable to save this message to chat history. "
            "Please try again."
        )
        return False

    except backend.BackendValidationError as error:
        st.error(f"Unable to save this message: {error}")
        return False

    return True


# --------------------------------------------------
# 7. RENDER CHAT MESSAGE
# --------------------------------------------------

def _render_chat_message(message: dict[str, object]) -> None:

    role = message["role"]
    content = message["content"]

    if not isinstance(role, str) or role not in ("user", "assistant"):
        return

    if not isinstance(content, str):
        return

    with st.chat_message(role):

        kind = message.get("kind")

        if kind == "error":
            st.error(content)

        elif kind == "info":
            st.info(content)

        elif role == "assistant" and content == ai.UNCONFIRMED_ANSWER:
            st.info(content)

        else:
            st.markdown(content)

        sources = message.get("sources", [])

        if isinstance(sources, list) and sources:
            st.caption(
                "Sources: " +
                ", ".join(str(source) for source in sources)
            )

        retrieval_errors = message.get("retrieval_errors", [])

        if isinstance(retrieval_errors, list):
            for error in retrieval_errors:
                st.caption(str(error))


# --------------------------------------------------
# 8. CAMPUS CONNECT CHAT
# --------------------------------------------------

def _show_chat_page() -> None:

    st.header("Campus Connect Chat")

    for message in st.session_state["chat_messages"]:
        _render_chat_message(message)

    prompt = st.chat_input(
        "Ask a question about campus services or support",
        key="campus_question",
        submit_mode="disable",
    )

    if not prompt:
        return

    if not prompt.strip():
        st.warning("Please enter a campus question.")
        return

    if not _save_chat_message("user", prompt):
        return

    user_message = {
        "role": "user",
        "content": prompt,
    }

    st.session_state["chat_messages"].append(user_message)

    with st.chat_message("user"):
        st.markdown(prompt)

    assistant_content = ""

    with st.chat_message("assistant"):

        try:
            with st.spinner("Checking approved campus information..."):

                result = backend.answer_question(prompt)

            answer = result.get("answer")
            sources = result.get("sources", [])
            retrieval_errors = result.get("retrieval_errors", [])

            if not isinstance(answer, str) or not isinstance(sources, list):
                raise backend.BackendError(
                    "The campus answer result was invalid."
                )

            assistant_content = answer

            if answer == ai.UNCONFIRMED_ANSWER:
                st.info(answer)
            else:
                st.markdown(answer)

            source_names = [str(source) for source in sources]

            if source_names:
                st.caption("Sources: " + ", ".join(source_names))

            if isinstance(retrieval_errors, list):
                for error in retrieval_errors:
                    st.caption(str(error))

            assistant_message = {
                "role": "assistant",
                "content": answer,
                "sources": source_names,
                "retrieval_errors": (
                    retrieval_errors
                    if isinstance(retrieval_errors, list)
                    else []
                ),
            }

        except backend.ClarificationRequiredError as error:

            assistant_content = str(error)
            st.info(assistant_content)

            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "kind": "info",
            }

        except backend.EmergencyRequestError as error:

            assistant_content = str(error)
            st.warning(assistant_content)

            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "kind": "info",
            }

        except ai.AIConfigurationError as error:

            assistant_content = str(error)
            st.error(assistant_content)

            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "kind": "error",
            }

        except ai.AIRateLimitError:

            assistant_content = ai.AI_RATE_LIMIT_MESSAGE
            st.error(assistant_content)

            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "kind": "error",
            }

        except ai.AIServiceUnavailableError:

            assistant_content = ai.AI_UNAVAILABLE_MESSAGE
            st.error(assistant_content)

            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "kind": "error",
            }

        except ai.MalformedAIResponseError:

            assistant_content = ai.MALFORMED_RESPONSE_MESSAGE
            st.error(assistant_content)

            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "kind": "error",
            }

        except backend.BackendValidationError as error:

            assistant_content = str(error)
            st.error(assistant_content)

            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "kind": "error",
            }

        except backend.BackendError:

            assistant_content = (
                "The campus question could not be answered right now."
            )

            st.error(assistant_content)

            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "kind": "error",
            }

    _save_chat_message("assistant", assistant_content)

    st.session_state["chat_messages"].append(assistant_message)


# --------------------------------------------------
# 9. SUBMIT A COMPLAINT
# --------------------------------------------------

def _show_complaint_page() -> None:

    st.header("Submit a Complaint")

    st.caption(
        "This workshop form records a synthetic sample. "
        "It does not notify staff."
    )

    category_options = [
        "Let ResolveHub determine",
        *(department[1] for department in db.DEPARTMENTS),
    ]

    with st.form("complaint_submission_form"):

        complaint_text = st.text_area(
            "Describe the campus issue",
            key="complaint_text",
            help=(
                "Maximum 1000 characters. "
                "Do not include sensitive personal information."
            ),
        )

        category_choice = st.selectbox(
            "Category",
            category_options,
            key="complaint_category",
        )

        submitted = st.form_submit_button(
            "Submit complaint",
            key="submit_complaint",
        )

    if submitted:

        st.session_state["complaint_submission_result"] = None

        if not complaint_text.strip():

            st.error("Complaint text must not be empty.")

        elif len(complaint_text) > backend.MAX_COMPLAINT_LENGTH:

            st.error(
                "Complaint text must be 1000 characters or fewer."
            )

        else:

            category = (
                None
                if category_choice == "Let ResolveHub determine"
                else category_choice
            )

            try:

                with st.spinner("Routing the sample complaint..."):

                    result = backend.submit_complaint(
                        complaint_text=complaint_text,
                        category=category,
                    )

                st.session_state["complaint_submission_result"] = result

            except backend.ClarificationRequiredError as error:
                st.info(str(error))

            except backend.EmergencyRequestError as error:
                st.warning(str(error))

            except backend.BackendValidationError as error:
                st.error(str(error))

            except ai.AIConfigurationError as error:
                st.error(str(error))

            except ai.AIRateLimitError:
                st.error(ai.AI_RATE_LIMIT_MESSAGE)

            except ai.AIServiceUnavailableError:
                st.error(ai.AI_UNAVAILABLE_MESSAGE)

            except ai.MalformedAIResponseError:
                st.error(ai.MALFORMED_RESPONSE_MESSAGE)

            except db.DatabaseError:
                st.error(
                    "The complaint could not be saved. "
                    "No submission is confirmed."
                )

            except backend.BackendError:
                st.error(
                    "The complaint could not be submitted. "
                    "No submission is confirmed."
                )

            except tools.ToolError:
                st.error(
                    "The complaint could not be submitted. "
                    "No submission is confirmed."
                )

    result = st.session_state["complaint_submission_result"]

    if isinstance(result, dict):

        st.success(
            "The sample complaint was saved in the workshop database."
        )

        st.caption(
            "This is not staff acceptance, notification, or resolution."
        )

        st.table(
            {
                "Complaint ID": result["complaint_id"],
                "Category": result["category"],
                "Assigned department": result["assigned_department"],
                "Status": result["status"],
                "Reason": result["reason"],
            }
        )


# --------------------------------------------------
# 10. REQUEST HISTORY
# --------------------------------------------------

def _show_history_page() -> None:

    st.header("Request History")

    departments = [
        "All departments",
        *(department[0] for department in db.DEPARTMENTS),
    ]

    selected_department = st.selectbox(
        "Filter by department",
        departments,
        key="history_department",
    )

    department_filter = (
        None
        if selected_department == "All departments"
        else selected_department
    )

    try:

        complaints = backend.list_complaints(
            department=department_filter
        )

        rows = [
            {
                "Complaint ID": complaint["id"],
                "Summary": backend.summarize_complaint_text(
                    complaint["complaint_text"]
                ),
                "Department": complaint["assigned_department"],
                "Status": complaint["status"],
                "Timestamp": complaint["created_at"],
            }
            for complaint in complaints
        ]

    except (
        db.DatabaseError,
        backend.BackendError,
        backend.BackendValidationError,
    ):

        st.error("Request history is temporarily unavailable.")
        return

    if not rows:
        st.info("No sample complaints match this filter.")
        return

    st.dataframe(
        rows,
        hide_index=True,
    )


# --------------------------------------------------
# 11. DEPARTMENT OVERVIEW
# --------------------------------------------------

def _show_department_page() -> None:

    st.header("Department Overview")

    include_counts = st.checkbox(
        "Include sample request counts"
    )

    counts: dict[str, int] = {}

    if include_counts:

        try:
            complaints = backend.list_complaints()

        except (
            db.DatabaseError,
            backend.BackendError,
            backend.BackendValidationError,
        ):

            st.error(
                "Department request counts are temporarily unavailable."
            )
            return

        for complaint in complaints:

            department = complaint.get("assigned_department")

            if isinstance(department, str):
                counts[department] = counts.get(department, 0) + 1

    overview = []

    for name, category, description in db.DEPARTMENTS:

        row: dict[str, object] = {
            "Department": name,
            "Category": category,
            "Responsibilities": description,
        }

        if include_counts:
            row["Sample requests"] = counts.get(name, 0)

        overview.append(row)

    st.dataframe(
        overview,
        hide_index=True,
    )


# --------------------------------------------------
# 12. PAGE ROUTING
# --------------------------------------------------

if page == "Campus Connect Chat":

    _show_chat_page()

elif page == "Submit a Complaint":

    _show_complaint_page()

elif page == "Request History":

    _show_history_page()

else:

    _show_department_page()
