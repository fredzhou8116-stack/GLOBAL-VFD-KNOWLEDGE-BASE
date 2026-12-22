
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER SERVICE ACCEPTANCE TEST
# VERSION: V1.0
#
# Functions:
# 1. Verify real parameter service initialization
# 2. Verify temporary database isolation
# 3. Verify parameter search and exact detail
# 4. Verify parameter update and change history
# 5. Verify protected field restrictions
# 6. Verify deletion confirmation
# 7. Verify operation logs
# 8. Verify approval security configuration
# 9. Verify database integrity
# 10. Verify service report generation
# 11. Verify production files remain unchanged
#
# SECURITY:
# - All business tests use a temporary database
# - Production database is never intentionally modified
# - No automatic approval
# - No production parameter deletion
# - No automatic import into production database
# - Original module paths are restored after testing
# ============================================================

import argparse
import hashlib
import importlib
import json
import sys
import tempfile

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path


PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.0"
MODULE_NAME = "PARAMETER SERVICE ACCEPTANCE TEST"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REPORT_DIR = (
    PROJECT_ROOT
    / "reports"
    / "acceptance"
)

DEFAULT_REPORT_FILE = (
    REPORT_DIR
    / "parameter_service_acceptance.json"
)


# ============================================================
# 1. BASIC UTILITIES
# ============================================================

def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


