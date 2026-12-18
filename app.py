
"""Streamlit user interface for ResolveHub."""
from __future__ import annotations

from html import escape
from pathlib import Path
import uuid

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
# 3.1 FRONTEND PRESENTATION
# --------------------------------------------------

st.markdown(
    """
    <style>
    :root {
        --rh-lavender: #A78BFA;
        --rh-purple: #A855F7;
        --rh-pink: #EC70C8;
        --rh-cyan: #65DDEB;
        --rh-peach: #FFE9DC;
        --rh-bg: #F8F7FC;
        --rh-ink: #252238;
        --rh-muted: #66637A;
        --rh-glass: rgba(255, 255, 255, 0.78);
        --rh-line: rgba(95, 78, 140, 0.14);
        --rh-shadow: 0 16px 42px rgba(58, 42, 91, 0.08);
    }

    .stApp {
        color: var(--rh-ink);
        background:
            radial-gradient(ellipse at 82% 4%, rgba(236, 112, 200, 0.12), transparent 29rem),
            radial-gradient(ellipse at 4% 24%, rgba(101, 221, 235, 0.12), transparent 28rem),
            var(--rh-bg);
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    [data-testid="stHeader"] {
        background: rgba(248, 247, 252, 0.78);
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 1240px;
        padding-top: 2rem;
        padding-bottom: 4rem;
    }

    body:has(.rh-hero) [data-testid="stMainBlockContainer"] {
        width: calc(100% - 2rem);
        max-width: 72rem;
        min-height: min(52rem, calc(100vh - 2rem));
        margin: 1rem auto;
        padding: 1.5rem clamp(1.25rem, 3vw, 3rem);
        border: 1px solid rgba(255, 255, 255, 0.9);
        border-radius: 1.5rem;
        background:
            radial-gradient(ellipse at 50% 35%, rgba(255, 255, 255, 0.8), transparent 60%),
            linear-gradient(145deg, rgba(255, 255, 255, 0.58), rgba(246, 242, 255, 0.48));
        box-shadow:
            0 24px 60px rgba(58, 42, 91, 0.1),
            inset 0 1px 0 rgba(255, 255, 255, 0.95);
        -webkit-backdrop-filter: blur(16px) saturate(115%);
        backdrop-filter: blur(16px) saturate(115%);
    }

    body:has(.rh-hero):not(:has([data-testid="stChatMessage"])) [data-testid="stMainBlockContainer"] {
        min-height: min(52rem, calc(100svh - 2rem));
    }

    .stApp h1, .stApp h2, .stApp h3 {
        color: var(--rh-ink);
        letter-spacing: -0.035em;
        line-height: 1.16;
    }

    .stApp h1 {
        font-weight: 760;
    }

    .stApp h2 {
        font-weight: 720;
    }

    .stApp p, .stApp label, .stApp [data-testid="stCaptionContainer"] {
        line-height: 1.6;
    }

    [data-testid="stSidebar"] {
        background:
            radial-gradient(ellipse at 10% 2%, rgba(167, 139, 250, 0.15), transparent 20rem),
            linear-gradient(180deg, #FBFAFF 0%, #F5F2FC 100%);
        border-right: 1px solid var(--rh-line);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.5rem;
    }

    [data-testid="stRadio"] [role="radiogroup"] {
        gap: 0.4rem;
    }

    [data-testid="stRadio"] label {
        padding: 0.58rem 0.72rem;
        border: 1px solid transparent;
        border-radius: 0.8rem;
        color: #514D67;
        transition: background 150ms ease, border-color 150ms ease;
    }

    [data-testid="stRadio"] label:has(input:checked) {
        border-color: rgba(168, 85, 247, 0.2);
        color: #4F3478;
        background: rgba(255, 255, 255, 0.78);
        box-shadow: 0 5px 16px rgba(80, 57, 123, 0.07);
    }

    .rh-brand {
        display: flex;
        align-items: center;
        gap: 0.8rem;
        margin: 0 0 1.5rem;
        padding: 0.5rem 0.2rem 1.1rem;
        border-bottom: 1px solid var(--rh-line);
    }

    .rh-brand-mark {
        display: grid;
        width: 2.65rem;
        height: 2.65rem;
        place-items: center;
        border: 1px solid rgba(168, 85, 247, 0.2);
        border-radius: 0.9rem;
        color: #6337A7;
        background: linear-gradient(145deg, rgba(167, 139, 250, 0.28), rgba(101, 221, 235, 0.28));
        font-size: 1.05rem;
        font-weight: 800;
        box-shadow: 0 7px 18px rgba(101, 73, 147, 0.1);
    }

    .rh-brand-name {
        color: var(--rh-ink);
        font-size: 1.03rem;
        font-weight: 750;
        letter-spacing: -0.025em;
    }

    .rh-brand-caption {
        margin-top: 0.15rem;
        color: var(--rh-muted);
        font-size: 0.75rem;
    }

    .rh-hero {
        position: relative;
        display: grid;
        justify-items: center;
        gap: 1rem;
        margin: clamp(1.25rem, 5vh, 3.25rem) auto 1.75rem;
        padding: 2rem 1.5rem 1.1rem;
        text-align: center;
    }

    .rh-hero-copy {
        position: relative;
        z-index: 1;
        width: min(100%, 43rem);
        text-align: center;
    }

    .rh-assistant-mark {
        display: grid;
        width: 3.5rem;
        height: 3.5rem;
        place-items: center;
        border: 1px solid rgba(168, 85, 247, 0.2);
        border-radius: 1.1rem;
        color: #6337A7;
        background: linear-gradient(145deg, rgba(167, 139, 250, 0.3), rgba(101, 221, 235, 0.3));
        box-shadow: 0 12px 26px rgba(80, 57, 123, 0.12);
        font-size: 1.4rem;
        font-weight: 800;
    }

    .rh-demo-tag {
        position: absolute;
        top: 0;
        right: 0;
        z-index: 2;
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.38rem 0.68rem;
        border: 1px solid rgba(112, 83, 163, 0.16);
        border-radius: 999px;
        color: #5B4778;
        background: rgba(255, 255, 255, 0.7);
        font-size: 0.76rem;
        font-weight: 650;
        letter-spacing: 0.015em;
    }

    .rh-demo-dot {
        width: 0.48rem;
        height: 0.48rem;
        border-radius: 50%;
        background: #A855F7;
        box-shadow: 0 0 0 3px rgba(168, 85, 247, 0.12);
    }

    .rh-hero-title {
        margin: 0;
        color: var(--rh-ink);
        font-size: clamp(2rem, 4vw, 3rem);
        font-weight: 790;
        letter-spacing: -0.06em;
        line-height: 1.08;
    }

    .rh-title-accent {
        color: #4F3478;
        background: linear-gradient(105deg, #5A3AA3 5%, #70409A 58%, #315EA8 100%);
        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .rh-hero-subtitle {
        margin: 0.7rem 0 0;
        color: #5F5B73;
        font-size: 1.02rem;
        line-height: 1.65;
    }

    .rh-demo-note {
        margin: 0.75rem 0 0;
        color: var(--rh-muted);
        font-size: 0.84rem;
    }

    .rh-starter-title {
        margin: 0 auto 0.35rem;
        color: var(--rh-muted);
        font-size: 0.84rem;
        font-weight: 650;
        text-align: center;
    }

    .rh-pathway {
        min-height: 7.5rem;
        padding: 0.9rem 0.9rem 0.75rem;
        border: 1px solid var(--rh-line);
        border-top: 2px solid var(--rh-pathway-accent, #A78BFA);
        border-radius: 0.9rem;
        background: rgba(255, 255, 255, 0.7);
    }

    .rh-pathway-academic {
        --rh-pathway-accent: #8662C5;
    }

    .rh-pathway-wellbeing {
        --rh-pathway-accent: #348E96;
    }

    .rh-pathway-campus {
        --rh-pathway-accent: #668457;
    }

    .rh-pathway-meta {
        display: flex;
        align-items: center;
        gap: 0.45rem;
    }

    .rh-pathway-icon {
        display: grid;
        width: 1.65rem;
        height: 1.65rem;
        flex: 0 0 1.65rem;
        place-items: center;
        border: 1px solid rgba(95, 78, 140, 0.15);
        border-radius: 0.55rem;
        color: var(--rh-pathway-accent);
        background: rgba(167, 139, 250, 0.1);
        font-size: 0.9rem;
        font-weight: 700;
    }

    .rh-pathway-category {
        color: var(--rh-pathway-accent);
        font-size: 0.68rem;
        font-weight: 750;
        letter-spacing: 0.08em;
    }

    .rh-pathway-title {
        margin: 0.65rem 0 0.12rem;
        color: var(--rh-ink);
        font-size: 0.96rem;
        font-weight: 700;
        line-height: 1.25;
    }

    .rh-pathway-copy {
        margin: 0;
        color: var(--rh-muted);
        font-size: 0.79rem;
        line-height: 1.45;
    }

    .rh-chat-active {
        height: 0;
    }

    body:has(.rh-chat-active) [data-testid="stMainBlockContainer"] {
        max-width: 68rem;
        padding-bottom: 5.5rem;
    }

    .rh-chat-heading {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.2rem 0;
    }

    .rh-chat-heading-mark {
        display: grid;
        width: 2.6rem;
        height: 2.6rem;
        flex: 0 0 2.6rem;
        place-items: center;
        border: 1px solid rgba(168, 85, 247, 0.2);
        border-radius: 0.9rem;
        color: #6337A7;
        background: linear-gradient(145deg, rgba(167, 139, 250, 0.3), rgba(101, 221, 235, 0.3));
        font-size: 1rem;
        font-weight: 800;
    }

    .rh-chat-heading h2 {
        margin: 0;
        font-size: 1.15rem;
        letter-spacing: -0.025em;
    }

    .rh-chat-heading p {
        margin: 0.15rem 0 0;
        color: var(--rh-muted);
        font-size: 0.82rem;
    }

    .rh-chat-status {
        display: inline-block;
        width: 0.45rem;
        height: 0.45rem;
        margin-right: 0.32rem;
        border-radius: 50%;
        background: #45A991;
        vertical-align: 0.04rem;
    }

    .st-key-department_card_grid [data-testid="stVerticalBlockBorderWrapper"] {
        height: 100%;
        border: 1px solid rgba(255, 255, 255, 0.88);
        border-radius: 1.1rem;
        background:
            linear-gradient(145deg, rgba(255, 255, 255, 0.86), rgba(250, 247, 255, 0.62));
        box-shadow:
            0 12px 30px rgba(58, 42, 91, 0.09),
            inset 0 1px 0 rgba(255, 255, 255, 0.95);
        -webkit-backdrop-filter: blur(12px) saturate(120%);
        backdrop-filter: blur(12px) saturate(120%);
        transform: perspective(1000px) translateY(0) rotateX(0.35deg);
        transform-origin: center;
        transition: transform 180ms ease, box-shadow 180ms ease, border-color 180ms ease;
    }

    .st-key-department_card_grid [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: rgba(167, 139, 250, 0.38);
        box-shadow:
            0 18px 38px rgba(70, 49, 111, 0.14),
            inset 0 1px 0 rgba(255, 255, 255, 0.98);
        transform: perspective(1000px) translateY(-4px) rotateX(0deg);
    }

    .st-key-complaint_result_card [data-testid="stVerticalBlockBorderWrapper"] {
        -webkit-backdrop-filter: blur(12px) saturate(120%);
        backdrop-filter: blur(12px) saturate(120%);
    }

    .st-key-department_card_grid [data-testid="stVerticalBlockBorderWrapper"] > div {
        padding: 1rem 1.15rem;
    }

    .rh-source-list {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.38rem;
        margin-top: 0.45rem;
    }

    .rh-source-label {
        color: var(--rh-muted);
        font-size: 0.78rem;
        font-weight: 650;
    }

    .rh-source-badge {
        display: inline-block;
        padding: 0.2rem 0.55rem;
        border: 1px solid rgba(112, 83, 163, 0.14);
        border-radius: 999px;
        color: #55416F;
        background: rgba(255, 255, 255, 0.74);
        font-size: 0.76rem;
        line-height: 1.45;
        overflow-wrap: anywhere;
    }

    [data-testid="stChatInput"] {
        width: min(calc(100% - 2rem), 48rem);
        margin: 0 auto;
        border: 1px solid transparent;
        border-radius: 1.15rem;
        background:
            linear-gradient(transparent, transparent) padding-box,
            linear-gradient(110deg, rgba(167, 139, 250, 0.72), rgba(236, 112, 200, 0.48), rgba(101, 221, 235, 0.72)) border-box;
        box-shadow:
            0 12px 30px rgba(58, 42, 91, 0.1),
            inset 0 1px 0 rgba(255, 255, 255, 0.38);
        -webkit-backdrop-filter: blur(16px) saturate(130%);
        backdrop-filter: blur(16px) saturate(130%);
    }

    [data-testid="stChatInput"] textarea,
    [data-testid="stChatInput"] [data-baseweb="textarea"] {
        color: var(--rh-ink);
        background: transparent !important;
        border-radius: inherit;
    }

    [data-testid="stChatMessage"] {
        display: flex;
        align-items: flex-start;
        gap: 0.7rem;
        width: min(100%, 56rem);
        margin: 0.65rem auto;
        padding: 0;
    }

    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        justify-content: flex-end;
    }

    [data-testid="stChatMessage"] > div:first-child {
        display: grid;
        width: 2.15rem !important;
        min-width: 2.15rem !important;
        max-width: 2.15rem !important;
        height: 2.15rem !important;
        flex: 0 0 2.15rem !important;
        place-items: center;
        overflow: hidden;
        border: 1px solid rgba(95, 78, 140, 0.12);
        border-radius: 50%;
        background: rgba(167, 139, 250, 0.18);
    }

    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) > div:first-child {
        order: 2;
        background: rgba(101, 221, 235, 0.2);
    }

    [data-testid="stChatMessage"] > div:last-child {
        min-width: 0;
        max-width: calc(100% - 2.85rem);
        flex: 0 1 auto;
    }

    [data-testid="stChatMessage"] [data-testid^="chatAvatarIcon-"] {
        width: 100%;
        height: 100%;
        min-width: 0;
        border-radius: inherit;
    }

    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"] {
        max-width: min(100%, 42rem);
        margin-left: auto;
        padding: 0.75rem 0.95rem;
        border: 1px solid rgba(168, 85, 247, 0.14);
        border-radius: 1rem 0.35rem 1rem 1rem;
        background: rgba(236, 228, 255, 0.72);
        overflow-wrap: anywhere;
    }

    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) [data-testid="stChatMessageContent"] {
        max-width: min(100%, 49rem);
        margin-right: auto;
        padding: 0.75rem 0.95rem;
        border: 1px solid rgba(95, 78, 140, 0.1);
        border-radius: 0.35rem 1rem 1rem 1rem;
        background: rgba(255, 255, 255, 0.72);
        overflow-wrap: anywhere;
    }

    [data-testid="stChatMessageContent"] pre {
        max-width: 100%;
        overflow-x: auto;
    }

    [data-testid="stForm"], [data-testid="stDataFrame"], [data-testid="stTable"] {
        overflow: hidden;
        border: 1px solid var(--rh-line);
        border-radius: 1.1rem;
        background: var(--rh-glass);
        box-shadow: 0 10px 28px rgba(58, 42, 91, 0.055);
        -webkit-backdrop-filter: blur(12px) saturate(120%);
        backdrop-filter: blur(12px) saturate(120%);
    }

    [data-testid="stDataFrame"] {
        padding: 0.35rem;
    }

    [data-testid="stAlert"] {
        border-radius: 0.9rem;
    }

    [data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button {
        min-height: 2.7rem;
        border: 1px solid rgba(125, 86, 185, 0.2);
        border-radius: 0.85rem;
        color: #4F3478;
        background: rgba(255, 255, 255, 0.76);
        font-weight: 650;
        transition: border-color 160ms ease, background 160ms ease, transform 160ms ease, box-shadow 160ms ease;
    }

    [data-testid="stButton"] button:hover, [data-testid="stFormSubmitButton"] button:hover {
        border-color: rgba(168, 85, 247, 0.52);
        background: #FFFFFF;
        box-shadow: 0 7px 18px rgba(110, 75, 156, 0.1);
        transform: translateY(-1px);
    }

    [data-testid="stButton"] button:focus-visible,
    [data-testid="stFormSubmitButton"] button:focus-visible,
    [data-testid="stSelectbox"] [role="combobox"]:focus-visible,
    [data-testid="stTextArea"] textarea:focus-visible,
    [data-testid="stCheckbox"] input:focus-visible,
    [data-testid="stChatInput"] textarea:focus-visible {
        outline: 3px solid rgba(101, 221, 235, 0.9);
        outline-offset: 3px;
    }

    @media (max-width: 760px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1.2rem 1rem 2.5rem;
        }

        body:has(.rh-hero) [data-testid="stMainBlockContainer"] {
            width: 100%;
            min-height: 0;
            margin: 0;
            padding: 1rem 0.85rem 2.5rem;
            border: 0;
            border-radius: 0;
            background: transparent;
            box-shadow: none;
            -webkit-backdrop-filter: none;
            backdrop-filter: none;
        }

        body:has(.rh-hero):not(:has([data-testid="stChatMessage"])) [data-testid="stMainBlockContainer"] {
            min-height: 0;
        }

        .rh-demo-tag {
            position: static;
            margin-bottom: 0.15rem;
        }

        .rh-hero-copy {
            max-width: 100%;
        }

        .rh-hero {
            gap: 0.3rem;
            margin: 0.25rem auto 0.5rem;
            padding: 0.35rem;
        }

        .rh-assistant-mark {
            width: 2.4rem;
            height: 2.4rem;
            border-radius: 0.75rem;
            font-size: 1rem;
        }

        .stApp .rh-hero-title {
            padding: 0;
            font-size: clamp(1.5rem, 6.5vw, 1.7rem);
            line-height: 1.08;
        }

        .stApp .rh-hero-subtitle {
            margin-top: 0.3rem;
            font-size: 0.9rem;
            line-height: 1.4;
        }

        .stApp .rh-demo-note {
            margin-top: 0.25rem;
            font-size: 0.75rem;
            line-height: 1.4;
        }

        .stApp .rh-starter-title {
            margin-bottom: 0.2rem;
            font-size: 0.8rem;
        }

        .rh-pathway {
            min-height: 0;
            padding: 0.55rem 0.7rem 0.45rem;
        }

        .rh-pathway-icon {
            width: 1.45rem;
            height: 1.45rem;
            flex-basis: 1.45rem;
            font-size: 0.78rem;
        }

        .rh-pathway-category {
            font-size: 0.64rem;
        }

        .stApp .rh-pathway-title {
            margin-top: 0.35rem;
            font-size: 0.88rem;
            line-height: 1.3;
        }

        .stApp .rh-pathway-copy {
            font-size: 0.73rem;
            line-height: 1.32;
        }

        [data-testid="stHorizontalBlock"]:has(.st-key-chat_starter_0) {
            flex-direction: column !important;
            gap: 0.25rem;
        }

        [data-testid="stHorizontalBlock"]:has(.st-key-chat_starter_0) [data-testid="column"] {
            width: 100% !important;
            flex: 1 1 100% !important;
        }

        .st-key-chat_starter_0 [data-testid="stButton"] button,
        .st-key-chat_starter_1 [data-testid="stButton"] button,
        .st-key-chat_starter_2 [data-testid="stButton"] button {
            min-height: 2.2rem;
            padding: 0.35rem 0.5rem;
            font-size: 0.82rem;
        }

        .st-key-department_card_grid [data-testid="stHorizontalBlock"],
        .st-key-complaint_result_card [data-testid="stHorizontalBlock"] {
            flex-direction: column !important;
            gap: 0.55rem;
        }

        .st-key-department_card_grid [data-testid="column"],
        .st-key-complaint_result_card [data-testid="column"] {
            width: 100% !important;
            flex: 1 1 100% !important;
        }

        [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"],
        [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) [data-testid="stChatMessageContent"] {
            max-width: 100%;
            padding: 0.7rem 0.8rem;
        }

        [data-testid="stChatInput"] {
            width: calc(100% - 1rem);
            border-radius: 1rem;
        }

        body:has(.rh-chat-active) [data-testid="stMainBlockContainer"] {
            padding: 1rem 0.75rem 5.5rem;
        }
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            scroll-behavior: auto !important;
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
            transform: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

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

st.sidebar.markdown(
    """
    <div class="rh-brand">
        <div class="rh-brand-mark" aria-hidden="true">R</div>
        <div>
            <div class="rh-brand-name">ResolveHub</div>
            <div class="rh-brand-caption">Campus support, connected</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

page = st.sidebar.radio(
    "Choose a page",
    [
        "Campus Connect Chat",
        "Submit a Complaint",
        "Request History",
        "Department Overview",
    ],
    key="page",
)

if page != "Campus Connect Chat":
    st.title("ResolveHub")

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


def _render_sources(sources: list[object]) -> None:
    badges = "".join(
        f'<span class="rh-source-badge">{escape(str(source))}</span>'
        for source in sources
    )
    st.markdown(
        f'<div class="rh-source-list"><span class="rh-source-label">Sources</span>{badges}</div>',
        unsafe_allow_html=True,
    )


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
            _render_sources(sources)

        retrieval_errors = message.get("retrieval_errors", [])

        if isinstance(retrieval_errors, list):
            for error in retrieval_errors:
                st.caption(str(error))


# --------------------------------------------------
# 8. CAMPUS CONNECT CHAT
# --------------------------------------------------

def _start_new_chat() -> None:
    st.session_state["session_id"] = uuid.uuid4().hex
    st.session_state["chat_messages"] = []
    st.session_state.pop("campus_question", None)


def _set_chat_prompt(prompt: str) -> None:
    st.session_state["campus_question"] = prompt


def _show_chat_page() -> None:

    if st.session_state["chat_messages"]:
        st.markdown('<div class="rh-chat-active" aria-hidden="true"></div>', unsafe_allow_html=True)
        heading_col, action_col = st.columns([5, 1.35], vertical_alignment="center")

        with heading_col:
            st.markdown(
                """
                <section class="rh-chat-heading" aria-label="Campus Connect conversation">
                    <div class="rh-chat-heading-mark" aria-hidden="true">R</div>
                    <div>
                        <h2>Campus Connect</h2>
                        <p><span class="rh-chat-status"></span>Workshop demo · approved campus information</p>
                    </div>
                </section>
                """,
                unsafe_allow_html=True,
            )

        with action_col:
            st.button("＋ New chat", key="new_chat", on_click=_start_new_chat)
    else:
        st.markdown(
            """
            <section class="rh-hero" aria-label="Campus Connect">
                <div class="rh-demo-tag"><span class="rh-demo-dot"></span>Workshop demo</div>
                <div class="rh-assistant-mark" aria-hidden="true">R</div>
                <div class="rh-hero-copy">
                    <h2 class="rh-hero-title">Your campus, <span class="rh-title-accent">connected.</span></h2>
                    <p class="rh-hero-subtitle">
                        Ask a question and find clear guidance from approved campus information.
                    </p>
                    <p class="rh-demo-note">This workshop demo does not notify campus staff.</p>
                </div>
            </section>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<p class="rh-starter-title">Not sure where to start?</p>', unsafe_allow_html=True)
        starter_cols = st.columns(3)
        pathways = [
            (
                "academic",
                "▤",
                "ACADEMICS",
                "Academic support",
                "Find tutoring, advising, and study resources.",
                "Explore academic support",
                "Where can I find academic support?",
            ),
            (
                "wellbeing",
                "✦",
                "WELLBEING",
                "Wellbeing support",
                "Explore wellness, counseling, and peer support.",
                "Explore wellbeing support",
                "What wellbeing support is available?",
            ),
            (
                "campus",
                "⌖",
                "CAMPUS ISSUE",
                "Campus issue",
                "Understand where to raise a campus concern.",
                "Find an issue pathway",
                "How can I report a campus issue?",
            ),
        ]
        for index, (column, pathway) in enumerate(zip(starter_cols, pathways)):
            category, icon, title, heading, helper, button_label, prompt_text = pathway
            with column:
                st.markdown(
                    f"""
                    <div class="rh-pathway rh-pathway-{category}">
                        <div class="rh-pathway-meta">
                            <span class="rh-pathway-icon" aria-hidden="true">{icon}</span>
                            <span class="rh-pathway-category">{title}</span>
                        </div>
                        <p class="rh-pathway-title">{heading}</p>
                        <p class="rh-pathway-copy">{helper}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.button(
                    button_label,
                    key=f"chat_starter_{index}",
                    on_click=_set_chat_prompt,
                    args=(prompt_text,),
                    use_container_width=True,
                )

    for message in st.session_state["chat_messages"]:
        _render_chat_message(message)

    prompt = st.chat_input(
        "Ask a question about campus services or support",
        key="campus_question",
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
                _render_sources(source_names)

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
    st.rerun()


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

        with st.container(key="complaint_result_card", border=True):
            st.success(
                "The sample complaint was saved in the workshop database."
            )

            st.caption(
                "This is not staff acceptance, notification, or resolution."
            )

            result_columns = st.columns(2)
            result_fields = [
                ("Complaint ID", "complaint_id"),
                ("Category", "category"),
                ("Assigned department", "assigned_department"),
                ("Status", "status"),
            ]

            for index, (label, key) in enumerate(result_fields):
                with result_columns[index % 2]:
                    st.caption(label)
                    st.text(str(result[key]))

            st.caption("Reason")
            st.text(str(result["reason"]))


# --------------------------------------------------
# 10. REQUEST HISTORY
# --------------------------------------------------

def _show_history_page() -> None:

    st.header("Request History")
    st.caption("Workshop sample records only. Summaries are derived from the stored complaint text.")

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

    st.metric(
        "Matching sample requests",
        len(rows),
        help="Count of records returned by the current department filter.",
    )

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
    st.caption("Explore the existing campus support departments and their responsibilities.")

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

    with st.container(key="department_card_grid"):
        department_columns = st.columns(2)

        for index, row in enumerate(overview):
            with department_columns[index % len(department_columns)]:
                with st.container(border=True):
                    st.subheader(str(row["Department"]))
                    st.caption(f"Category · {row['Category']}")
                    st.write(row["Responsibilities"])

                    if include_counts:
                        st.caption(
                            f"{row['Sample requests']} sample requests"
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
