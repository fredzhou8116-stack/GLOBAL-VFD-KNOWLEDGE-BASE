
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PROJECT HEALTH CHECKER
# VERSION: V1.1
#
# Functions:
# 1. Check project directories and required files
# 2. Validate JSON database structures
# 3. Check core Python module imports
# 4. Check parameter database integrity
# 5. Run the real data validator
# 6. Inspect security configuration
# 7. Check GitHub Actions and requirements
# 8. Generate a complete health report
#
# SECURITY:
# - Read-only health inspection
# - No production database modification
# - No automatic approval
# - No automatic deletion
# - Manual review required
# - Deletion requires explicit confirmation
# ============================================================

import argparse
import hashlib
import importlib
import json
import re

from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.1"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REPORT_FILE = (
    PROJECT_ROOT
    / "reports"
    / "project_health_report.json"
)

REQUIRED_DIRECTORIES = [
    "database",
    "collectors",
    "processors",
    "tests",
    "manuals",
    "reports",
    ".github",
    ".github/workflows",
]

REQUIRED_FILES = [
    "README.md",
    "config.py",
    "requirements.txt",

    "database/brands.json",
    "database/models.json",
    "database/parameters.json",
    "database/fault_codes.json",
    "database/commissioning.json",
    "database/parameter_mapping.json",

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

CORE_MODULES = [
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
]

SAFETY_SOURCE_FILES = [
    "processors/parameter_quality_checker.py",
    "processors/parameter_review_manager.py",
    "processors/parameter_database_manager.py",
    "processors/parameter_management_api.py",
    "processors/parameter_service.py",
    "processors/parameter_service_acceptance.py",
]

SAFETY_RULES = {
    "production_database_mutation": False,
    "automatic_approval": False,
    "automatic_delete": False,
    "manual_review_required": True,
    "manual_verification_required": True,
    "health_checker_read_only": True,
}


# ============================================================
# 2. BASIC UTILITIES
# ============================================================

def current_time():
    return datetime.now(timezone.utc).isoformat()


def calculate_sha256(file_path):
    file_path = Path(file_path)

    if not file_path.exists() or not file_path.is_file():
        return None

    sha256 = hashlib.sha256()

    try:
        with file_path.open("rb") as file:
            for chunk in iter(
                lambda: file.read(65536),
                b"",
            ):
                sha256.update(chunk)

        return sha256.hexdigest()

    except OSError:
        return None


def load_json_file(file_path):
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(str(file_path))

    with file_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def save_json_file(data, output_file):
    output_file = Path(output_file)

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_file.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2,
        )

    return str(output_file)


def make_check(name, passed, message, details=None):
    passed = bool(passed)

    return {
        "name": name,
        "status": "passed" if passed else "failed",
        "passed": passed,
        "message": str(message),
        "details": details or {},
    }


def read_source_file(relative_path):
    path = PROJECT_ROOT / relative_path

    if not path.exists():
        raise FileNotFoundError(str(path))

    return path.read_text(
        encoding="utf-8"
    )


# ============================================================
# 3. PROJECT DIRECTORY CHECK
# ============================================================

def check_project_directories():
    results = []

    for relative_path in REQUIRED_DIRECTORIES:
        path = PROJECT_ROOT / relative_path

        passed = path.exists() and path.is_dir()

        results.append(
            make_check(
                f"directory:{relative_path}",
                passed,
                (
                    "目录存在"
                    if passed
                    else "目录缺失"
                ),
                {
                    "path": str(path),
                },
            )
        )

    return results


# ============================================================
# 4. REQUIRED FILE CHECK
# ============================================================

def check_required_files():
    results = []

    for relative_path in REQUIRED_FILES:
        path = PROJECT_ROOT / relative_path

        exists = path.exists() and path.is_file()

        non_empty = (
            exists
            and path.stat().st_size > 0
        )

        passed = bool(exists and non_empty)

        if not exists:
            message = "文件不存在"
        elif not non_empty:
            message = "文件为空"
        else:
            message = "文件存在且非空"

        results.append(
            make_check(
                f"file:{relative_path}",
                passed,
                message,
                {
                    "path": str(path),
                    "exists": exists,
                    "size": (
                        path.stat().st_size
                        if exists
                        else 0
                    ),
                    "sha256": (
                        calculate_sha256(path)
                        if exists
                        else None
                    ),
                },
            )
        )

    return results


# ============================================================
# 5. JSON DATABASE VALIDATION
# ============================================================

