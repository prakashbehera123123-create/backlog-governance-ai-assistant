from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from backlog_governance_ai.approval import (
    APPROVED,
    PENDING,
    REJECTED,
    approve_email,
    get_approval_status,
    reject_email,
)
from backlog_governance_ai.email_generator import EmailDraft, generate_emails
from backlog_governance_ai.process_excel import generate_manager_reports


BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / "input"
REPORTS_DIR = BASE_DIR / "reports"


def _status_badge(status: str) -> str:
    if status == APPROVED:
        return "🟢 Approved"
    if status == REJECTED:
        return "🔴 Rejected"
    return "🟡 Pending"


def _risk_label(avg_aging: float | None) -> str:
    if avg_aging is None:
        return "Unknown"
    if avg_aging < 30:
        return "Low"
    if avg_aging <= 60:
        return "Medium"
    return "High"


def _risk_color(risk: str) -> str:
    return {
        "Low": "#dff3e3",
        "Medium": "#fff3cd",
        "High": "#f8d7da",
    }.get(risk, "#eef2f6")


def _style_risk(row: pd.Series) -> list[str]:
    color = _risk_color(str(row.get("risk_level", "")))
    return [f"background-color: {color}" if column == "risk_level" else "" for column in row.index]


def _save_uploaded_file(uploaded_file) -> Path:
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    file_path = INPUT_DIR / uploaded_file.name
    file_path.write_bytes(uploaded_file.getbuffer())
    return file_path


def _run_backlog_workflow(uploaded_file) -> tuple[list[dict[str, Any]], list[EmailDraft]]:
    uploaded_path = _save_uploaded_file(uploaded_file)
    summaries = generate_manager_reports(uploaded_path, reports_dir=REPORTS_DIR)
    email_drafts = generate_emails(summaries)
    return summaries, email_drafts


def _summary_dataframe(summaries: list[dict[str, Any]]) -> pd.DataFrame:
    df = pd.DataFrame(summaries)
    if df.empty:
        return df

    df["risk_level"] = df["avg_aging"].apply(_risk_label)
    columns = [
        "service_manager",
        "service_delivery_manager",
        "ticket_count",
        "avg_aging",
        "max_aging",
        "stale_tickets",
        "aged_30_plus",
        "aged_60_plus",
        "aged_90_plus",
        "high_priority_tickets",
        "risk_level",
        "report_path",
    ]
    visible_columns = [column for column in columns if column in df.columns]
    return df[visible_columns]


def _render_kpi(label: str, value: Any) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_sidebar(summaries: list[dict[str, Any]]) -> None:
    st.sidebar.header("Upload Excel File")
    uploaded_file = st.sidebar.file_uploader(
        "ServiceNow backlog extract",
        type=["xlsx", "xls"],
        label_visibility="collapsed",
    )

    if uploaded_file and st.sidebar.button("Process Backlog", type="primary", use_container_width=True):
        with st.spinner("Analyzing backlog and generating email drafts..."):
            summaries, email_drafts = _run_backlog_workflow(uploaded_file)
            st.session_state["manager_summaries"] = summaries
            st.session_state["email_drafts"] = email_drafts

    st.sidebar.divider()

    total_tickets = sum(summary.get("ticket_count", 0) for summary in summaries)
    st.sidebar.metric("Total Managers", len(summaries))
    st.sidebar.metric("Total Tickets", total_tickets)
    st.sidebar.metric("Reports Generated", len(summaries))

    st.sidebar.divider()
    st.sidebar.subheader("Upcoming Features")
    st.sidebar.write("Outlook Integration")
    st.sidebar.write("Reminder Agent")
    st.sidebar.write("Governance Trend Analysis")
    st.sidebar.write("Automated Follow-up Agent")