def save_json(data, output_file):

    output_path = Path(output_file)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = output_path.with_suffix(
        output_path.suffix + ".tmp"
    )

    with temporary_path.open(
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

    temporary_path.replace(
        output_path
    )

    return str(output_path)


def load_json(path):

    path = Path(path)

    if not path.exists():

        raise FileNotFoundError(
            f"File not found: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


def file_sha256(path):

    path = Path(path)

    if not path.exists():

        return None

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):

            digest.update(chunk)

    return digest.hexdigest()


def normalize_records(value):

    if isinstance(value, list):

        return value

    if isinstance(value, dict):

        for key in [
            "records",
            "logs",
            "results",
        ]:

            records = value.get(key)

            if isinstance(records, list):

                return records

    return []


# ============================================================
# 2. MODULE LOADER
# ============================================================

def load_project_modules():

    if str(PROJECT_ROOT) not in sys.path:

        sys.path.insert(
            0,
            str(PROJECT_ROOT),
        )

    module_names = [
        "parameter_database_manager",
        "parameter_review_manager",
        "parameter_query_api",
        "parameter_management_api",
        "parameter_service",
    ]

    modules = {}

    for name in module_names:

        modules[name] = importlib.import_module(
            f"processors.{name}"
        )

    return modules


# ============================================================
# 3. PRODUCTION FILE SNAPSHOT
# ============================================================

def snapshot_production_files(modules):

    snapshot = {}

    for module_name, module in modules.items():

        for name, value in vars(module).items():

            if not isinstance(value, Path):

                continue

            if not value.is_file():

                continue

            try:

                resolved = value.resolve()

                if not resolved.is_relative_to(
                    PROJECT_ROOT.resolve()
                ):

                    continue

            except Exception:

                continue

            snapshot[str(resolved)] = (
                file_sha256(resolved)
            )

    return snapshot


def compare_production_snapshots(before):

    changes = []

    for path, old_hash in before.items():

        current_hash = file_sha256(path)

        if current_hash != old_hash:

            changes.append({
                "path": path,
                "before": old_hash,
                "after": current_hash,
            })

    return {
        "passed": len(changes) == 0,
        "checked_files": len(before),
        "changed_files": changes,
    }


# ============================================================
# 4. TEMPORARY PATH REDIRECTOR
# ============================================================

class TemporaryPathRedirector:
    """
    Redirect module-level Path constants to a temporary
    test directory.

    Original values are restored after testing.
    """

    def __init__(
        self,
        modules,
        temporary_root,
    ):

        self.modules = modules

        self.temporary_root = Path(
            temporary_root
        )

        self.original_values = []

    def redirect(self):

        database_dir = (
            self.temporary_root
            / "database"
        )

        report_dir = (
            self.temporary_root
            / "reports"
        )

        database_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        report_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        for module in self.modules.values():

            for name, value in list(
                vars(module).items()
            ):

                if not isinstance(value, Path):

                    continue

                original = value

                if name == "PROJECT_ROOT":

                    replacement = (
                        self.temporary_root
                    )

                elif name == "DATABASE_DIR":

                    replacement = database_dir

                elif name == "REPORT_DIR":

                    replacement = report_dir

                elif name == "PARAMETER_FILE":

                    replacement = (
                        database_dir
                        / "parameters.json"
                    )

                elif name == "REVIEW_FILE":

                    replacement = (
                        report_dir
                        / "parameter_review_records.json"
                    )

                elif (
                    name.endswith("_FILE")
                    or name.endswith("_PATH")
                    or "REPORT" in name
                    or "LOG" in name
                    or "EXPORT" in name
                    or "CANDIDATE" in name
                ):

                    if original.parent.name.lower() == "database":

                        replacement_parent = database_dir

                    else:

                        replacement_parent = report_dir

                    replacement = (
                        replacement_parent
                        / original.name
                    )

                else:

                    continue

                self.original_values.append(
                    (
                        module,
                        name,
                        original,
                    )
                )

                setattr(
                    module,
                    name,
                    replacement,
                )

    def restore(self):

        for module, name, original in reversed(
            self.original_values
        ):

            setattr(
                module,
                name,
                original,
            )

        self.original_values.clear()


# ============================================================
# 5. ACCEPTANCE TEST CONTEXT
# ============================================================

class AcceptanceContext:

    def __init__(self, modules):

        self.modules = modules

        self.manager = modules[
            "parameter_database_manager"
        ]

        self.review_manager = modules[
            "parameter_review_manager"
        ]

        self.query_api = modules[
            "parameter_query_api"
        ]

        self.management_api = modules[
            "parameter_management_api"
        ]

        self.service_module = modules[
            "parameter_service"
        ]

        self.service = None

        self.test_record = None

        self.database_record_id = None

    def initialize(self):

        reset_service = getattr(
            self.service_module,
            "reset_service",
            None,
        )

        if callable(reset_service):

            reset_service()

        self.service = (
            self.service_module.get_service()
        )

        if self.service is None:

            raise RuntimeError(
                "Parameter service initialization failed."
            )

    def create_test_record(self):

        document_hash = (
            "a" * 64
        )

        review_time = current_time()

        record = {

            "brand": "TEST_BRAND",

            "series": "TEST_SERIES",

            "model": "TEST_MODEL_001",

            "parameter_code": "P00.01",

            "parameter_name": "Test parameter",

            "parameter_range": "0-100",

            "default_value": "50",

            "unit": "%",

            "description": "Acceptance test parameter",

            "source": {

                "document_sha256": document_hash,

                "page_number": 1,

                "source_url": (
                    "https://example.com/test-manual.pdf"
                ),

                "manual_version": "TEST-V1.0",

            },

            "review_status": "approved",

            "approved": True,

            "last_review": {

                "reviewer": "acceptance_test",

                "reviewed_at": review_time,

                "review_notes": (
                    "Temporary acceptance test record."
                ),

                "evidence": {

                    "verified_against_official_manual": True,

                    "source_url": (
                        "https://example.com/test-manual.pdf"
                    ),

                    "manual_version": "TEST-V1.0",

                    "page_number": 1,

                    "document_sha256": document_hash,

                },

            },

            "review_history": [],

            "database_status": "active",

        }

        errors = (
            self.manager.validate_parameter_record(
                record
            )
        )

        if errors:

            raise ValueError(
                "Test record validation failed: "
                + "; ".join(errors)
            )

        record["database_record_id"] = (
            self.manager.calculate_record_id(
                record
            )
        )

        record["database_created_at"] = review_time

        record["database_updated_at"] = review_time

        database = self.manager.empty_database()

        database["records"] = [
            deepcopy(record)
        ]

        self.manager.save_database(
            database
        )

        self.test_record = record

        self.database_record_id = (
            record["database_record_id"]
        )

        return record


# ============================================================
# 6. ACCEPTANCE CHECK RUNNER
# ============================================================

def execute_check(
    name,
    function,
):

    result = {
        "name": name,
        "passed": False,
        "errors": [],
        "details": {},
    }

    try:

        details = function()

        if isinstance(details, dict):

            result["details"] = details

        result["passed"] = True

    except Exception as exc:

        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )

    return result