def validate_database_file(
    database_name,
    relative_path,
):
    path = PROJECT_ROOT / relative_path

    if not path.exists():
        return make_check(
            f"database:{database_name}",
            False,
            "数据库文件不存在",
            {
                "path": str(path),
            },
        )

    try:
        data = load_json_file(path)

    except json.JSONDecodeError as exc:
        return make_check(
            f"database:{database_name}",
            False,
            "JSON 格式错误",
            {
                "error": str(exc),
                "line": exc.lineno,
                "column": exc.colno,
            },
        )

    except Exception as exc:
        return make_check(
            f"database:{database_name}",
            False,
            "数据库读取失败",
            {
                "error": str(exc),
                "error_type": type(exc).__name__,
            },
        )

    if not isinstance(data, dict):
        return make_check(
            f"database:{database_name}",
            False,
            "数据库顶层必须是 JSON 对象",
            {
                "root_type": type(data).__name__,
            },
        )

    required_field = DATABASE_EXPECTED_FIELDS.get(
        database_name,
        "records",
    )

    if required_field not in data:
        return make_check(
            f"database:{database_name}",
            False,
            f"缺少必要字段：{required_field}",
            {
                "required_field": required_field,
                "available_fields": list(data.keys()),
            },
        )

    records = data.get(required_field)

    if not isinstance(records, list):
        return make_check(
            f"database:{database_name}",
            False,
            f"{required_field} 必须是列表",
            {
                "actual_type": type(records).__name__,
            },
        )

    return make_check(
        f"database:{database_name}",
        True,
        "数据库结构正常",
        {
            "path": str(path),
            "record_count": len(records),
            "required_field": required_field,
        },
    )


def check_json_databases():
    results = []

    for database_name, relative_path in DATABASE_FILES.items():
        results.append(
            validate_database_file(
                database_name,
                relative_path,
            )
        )

    return results


# ============================================================
# 6. CORE MODULE IMPORT CHECK
# ============================================================

def check_module_imports():
    results = []

    for module_name in CORE_MODULES:
        try:
            importlib.import_module(module_name)

            results.append(
                make_check(
                    f"module:{module_name}",
                    True,
                    "模块导入成功",
                )
            )

        except Exception as exc:
            results.append(
                make_check(
                    f"module:{module_name}",
                    False,
                    "模块导入失败",
                    {
                        "error": str(exc),
                        "error_type": type(exc).__name__,
                    },
                )
            )

    return results


# ============================================================
# 7. PARAMETER DATABASE INTEGRITY
# ============================================================

def check_parameter_database_integrity():
    try:
        module = importlib.import_module(
            "processors.parameter_database_manager"
        )

        function = getattr(
            module,
            "check_database_integrity",
            None,
        )

        if not callable(function):
            return make_check(
                "parameter_database_integrity",
                False,
                "未找到 check_database_integrity 函数",
            )

        report = function()

        if not isinstance(report, dict):
            return make_check(
                "parameter_database_integrity",
                False,
                "数据库完整性检查返回格式错误",
                {
                    "actual_type": type(report).__name__,
                },
            )

        passed = report.get("passed") is True

        return make_check(
            "parameter_database_integrity",
            passed,
            (
                "正式参数数据库完整性检查通过"
                if passed
                else "正式参数数据库完整性检查未通过"
            ),
            report,
        )

    except Exception as exc:
        return make_check(
            "parameter_database_integrity",
            False,
            "数据库完整性检查执行异常",
            {
                "error": str(exc),
                "error_type": type(exc).__name__,
            },
        )


# ============================================================
# 8. DATA VALIDATOR
# ============================================================

def check_data_validator():
    try:
        module = importlib.import_module(
            "processors.data_validator"
        )

        function = getattr(
            module,
            "run_validation",
            None,
        )

        if not callable(function):
            return make_check(
                "data_validator",
                False,
                "未找到真实的数据校验函数 run_validation",
            )

        result = function()

        passed = result is True

        if isinstance(result, dict):
            passed = (
                result.get("passed") is True
                or result.get("success") is True
            )

        return make_check(
            "data_validator",
            passed,
            (
                "数据库数据校验通过"
                if passed
                else "数据库数据校验未通过"
            ),
            {
                "result": result,
                "function": "run_validation",
            },
        )

    except Exception as exc:
        return make_check(
            "data_validator",
            False,
            "数据校验器执行异常",
            {
                "error": str(exc),
                "error_type": type(exc).__name__,
            },
        )


# ============================================================
# 9. SECURITY CONFIGURATION
# ============================================================

