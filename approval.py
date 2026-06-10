PENDING = "PENDING"
APPROVED = "APPROVED"
REJECTED = "REJECTED"


_approval_decisions: dict[str, str] = {}


def approve_email(manager_name: str) -> str:
    """Mark a manager email draft as approved."""
    _approval_decisions[manager_name] = APPROVED
    return APPROVED


def reject_email(manager_name: str) -> str:
    """Mark a manager email draft as rejected."""
    _approval_decisions[manager_name] = REJECTED
    return REJECTED


def get_approval_status(manager_name: str) -> str:
    """Return the current approval status for a manager email draft."""
    return _approval_decisions.get(manager_name, PENDING)
