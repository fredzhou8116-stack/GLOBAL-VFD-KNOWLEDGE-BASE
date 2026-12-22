
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PROJECT HEALTH CHECKER
# VERSION: V1.2
#
# V1.2 FEATURES:
# 1. Project directory and file checks
# 2. JSON database structure checks
# 3. Python syntax checks
# 4. Core module import checks
# 5. Critical module interface checks
# 6. Parameter database integrity checks
# 7. Data validator execution checks
# 8. Processor and test coverage checks
# 9. Security configuration checks
# 10. GitHub Actions workflow checks
# 11. Dependency configuration checks
# 12. Consistent JSON health reports
#
# SAFETY:
# - Production database inspection is read-only
# - No automatic parameter approval
# - No automatic parameter deletion
# - No production parameter modification
# - Manual review remains mandatory
# ============================================================

import argparse
import ast
import hashlib
import importlib
import json
import re
import sys

from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
MODULE_NAME = "PROJECT HEALTH CHECKER"
VERSION = "V1.2"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_DIR = PROJECT_ROOT / "database"
PROCESSORS_DIR = PROJECT_ROOT / "processors"
COLLECTORS_DIR = PROJECT_ROOT / "collectors"
TESTS_DIR = PROJECT_ROOT / "tests"
REPORTS_DIR = PROJECT_ROOT / "reports"

DEFAULT_REPORT_FILE = (
    REPORTS_DIR / "project_health_report.json"
)


# ============================================================
# 2. REQUIRED FILES
# ============================================================

REQUIRED_FILES = [
    "README.md",
    "config.py",
    "requirements.txt",
    "main.py",

    "database/brands.json",
    "database/models.json",
    "database/parameters.json",
    "database/fault_codes.json",
    "database/commissioning.json",
    "database/parameter_mapping.json",

    "collectors/__init__.py",
    "collectors/official_sources.py",
    "collectors/pdf_downloader.py",
    "collectors/document_parser.py",
    "collectors/parameter_extractor.py",

    "processors/data_validator.py",
    "processors/parameter_quality_checker.py",
    "processors/parameter_review_manager.py",
    "processors/parameter_database_manager.py",
    "processors/parameter_query_api.py",
    "processors/parameter_management_api.py",
    "processors/parameter_service.py",
    "processors/parameter_service_cli.py",
    "processors/parameter_service_integration.py",
    "processors/parameter_service_acceptance.py",
    "processors/project_health_checker.py",

    "tests/test_validator.py",
    "tests/test_parameter_extractor.py",
    "tests/test_parameter_quality_checker.py",
    "tests/test_parameter_review_manager.py",
    "tests/test_parameter_database_manager.py",
    "tests/test_parameter_query_api.py",
    "tests/test_parameter_management_api.py",
    "tests/test_parameter_service.py",
    "tests/test_parameter_service_cli.py",
    "tests/test_parameter_service_integration.py",
    "tests/test_parameter_service_acceptance.py",
    "tests/test_project_health_checker.py",

    ".github/workflows/auto_test.yml",
    ".github/workflows/project_health_check.yml",
]


# ============================================================
# 3. REQUIRED DIRECTORIES
# ============================================================

REQUIRED_DIRECTORIES = [
    "database",
    "collectors",
    "processors",
    "tests",
    "manuals",
    "reports",
    ".github/workflows",
]


# ============================================================
# 4. DATABASE CONFIGURATION
# ============================================================

DATABASE_FILES = {
    "brands": "database/brands.json",
    "models": "database/models.json",
    "parameters": "database/parameters.json",
    "fault_codes": "database/fault_codes.json",
    "commissioning": "database/commissioning.json",
    "parameter_mapping": "database/parameter_mapping.json",
}

DATABASE_EXPECTED_FIELDS = {
    "brands": "records",
    "models": "records",
    "parameters": "records",
    "fault_codes": "records",
    "commissioning": "records",
    "parameter_mapping": "records",
}


# ============================================================
# 5. CORE PYTHON MODULES
# ============================================================

