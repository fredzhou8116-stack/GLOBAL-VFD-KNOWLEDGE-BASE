
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER SERVICE CLI
# VERSION: V1.0
#
# Functions:
# 1. Unified command-line interface
# 2. Parameter search and detail
# 3. Parameter update and delete
# 4. Change history and operation logs
# 5. Review status query
# 6. Database statistics and integrity
# 7. Data export
# 8. Report generation
#
# Security:
# - No automatic approval
# - No direct database modification
# - Protected identity and source fields
# - Delete requires explicit confirmation
# ============================================================

import argparse
import json
import sys

from pathlib import Path
from datetime import datetime, timezone


PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.0"
MODULE_NAME = "PARAMETER SERVICE CLI"


# ============================================================
# 1. LOAD PARAMETER SERVICE
# ============================================================

def get_parameter_service():

    try:
        from processors.parameter_service import get_service

    except ImportError:

        try:
            from parameter_service import get_service

        except ImportError as exc:

            raise RuntimeError(
                "Cannot import parameter_service.py. "
                "Please check the project directory."
            ) from exc

    return get_service()


# ============================================================
# 2. OUTPUT UTILITIES
# ============================================================

def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


def json_default(value):

    if isinstance(value, Path):
        return str(value)

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return str(value)


def print_json(data):

    print(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            default=json_default,
        )
    )


def save_json(data, output_file):

    output_path = Path(output_file)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2,
            default=json_default,
        )

    return str(output_path)


def print_success(message):

    print(f"[SUCCESS] {message}")


def print_error(message):

    print(f"[ERROR] {message}")


# ============================================================
# 3. ARGUMENT PARSER
# ============================================================

