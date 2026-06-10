from typing import List

from process_excel import generate_manager_reports


def print_summary(summary: dict) -> None:
    print("========================================")
    print(f"Service Manager : {summary.get('service_manager')}")
    print(f"Tickets         : {summary.get('ticket_count')}")
    print(f"Average Aging   : {summary.get('avg_aging')}")
    print(f"90+ Day Tickets : {summary.get('aged_90_plus')}")
    print(f"Report          : {summary.get('report_path')}")
    print("========================================")

def main():
    file_path = "input/Book2.xlsx"
    

    summaries: List[dict] = generate_manager_reports(file_path)

    for summary in summaries:
        print_summary(summary)

if __name__ == "__main__":
    main()