CORE_MODULES = [
    "config",

    "collectors.official_sources",
    "collectors.pdf_downloader",
    "collectors.document_parser",
    "collectors.parameter_extractor",

    "processors.data_validator",
    "processors.parameter_quality_checker",
    "processors.parameter_review_manager",
    "processors.parameter_database_manager",
    "processors.parameter_query_api",
    "processors.parameter_management_api",
    "processors.parameter_service",
    "processors.parameter_service_cli",
    "processors.parameter_service_integration",
    "processors.parameter_service_acceptance",
    "processors.project_health_checker",
]


# ============================================================
# 6. CRITICAL MODULE INTERFACES
# ============================================================

MODULE_INTERFACES = {
    "collectors.official_sources": [
        "get_brand_source",
        "get_all_brands",
        "create_collection_task",
        "validate_sources",
    ],

    "collectors.pdf_downloader": [
        "discover_pdf_links",
        "download_pdf",
        "collect_brand",
    ],

    "collectors.document_parser": [
        "parse_pdf",
        "parse_directory",
    ],

    "collectors.parameter_extractor": [
        "extract_parameter_candidates",
        "extract_table_candidates",
        "extract_from_parsed_document",
    ],

    "processors.data_validator": [
        "run_validation",
    ],

    "processors.parameter_quality_checker": [
        "check_parameter_record",
        "audit_parameters",
        "audit_file",
    ],

    "processors.parameter_review_manager": [
        "build_review_queue",
        "review_parameter",
        "get_approved_records",
        "export_approved_parameters",
    ],

    "processors.parameter_database_manager": [
        "load_database",
        "search_parameters",
        "update_parameter",
        "delete_parameter",
        "check_database_integrity",
    ],

    "processors.parameter_query_api": [
        "search_parameters",
        "get_parameter_detail",
        "get_database_statistics",
        "get_database_integrity",
    ],

    "processors.parameter_management_api": [
        "update_parameter",
        "delete_parameter",
        "get_operation_logs",
        "get_parameter_change_history",
    ],

    "processors.parameter_service": [
        "get_service",
        "reset_service",
    ],

    "processors.parameter_service_cli": [
        "main",
    ],

    "processors.parameter_service_integration": [
        "run_integration_checks",
        "generate_integration_report",
    ],

    "processors.parameter_service_acceptance": [
        "run_acceptance_tests",
        "generate_acceptance_report",
    ],

    "processors.project_health_checker": [
        "run_health_checks",
        "generate_health_report",
    ],
}


# ============================================================
# 7. MODULE AND TEST COVERAGE
# ============================================================

MODULE_TEST_PAIRS = {
    "processors.data_validator":
        "tests/test_validator.py",

    "processors.parameter_quality_checker":
        "tests/test_parameter_quality_checker.py",

    "processors.parameter_review_manager":
        "tests/test_parameter_review_manager.py",

    "processors.parameter_database_manager":
        "tests/test_parameter_database_manager.py",

    "processors.parameter_query_api":
        "tests/test_parameter_query_api.py",

    "processors.parameter_management_api":
        "tests/test_parameter_management_api.py",

    "processors.parameter_service":
        "tests/test_parameter_service.py",

    "processors.parameter_service_cli":
        "tests/test_parameter_service_cli.py",

    "processors.parameter_service_integration":
        "tests/test_parameter_service_integration.py",

    "processors.parameter_service_acceptance":
        "tests/test_parameter_service_acceptance.py",

    "processors.project_health_checker":
        "tests/test_project_health_checker.py",

    "collectors.parameter_extractor":
        "tests/test_parameter_extractor.py",
}


# ============================================================
# 8. SECURITY CONFIGURATION
# ============================================================

SAFETY_RULES = {
    "production_database_mutation": False,
    "automatic_approval": False,
    "automatic_delete": False,
    "manual_review_required": True,
    "manual_delete_confirmation_required": True,
}

SAFETY_SOURCE_FILES = [
    "processors/parameter_quality_checker.py",
    "processors/parameter_review_manager.py",
    "processors/parameter_database_manager.py",
    "processors/parameter_management_api.py",
    "processors/parameter_service.py",
    "processors/parameter_service_acceptance.py",
]