def build_parser():

    parser = argparse.ArgumentParser(
        prog="parameter_service_cli",
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER SERVICE CLI V1.0"
        ),
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"{PROJECT_NAME} {VERSION}",
    )

    subparsers = parser.add_subparsers(
        dest="command",
    )

    # --------------------------------------------------------
    # INFO
    # --------------------------------------------------------

    subparsers.add_parser(
        "info",
        help="Display service information",
    )

    # --------------------------------------------------------
    # SEARCH
    # --------------------------------------------------------

    search_parser = subparsers.add_parser(
        "search",
        help="Search parameter records",
    )

    search_parser.add_argument("--brand")
    search_parser.add_argument("--series")
    search_parser.add_argument("--model")
    search_parser.add_argument("--parameter-code")
    search_parser.add_argument("--keyword")
    search_parser.add_argument("--source-keyword")
    search_parser.add_argument("--review-status")

    search_parser.add_argument(
        "--limit",
        type=int,
        default=100,
    )

    search_parser.add_argument(
        "--output",
        help="Optional JSON output file",
    )

    # --------------------------------------------------------
    # DETAIL
    # --------------------------------------------------------

    detail_parser = subparsers.add_parser(
        "detail",
        help="Get exact parameter details",
    )

    detail_parser.add_argument(
        "--brand",
        required=True,
    )

    detail_parser.add_argument(
        "--series",
        required=True,
    )

    detail_parser.add_argument(
        "--model",
        required=True,
    )

    detail_parser.add_argument(
        "--parameter-code",
        required=True,
    )

    # --------------------------------------------------------
    # ID
    # --------------------------------------------------------

    id_parser = subparsers.add_parser(
        "id",
        help="Get parameter by database record ID",
    )

    id_parser.add_argument(
        "--record-id",
        required=True,
    )

    # --------------------------------------------------------
    # UPDATE
    # --------------------------------------------------------

    update_parser = subparsers.add_parser(
        "update",
        help="Update approved parameter information",
    )

    update_parser.add_argument(
        "--record-id",
        required=True,
    )

    update_parser.add_argument(
        "--updates",
        required=True,
        help="JSON object containing permitted update fields",
    )

    update_parser.add_argument(
        "--operator",
        required=True,
    )

    update_parser.add_argument(
        "--notes",
        required=True,
    )

    # --------------------------------------------------------
    # DELETE
    # --------------------------------------------------------

    delete_parser = subparsers.add_parser(
        "delete",
        help="Delete a parameter record with confirmation",
    )

    delete_parser.add_argument(
        "--record-id",
        required=True,
    )

    delete_parser.add_argument(
        "--operator",
        required=True,
    )

    delete_parser.add_argument(
        "--notes",
        required=True,
    )

    delete_parser.add_argument(
        "--confirm",
        action="store_true",
        help="Explicitly confirm deletion",
    )

    delete_parser.add_argument(
        "--confirmation-text",
        default="",
        help="Must equal DELETE:<record-id>",
    )

    # --------------------------------------------------------
    # HISTORY
    # --------------------------------------------------------

    history_parser = subparsers.add_parser(
        "history",
        help="Get parameter change history",
    )

    history_parser.add_argument(
        "--record-id",
        required=True,
    )

    # --------------------------------------------------------
    # LOGS
    # --------------------------------------------------------

    logs_parser = subparsers.add_parser(
        "logs",
        help="Search parameter operation logs",
    )

    logs_parser.add_argument("--record-id")
    logs_parser.add_argument("--action")
    logs_parser.add_argument("--operator")

    logs_parser.add_argument(
        "--limit",
        type=int,
        default=100,
    )

    # --------------------------------------------------------
    # REVIEW STATUS
    # --------------------------------------------------------

    review_parser = subparsers.add_parser(
        "review-status",
        help="Get parameter review status",
    )

    review_parser.add_argument(
        "--record-id",
    )

    # --------------------------------------------------------
    # STATS
    # --------------------------------------------------------

    subparsers.add_parser(
        "stats",
        help="Display database statistics",
    )

    # --------------------------------------------------------
    # CHECK
    # --------------------------------------------------------

    subparsers.add_parser(
        "check",
        help="Check database integrity",
    )

    # --------------------------------------------------------
    # EXPORT
    # --------------------------------------------------------

    export_parser = subparsers.add_parser(
        "export",
        help="Search and export parameter records",
    )

    export_parser.add_argument("--brand")
    export_parser.add_argument("--series")
    export_parser.add_argument("--model")
    export_parser.add_argument("--parameter-code")
    export_parser.add_argument("--keyword")
    export_parser.add_argument("--source-keyword")
    export_parser.add_argument("--review-status")

    export_parser.add_argument(
        "--limit",
        type=int,
        default=100,
    )

    export_parser.add_argument(
        "--output",
        required=True,
    )

    # --------------------------------------------------------
    # REPORT
    # --------------------------------------------------------

    report_parser = subparsers.add_parser(
        "report",
        help="Generate system reports",
    )

    report_parser.add_argument(
        "--type",
        choices=[
            "database",
            "management",
            "service",
        ],
        default="service",
    )

    report_parser.add_argument(
        "--output",
        help="Optional JSON report output path",
    )

    return parser


# ============================================================
# 4. COMMAND HANDLERS
# ============================================================

def command_info(service):

    result = service.get_service_info()

    print_json(result)

    return 0


def command_search(service, args):

    records = service.search_parameters(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.parameter_code,
        keyword=args.keyword,
        source_keyword=args.source_keyword,
        review_status=args.review_status,
        limit=args.limit,
    )

    if args.output:

        output_path = save_json(
            records,
            args.output,
        )

        print_success(
            f"Search results saved: {output_path}"
        )

    print_json({
        "total": len(records),
        "records": records,
    })

    return 0


def command_detail(service, args):

    record = service.get_parameter_detail(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.parameter_code,
    )

    if record is None:

        print_error("Parameter record not found.")

        return 1

    print_json(record)

    return 0


def command_id(service, args):

    record = service.get_parameter_by_id(
        args.record_id
    )

    if record is None:

        print_error("Parameter record not found.")

        return 1

    print_json(record)

    return 0


