
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# MAIN PROGRAM
# VERSION: V1.0
#
# Main functions:
# 1. Unified project entry
# 2. Parameter quality audit
# 3. Human review management
# 4. Approved parameter export
# 5. Official database import
# 6. Database search / statistics / integrity check
# 7. Workflow reports and logging
#
# SECURITY:
# - No automatic approval
# - No unreviewed database import
# - No automatic document downloads
# - Human review is mandatory
# ============================================================

import argparse
import json
import logging
import sys

from pathlib import Path
from datetime import datetime, timezone


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "1.0"

REPORT_DIR = PROJECT_ROOT / "reports"
LOG_DIR = REPORT_DIR / "logs"

CANDIDATE_FILE = REPORT_DIR / "parameter_candidates.json"

MAIN_REPORT_FILE = REPORT_DIR / "main_workflow_report.json"
LOG_FILE = LOG_DIR / "main.log"


# ============================================================
# DIRECTORY AND LOGGING
# ============================================================

def current_time():
    return datetime.now(timezone.utc).isoformat()


def ensure_directories():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def setup_logging():
    ensure_directories()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(
                LOG_FILE,
                encoding="utf-8"
            ),
            logging.StreamHandler(sys.stdout)
        ],
        force=True
    )


# ============================================================
# OUTPUT UTILITIES
# ============================================================

def print_json(data):
    print(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            default=str
        )
    )


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = path.with_suffix(
        path.suffix + ".tmp"
    )

    with temporary_path.open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2,
            default=str
        )

    temporary_path.replace(path)