# ============================================================
# 9. BASIC UTILITIES
# ============================================================

def current_time():
    return datetime.now(timezone.utc).isoformat()


def calculate_sha256(file_path):
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        return None

    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def load_json_file(file_path):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"JSON file does not exist: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def save_json_file(data, output_file):
    path = Path(output_file)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4,
        )

    return str(path)


def make_check(
    name,
    passed,
    message,
    details=None,
):
    return {
        "name": name,
        "status": "passed" if passed else "failed",
        "passed": bool(passed),
        "message": str(message),
        "details": details or {},
    }


def ensure_project_root():
    root_string = str(PROJECT_ROOT)

    if root_string not in sys.path:
        sys.path.insert(0, root_string)


# ============================================================
# CHECK 1: PROJECT DIRECTORIES
# ============================================================

def check_project_directories():
    results = []

    for directory in REQUIRED_DIRECTORIES:
        path = PROJECT_ROOT / directory

        passed = (
            path.exists()
            and path.is_dir()
        )

        results.append(
            make_check(
                name=f"directory:{directory}",
                passed=passed,
                message=(
                    "Directory exists"
                    if passed
                    else "Directory is missing"
                ),
                details={
                    "path": str(path),
                },
            )
        )

    return results


# ============================================================
# CHECK 2: REQUIRED FILES
# ============================================================

def check_required_files():
    results = []

    for relative_path in REQUIRED_FILES:
        path = PROJECT_ROOT / relative_path

        exists = (
            path.exists()
            and path.is_file()
        )

        try:
            size = path.stat().st_size if exists else 0
        except OSError:
            size = 0

        passed = exists and size > 0

        results.append(
            make_check(
                name=f"file:{relative_path}",
                passed=passed,
                message=(
                    "File exists and is not empty"
                    if passed
                    else "File is missing or empty"
                ),
                details={
                    "path": str(path),
                    "exists": exists,
                    "size": size,
                },
            )
        )

    return results


# ============================================================
# CHECK 3: JSON DATABASE VALIDATION
# ============================================================

def validate_database_file(
    database_name,
    relative_path,
):
    path = PROJECT_ROOT / relative_path

    if not path.exists():
        return make_check(
            name=f"database:{database_name}",
            passed=False,
            message="Database file does not exist",
        )

    try:
        data = load_json_file(path)

    except json.JSONDecodeError as error:
        return make_check(
            name=f"database:{database_name}",
            passed=False,
            message="Invalid JSON format",
            details={
                "error": str(error),
                "line": error.lineno,
                "column": error.colno,
            },
        )

    except Exception as error:
        return make_check(
            name=f"database:{database_name}",
            passed=False,
            message="Failed to read database",
            details={
                "error": str(error),
            },
        )

    if not isinstance(data, dict):
        return make_check(
            name=f"database:{database_name}",
            passed=False,
            message="Database root must be a JSON object",
        )

    required_field = DATABASE_EXPECTED_FIELDS.get(
        database_name
    )

    if not required_field:
        return make_check(
            name=f"database:{database_name}",
            passed=False,
            message="Database field configuration is missing",
        )

    if required_field not in data:
        return make_check(
            name=f"database:{database_name}",
            passed=False,
            message="Required database field is missing",
            details={
                "required_field": required_field,
                "available_fields": list(data.keys()),
            },
        )

    records = data.get(required_field)

    if not isinstance(records, list):
        return make_check(
            name=f"database:{database_name}",
            passed=False,
            message="Database records field must be a list",
            details={
                "field": required_field,
                "actual_type": type(records).__name__,
            },
        )

    invalid_records = [
        index
        for index, record in enumerate(records)
        if not isinstance(record, dict)
    ]

    passed = len(invalid_records) == 0

    return make_check(
        name=f"database:{database_name}",
        passed=passed,
        message=(
            "JSON database structure is valid"
            if passed
            else "Database contains non-object records"
        ),
        details={
            "file": relative_path,
            "record_field": required_field,
            "record_count": len(records),
            "invalid_record_indexes": invalid_records,
            "sha256": calculate_sha256(path),
        },
    )


