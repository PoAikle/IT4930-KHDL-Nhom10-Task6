"""Custom CSS styling and lightweight HTML helpers for a clean presentation-ready Streamlit UI."""

from __future__ import annotations

import html

import streamlit as st


def inject_custom_css() -> None:
    """Inject modern light-executive styling, clean cards, pill nav, and hide Streamlit chrome."""
    st.markdown(
        """
        <style>
        /* Remove sticky white top header bar & Deploy/menu chrome so nothing covers content */
        header[data-testid="stHeader"] {
            background: transparent !important;
            height: 0 !important;
            min-height: 0 !important;
            overflow: visible !important;
            pointer-events: none !important;
        }
        [data-testid="stExpandSidebarButton"],
        [data-testid="collapsedControl"] {
            pointer-events: auto !important;
            position: fixed !important;
            top: 0.7rem !important;
            left: 0.7rem !important;
            z-index: 999999 !important;
        }
        [data-testid="stToolbar"],
        [data-testid="stToolbarActions"],
        [data-testid="stAppDeployButton"],
        [data-testid="stDecoration"],
        .stAppDeployButton,
        .stDeployButton,
        #MainMenu,
        footer {
            visibility: hidden !important;
            display: none !important;
        }

        /* Main canvas layout & breathing room */
        .block-container {
            padding-top: 1.8rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1320px !important;
        }

        /* Sidebar refinement */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF !important;
            border-right: 1px solid #E2E8F0 !important;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 1.25rem !important;
        }

        /* Brand card in sidebar */
        .brand-card {
            background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%);
            color: #FFFFFF;
            padding: 1rem 1.1rem;
            border-radius: 12px;
            margin-bottom: 1rem;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.16);
        }
        .brand-card h2 {
            color: #FFFFFF !important;
            font-size: 1.08rem !important;
            font-weight: 700 !important;
            margin: 0 0 0.2rem 0 !important;
            letter-spacing: -0.01em;
        }
        .brand-card p {
            color: rgba(255, 255, 255, 0.86) !important;
            font-size: 0.78rem !important;
            margin: 0 !important;
            line-height: 1.35;
        }

        /* Page header banner */
        .page-hero {
            margin: 0.35rem 0 1.1rem 0;
        }
        .page-hero h1 {
            font-size: 1.75rem !important;
            font-weight: 750 !important;
            color: #0F172A !important;
            margin: 0 0 0.25rem 0 !important;
            letter-spacing: -0.02em;
            line-height: 1.25;
        }
        .page-hero p {
            color: #475569 !important;
            font-size: 0.92rem !important;
            margin: 0 !important;
            line-height: 1.45;
        }

        /* Top navigation radio styled as sleek pill tabs */
        div[data-testid="stRadio"] > div[role="radiogroup"] {
            gap: 0.5rem;
            background: #FFFFFF;
            padding: 0.35rem;
            border-radius: 12px;
            border: 1px solid #E2E8F0;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            width: fit-content;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label {
            background: transparent;
            padding: 0.45rem 1.05rem !important;
            border-radius: 9px !important;
            margin: 0 !important;
            transition: all 0.15s ease;
            border: 1px solid transparent;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label > div:first-child {
            display: none !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label:hover {
            background: #F1F5F9;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) {
            background: #EFF6FF !important;
            border-color: #BFDBFE !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) p {
            color: #1D4ED8 !important;
            font-weight: 600 !important;
        }

        /* Metric KPI cards */
        div[data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.9rem 1.05rem !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stMetricLabel"] p {
            color: #64748B !important;
            font-size: 0.8rem !important;
            font-weight: 600 !important;
            text-transform: uppercase;
            letter-spacing: 0.02em;
        }
        div[data-testid="stMetricValue"] {
            color: #0F172A !important;
            font-size: 1.55rem !important;
            font-weight: 700 !important;
        }

        /* Clean underlined tabs */
        button[data-baseweb="tab"] {
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            padding: 0.55rem 0.9rem !important;
            color: #475569 !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #1D4ED8 !important;
        }

        /* Chart card framing */
        div[data-testid="stPlotlyChart"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.45rem 0.45rem 0.25rem 0.45rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            margin-bottom: 0.75rem;
        }

        /* Clean buttons */
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
            border: none !important;
            border-radius: 9px !important;
            font-weight: 600 !important;
            padding: 0.5rem 1.25rem !important;
            box-shadow: 0 2px 6px rgba(37, 99, 235, 0.25) !important;
        }
        .stButton > button[kind="secondary"] {
            border-radius: 9px !important;
            border: 1px solid #CBD5E1 !important;
            font-weight: 500 !important;
        }

        /* Skill chips/badges for Estimator result */
        .skill-chip-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 0.4rem;
            margin-top: 0.4rem;
        }
        .skill-chip {
            display: inline-block;
            padding: 0.22rem 0.62rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 500;
            line-height: 1.4;
        }
        .skill-chip-match {
            background: #ECFDF5;
            color: #065F46;
            border: 1px solid #A7F3D0;
        }
        .skill-chip-missing {
            background: #FFF7ED;
            color: #9A3412;
            border: 1px solid #FED7AA;
        }
        .skill-chip-bonus {
            background: #EFF6FF;
            color: #1E40AF;
            border: 1px solid #BFDBFE;
        }

        /* Subtle info strip */
        .subtle-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            background: #F1F5F9;
            color: #475569;
            padding: 0.35rem 0.75rem;
            border-radius: 8px;
            font-size: 0.82rem;
            margin-bottom: 0.85rem;
            border: 1px solid #E2E8F0;
        }

        /* Filter sidebar section title */
        .sidebar-section-title {
            font-size: 0.82rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin: 0.25rem 0 0.6rem 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand_sidebar() -> None:
    """Render clean product branding at the top of the sidebar."""
    st.markdown(
        """
        <div class="brand-card">
            <h2>📊 Vietnam IT Job Market</h2>
            <p>Phân tích thị trường tuyển dụng &amp; Định giá JD ngành CNTT</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_hero(title: str, subtitle: str) -> None:
    """Render clean title and subtitle header."""
    st.markdown(
        f"""
        <div class="page-hero">
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_skill_chips(labels: list[str], variant: str = "match") -> None:
    """Render a wrapped row of pill badges for matched/missing/bonus skills."""
    cls = {
        "match": "skill-chip-match",
        "missing": "skill-chip-missing",
        "bonus": "skill-chip-bonus",
    }.get(variant, "skill-chip-match")
    chips = "".join(f'<span class="skill-chip {cls}">{html.escape(lbl)}</span>' for lbl in labels)
    st.markdown(f'<div class="skill-chip-wrap">{chips}</div>', unsafe_allow_html=True)


def render_takeaway(text: str, persona: str = "hr") -> None:
    """Render a 1-line actionable takeaway banner below each chart in Streamlit."""
    is_hr = str(persona).lower() == "hr"
    border_col = "#C84B31" if is_hr else "#1E6B52"
    bg_col = "#FCF9F7" if is_hr else "#F6FAF8"
    badge = "HR ACTION" if is_hr else "ỨNG VIÊN"
    st.markdown(
        f'<div style="border-left:3px solid {border_col};background:{bg_col};border-top:1px solid #E2DDD3;'
        f'border-right:1px solid #E2DDD3;border-bottom:1px solid #E2DDD3;border-radius:0 6px 6px 0;'
        f'padding:0.55rem 0.8rem;margin:-0.35rem 0 0.9rem 0;font-size:0.84rem;color:#141413;line-height:1.45;">'
        f'<span style="font-weight:700;font-size:0.72rem;letter-spacing:0.04em;color:{border_col};margin-right:0.45rem;">'
        f'[{badge}]</span>{html.escape(text)}</div>',
        unsafe_allow_html=True,
    )