# ============================================================
# 7. SERVICE INITIALIZATION CHECK
# ============================================================

def check_service_initialization(context):

    service = context.service

    if service is None:

        raise RuntimeError(
            "Service instance is missing."
        )

    info = service.get_service_info()

    if not isinstance(info, dict):

        raise TypeError(
            "Service information must be a dictionary."
        )

    return {
        "service_class": service.__class__.__name__,
        "service_info": info,
    }


# ============================================================
# 8. TEMPORARY DATABASE CHECK
# ============================================================

def check_temporary_database(context):

    database = context.manager.load_database()

    records = database.get("records")

    if not isinstance(records, list):

        raise TypeError(
            "Temporary database records must be a list."
        )

    if len(records) != 1:

        raise AssertionError(
            "Temporary database should contain exactly one test record."
        )

    if (
        records[0].get("database_record_id")
        != context.database_record_id
    ):

        raise AssertionError(
            "Temporary test record identity mismatch."
        )

    return {
        "record_count": len(records),
        "database_record_id": (
            context.database_record_id
        ),
    }


# ============================================================
# 9. PARAMETER SEARCH CHECK
# ============================================================

def check_parameter_search(context):

    records = context.service.search_parameters(
        brand="TEST_BRAND",
        series="TEST_SERIES",
        model="TEST_MODEL_001",
        parameter_code="P00.01",
        limit=10,
    )

    if not isinstance(records, list):

        raise TypeError(
            "Search result must be a list."
        )

    if len(records) != 1:

        raise AssertionError(
            "Expected exactly one matching test record."
        )

    return {
        "search_result_count": len(records),
        "parameter_code": records[0].get(
            "parameter_code"
        ),
    }


# ============================================================
# 10. EXACT DETAIL CHECK
# ============================================================

def check_parameter_detail(context):

    detail = context.service.get_parameter_detail(
        brand="TEST_BRAND",
        series="TEST_SERIES",
        model="TEST_MODEL_001",
        parameter_code="P00.01",
    )

    if detail is None:

        raise AssertionError(
            "Exact parameter detail lookup returned None."
        )

    if (
        detail.get("database_record_id")
        != context.database_record_id
    ):

        raise AssertionError(
            "Detail lookup returned an unexpected record."
        )

    return {
        "brand": detail.get("brand"),
        "series": detail.get("series"),
        "model": detail.get("model"),
        "parameter_code": detail.get(
            "parameter_code"
        ),
    }


# ============================================================
# 11. PARAMETER UPDATE CHECK
# ============================================================

def check_parameter_update(context):

    updated = context.service.update_parameter(
        database_record_id=context.database_record_id,

        updates={
            "description": (
                "Updated by acceptance test."
            ),
        },

        operator="acceptance_test",

        update_notes=(
            "Verify temporary database update."
        ),
    )

    if not isinstance(updated, dict):

        raise TypeError(
            "Update result must be a dictionary."
        )

    if (
        updated.get("description")
        != "Updated by acceptance test."
    ):

        raise AssertionError(
            "Parameter description was not updated."
        )

    history = updated.get(
        "database_change_history",
        [],
    )

    if not isinstance(history, list) or not history:

        raise AssertionError(
            "Parameter change history was not recorded."
        )

    latest = history[-1]

    if latest.get("reviewer") != "acceptance_test":

        raise AssertionError(
            "Update operator was not recorded correctly."
        )

    return {
        "updated": True,
        "history_count": len(history),
        "updated_fields": latest.get(
            "updated_fields",
            [],
        ),
    }