def check_json_databases():
    results = []

    for database_name, relative_path in (
        DATABASE_FILES.items()
    ):
        results.append(
            validate_database_file(
                database_name,
                relative_path,
            )
        )

    return results


# ============================================================
# CHECK 4: PYTHON SOURCE SYNTAX
# ============================================================

def check_python_syntax():
    results = []

    excluded_directories = {
        ".git",
        "__pycache__",
        ".venv",
        "venv",
    }

    python_files = []

    for path in PROJECT_ROOT.rglob("*.py"):
        relative_parts = path.relative_to(
            PROJECT_ROOT
        ).parts

        if any(
            part in excluded_directories
            for part in relative_parts
        ):
            continue

        python_files.append(path)

    if not python_files:
        return [
            make_check(
                name="python_syntax",
                passed=False,
                message="No Python files found",
            )
        ]

    for path in sorted(python_files):
        relative_path = str(
            path.relative_to(PROJECT_ROOT)
        )

        try:
            source = path.read_text(
                encoding="utf-8"
            )

            compile(
                source,
                str(path),
                "exec",
            )

            results.append(
                make_check(
                    name=f"syntax:{relative_path}",
                    passed=True,
                    message="Python syntax is valid",
                )
            )

        except Exception as error:
            results.append(
                make_check(
                    name=f"syntax:{relative_path}",
                    passed=False,
                    message="Python syntax check failed",
                    details={
                        "error_type": type(error).__name__,
                        "error": str(error),
                    },
                )
            )

    return results


# ============================================================
# CHECK 5: CORE MODULE IMPORTS
# ============================================================

def check_module_imports():
    results = []

    ensure_project_root()

    for module_name in CORE_MODULES:
        try:
            importlib.import_module(module_name)

            results.append(
                make_check(
                    name=f"module:{module_name}",
                    passed=True,
                    message="Module imported successfully",
                )
            )

        except Exception as error:
            results.append(
                make_check(
                    name=f"module:{module_name}",
                    passed=False,
                    message="Module import failed",
                    details={
                        "error_type": type(error).__name__,
                        "error": str(error),
                    },
                )
            )

    return results


# ============================================================
# CHECK 6: CRITICAL MODULE INTERFACES
# ============================================================

def check_module_interfaces():
    results = []

    ensure_project_root()

    for module_name, expected_functions in (
        MODULE_INTERFACES.items()
    ):
        try:
            module = importlib.import_module(
                module_name
            )

            missing_functions = [
                function_name
                for function_name in expected_functions
                if not callable(
                    getattr(module, function_name, None)
                )
            ]

            passed = len(missing_functions) == 0

            results.append(
                make_check(
                    name=f"interface:{module_name}",
                    passed=passed,
                    message=(
                        "Critical module interfaces are available"
                        if passed
                        else "One or more required functions are missing"
                    ),
                    details={
                        "expected_functions": expected_functions,
                        "missing_functions": missing_functions,
                    },
                )
            )

        except Exception as error:
            results.append(
                make_check(
                    name=f"interface:{module_name}",
                    passed=False,
                    message="Module interface inspection failed",
                    details={
                        "error_type": type(error).__name__,
                        "error": str(error),
                    },
                )
            )

    return results


# ============================================================
# CHECK 7: PARAMETER DATABASE INTEGRITY
# ============================================================

def check_parameter_database_integrity():
    ensure_project_root()

    try:
        module = importlib.import_module(
            "processors.parameter_database_manager"
        )

        if not callable(
            getattr(module, "check_database_integrity", None)
        ):
            return make_check(
                name="parameter_database_integrity",
                passed=False,
                message="Database integrity function is missing",
            )

        result = module.check_database_integrity()

        if not isinstance(result, dict):
            return make_check(
                name="parameter_database_integrity",
                passed=False,
                message="Unexpected integrity report format",
                details={
                    "result_type": type(result).__name__,
                },
            )

        passed = result.get("passed") is True

        return make_check(
            name="parameter_database_integrity",
            passed=passed,
            message=(
                "Parameter database integrity check passed"
                if passed
                else "Parameter database integrity check failed"
            ),
            details=result,
        )

    except Exception as error:
        return make_check(
            name="parameter_database_integrity",
            passed=False,
            message="Parameter database integrity check error",
            details={
                "error_type": type(error).__name__,
                "error": str(error),
            },
        )