def _render_header() -> None:
    st.markdown(
        """
        <div class="page-header">
            <h1>Backlog Governance AI Assistant</h1>
            <p>AI-Assisted Backlog Analysis and Governance Workflow</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_executive_summary(summaries: list[dict[str, Any]]) -> None:
    if not summaries:
        return

    total_backlog = sum(summary.get("ticket_count", 0) for summary in summaries)
    highest_aging = max((summary.get("max_aging") or 0 for summary in summaries), default=0)
    critical_managers = [
        summary.get("service_manager", "Unassigned")
        for summary in summaries
        if (summary.get("avg_aging") or 0) > 60
    ]

    st.subheader("Executive Summary")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Managers Processed", len(summaries))
    col2.metric("Total Backlog", total_backlog)
    col3.metric("Highest Aging", f"{highest_aging} days")
    col4.metric("Critical Managers", len(critical_managers))

    if critical_managers:
        st.caption("High-aging managers: " + ", ".join(critical_managers[:6]))


def _render_dashboard(summaries: list[dict[str, Any]], email_drafts: list[EmailDraft]) -> None:
    total_tickets = sum(summary.get("ticket_count", 0) for summary in summaries)
    avg_values = [summary.get("avg_aging") for summary in summaries if summary.get("avg_aging") is not None]
    portfolio_avg = round(sum(avg_values) / len(avg_values), 2) if avg_values else "N/A"

    st.subheader("Main Dashboard")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        _render_kpi("Managers Processed", len(summaries))
    with col2:
        _render_kpi("Tickets Analyzed", total_tickets)
    with col3:
        _render_kpi("Average Aging", f"{portfolio_avg} days" if portfolio_avg != "N/A" else portfolio_avg)
    with col4:
        _render_kpi("Generated Emails", len(email_drafts))

    st.subheader("Manager Overview")
    df = _summary_dataframe(summaries)
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Risk Visualization")
    risk_df = df[["service_manager", "ticket_count", "avg_aging", "risk_level"]].copy()
    st.dataframe(risk_df.style.apply(_style_risk, axis=1), use_container_width=True, hide_index=True)

    _render_executive_summary(summaries)

    st.subheader("Email Review")
    email_map = {
        summary.get("service_manager", f"Manager {index + 1}"): draft
        for index, (summary, draft) in enumerate(zip(summaries, email_drafts))
    }

    for summary in summaries:
        manager_name = summary.get("service_manager", "Unassigned")
        draft = email_map.get(manager_name)
        status = get_approval_status(manager_name)

        with st.expander(manager_name):
            metric_cols = st.columns(5)
            metric_cols[0].metric("Tickets", summary.get("ticket_count", 0))
            metric_cols[1].metric("Avg Aging", summary.get("avg_aging", "N/A"))
            metric_cols[2].metric("Max Aging", summary.get("max_aging", "N/A"))
            metric_cols[3].metric("90+ Days", summary.get("aged_90_plus", 0))
            metric_cols[4].metric("High Priority", summary.get("high_priority_tickets", 0))

            st.markdown(f"**Status:** {_status_badge(status)}")

            if draft:
                st.markdown("**Generated Email Subject**")
                st.info(draft.subject)
                st.markdown("**Generated Email Body**")
                st.text_area(
                    "Email Body",
                    draft.body,
                    height=260,
                    key=f"email_body_{manager_name}",
                    label_visibility="collapsed",
                )

            approve_col, reject_col = st.columns([1, 1])
            if approve_col.button("Approve", key=f"approve_{manager_name}"):
                approve_email(manager_name)
                st.rerun()
            if reject_col.button("Reject", key=f"reject_{manager_name}"):
                reject_email(manager_name)
                st.rerun()


def render_app() -> None:
    st.set_page_config(
        page_title="Backlog Governance AI Assistant",
        page_icon="📊",
        layout="wide",
    )

    st.markdown(
        """
        <style>
            .stApp {
                background-color: #f5f7fb;
                color: #173b57;
            }
            [data-testid="stAppViewContainer"] .main {
                color: #173b57;
            }
            [data-testid="stAppViewContainer"] .main h1,
            [data-testid="stAppViewContainer"] .main h2,
            [data-testid="stAppViewContainer"] .main h3,
            [data-testid="stAppViewContainer"] .main h4,
            [data-testid="stAppViewContainer"] .main p,
            [data-testid="stAppViewContainer"] .main label,
            [data-testid="stAppViewContainer"] .main strong {
                color: #173b57;
            }
            [data-testid="stAppViewContainer"] .main [data-testid="stCaptionContainer"],
            [data-testid="stAppViewContainer"] .main [data-testid="stMarkdownContainer"] small {
                color: #5f6f7f;
            }
            [data-testid="stAppViewContainer"] .main [data-testid="stMetricLabel"] p {
                color: #5f6f7f;
            }
            [data-testid="stAppViewContainer"] .main [data-testid="stMetricValue"] {
                color: #173b57;
            }
            [data-testid="stAppViewContainer"] .main [data-testid="stExpander"] {
                background: #ffffff;
                border-color: #d9e2ec;
            }
            [data-testid="stAppViewContainer"] .main [data-testid="stExpander"] summary,
            [data-testid="stAppViewContainer"] .main [data-testid="stExpander"] summary p {
                color: #173b57;
            }
            [data-testid="stAppViewContainer"] .main textarea,
            [data-testid="stAppViewContainer"] .main input {
                background-color: #ffffff;
                color: #173b57;
                border-color: #cbd5e1;
            }
            [data-testid="stAppViewContainer"] .main [data-testid="stAlert"] {
                color: #173b57;
            }
            .page-header {
                background: #ffffff;
                border: 1px solid #d9e2ec;
                border-radius: 8px;
                padding: 1.25rem 1.5rem;
                margin-bottom: 1.25rem;
            }
            .page-header h1 {
                color: #173b57;
                font-size: 2rem;
                margin: 0;
            }
            .page-header p {
                color: #5f6f7f;
                font-size: 1rem;
                margin: 0.35rem 0 0 0;
            }
            .kpi-card {
                background: #ffffff;
                border: 1px solid #d9e2ec;
                border-left: 4px solid #1f6feb;
                border-radius: 8px;
                padding: 1rem;
                min-height: 105px;
            }
            .kpi-label {
                color: #5f6f7f;
                font-size: 0.82rem;
                text-transform: uppercase;
                letter-spacing: 0;
                margin-bottom: 0.45rem;
            }
            .kpi-value {
                color: #173b57;
                font-size: 1.65rem;
                font-weight: 700;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    summaries = st.session_state.get("manager_summaries", [])
    email_drafts = st.session_state.get("email_drafts", [])

    _render_sidebar(summaries)
    _render_header()

    if not summaries:
        st.info("Upload a backlog Excel file from the sidebar to begin the governance workflow.")
        return

    _render_dashboard(summaries, email_drafts)
