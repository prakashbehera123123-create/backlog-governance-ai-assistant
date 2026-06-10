from pathlib import Path
from typing import Any

import pandas as pd


EXPECTED_COLUMNS = [
    "Number",
    "State",
    "On hold reason",
    "Assignment group",
    "Service Manager",
    "Organizational Entity",
    "Assigned to",
    "Service",
    "Priority",
    "Created",
    "Last updated on",
    "Service Delivery Manager",
]


def read_backlog_excel(file_path: str | Path) -> pd.DataFrame:
    """Read the ServiceNow backlog Excel file and validate required columns."""
    df = pd.read_excel(file_path)
    missing_columns = [column for column in EXPECTED_COLUMNS if column not in df.columns]

    if missing_columns:
        missing = ", ".join(missing_columns)
        raise ValueError(f"Missing required column(s): {missing}")

    return df


def prepare_backlog_data(df: pd.DataFrame, current_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Convert date columns and add aging metrics used in reporting."""
    prepared_df = df.copy()
    current_date = (current_date or pd.Timestamp.today()).normalize()

    prepared_df["Created"] = pd.to_datetime(prepared_df["Created"], errors="coerce")
    prepared_df["Last updated on"] = pd.to_datetime(
        prepared_df["Last updated on"], errors="coerce"
    )

    prepared_df["aging_days"] = (current_date - prepared_df["Created"]).dt.days
    prepared_df["days_since_update"] = (
        current_date - prepared_df["Last updated on"]
    ).dt.days

    return prepared_df


def is_high_priority(priority: Any) -> bool:
    """Return True for common ServiceNow high-priority values."""
    if pd.isna(priority):
        return False

    normalized_priority = str(priority).strip().lower()
    high_priority_values = {
        "1",
        "2",
        "p1",
        "p2",
        "priority 1",
        "priority 2",
        "critical",
        "high",
        "1 - critical",
        "2 - high",
    }

    return normalized_priority in high_priority_values


def safe_report_name(manager_name: Any) -> str:
    """Create a filesystem-friendly report filename from a manager name."""
    manager = "Unassigned" if pd.isna(manager_name) else str(manager_name).strip()
    safe_name = "".join(
        character if character.isalnum() or character in (" ", "-", "_") else "_"
        for character in manager
    ).strip()

    return safe_name or "Unassigned"


def build_manager_summary(service_manager: Any, manager_df: pd.DataFrame) -> dict[str, Any]:
    """Build one summary dictionary for a single Service Manager."""
    service_delivery_managers = (
        manager_df["Service Delivery Manager"].dropna().astype(str).str.strip().unique()
    )

    # Service Delivery Manager: prefer a readable string, mark when not assigned
    if len(service_delivery_managers) == 0:
        sdm_display = "Not Assigned"
    else:
        sdm_display = ", ".join(service_delivery_managers)

    aging_present = manager_df["aging_days"].notna().any()

    aged_30 = int((manager_df["aging_days"] > 30).sum())
    aged_60 = int((manager_df["aging_days"] > 60).sum())
    aged_90 = int((manager_df["aging_days"] > 90).sum())

    return {
        "service_manager": "Unassigned"
        if pd.isna(service_manager)
        else str(service_manager).strip(),
        "service_delivery_manager": sdm_display,
        "ticket_count": int(len(manager_df)),
        "avg_aging": round(float(manager_df["aging_days"].mean()), 2)
        if aging_present
        else None,
        "max_aging": int(manager_df["aging_days"].max()) if aging_present else None,
        "stale_tickets": int((manager_df["days_since_update"] > 7).sum()),
        "very_stale_tickets": int((manager_df["days_since_update"] > 14).sum()),
        "on_hold_tickets": int(
            manager_df["State"].astype(str).str.contains("On Hold", case=False).sum()
        ),
        "high_priority_tickets": int(manager_df["Priority"].apply(is_high_priority).sum()),
        "aged_30_plus": aged_30,
        "aged_60_plus": aged_60,
        "aged_90_plus": aged_90,
    }


def write_manager_report(
    service_manager: Any, manager_df: pd.DataFrame, reports_dir: str | Path
) -> Path:
    """Write a separate Excel report for a Service Manager and return its path."""
    reports_path = Path(reports_dir)
    reports_path.mkdir(parents=True, exist_ok=True)

    report_path = reports_path / f"{safe_report_name(service_manager)}.xlsx"
    manager_df.to_excel(report_path, index=False)

    return report_path


def generate_manager_reports(
    file_path: str | Path, reports_dir: str | Path | None = None
) -> list[dict[str, Any]]:
    """
    Process a ServiceNow backlog Excel file.

    Creates one Excel report per Service Manager and returns summary dictionaries.
    """
    print("Processing backlog file...")
    reports_dir = reports_dir or Path(__file__).resolve().parent / "reports"
    backlog_df = read_backlog_excel(file_path)
    prepared_df = prepare_backlog_data(backlog_df)

    summaries: list[dict[str, Any]] = []

    for service_manager, manager_df in prepared_df.groupby("Service Manager", dropna=False):
        print(f"Generating report for {service_manager}...")
        summary = build_manager_summary(service_manager, manager_df)
        report_path = write_manager_report(service_manager, manager_df, reports_dir)
        # Store generated report path for later use (email attachments, etc.)
        summary["report_path"] = str(report_path)
        summaries.append(summary)

    # Sort summaries by ticket_count descending so busiest managers appear first
    summaries.sort(key=lambda s: s.get("ticket_count", 0), reverse=True)

    print(f"Generated {len(summaries)} manager reports.")

    return summaries


if __name__ == "__main__":
    raise SystemExit(
        "Import this module and call generate_manager_reports(file_path, reports_dir)."
    )