# ============================================================
# CHECK 8: ACTUAL DATA VALIDATOR INTERFACE
# ============================================================

def check_data_validator():
    ensure_project_root()

    try:
        module = importlib.import_module(
            "processors.data_validator"
        )

        if not callable(
            getattr(module, "run_validation", None)
        ):
            return make_check(
                name="data_validator",
                passed=False,
                message="run_validation function was not found",
            )

        result = module.run_validation()

        passed = result is True

        details = {
            "function": "run_validation",
            "result": result,
            "result_type": type(result).__name__,
        }

        for attribute in [
            "ERRORS",
            "WARNINGS",
            "CHECKED_FILES",
            "TOTAL_RECORDS",
        ]:
            if hasattr(module, attribute):
                value = getattr(module, attribute)

                if attribute in [
                    "ERRORS",
                    "WARNINGS",
                ]:
                    details[
                        attribute.lower() + "_count"
                    ] = len(value)

                else:
                    details[
                        attribute.lower()
                    ] = value

        return make_check(
            name="data_validator",
            passed=passed,
            message=(
                "Data validator executed successfully"
                if passed
                else "Data validator reported validation errors"
            ),
            details=details,
        )

    except Exception as error:
        return make_check(
            name="data_validator",
            passed=False,
            message="Data validator execution failed",
            details={
                "error_type": type(error).__name__,
                "error": str(error),
            },
        )


# ============================================================
# CHECK 9: MODULE AND TEST COVERAGE
# ============================================================

def check_test_coverage():
    results = []

    for module_name, test_file in (
        MODULE_TEST_PAIRS.items()
    ):
        module_path = (
            PROJECT_ROOT
            / (module_name.replace(".", "/") + ".py")
        )

        test_path = PROJECT_ROOT / test_file

        module_exists = (
            module_path.exists()
            and module_path.is_file()
        )

        test_exists = (
            test_path.exists()
            and test_path.is_file()
            and test_path.stat().st_size > 0
        )

        passed = (
            module_exists
            and test_exists
        )

        results.append(
            make_check(
                name=f"test_coverage:{module_name}",
                passed=passed,
                message=(
                    "Module and corresponding test file exist"
                    if passed
                    else "Module or corresponding test file is missing"
                ),
                details={
                    "module_file": str(module_path),
                    "module_exists": module_exists,
                    "test_file": test_file,
                    "test_exists": test_exists,
                },
            )
        )

    return results


# ============================================================
# CHECK 10: SECURITY SOURCE FILES
# ============================================================

def load_security_sources():
    contents = {}
    results = []

    for relative_path in SAFETY_SOURCE_FILES:
        path = PROJECT_ROOT / relative_path

        if not path.exists():
            results.append(
                make_check(
                    name=f"security_source:{relative_path}",
                    passed=False,
                    message="Security source file is missing",
                )
            )
            continue

        try:
            contents[relative_path] = (
                path.read_text(encoding="utf-8")
            )

            results.append(
                make_check(
                    name=f"security_source:{relative_path}",
                    passed=True,
                    message="Security source file is readable",
                )
            )

        except Exception as error:
            results.append(
                make_check(
                    name=f"security_source:{relative_path}",
                    passed=False,
                    message="Failed to read security source file",
                    details={
                        "error": str(error),
                    },
                )
            )

    return contents, results


# ============================================================
# CHECK 11: SECURITY CONFIGURATION
# ============================================================