# ============================================================
# 12. PROTECTED FIELD CHECK
# ============================================================

def check_protected_field_restrictions(context):

    rejected = False

    error_message = None

    try:

        context.service.update_parameter(
            database_record_id=context.database_record_id,

            updates={
                "approved": False,
            },

            operator="acceptance_test",

            update_notes=(
                "This operation must be rejected."
            ),
        )

    except (ValueError, PermissionError) as exc:

        rejected = True

        error_message = str(exc)

    if not rejected:

        raise AssertionError(
            "Protected field update was not rejected."
        )

    record = context.manager.load_database()[
        "records"
    ][0]

    if record.get("approved") is not True:

        raise AssertionError(
            "Protected approval status was unexpectedly changed."
        )

    return {
        "protected_field": "approved",
        "rejected": True,
        "error": error_message,
    }


# ============================================================
# 13. DELETE CONFIRMATION CHECK
# ============================================================

def check_delete_confirmation(context):

    rejected = False

    error_message = None

    try:

        context.service.delete_parameter(
            database_record_id=context.database_record_id,

            operator="acceptance_test",

            delete_notes=(
                "Negative deletion confirmation test."
            ),

            confirm=False,

            confirmation_text="",
        )

    except (ValueError, PermissionError) as exc:

        rejected = True

        error_message = str(exc)

    if not rejected:

        raise AssertionError(
            "Deletion without confirmation was not rejected."
        )

    database = context.manager.load_database()

    if len(database["records"]) != 1:

        raise AssertionError(
            "Test record was unexpectedly deleted."
        )

    return {
        "unconfirmed_delete_rejected": True,
        "record_preserved": True,
        "error": error_message,
    }


# ============================================================
# 14. OPERATION LOG CHECK
# ============================================================

def check_operation_logs(context):

    logs = context.service.get_operation_logs(
        database_record_id=context.database_record_id,
        limit=50,
    )

    records = normalize_records(logs)

    if not records:

        raise AssertionError(
            "No operation logs were returned."
        )

    update_logs = []

    for item in records:

        if not isinstance(item, dict):

            continue

        action = str(
            item.get("action", "")
        ).lower()

        if "update" in action:

            update_logs.append(item)

    if not update_logs:

        raise AssertionError(
            "Parameter update operation was not recorded in logs."
        )

    return {
        "total_logs": len(records),
        "update_log_count": len(update_logs),
    }


# ============================================================
# 15. APPROVAL SECURITY CHECK
# ============================================================

def check_approval_security(context):

    info = context.service.get_service_info()

    required_rules = {

        "automatic_approval": False,

        "manual_review_required": True,

    }

    errors = []

    for key, expected in required_rules.items():

        actual = info.get(key)

        if actual is not expected:

            errors.append(
                f"Security rule mismatch: {key}"
            )

    required_evidence = getattr(
        context.review_manager,
        "REQUIRED_EVIDENCE_FIELDS",
        [],
    )

    if not isinstance(
        required_evidence,
        (list, tuple, set),
    ):

        errors.append(
            "Review evidence configuration is invalid."
        )

    else:

        for field in [
            "source_url",
            "manual_version",
        ]:

            if field not in required_evidence:

                errors.append(
                    f"Missing required review evidence field: {field}"
                )

    if not callable(
        getattr(
            context.review_manager,
            "validate_approval_evidence",
            None,
        )
    ):

        errors.append(
            "Approval evidence validator is unavailable."
        )

    if not callable(
        getattr(
            context.review_manager,
            "review_parameter",
            None,
        )
    ):

        errors.append(
            "Manual review function is unavailable."
        )

    if errors:

        raise AssertionError(
            "; ".join(errors)
        )

    return {
        "automatic_approval": False,
        "manual_review_required": True,
        "required_evidence_fields": list(
            required_evidence
        ),
        "approval_validator_available": True,
    }


# ============================================================
# 16. DATABASE INTEGRITY CHECK
# ============================================================