def load_json(path):
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(
            f"找不到文件: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


# ============================================================
# MODULE LOADING
# ============================================================

def load_project_modules():

    try:
        from processors import parameter_quality_checker
        from processors import parameter_review_manager
        from processors import parameter_database_manager

    except Exception as exc:
        raise RuntimeError(
            "项目管理模块加载失败，请检查 processors 目录及 "
            f"__init__.py 文件: {exc}"
        ) from exc

    return {
        "quality": parameter_quality_checker,
        "review": parameter_review_manager,
        "database": parameter_database_manager
    }


# ============================================================
# PROJECT STATUS
# ============================================================

def project_status():

    modules = load_project_modules()

    status = {
        "project": PROJECT_NAME,
        "version": VERSION,
        "checked_at": current_time(),
        "modules": {},
        "files": {},
        "security": {
            "automatic_approval": False,
            "manual_review_required": True,
            "unreviewed_database_import": False
        }
    }

    for name, module in modules.items():
        status["modules"][name] = {
            "loaded": module is not None
        }

    important_files = [
        PROJECT_ROOT / "config.py",
        PROJECT_ROOT / "requirements.txt",
        PROJECT_ROOT / "database" / "brands.json",
        PROJECT_ROOT / "database" / "models.json",
        PROJECT_ROOT / "database" / "parameters.json",
        PROJECT_ROOT / "database" / "fault_codes.json",
        PROJECT_ROOT / "database" / "commissioning.json",
        PROJECT_ROOT / "database" / "parameter_mapping.json"
    ]

    for path in important_files:
        status["files"][str(path.relative_to(PROJECT_ROOT))] = (
            path.exists()
        )

    return status


# ============================================================
# PARAMETER QUALITY AUDIT
# ============================================================

def run_quality_audit(
    input_file=None,
    output_file=None
):

    modules = load_project_modules()
    quality = modules["quality"]

    input_path = Path(
        input_file or CANDIDATE_FILE
    )

    if not input_path.exists():
        raise FileNotFoundError(
            f"参数候选文件不存在: {input_path}"
        )

    output_path = Path(
        output_file
        or REPORT_DIR / "parameter_quality_report.json"
    )

    logging.info("开始参数质量检查")
    logging.info("输入文件: %s", input_path)

    report = quality.audit_file(
        input_path=str(input_path),
        output_path=str(output_path)
    )

    logging.info("参数质量检查完成")
    logging.info("质量报告: %s", output_path)

    return report


# ============================================================
# HUMAN REVIEW QUEUE
# ============================================================

def run_pending_review(
    candidate_file=None,
    brand=None,
    series=None,
    model=None
):

    modules = load_project_modules()
    review = modules["review"]

    records = review.list_pending(
        candidate_file=candidate_file,
        brand=brand,
        series=series,
        model=model
    )

    result = {
        "generated_at": current_time(),
        "total_pending": len(records),
        "automatic_approval": False,
        "records": [
            {
                "review_id": item.get("review_id"),
                "brand": item.get("brand"),
                "series": item.get("series"),
                "model": item.get("model"),
                "parameter_code": item.get("parameter_code"),
                "parameter_name": item.get("parameter_name"),
                "review_status": item.get("review_status")
            }
            for item in records
        ]
    }

    logging.info(
        "待人工审核参数数量: %s",
        len(records)
    )

    return result


# ============================================================
# HUMAN REVIEW ACTION
# ============================================================

def run_review_action(args):

    modules = load_project_modules()
    review = modules["review"]

    action = review.review_parameter(
        review_id=args.review_id,
        action=args.action,
        reviewer=args.reviewer,
        review_notes=args.notes,
        candidate_file=args.candidate_file,
        source_url=args.source_url,
        manual_version=args.manual_version,
        page_number=args.page_number,
        document_sha256=args.document_sha256,
        verified_against_official_manual=(
            args.verified_official_manual
        )
    )

    logging.info(
        "人工审核完成: %s",
        args.review_id
    )

    return {
        "success": True,
        "review_id": action.get("review_id"),
        "review_status": action.get("review_status"),
        "approved": action.get("approved"),
        "automatic_approval": False
    }


# ============================================================
# REVIEW REPORT
# ============================================================

def run_review_report():

    modules = load_project_modules()
    review = modules["review"]

    report = review.generate_review_report()

    logging.info("人工审核报告已生成")

    return report


# ============================================================
# EXPORT APPROVED PARAMETERS
# ============================================================

def run_export_approved(output_file=None):

    modules = load_project_modules()
    review = modules["review"]

    result = review.export_approved_parameters(
        output_file=output_file,
        merge_into_database=False
    )

    logging.info(
        "已导出人工批准参数: %s",
        result.get("total", 0)
    )

    return result


# ============================================================
# IMPORT APPROVED PARAMETERS
# ============================================================

def run_database_import():

    modules = load_project_modules()
    database = modules["database"]

    logging.info("开始正式数据库导入")
    logging.info("只允许导入人工审核通过且证据完整的参数")

    result = database.import_approved_parameters()

    logging.info(
        "正式入库完成，新增记录: %s",
        result.get("imported", 0)
    )

    return result


# ============================================================
# DATABASE SEARCH
# ============================================================

def run_database_search(args):

    modules = load_project_modules()
    database = modules["database"]

    records = database.search_parameters(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.code,
        keyword=args.keyword
    )

    return {
        "generated_at": current_time(),
        "total": len(records),
        "records": records
    }


# ============================================================
# DATABASE STATISTICS
# ============================================================

def run_database_statistics():

    modules = load_project_modules()
    database = modules["database"]

    return database.database_statistics()


# ============================================================
# DATABASE INTEGRITY CHECK
# ============================================================

def run_database_check():

    modules = load_project_modules()
    database = modules["database"]

    report = database.check_database_integrity()

    if report.get("passed"):
        logging.info("正式数据库完整性检查通过")
    else:
        logging.error(
            "正式数据库检查发现 %s 个问题",
            report.get("error_count", 0)
        )

    return report


# ============================================================
# MAIN WORKFLOW
# ============================================================

def run_workflow(candidate_file=None):

    """
    Safe workflow:

    1. Read existing extracted candidates
    2. Run quality audit
    3. Generate pending human review queue
    4. Generate review report

    IMPORTANT:
    This workflow does not:
    - Download documents
    - Automatically approve parameters
    - Import candidates into the official database
    """

    modules = load_project_modules()

    candidate_path = Path(
        candidate_file or CANDIDATE_FILE
    )

    if not candidate_path.exists():
        raise FileNotFoundError(
            "没有找到参数候选文件。"
            "请先完成资料解析和参数提取。"
            f" 文件位置: {candidate_path}"
        )

    logging.info("=" * 60)
    logging.info("GLOBAL VFD KNOWLEDGE BASE WORKFLOW")
    logging.info("=" * 60)

    started_at = current_time()

    result = {
        "project": PROJECT_NAME,
        "version": VERSION,
        "started_at": started_at,
        "candidate_file": str(candidate_path),
        "stages": {},
        "security": {
            "automatic_approval": False,
            "automatic_database_import": False,
            "manual_review_required": True
        }
    }

    # Stage 1: Quality audit

    logging.info("阶段 1/3：参数质量检查")

    quality_output = (
        REPORT_DIR / "parameter_quality_report.json"
    )

    quality_report = modules["quality"].audit_file(
        input_path=str(candidate_path),
        output_path=str(quality_output)
    )

    result["stages"]["quality_audit"] = {
        "success": True,
        "report_file": str(quality_output),
        "statistics": quality_report.get(
            "statistics",
            {}
        )
    }

    # Stage 2: Pending human review

    logging.info("阶段 2/3：建立人工审核队列")

    pending_records = modules["review"].list_pending(
        candidate_file=str(candidate_path)
    )

    result["stages"]["human_review_queue"] = {
        "success": True,
        "pending_count": len(pending_records),
        "automatic_approval": False
    }

    # Stage 3: Review report

    logging.info("阶段 3/3：生成审核报告")

    review_report = (
        modules["review"].generate_review_report()
    )

    result["stages"]["review_report"] = {
        "success": True,
        "total": review_report.get("total", 0),
        "pending": review_report.get("pending", 0),
        "approved": review_report.get("approved", 0),
        "rejected": review_report.get("rejected", 0)
    }

    result["finished_at"] = current_time()

    result["next_action"] = (
        "请人工核对官方手册并审核参数。"
        "只有审核通过且证据完整的参数才能正式入库。"
    )

    save_json(
        MAIN_REPORT_FILE,
        result
    )

    logging.info("=" * 60)
    logging.info("工作流程完成")
    logging.info("尚未执行自动批准或正式入库")
    logging.info("主流程报告: %s", MAIN_REPORT_FILE)
    logging.info("=" * 60)

    return result


# ============================================================
# COMMAND LINE
# ============================================================

def build_parser():

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "MAIN PROGRAM V1.0"
        )
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {VERSION}"
    )

    subparsers = parser.add_subparsers(
        dest="command"
    )

    # Status

    subparsers.add_parser(
        "status",
        help="检查项目模块和文件状态"
    )

    # Quality audit

    audit_parser = subparsers.add_parser(
        "audit",
        help="执行参数质量检查"
    )

    audit_parser.add_argument(
        "--input",
        dest="input_file"
    )

    audit_parser.add_argument(
        "--output",
        dest="output_file"
    )

    # Pending review

    pending_parser = subparsers.add_parser(
        "pending",
        help="查看待人工审核参数"
    )

    pending_parser.add_argument(
        "--candidate-file"
    )

    pending_parser.add_argument(
        "--brand"
    )

    pending_parser.add_argument(
        "--series"
    )

    pending_parser.add_argument(
        "--model"
    )

    # Review action

    review_parser = subparsers.add_parser(
        "review",
        help="人工审核参数"
    )

    review_parser.add_argument(
        "--review-id",
        required=True
    )

    review_parser.add_argument(
        "--action",
        required=True,
        choices=[
            "approve",
            "reject",
            "needs_more_info"
        ]
    )

    review_parser.add_argument(
        "--reviewer",
        required=True
    )

    review_parser.add_argument(
        "--notes",
        required=True
    )

    review_parser.add_argument(
        "--candidate-file"
    )

    review_parser.add_argument(
        "--source-url"
    )

    review_parser.add_argument(
        "--manual-version"
    )

    review_parser.add_argument(
        "--page-number",
        type=int
    )

    review_parser.add_argument(
        "--document-sha256"
    )

    review_parser.add_argument(
        "--verified-official-manual",
        action="store_true"
    )

    # Review report

    subparsers.add_parser(
        "review-report",
        help="生成审核统计报告"
    )

    # Export approved records

    export_parser = subparsers.add_parser(
        "export-approved",
        help="导出已人工批准的参数"
    )

    export_parser.add_argument(
        "--output"
    )

    # Import approved records

    subparsers.add_parser(
        "import-approved",
        help="导入已审核批准的参数到正式数据库"
    )

    # Database search

    search_parser = subparsers.add_parser(
        "search",
        help="查询正式参数数据库"
    )

    search_parser.add_argument("--brand")
    search_parser.add_argument("--series")
    search_parser.add_argument("--model")
    search_parser.add_argument("--code")
    search_parser.add_argument("--keyword")

    # Database statistics

    subparsers.add_parser(
        "stats",
        help="正式数据库统计"
    )

    # Database integrity

    subparsers.add_parser(
        "check",
        help="检查正式数据库完整性"
    )

    # Workflow

    workflow_parser = subparsers.add_parser(
        "workflow",
        help="执行质量检查和人工审核队列工作流"
    )

    workflow_parser.add_argument(
        "--candidate-file"
    )

    return parser