def command_update(service, args):

    try:

        updates = json.loads(
            args.updates
        )

    except json.JSONDecodeError as exc:

        raise ValueError(
            f"Invalid JSON in --updates: {exc}"
        ) from exc

    if not isinstance(updates, dict):

        raise ValueError(
            "--updates must be a JSON object."
        )

    result = service.update_parameter(
        database_record_id=args.record_id,
        updates=updates,
        operator=args.operator,
        update_notes=args.notes,
    )

    print_json(result)

    return 0


def command_delete(service, args):

    expected_text = (
        "DELETE:" + args.record_id
    )

    if not args.confirm:

        raise ValueError(
            "Deletion rejected: --confirm is required."
        )

    if args.confirmation_text != expected_text:

        raise ValueError(
            "Deletion rejected: confirmation text does not match. "
            f"Expected: {expected_text}"
        )

    result = service.delete_parameter(
        database_record_id=args.record_id,
        operator=args.operator,
        delete_notes=args.notes,
        confirm=True,
        confirmation_text=args.confirmation_text,
    )

    print_json(result)

    return 0


def command_history(service, args):

    result = service.get_parameter_change_history(
        args.record_id
    )

    print_json(result)

    return 0


def command_logs(service, args):

    result = service.get_operation_logs(
        database_record_id=args.record_id,
        action=args.action,
        operator=args.operator,
        limit=args.limit,
    )

    print_json({
        "total": len(result),
        "logs": result,
    })

    return 0


def command_review_status(service, args):

    result = service.get_review_status(
        args.record_id
    )

    print_json(result)

    return 0


def command_stats(service):

    result = service.get_database_statistics()

    print_json(result)

    return 0


def command_check(service):

    result = service.get_database_integrity()

    print_json(result)

    if isinstance(result, dict):

        if result.get("passed") is False:

            return 1

        if result.get("error_count", 0) > 0:

            return 1

    return 0


def command_export(service, args):

    records = service.search_parameters(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.parameter_code,
        keyword=args.keyword,
        source_keyword=args.source_keyword,
        review_status=args.review_status,
        limit=args.limit,
    )

    result = service.export_search_results(
        records=records,
        output_file=args.output,
    )

    print_json({
        "success": True,
        "total": len(records),
        "output": result,
    })

    return 0


def command_report(service, args):

    if args.type == "database":

        result = service.generate_database_report()

    elif args.type == "management":

        result = service.generate_management_report()

    elif args.type == "service":

        result = service.generate_service_report()

    else:

        raise ValueError(
            "Unsupported report type."
        )

    if args.output:

        output_path = save_json(
            result,
            args.output,
        )

        print_success(
            f"Report saved: {output_path}"
        )

    print_json(result)

    return 0


# ============================================================
# 5. COMMAND DISPATCHER
# ============================================================

def execute_command(service, args):

    command = args.command

    if command == "info":

        return command_info(service)

    if command == "search":

        return command_search(service, args)

    if command == "detail":

        return command_detail(service, args)

    if command == "id":

        return command_id(service, args)

    if command == "update":

        return command_update(service, args)

    if command == "delete":

        return command_delete(service, args)

    if command == "history":

        return command_history(service, args)

    if command == "logs":

        return command_logs(service, args)

    if command == "review-status":

        return command_review_status(service, args)

    if command == "stats":

        return command_stats(service)

    if command == "check":

        return command_check(service)

    if command == "export":

        return command_export(service, args)

    if command == "report":

        return command_report(service, args)

    raise ValueError(
        f"Unknown command: {command}"
    )


# ============================================================
# 6. MAIN
# ============================================================

def main(argv=None):

    parser = build_parser()

    args = parser.parse_args(argv)

    if not args.command:

        parser.print_help()

        return 0

    try:

        service = get_parameter_service()

        return execute_command(
            service,
            args,
        )

    except (ValueError, TypeError, RuntimeError) as exc:

        print_error(str(exc))

        return 1

    except Exception as exc:

        print_error(
            f"Unexpected error: {type(exc).__name__}: {exc}"
        )

        return 1


# ============================================================
# 7. TEST / ENTRY POINT
# ============================================================

if __name__ == "__main__":

    sys.exit(main())
