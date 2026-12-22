
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER SERVICE INTEGRATION
# VERSION: V1.0
#
# Functions:
# 1. Verify real module connections
# 2. Verify query API and management API
# 3. Verify database consistency
# 4. Verify parameter search and detail
# 5. Verify statistics and integrity
# 6. Verify report generation
# 7. Verify security configuration
#
# Security:
# - Read-only by default
# - No automatic approval
# - No production database mutation
# - No automatic deletion
# ============================================================

import argparse
import json
import sys

from datetime import datetime, timezone
from pathlib import Path
from importlib import import_module


PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.0"
MODULE_NAME = "PARAMETER SERVICE INTEGRATION"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REPORT_DIR = PROJECT_ROOT / "reports" / "integration"

DEFAULT_REPORT_FILE = (
    REPORT_DIR / "parameter_service_integration.json"
)


# ============================================================
# 1. BASIC UTILITIES
# ============================================================

def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


def ensure_directory():

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )


def load_json(path):

    file_path = Path(path)

    if not file_path.exists():

        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    with file_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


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
            default=str,
        )

    return str(output_path)


# ============================================================
# 2. MODULE LOADER
# ============================================================

def load_module(module_name):

    if str(PROJECT_ROOT) not in sys.path:

        sys.path.insert(
            0,
            str(PROJECT_ROOT),
        )

    return import_module(
        f"processors.{module_name}"
    )


# ============================================================
# 3. DATABASE PATH CHECK
# ============================================================

def get_database_path():

    return (
        PROJECT_ROOT
        / "database"
        / "parameters.json"
    )


def check_database_file():

    database_path = get_database_path()

    result = {
        "name": "database_file",
        "passed": False,
        "path": str(database_path),
        "exists": database_path.exists(),
        "errors": [],
    }

    if not database_path.exists():

        result["errors"].append(
            "Parameter database file does not exist."
        )

        return result

    try:

        data = load_json(database_path)

        if not isinstance(data, dict):

            raise ValueError(
                "Database root must be a JSON object."
            )

        if not isinstance(
            data.get("records"),
            list,
        ):

            raise ValueError(
                "Database records must be a list."
            )

        result["record_count"] = len(
            data["records"]
        )

        result["passed"] = True

    except Exception as exc:

        result["errors"].append(
            str(exc)
        )

    return result


# ============================================================
# 4. SERVICE LOADING CHECK
# ============================================================

def check_service_loading():

    result = {
        "name": "service_loading",
        "passed": False,
        "errors": [],
    }

    try:

        service_module = load_module(
            "parameter_service"
        )

        service = service_module.get_service()

        if service is None:

            raise RuntimeError(
                "Parameter service instance is None."
            )

        result["passed"] = True

        result["service_class"] = (
            service.__class__.__name__
        )

        result["service_info"] = (
            service.get_service_info()
        )

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 5. QUERY API CHECK
# ============================================================

def check_query_api():

    result = {
        "name": "query_api",
        "passed": False,
        "errors": [],
    }

    try:

        query_api = load_module(
            "parameter_query_api"
        )

        statistics = (
            query_api.get_database_statistics()
        )

        if not isinstance(statistics, dict):

            raise TypeError(
                "Query API statistics must be a dictionary."
            )

        integrity = (
            query_api.get_database_integrity()
        )

        if not isinstance(integrity, dict):

            raise TypeError(
                "Query API integrity result must be a dictionary."
            )

        result["statistics"] = statistics

        result["integrity"] = integrity

        result["passed"] = True

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 6. MANAGEMENT API CHECK
# ============================================================

def check_management_api():

    result = {
        "name": "management_api",
        "passed": False,
        "errors": [],
    }

    try:

        management_api = load_module(
            "parameter_management_api"
        )

        statistics = (
            management_api.get_database_statistics()
        )

        if not isinstance(statistics, dict):

            raise TypeError(
                "Management API statistics must be a dictionary."
            )

        integrity = (
            management_api.get_database_integrity()
        )

        if not isinstance(integrity, dict):

            raise TypeError(
                "Management API integrity result must be a dictionary."
            )

        result["statistics"] = statistics

        result["integrity"] = integrity

        result["passed"] = True

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 7. DATABASE MANAGER CHECK
# ============================================================

