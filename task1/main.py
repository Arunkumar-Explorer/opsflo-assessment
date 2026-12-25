import argparse
import json
from pathlib import Path

from .classifier import process_complaint
from .database import MaintenanceDatabase


DEFAULT_DATABASE = Path(__file__).resolve().parent / "database" / "maintenance.db"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OpsFlo Intelligent Maintenance Agent")
    parser.add_argument("complaint", nargs="?", help="Natural-language maintenance complaint")
    parser.add_argument(
        "--database",
        default=str(DEFAULT_DATABASE),
        help="SQLite database path (default: task1/database/maintenance.db)",
    )
    parser.add_argument("--list", action="store_true", help="List recently stored records")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    database = MaintenanceDatabase(args.database)

    if args.list:
        print(json.dumps(database.list_records(), indent=2))
        return 0

    complaint = args.complaint
    if complaint is None:
        complaint = input("Enter maintenance complaint: ").strip()
    if not complaint:
        print(json.dumps({"status": "error", "error": "complaint must not be empty"}))
        return 2

    try:
        result = process_complaint(complaint)
        record_id = database.insert(result)
    except ValueError as error:
        print(json.dumps({"status": "error", "error": str(error)}, indent=2))
        return 2

    output = {
        "status": "success",
        "id": record_id,
        **result.to_dict(),
    }
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