def check_database_integrity(context):

    result = context.service.get_database_integrity()

    if not isinstance(result, dict):

        raise TypeError(
            "Database integrity result must be a dictionary."
        )

    if result.get("passed") is False:

        raise AssertionError(
            "Database integrity check failed."
        )

    if result.get("success") is False:

        raise AssertionError(
            "Database integrity check reported failure."
        )

    errors = result.get("errors", [])

    if errors:

        raise AssertionError(
            f"Database integrity errors: {errors}"
        )

    return {
        "integrity_result": result,
    }


# ============================================================
# 17. SERVICE REPORT CHECK
# ============================================================

def check_service_report(context):

    report = context.service.generate_service_report()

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

    missing = [
        section
        for section in required_sections
        if section not in report
    ]

    if missing:

        raise AssertionError(
            "Missing service report sections: "
            + ", ".join(missing)
        )

    return {
        "report_sections": list(
            report.keys()
        ),
    }


# ============================================================
# 18. CONFIRMED DELETE CHECK
# ============================================================

def check_confirmed_delete(context):

    confirmation_text = (
        "DELETE:"
        + context.database_record_id
    )

    result = context.service.delete_parameter(
        database_record_id=context.database_record_id,

        operator="acceptance_test",

        delete_notes=(
            "Confirmed deletion of temporary acceptance test record."
        ),

        confirm=True,

        confirmation_text=confirmation_text,
    )

    if not isinstance(result, dict):

        raise TypeError(
            "Delete result must be a dictionary."
        )

    if result.get("deleted") is not True:

        raise AssertionError(
            "Confirmed deletion did not succeed."
        )

    database = context.manager.load_database()

    if database.get("records"):

        raise AssertionError(
            "Temporary database still contains the deleted test record."
        )

    return {
        "deleted": True,
        "temporary_database_record_count": 0,
        "confirmation_required": True,
    }


# ============================================================
# 19. POST-DELETE OPERATION LOG CHECK
# ============================================================

def check_delete_operation_logs(context):

    logs = context.service.get_operation_logs(
        database_record_id=context.database_record_id,
        limit=50,
    )

    records = normalize_records(logs)

    delete_logs = []

    for item in records:

        if not isinstance(item, dict):

            continue

        action = str(
            item.get("action", "")
        ).lower()

        if "delete" in action:

            delete_logs.append(item)

    if not delete_logs:

        raise AssertionError(
            "Confirmed deletion was not recorded in operation logs."
        )

    return {
        "delete_log_count": len(delete_logs),
    }


# ============================================================
# 20. RUN ACCEPTANCE TESTS
# ============================================================