def check_database_manager():

    result = {
        "name": "database_manager",
        "passed": False,
        "errors": [],
    }

    try:

        manager_module = load_module(
            "parameter_database_manager"
        )

        database = manager_module.load_database()

        if not isinstance(database, dict):

            raise TypeError(
                "Database manager must return a dictionary."
            )

        records = database.get("records")

        if not isinstance(records, list):

            raise TypeError(
                "Database records must be a list."
            )

        result["record_count"] = len(records)

        result["passed"] = True

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 8. DATABASE CONSISTENCY CHECK
# ============================================================

def check_database_consistency():

    result = {
        "name": "database_consistency",
        "passed": False,
        "errors": [],
    }

    try:

        query_api = load_module(
            "parameter_query_api"
        )

        management_api = load_module(
            "parameter_management_api"
        )

        manager_module = load_module(
            "parameter_database_manager"
        )

        query_stats = (
            query_api.get_database_statistics()
        )

        management_stats = (
            management_api.get_database_statistics()
        )

        database = manager_module.load_database()

        actual_count = len(
            database.get("records", [])
        )

        result["query_statistics"] = query_stats

        result["management_statistics"] = management_stats

        result["actual_record_count"] = actual_count

        query_count = query_stats.get(
            "total_parameters"
        )

        management_count = management_stats.get(
            "total_parameters"
        )

        if query_count is not None:

            if query_count != actual_count:

                result["errors"].append(
                    "Query API record count does not match database."
                )

        if management_count is not None:

            if management_count != actual_count:

                result["errors"].append(
                    "Management API record count does not match database."
                )

        result["passed"] = (
            len(result["errors"]) == 0
        )

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 9. SEARCH AND DETAIL INTEGRATION CHECK
# ============================================================

def check_search_integration():

    result = {
        "name": "search_integration",
        "passed": False,
        "errors": [],
    }

    try:

        service_module = load_module(
            "parameter_service"
        )

        service = service_module.get_service()

        records = service.search_parameters(
            limit=5
        )

        if not isinstance(records, list):

            raise TypeError(
                "Search result must be a list."
            )

        result["search_result_count"] = len(records)

        if records:

            first_record = records[0]

            brand = first_record.get("brand")
            series = first_record.get("series")
            model = first_record.get("model")
            parameter_code = first_record.get(
                "parameter_code"
            )

            if all([
                brand,
                series,
                model,
                parameter_code,
            ]):

                detail = service.get_parameter_detail(
                    brand=brand,
                    series=series,
                    model=model,
                    parameter_code=parameter_code,
                )

                result["detail_lookup_performed"] = True

                if detail is None:

                    raise ValueError(
                        "Search result cannot be retrieved by exact detail query."
                    )

                result["detail_lookup_passed"] = True

            else:

                result["detail_lookup_performed"] = False

                result["warnings"] = [
                    "First search record lacks complete identity fields."
                ]

        result["passed"] = True

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 10. SECURITY CONFIGURATION CHECK
# ============================================================

def check_security_configuration():

    result = {
        "name": "security_configuration",
        "passed": False,
        "errors": [],
    }

    try:

        service_module = load_module(
            "parameter_service"
        )

        service = service_module.get_service()

        info = service.get_service_info()

        required_rules = {
            "automatic_approval": False,
            "direct_database_write": False,
            "manual_review_required": True,
            "delete_confirmation_required": True,
        }

        for key, expected in required_rules.items():

            actual = info.get(key)

            if actual is not expected:

                result["errors"].append(
                    f"Security rule mismatch: {key}"
                )

        result["security_configuration"] = info

        result["passed"] = (
            len(result["errors"]) == 0
        )

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 11. REPORT GENERATION CHECK
# ============================================================

