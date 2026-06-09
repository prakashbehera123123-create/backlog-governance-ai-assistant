from backlog_governance_ai.email_generator import generate_email
from backlog_governance_ai.process_excel import generate_manager_reports


def main() -> None:
    """Run the Excel-to-summary-to-email flow for the first Service Manager."""
    file_path = "Book2.xlsx"

    # Step 1: Use the completed analysis layer to create manager summaries.
    manager_summaries = generate_manager_reports(file_path)

    # Step 2: Keep the runner simple and demonstrate one email draft.
    if not manager_summaries:
        raise ValueError("No manager summaries were generated from the Excel file.")

    first_summary = manager_summaries[0]

    # Step 3: Pass the first summary into the AI Communication Agent.
    email_draft = generate_email(first_summary)

    # Step 4: Print the validated structured output for stakeholder demos.
    print("Subject:")
    print(email_draft.subject)
    print()
    print("Body:")
    print(email_draft.body)


if __name__ == "__main__":
    main()
