import sys
from pathlib import Path


if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backlog_governance_ai.ui import render_app


def main() -> None:
    """Launch the Streamlit Backlog Governance AI Assistant."""
    render_app()


if __name__ == "__main__":
    main()