def check_report_generation():

    result = {
        "name": "report_generation",
        "passed": False,
        "errors": [],
    }

    try:

        service_module = load_module(
            "parameter_service"
        )

        service = service_module.get_service()

        report = service.generate_service_report()

        if not isinstance(report, dict):

            raise TypeError(
                "Service report must be a dictionary."
            )

        required_sections = [
            "service",
            "database",
            "management",
            "security",
        ]

        for section in required_sections:

            if section not in report:

                result["errors"].append(
                    f"Missing report section: {section}"
                )

        result["report_sections"] = list(
            report.keys()
        )

        result["passed"] = (
            len(result["errors"]) == 0
        )

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 12. RUN ALL INTEGRATION CHECKS
# ============================================================

def run_integration_checks():

    checks = [
        check_database_file,
        check_service_loading,
        check_query_api,
        check_management_api,
        check_database_manager,
        check_database_consistency,
        check_search_integration,
        check_security_configuration,
        check_report_generation,
    ]

    results = []

    for check in checks:

        results.append(
            check()
        )

    passed_count = sum(
        1
        for item in results
        if item["passed"]
    )

    failed_count = len(results) - passed_count

    report = {
        "project": PROJECT_NAME,
        "module": MODULE_NAME,
        "version": VERSION,
        "integration_time": current_time(),

        "summary": {
            "total_checks": len(results),
            "passed": passed_count,
            "failed": failed_count,
            "success": failed_count == 0,
        },

        "security": {
            "read_only": True,
            "automatic_approval": False,
            "production_database_mutation": False,
            "automatic_delete": False,
        },

        "checks": results,
    }

    return report


# ============================================================
# 13. REPORT EXPORT
# ============================================================

def generate_integration_report(
    output_file=None,
):

    report = run_integration_checks()

    if output_file is None:

        output_file = DEFAULT_REPORT_FILE

    # 统一处理输出路径
    report_path = str(
        Path(output_file)
    )

    # 先将报告路径写入报告数据
    # 确保返回数据和保存文件内容完全一致
    report["report_file"] = report_path

    # 再保存完整报告
    save_json(
        report,
        report_path,
    )

    return report


# ============================================================
# 14. DISPLAY
# ============================================================

def display_report(report):

    print("=" * 65)

    print(PROJECT_NAME)

    print(MODULE_NAME)

    print(f"Version: {VERSION}")

    print("=" * 65)

    summary = report.get(
        "summary",
        {},
    )

    print(
        f"Total checks: {summary.get('total_checks', 0)}"
    )

    print(
        f"Passed: {summary.get('passed', 0)}"
    )

    print(
        f"Failed: {summary.get('failed', 0)}"
    )

    print("-" * 65)

    for item in report.get("checks", []):

        status = (
            "PASS"
            if item.get("passed")
            else "FAIL"
        )

        print(
            f"[{status}] {item.get('name')}"
        )

        for error in item.get("errors", []):

            print(
                f"  ERROR: {error}"
            )

        for warning in item.get("warnings", []):

            print(
                f"  WARNING: {warning}"
            )

    print("=" * 65)

    print(
        "INTEGRATION SUCCESS"
        if summary.get("success")
        else "INTEGRATION FAILED"
    )

    print("=" * 65)


# ============================================================
# 15. COMMAND LINE
# ============================================================

def build_parser():

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER SERVICE INTEGRATION V1.0"
        )
    )

    parser.add_argument(
        "--output",
        help="Custom integration report output path",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Print full JSON report",
    )

    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not save integration report",
    )

    return parser


def main(argv=None):

    parser = build_parser()

    args = parser.parse_args(argv)

    try:

        if args.no_save:

            report = run_integration_checks()

        else:

            report = generate_integration_report(
                output_file=args.output
            )

        if args.json:

            print(
                json.dumps(
                    report,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            )

        else:

            display_report(report)

        if not report["summary"]["success"]:

            return 1

        return 0

    except Exception as exc:

        print(
            f"[ERROR] {type(exc).__name__}: {exc}"
        )

        return 1


# ============================================================
# 16. ENTRY POINT
# ============================================================

if __name__ == "__main__":

    sys.exit(main())