def check_security_configuration():
    source_contents, results = load_security_sources()

    combined_source = "\n".join(
        source_contents.values()
    )

    # Automatic approval must remain disabled.
    approval_patterns = [
        r"automatic_approval\s*=\s*False",
        r"automatic_database_import\s*=\s*False",
        r"automatic_approval\s*:\s*False",
        r"automatic_database_import\s*:\s*False",
    ]

    approval_disabled = any(
        re.search(
            pattern,
            combined_source,
            flags=re.IGNORECASE,
        )
        for pattern in approval_patterns
    )

    results.append(
        make_check(
            name="security:automatic_approval_disabled",
            passed=approval_disabled,
            message=(
                "Automatic approval is disabled"
                if approval_disabled
                else "Automatic approval safeguard not found"
            ),
        )
    )

    # Manual review must remain required.
    manual_review_patterns = [
        r"manual_review_required\s*=\s*True",
        r"manual_verification_required\s*=\s*True",
        r"manual_review_required\s*:\s*True",
        r"manual_verification_required\s*:\s*True",
    ]

    manual_review_required = any(
        re.search(
            pattern,
            combined_source,
            flags=re.IGNORECASE,
        )
        for pattern in manual_review_patterns
    )

    results.append(
        make_check(
            name="security:manual_review_required",
            passed=manual_review_required,
            message=(
                "Manual review requirement found"
                if manual_review_required
                else "Manual review safeguard not found"
            ),
        )
    )

    # Deletion must require explicit human confirmation.
    management_path = (
        PROJECT_ROOT
        / "processors"
        / "parameter_management_api.py"
    )

    deletion_guard_passed = False
    deletion_guard_details = {}

    if management_path.exists():
        try:
            management_source = management_path.read_text(
                encoding="utf-8"
            )

            has_confirm_argument = bool(
                re.search(
                    r"confirm\s*is\s*not\s*True|"
                    r"confirm\s*!=\s*True|"
                    r"confirm\s*==\s*False",
                    management_source,
                    flags=re.IGNORECASE,
                )
            )

            has_confirmation_text = (
                "confirmation_text" in management_source
            )

            has_delete_prefix = (
                "DELETE:" in management_source
            )

            deletion_guard_passed = (
                has_confirm_argument
                and has_confirmation_text
                and has_delete_prefix
            )

            deletion_guard_details = {
                "confirm_argument_guard": has_confirm_argument,
                "confirmation_text_guard": has_confirmation_text,
                "delete_prefix_guard": has_delete_prefix,
            }

        except Exception as error:
            deletion_guard_details = {
                "error": str(error),
            }

    results.append(
        make_check(
            name="security:automatic_delete_disabled",
            passed=deletion_guard_passed,
            message=(
                "Deletion requires explicit manual confirmation"
                if deletion_guard_passed
                else "Manual deletion confirmation safeguard not verified"
            ),
            details=deletion_guard_details,
        )
    )

    # Health checker must not call database management operations.
    checker_path = Path(__file__)

    try:
        checker_source = checker_path.read_text(
            encoding="utf-8"
        )

        syntax_tree = ast.parse(checker_source)

        forbidden_calls = {
            "delete_parameter",
            "update_parameter",
            "import_approved_parameters",
            "review_parameter",
            "save_database",
        }

        dangerous_calls = []

        for node in ast.walk(syntax_tree):
            if not isinstance(node, ast.Call):
                continue

            function = node.func

            if isinstance(function, ast.Name):
                function_name = function.id

            elif isinstance(function, ast.Attribute):
                function_name = function.attr

            else:
                continue

            if function_name in forbidden_calls:
                dangerous_calls.append(
                    function_name
                )

        dangerous_calls = sorted(
            set(dangerous_calls)
        )

        results.append(
            make_check(
                name="security:health_checker_read_only",
                passed=not dangerous_calls,
                message=(
                    "Health checker contains no direct database management calls"
                    if not dangerous_calls
                    else "Potential database management call detected"
                ),
                details={
                    "detected_calls": dangerous_calls,
                },
            )
        )

    except Exception as error:
        results.append(
            make_check(
                name="security:health_checker_read_only",
                passed=False,
                message="Unable to inspect health checker source",
                details={
                    "error": str(error),
                },
            )
        )

    # Confirm the declared security policy.
    policy_passed = (
        SAFETY_RULES["production_database_mutation"] is False
        and SAFETY_RULES["automatic_approval"] is False
        and SAFETY_RULES["automatic_delete"] is False
        and SAFETY_RULES["manual_review_required"] is True
        and SAFETY_RULES[
            "manual_delete_confirmation_required"
        ] is True
    )

    results.append(
        make_check(
            name="security:declared_safety_policy",
            passed=policy_passed,
            message=(
                "Declared security policy is valid"
                if policy_passed
                else "Declared security policy is invalid"
            ),
            details=SAFETY_RULES,
        )
    )

    return results