def run_acceptance_tests():

    results = []

    production_snapshot = {}

    modules = None

    redirector = None

    temporary_root = None

    try:

        modules = load_project_modules()

        production_snapshot = (
            snapshot_production_files(
                modules
            )
        )

        with tempfile.TemporaryDirectory(
            prefix="vfd_acceptance_"
        ) as temp_dir:

            temporary_root = Path(temp_dir)

            redirector = TemporaryPathRedirector(
                modules,
                temporary_root,
            )

            redirector.redirect()

            context = AcceptanceContext(
                modules
            )

            context.initialize()

            context.create_test_record()

            checks = [

                (
                    "service_initialization",
                    lambda: check_service_initialization(
                        context
                    ),
                ),

                (
                    "temporary_database_isolation",
                    lambda: check_temporary_database(
                        context
                    ),
                ),

                (
                    "parameter_search",
                    lambda: check_parameter_search(
                        context
                    ),
                ),

                (
                    "exact_parameter_detail",
                    lambda: check_parameter_detail(
                        context
                    ),
                ),

                (
                    "parameter_update",
                    lambda: check_parameter_update(
                        context
                    ),
                ),

                (
                    "protected_field_restrictions",
                    lambda: check_protected_field_restrictions(
                        context
                    ),
                ),

                (
                    "delete_confirmation",
                    lambda: check_delete_confirmation(
                        context
                    ),
                ),

                (
                    "operation_logs",
                    lambda: check_operation_logs(
                        context
                    ),
                ),

                (
                    "approval_security",
                    lambda: check_approval_security(
                        context
                    ),
                ),

                (
                    "database_integrity",
                    lambda: check_database_integrity(
                        context
                    ),
                ),

                (
                    "service_report",
                    lambda: check_service_report(
                        context
                    ),
                ),

                (
                    "confirmed_delete",
                    lambda: check_confirmed_delete(
                        context
                    ),
                ),

                (
                    "delete_operation_logs",
                    lambda: check_delete_operation_logs(
                        context
                    ),
                ),

            ]

            for name, function in checks:

                results.append(
                    execute_check(
                        name,
                        function,
                    )
                )

            reset_service = getattr(
                context.service_module,
                "reset_service",
                None,
            )

            if callable(reset_service):

                reset_service()

    except Exception as exc:

        results.append({

            "name": "acceptance_initialization",

            "passed": False,

            "errors": [
                f"{type(exc).__name__}: {exc}"
            ],

            "details": {},

        })

    finally:

        if redirector is not None:

            redirector.restore()

        if modules is not None:

            service_module = modules.get(
                "parameter_service"
            )

            if service_module is not None:

                reset_service = getattr(
                    service_module,
                    "reset_service",
                    None,
                )

                if callable(reset_service):

                    reset_service()

    # Verify production files after restoration.

    if modules is not None:

        try:

            production_result = (
                compare_production_snapshots(
                    production_snapshot
                )
            )

            results.append({

                "name": "production_files_unchanged",

                "passed": production_result["passed"],

                "errors": (
                    []
                    if production_result["passed"]
                    else [
                        "Production files changed during acceptance testing."
                    ]
                ),

                "details": production_result,

            })

        except Exception as exc:

            results.append({

                "name": "production_files_unchanged",

                "passed": False,

                "errors": [
                    f"{type(exc).__name__}: {exc}"
                ],

                "details": {},

            })

    passed_count = sum(
        1
        for item in results
        if item["passed"]
    )

    failed_count = (
        len(results) - passed_count
    )

    return {

        "project": PROJECT_NAME,

        "module": MODULE_NAME,

        "version": VERSION,

        "acceptance_time": current_time(),

        "summary": {

            "total_checks": len(results),

            "passed": passed_count,

            "failed": failed_count,

            "success": failed_count == 0,

        },

        "security": {

            "temporary_database_only": True,

            "production_database_mutation": False,

            "automatic_approval": False,

            "automatic_delete": False,

            "production_file_integrity_checked": True,

        },

        "checks": results,

    }


# ============================================================
# 21. REPORT EXPORT
# ============================================================

def generate_acceptance_report(
    output_file=None,
):

    report = run_acceptance_tests()

    if output_file is None:

        output_file = DEFAULT_REPORT_FILE

    report_path = str(
        Path(output_file)
    )

    report["report_file"] = report_path

    save_json(
        report,
        report_path,
    )

    return report


# ============================================================
# 22. DISPLAY REPORT
# ============================================================

def display_report(report):

    print("=" * 70)

    print(PROJECT_NAME)

    print(MODULE_NAME)

    print(f"Version: {VERSION}")

    print("=" * 70)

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

    print("-" * 70)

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

    print("-" * 70)

    print(
        "ACCEPTANCE SUCCESS"
        if summary.get("success")
        else "ACCEPTANCE FAILED"
    )

    print("=" * 70)


# ============================================================
# 23. COMMAND LINE
# ============================================================

def build_parser():

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER SERVICE ACCEPTANCE TEST V1.0"
        )
    )

    parser.add_argument(
        "--output",
        help="Custom acceptance report output path",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Print full JSON report",
    )

    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not save acceptance report",
    )

    return parser


def main(argv=None):

    parser = build_parser()

    args = parser.parse_args(argv)

    try:

        if args.no_save:

            report = run_acceptance_tests()

        else:

            report = generate_acceptance_report(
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
# 24. ENTRY POINT
# ============================================================

if __name__ == "__main__":

    sys.exit(main())