# ============================================================
# MAIN ENTRY
# ============================================================

def main():

    setup_logging()

    parser = build_parser()

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    try:

        logging.info(
            "%s V%s",
            PROJECT_NAME,
            VERSION
        )

        if args.command == "status":

            result = project_status()

        elif args.command == "audit":

            result = run_quality_audit(
                input_file=args.input_file,
                output_file=args.output_file
            )

        elif args.command == "pending":

            result = run_pending_review(
                candidate_file=args.candidate_file,
                brand=args.brand,
                series=args.series,
                model=args.model
            )

        elif args.command == "review":

            result = run_review_action(args)

        elif args.command == "review-report":

            result = run_review_report()

        elif args.command == "export-approved":

            result = run_export_approved(
                output_file=args.output
            )

        elif args.command == "import-approved":

            result = run_database_import()

        elif args.command == "search":

            result = run_database_search(args)

        elif args.command == "stats":

            result = run_database_statistics()

        elif args.command == "check":

            result = run_database_check()

        elif args.command == "workflow":

            result = run_workflow(
                candidate_file=args.candidate_file
            )

        else:

            parser.print_help()
            return

        print_json(result)

    except Exception as exc:

        logging.exception(
            "程序执行失败: %s",
            exc
        )

        error_result = {
            "success": False,
            "error": str(exc),
            "time": current_time()
        }

        print_json(error_result)

        sys.exit(1)


if __name__ == "__main__":
    main()