def check_security_configuration():
    results = []

    source_contents = {}

    for relative_path in SAFETY_SOURCE_FILES:
        try:
            source_contents[relative_path] = read_source_file(
                relative_path
            )

        except Exception as exc:
            results.append(
                make_check(
                    f"security:source:{relative_path}",
                    False,
                    "安全源文件缺失或无法读取",
                    {
                        "error": str(exc),
                    },
                )
            )

    combined_source = "\n".join(
        source_contents.values()
    )

    # --------------------------------------------------------
    # 9.1 Automatic approval disabled
    # --------------------------------------------------------

    approval_indicators = [
        r"automatic_approval\s*=\s*False",
        r"automatic_database_import\s*=\s*False",
        r"automatic_approval\s*:\s*False",
    ]

    approval_disabled = any(
        re.search(
            pattern,
            combined_source,
            re.IGNORECASE,
        )
        for pattern in approval_indicators
    )

    results.append(
        make_check(
            "security:automatic_approval_disabled",
            approval_disabled,
            (
                "自动审批已关闭"
                if approval_disabled
                else "未发现自动审批关闭配置"
            ),
        )
    )

    # --------------------------------------------------------
    # 9.2 Manual review required
    # --------------------------------------------------------

    manual_review_required = (
        "manual_review_required" in combined_source
        and re.search(
            r"manual_review_required\s*=\s*True",
            combined_source,
            re.IGNORECASE,
        ) is not None
    )

    results.append(
        make_check(
            "security:manual_review_required",
            manual_review_required,
            (
                "已配置人工审核要求"
                if manual_review_required
                else "未发现有效人工审核要求"
            ),
        )
    )

    # --------------------------------------------------------
    # 9.3 Manual verification required
    # --------------------------------------------------------

    manual_verification_required = (
        "verified_against_official_manual"
        in combined_source
        and "manual_version" in combined_source
    )

    results.append(
        make_check(
            "security:manual_verification_required",
            manual_verification_required,
            (
                "已配置官方手册核实证据"
                if manual_verification_required
                else "未发现完整官方手册核实证据"
            ),
        )
    )

    # --------------------------------------------------------
    # 9.4 Explicit deletion confirmation
    # --------------------------------------------------------

    management_source = source_contents.get(
        "processors/parameter_management_api.py",
        "",
    )

    delete_confirmation_required = (
        re.search(
            r"confirm\s+is\s+not\s+True",
            management_source,
        ) is not None
        and re.search(
            r"DELETE:",
            management_source,
        ) is not None
        and re.search(
            r"confirmation_text",
            management_source,
        ) is not None
    )

    results.append(
        make_check(
            "security:delete_confirmation_required",
            delete_confirmation_required,
            (
                "删除操作具有显式二次确认机制"
                if delete_confirmation_required
                else "未发现完整的删除二次确认机制"
            ),
        )
    )

    # --------------------------------------------------------
    # 9.5 Health checker read-only
    # --------------------------------------------------------

    checker_source_path = Path(__file__).resolve()

    try:
        checker_source = checker_source_path.read_text(
            encoding="utf-8"
        )

        read_only = (
            "save_json_file" in checker_source
            and "run_health_checks" in checker_source
            and "update_parameter(" not in checker_source
            and "delete_parameter(" not in checker_source
            and "import_approved_parameters(" not in checker_source
        )

    except Exception:
        read_only = False

    results.append(
        make_check(
            "security:health_checker_read_only",
            read_only,
            (
                "健康检查器仅执行检查和报告操作"
                if read_only
                else "健康检查器可能包含非只读操作"
            ),
        )
    )

    # --------------------------------------------------------
    # 9.6 Automatic deletion policy
    # --------------------------------------------------------

    results.append(
        make_check(
            "security:automatic_delete_disabled",
            (
                SAFETY_RULES["automatic_delete"] is False
                and delete_confirmation_required
            ),
            (
                "禁止自动删除，删除必须经过显式二次确认"
                if (
                    SAFETY_RULES["automatic_delete"] is False
                    and delete_confirmation_required
                )
                else "自动删除安全规则未通过"
            ),
        )
    )

    return results


# ============================================================
# 10. GITHUB ACTIONS CHECK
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
            "github_actions",
            False,
            "auto_test.yml 不存在",
        )

    try:
        content = workflow_path.read_text(
            encoding="utf-8"
        )

    except Exception as exc:
        return make_check(
            "github_actions",
            False,
            "无法读取 GitHub Actions 配置",
            {
                "error": str(exc),
            },
        )

    required_indicators = [
        "actions/checkout",
        "actions/setup-python",
        "requirements.txt",
        "unittest",
    ]

    missing = [
        item
        for item in required_indicators
        if item not in content
    ]

    passed = len(missing) == 0

    return make_check(
        "github_actions",
        passed,
        (
            "GitHub Actions 自动测试配置正常"
            if passed
            else "GitHub Actions 配置不完整"
        ),
        {
            "missing_indicators": missing,
        },
    )