# ============================================================
# CHECK 12: GITHUB ACTIONS
# ============================================================

def check_github_actions():
    workflow_path = (
        PROJECT_ROOT
        / ".github"
        / "workflows"
        / "auto_test.yml"
    )

    if not workflow_path.exists():
        return make_check(
            name="github_actions",
            passed=False,
            message="GitHub Actions workflow is missing",
        )

    try:
        content = workflow_path.read_text(
            encoding="utf-8"
        )

        has_python = (
            "python" in content.lower()
        )

        has_unittest = (
            "unittest" in content.lower()
        )

        has_install = (
            "pip install" in content.lower()
        )

        passed = (
            has_python
            and has_unittest
            and has_install
        )

        return make_check(
            name="github_actions",
            passed=passed,
            message=(
                "GitHub Actions workflow configuration is valid"
                if passed
                else "GitHub Actions workflow configuration is incomplete"
            ),
            details={
                "python_configuration": has_python,
                "unittest_configuration": has_unittest,
                "dependency_installation": has_install,
            },
        )

    except Exception as error:
        return make_check(
            name="github_actions",
            passed=False,
            message="Failed to inspect GitHub Actions workflow",
            details={
                "error": str(error),
            },
        )


# ============================================================
# CHECK 13: PROJECT HEALTH WORKFLOW
# ============================================================

def check_health_workflow():
    workflow_path = (
        PROJECT_ROOT
        / ".github"
        / "workflows"
        / "project_health_check.yml"
    )

    if not workflow_path.exists():
        return make_check(
            name="project_health_workflow",
            passed=False,
            message="Project health workflow is missing",
        )

    try:
        content = workflow_path.read_text(
            encoding="utf-8"
        )

        required_items = {
            "python": "setup-python" in content,
            "unit_tests": "unittest" in content,
            "health_checker": "project_health_checker.py" in content,
            "artifact_upload": "upload-artifact" in content,
        }

        passed = all(
            required_items.values()
        )

        return make_check(
            name="project_health_workflow",
            passed=passed,
            message=(
                "Project health workflow configuration is valid"
                if passed
                else "Project health workflow configuration is incomplete"
            ),
            details=required_items,
        )

    except Exception as error:
        return make_check(
            name="project_health_workflow",
            passed=False,
            message="Failed to inspect project health workflow",
            details={
                "error": str(error),
            },
        )


# ============================================================
# CHECK 14: REQUIREMENTS
# ============================================================

def check_requirements():
    path = PROJECT_ROOT / "requirements.txt"

    if not path.exists():
        return make_check(
            name="requirements",
            passed=False,
            message="requirements.txt is missing",
        )

    try:
        content = path.read_text(
            encoding="utf-8"
        )

        packages = [
            line.strip()
            for line in content.splitlines()
            if line.strip()
            and not line.strip().startswith("#")
        ]

        passed = len(packages) > 0

        return make_check(
            name="requirements",
            passed=passed,
            message=(
                "Dependency list is available"
                if passed
                else "Dependency list is empty"
            ),
            details={
                "package_count": len(packages),
                "packages": packages,
            },
        )

    except Exception as error:
        return make_check(
            name="requirements",
            passed=False,
            message="Failed to read requirements.txt",
            details={
                "error": str(error),
            },
        )


# ============================================================
# 15. RUN ALL HEALTH CHECKS
# ============================================================