# ============================================================
# 11. REQUIREMENTS CHECK
# ============================================================

def check_requirements():
    path = PROJECT_ROOT / "requirements.txt"

    if not path.exists():
        return make_check(
            "requirements",
            False,
            "requirements.txt 不存在",
        )

    try:
        lines = path.read_text(
            encoding="utf-8"
        ).splitlines()

        packages = [
            line.strip()
            for line in lines
            if line.strip()
            and not line.strip().startswith("#")
        ]

        passed = len(packages) > 0

        return make_check(
            "requirements",
            passed,
            (
                "依赖配置正常"
                if passed
                else "requirements.txt 没有有效依赖"
            ),
            {
                "package_count": len(packages),
                "packages": packages,
            },
        )

    except Exception as exc:
        return make_check(
            "requirements",
            False,
            "依赖文件读取失败",
            {
                "error": str(exc),
            },
        )


# ============================================================
# 12. HEALTH CHECK REPORT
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
        check_module_imports()
    )

    checks.append(
        check_parameter_database_integrity()
    )

    checks.append(
        check_data_validator()
    )

    checks.extend(
        check_security_configuration()
    )

    checks.append(
        check_github_actions()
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

    health_rate = (
        round(passed / total * 100, 2)
        if total
        else 0
    )

    success = (
        total > 0
        and failed == 0
    )

    return {
        "project": PROJECT_NAME,
        "version": VERSION,
        "check_time": current_time(),

        "summary": {
            "total_checks": total,
            "passed": passed,
            "failed": failed,
            "health_rate": health_rate,
            "success": success,
        },

        "security": dict(SAFETY_RULES),

        "checks": checks,
    }


# ============================================================
# 13. REPORT GENERATION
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
            else REPORT_FILE
        )

        report_file = str(target)

        report["report_file"] = report_file

        save_json_file(
            report,
            target,
        )

    else:
        report["report_file"] = None

    return report


# ============================================================
# 14. REPORT DISPLAY
# ============================================================

def display_report(report):
    summary = report.get(
        "summary",
        {},
    )

    success = summary.get(
        "success",
        False,
    )

    print("=" * 60)
    print(PROJECT_NAME)
    print("PROJECT HEALTH CHECKER", VERSION)
    print("=" * 60)

    print(
        "PROJECT STATUS:",
        "HEALTHY" if success else "NEEDS ATTENTION",
    )

    print(
        "TOTAL CHECKS:",
        summary.get("total_checks", 0),
    )

    print(
        "PASSED:",
        summary.get("passed", 0),
    )

    print(
        "FAILED:",
        summary.get("failed", 0),
    )

    print(
        "HEALTH RATE:",
        str(summary.get("health_rate", 0)) + "%",
    )

    print("-" * 60)

    for item in report.get("checks", []):
        status = (
            "PASS"
            if item.get("passed")
            else "FAIL"
        )

        print(
            f"[{status}] "
            f"{item.get('name')}: "
            f"{item.get('message')}"
        )

    print("-" * 60)
    print("SECURITY MODE: READ ONLY")
    print("PRODUCTION DATABASE MUTATION: DISABLED")
    print("AUTOMATIC APPROVAL: DISABLED")
    print("AUTOMATIC DELETE: DISABLED")
    print("=" * 60)

    if report.get("report_file"):
        print(
            "REPORT FILE:",
            report["report_file"],
        )


# ============================================================
# 15. COMMAND LINE
# ============================================================

def build_parser():
    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PROJECT HEALTH CHECKER V1.1"
        )
    )

    parser.add_argument(
        "--output",
        help="健康检查报告输出路径",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 格式输出报告",
    )

    parser.add_argument(
        "--no-save",
        action="store_true",
        help="不保存报告文件",
    )

    return parser


def main(argv=None):
    parser = build_parser()

    args = parser.parse_args(argv)

    report = generate_health_report(
        output_file=args.output,
        save_report=not args.no_save,
    )

    if args.json:
        print(
            json.dumps(
                report,
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        display_report(report)

    return (
        0
        if report["summary"]["success"]
        else 1
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    raise SystemExit(main())