def run_health_checks():
    checks = []

    checks.extend(
        check_project_directories()
    )

    checks.extend(
        check_required_files()
    )

    checks.extend(
        check_json_databases()
    )

    checks.extend(
        check_python_syntax()
    )

    checks.extend(
        check_module_imports()
    )

    checks.extend(
        check_module_interfaces()
    )

    checks.append(
        check_parameter_database_integrity()
    )

    checks.append(
        check_data_validator()
    )

    checks.extend(
        check_test_coverage()
    )

    checks.extend(
        check_security_configuration()
    )

    checks.append(
        check_github_actions()
    )

    checks.append(
        check_health_workflow()
    )

    checks.append(
        check_requirements()
    )

    total = len(checks)

    passed = sum(
        1
        for item in checks
        if item["passed"]
    )

    failed = total - passed

    success = failed == 0

    return {
        "project": PROJECT_NAME,
        "module": MODULE_NAME,
        "version": VERSION,
        "check_time": current_time(),

        "project_root": str(PROJECT_ROOT),

        "summary": {
            "total_checks": total,
            "passed": passed,
            "failed": failed,
            "success": success,
            "health_rate": round(
                passed / total * 100,
                2,
            ) if total else 0,
        },

        "security": {
            "production_database_mutation": False,
            "automatic_approval": False,
            "automatic_delete": False,
            "manual_review_required": True,
            "manual_delete_confirmation_required": True,
            "inspection_mode": "read_only",
        },

        "checks": checks,
    }


# ============================================================
# 16. GENERATE HEALTH REPORT
# ============================================================

def generate_health_report(
    output_file=None,
    save_report=True,
):
    report = run_health_checks()

    report_file = None

    if save_report:
        target = (
            Path(output_file)
            if output_file
            else DEFAULT_REPORT_FILE
        )

        report_file = str(target)

    report["report_file"] = report_file

    if save_report:
        save_json_file(
            report,
            report_file,
        )

    return report


# ============================================================
# 17. DISPLAY REPORT
# ============================================================

def display_report(report):
    print()
    print("=" * 70)
    print("GLOBAL VFD KNOWLEDGE BASE")
    print("PROJECT HEALTH CHECK REPORT")
    print("=" * 70)

    print(
        f"Version: {report.get('version')}"
    )

    print(
        f"Check time: {report.get('check_time')}"
    )

    summary = report.get("summary", {})

    print("-" * 70)

    print(
        f"Total checks : {summary.get('total_checks', 0)}"
    )

    print(
        f"Passed       : {summary.get('passed', 0)}"
    )

    print(
        f"Failed       : {summary.get('failed', 0)}"
    )

    print(
        f"Health rate  : {summary.get('health_rate', 0)}%"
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

        if not item.get("passed"):
            print(
                f"       {item.get('message')}"
            )

            details = item.get("details", {})

            if details:
                print(
                    f"       Details: {details}"
                )

    print("-" * 70)

    if summary.get("success"):
        print("PROJECT STATUS: HEALTHY")
    else:
        print("PROJECT STATUS: ATTENTION REQUIRED")

    print(
        "Production database mutation: DISABLED"
    )

    print(
        "Automatic parameter approval: DISABLED"
    )

    print(
        "Automatic parameter deletion: DISABLED"
    )

    print(
        "Manual review: REQUIRED"
    )

    print(
        "Inspection mode: READ ONLY"
    )

    print("=" * 70)

    if report.get("report_file"):
        print(
            f"Report saved: {report['report_file']}"
        )

    print()


# ============================================================
# 18. COMMAND LINE
# ============================================================

def build_parser():
    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PROJECT HEALTH CHECKER V1.2"
        )
    )

    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Custom JSON report output path",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Print complete JSON report",
    )

    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not save health report",
    )

    return parser


# ============================================================
# 19. MAIN
# ============================================================

def main(argv=None):
    parser = build_parser()

    args = parser.parse_args(argv)

    report = generate_health_report(
        output_file=args.output,
        save_report=not args.no_save,
    )

    display_report(report)

    if args.json:
        print(
            json.dumps(
                report,
                ensure_ascii=False,
                indent=4,
            )
        )

    return (
        0
        if report["summary"]["success"]
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())

