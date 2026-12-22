
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER QUERY API
# VERSION: V1.0
#
# Functions:
# 1. Read-only parameter database access
# 2. Exact parameter search
# 3. Keyword and source search
# 4. Parameter detail query
# 5. Official manual source information
# 6. Manual review information
# 7. Parameter formatting and display
# 8. JSON query result export
# 9. Database statistics and integrity report
# 10. Command line interface
#
# SECURITY:
# - READ ONLY
# - NO DATABASE UPDATE
# - NO DATABASE DELETE
# - NO AUTOMATIC APPROVAL
# ============================================================

import argparse
import json
import re
import sys

from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"

MODULE_NAME = "PARAMETER QUERY API"

VERSION = "V1.0"

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_EXPORT_DIR = BASE_DIR / "exports"


# ============================================================
# DATABASE MANAGER
# ============================================================

def get_database_manager():
    """
    Load parameter database manager.

    This module only reads database information.
    """

    try:
        from processors import parameter_database_manager

        return parameter_database_manager

    except ImportError:
        try:
            import parameter_database_manager

            return parameter_database_manager

        except ImportError as exc:
            raise RuntimeError(
                "无法导入 parameter_database_manager"
            ) from exc


# ============================================================
# BASIC UTILITIES
# ============================================================

def current_time():
    """
    Return UTC ISO 8601 time.
    """

    return datetime.now(
        timezone.utc
    ).isoformat()


def normalize_text(value):
    """
    Convert value to normalized string.
    """

    if value is None:
        return ""

    return str(value).strip()


def normalize_keyword(value):
    """
    Normalize search keyword.
    """

    return normalize_text(value).casefold()


def safe_filename(value):
    """
    Generate a safe filename.
    """

    value = normalize_text(value)

    if not value:
        return "query"

    value = re.sub(
        r'[\\/:*?"<>|\s]+',
        "_",
        value,
    )

    value = value.strip("._")

    if not value:
        return "query"

    return value[:100]


def ensure_export_directory():
    """
    Create export directory if necessary.
    """

    DEFAULT_EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    return DEFAULT_EXPORT_DIR


# ============================================================
# JSON UTILITIES
# ============================================================

def load_json_file(file_path):
    """
    Read JSON file.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"文件不存在: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def save_json_file(data, file_path):
    """
    Save JSON file.

    Used only for query reports and exports.
    Never writes to the parameter database.
    """

    path = Path(file_path)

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


# ============================================================
# DATABASE ACCESS
# ============================================================

def get_all_parameters():
    """
    Load all parameter records.

    READ ONLY.
    """

    manager = get_database_manager()

    database = manager.load_database()

    if not isinstance(database, dict):
        raise ValueError(
            "参数数据库格式错误：必须是字典"
        )

    records = database.get("records")

    if not isinstance(records, list):
        raise ValueError(
            "参数数据库 records 字段必须是列表"
        )

    return records


def get_database_statistics():
    """
    Get database statistics.
    """

    manager = get_database_manager()

    result = manager.database_statistics()

    if not isinstance(result, dict):
        raise ValueError(
            "数据库统计结果格式错误"
        )

    return result


def get_database_integrity():
    """
    Check database integrity.
    """

    manager = get_database_manager()

    result = manager.check_database_integrity()

    if not isinstance(result, dict):
        raise ValueError(
            "数据库完整性检查结果格式错误"
        )

    return result


# ============================================================
# EXACT MATCH
# ============================================================

def match_exact(value, query):
    """
    Exact matching.

    Empty query matches all values.
    """

    query = normalize_text(query)

    if not query:
        return True

    return (
        normalize_keyword(value)
        == normalize_keyword(query)
    )


# ============================================================
# RECORD VALUE HELPERS
# ============================================================

def get_nested_value(record, section, key):
    """
    Safely get nested dictionary value.
    """

    if not isinstance(record, dict):
        return None

    data = record.get(section)

    if not isinstance(data, dict):
        return None

    return data.get(key)


def get_record_text(record, fields):
    """
    Combine selected record fields.
    """

    values = []

    for field in fields:
        value = record.get(field)

        if isinstance(value, (dict, list)):
            continue

        if value is not None:
            values.append(str(value))

    return " ".join(values)


# ============================================================
# KEYWORD MATCH
# ============================================================

def match_keyword(record, keyword):
    """
    Search parameter information.
    """

    keyword = normalize_keyword(keyword)

    if not keyword:
        return True

    if not isinstance(record, dict):
        return False

    fields = [
        "parameter_code",
        "parameter_name",
        "name",
        "description",
        "function",
        "remark",
        "remarks",
        "unit",
        "brand",
        "series",
        "model",
        "default_value",
        "parameter_range",
    ]

    content = normalize_keyword(
        get_record_text(
            record,
            fields,
        )
    )

    return keyword in content


# ============================================================
# SOURCE MATCH
# ============================================================

def match_source(record, keyword):
    """
    Search source information.
    """

    keyword = normalize_keyword(keyword)

    if not keyword:
        return True

    if not isinstance(record, dict):
        return False

    source = record.get("source")

    if not isinstance(source, dict):
        return False

    fields = [
        "source_url",
        "url",
        "manual_name",
        "manual_version",
        "document_name",
        "file_name",
        "document_sha256",
        "file_sha256",
    ]

    values = []

    for field in fields:
        value = source.get(field)

        if value is not None:
            values.append(str(value))

    content = normalize_keyword(
        " ".join(values)
    )

    return keyword in content


# ============================================================
# REVIEW STATUS MATCH
# ============================================================

def match_review_status(record, status):
    """
    Match review status.
    """

    status = normalize_keyword(status)

    if not status:
        return True

    if not isinstance(record, dict):
        return False

    record_status = record.get(
        "review_status",
        "",
    )

    return (
        normalize_keyword(record_status)
        == status
    )


# ============================================================
# PARAMETER SEARCH
# ============================================================

def search_parameters(
    brand=None,
    series=None,
    model=None,
    parameter_code=None,
    keyword=None,
    source_keyword=None,
    review_status=None,
    limit=100,
):
    """
    Search parameter records.

    Supported conditions:
    - Brand
    - Series
    - Model
    - Parameter code
    - Keyword
    - Source keyword
    - Review status
    """

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or limit <= 0
    ):
        raise ValueError(
            "limit 必须是大于0的整数"
        )

    records = get_all_parameters()

    results = []

    for record in records:

        if not isinstance(record, dict):
            continue

        if not match_exact(
            record.get("brand"),
            brand,
        ):
            continue

        if not match_exact(
            record.get("series"),
            series,
        ):
            continue

        if not match_exact(
            record.get("model"),
            model,
        ):
            continue

        if not match_exact(
            record.get("parameter_code"),
            parameter_code,
        ):
            continue

        if not match_keyword(
            record,
            keyword,
        ):
            continue

        if not match_source(
            record,
            source_keyword,
        ):
            continue

        if not match_review_status(
            record,
            review_status,
        ):
            continue

        results.append(record)

        if len(results) >= limit:
            break

    return results


# ============================================================
# PARAMETER DETAIL
# ============================================================

def get_parameter_detail(
    brand,
    series,
    model,
    parameter_code,
):
    """
    Get a unique parameter record.

    All four conditions are required.
    """

    conditions = {
        "brand": brand,
        "series": series,
        "model": model,
        "parameter_code": parameter_code,
    }

    for name, value in conditions.items():

        if not normalize_text(value):
            raise ValueError(
                f"查询条件不能为空: {name}"
            )

    results = search_parameters(
        brand=brand,
        series=series,
        model=model,
        parameter_code=parameter_code,
        limit=1000,
    )

    if not results:
        return None

    if len(results) > 1:
        raise ValueError(
            "发现重复参数记录，无法确定唯一结果"
        )

    return results[0]


# ============================================================
# SOURCE INFORMATION
# ============================================================

def get_parameter_source(record):
    """
    Extract official manual source information.
    """

    source = {}

    if isinstance(record, dict):
        source = record.get("source", {})

    if not isinstance(source, dict):
        source = {}

    return {
        "source_url": (
            source.get("source_url")
            or source.get("url")
        ),

        "manual_name": (
            source.get("manual_name")
            or source.get("document_name")
            or source.get("file_name")
        ),

        "manual_version": source.get(
            "manual_version"
        ),

        "document_sha256": (
            source.get("document_sha256")
            or source.get("file_sha256")
        ),

        "page_number": source.get(
            "page_number"
        ),
    }


# ============================================================
# REVIEW INFORMATION
# ============================================================

def get_parameter_review(record):
    """
    Extract human review information.
    """

    if not isinstance(record, dict):
        record = {}

    last_review = record.get(
        "last_review",
        {},
    )

    if not isinstance(last_review, dict):
        last_review = {}

    evidence = last_review.get(
        "evidence",
        {},
    )

    if not isinstance(evidence, dict):
        evidence = {}

    return {
        "review_status": record.get(
            "review_status"
        ),

        "approved": record.get(
            "approved"
        ),

        "reviewer": last_review.get(
            "reviewer"
        ),

        "review_time": last_review.get(
            "review_time"
        ),

        "review_notes": last_review.get(
            "review_notes"
        ),

        "verified_against_official_manual": (
            evidence.get(
                "verified_against_official_manual"
            )
        ),
    }


# ============================================================
# PARAMETER FORMATTING
# ============================================================

def format_parameter(record):
    """
    Format parameter record for display.

    Does not modify original record.
    """

    if not isinstance(record, dict):
        raise ValueError(
            "参数记录必须是字典"
        )

    return {
        "parameter_id": (
            record.get("record_id")
            or record.get("parameter_id")
        ),

        "brand": record.get("brand"),

        "series": record.get("series"),

        "model": record.get("model"),

        "parameter_code": record.get(
            "parameter_code"
        ),

        "parameter_name": (
            record.get("parameter_name")
            or record.get("name")
        ),

        "description": record.get(
            "description"
        ),

        "default_value": record.get(
            "default_value"
        ),

        "parameter_range": record.get(
            "parameter_range"
        ),

        "unit": record.get("unit"),

        "function": record.get("function"),

        "source": get_parameter_source(
            record
        ),

        "review": get_parameter_review(
            record
        ),
    }


# ============================================================
# DISPLAY PARAMETER
# ============================================================

def display_parameter(record):
    """
    Display one parameter.
    """

    data = format_parameter(record)

    print()
    print("=" * 60)
    print("变频器参数详情")
    print("=" * 60)

    print(
        f"参数ID: {data['parameter_id']}"
    )

    print(
        f"品牌: {data['brand']}"
    )

    print(
        f"系列: {data['series']}"
    )

    print(
        f"型号: {data['model']}"
    )

    print(
        f"参数代码: {data['parameter_code']}"
    )

    print(
        f"参数名称: {data['parameter_name']}"
    )

    print(
        f"参数说明: {data['description']}"
    )

    print(
        f"默认值: {data['default_value']}"
    )

    print(
        f"参数范围: {data['parameter_range']}"
    )

    print(
        f"单位: {data['unit']}"
    )

    print()
    print("-" * 60)
    print("官方手册来源")
    print("-" * 60)

    source = data["source"]

    print(
        f"来源URL: {source['source_url']}"
    )

    print(
        f"手册名称: {source['manual_name']}"
    )

    print(
        f"手册版本: {source['manual_version']}"
    )

    print(
        f"SHA256: {source['document_sha256']}"
    )

    print(
        f"手册页码: {source['page_number']}"
    )

    print()
    print("-" * 60)
    print("人工审核信息")
    print("-" * 60)

    review = data["review"]

    print(
        f"审核状态: {review['review_status']}"
    )

    print(
        f"是否批准: {review['approved']}"
    )

    print(
        f"审核人员: {review['reviewer']}"
    )

    print(
        f"审核时间: {review['review_time']}"
    )

    print(
        f"审核备注: {review['review_notes']}"
    )

    print(
        "是否核对官方手册: "
        f"{review['verified_against_official_manual']}"
    )

    print("=" * 60)

    return data


# ============================================================
# DISPLAY SEARCH RESULTS
# ============================================================

def display_search_results(records):
    """
    Display search result list.
    """

    if not records:
        print("没有找到符合条件的参数记录。")

        return 0

    print()
    print("=" * 90)
    print("参数查询成功")
    print(f"查询结果数量: {len(records)}")
    print("=" * 90)

    for index, record in enumerate(
        records,
        start=1,
    ):

        data = format_parameter(record)

        print()
        print(
            f"[{index}] "
            f"{data['brand']} "
            f"{data['series']} "
            f"{data['model']}"
        )

        print(
            f"参数代码: {data['parameter_code']}"
        )

        print(
            f"参数名称: {data['parameter_name']}"
        )

        print(
            f"审核状态: "
            f"{data['review']['review_status']}"
        )

    print()
    print("=" * 90)

    return len(records)


# ============================================================
# EXPORT SEARCH RESULTS
# ============================================================

def export_search_results(
    records,
    output_file=None,
):
    """
    Export query results to JSON.

    Database remains unchanged.
    """

    if output_file is None or output_file == "AUTO":

        export_dir = ensure_export_directory()

        filename = (
            "parameter_query_"
            + datetime.now(
                timezone.utc
            ).strftime("%Y%m%d_%H%M%S")
            + ".json"
        )

        output_file = export_dir / filename

    formatted_records = [
        format_parameter(record)
        for record in records
        if isinstance(record, dict)
    ]

    data = {
        "project": PROJECT_NAME,

        "module": MODULE_NAME,

        "version": VERSION,

        "export_time": current_time(),

        "statistics": {
            "total_records": len(
                formatted_records
            ),
        },

        "security": {
            "read_only": True,
            "automatic_approval": False,
            "database_modified": False,
        },

        "records": formatted_records,
    }

    return save_json_file(
        data,
        output_file,
    )


# ============================================================
# DATABASE REPORT
# ============================================================

def generate_database_report():
    """
    Generate database report.
    """

    statistics = get_database_statistics()

    integrity = get_database_integrity()

    return {
        "project": PROJECT_NAME,

        "module": MODULE_NAME,

        "version": VERSION,

        "report_time": current_time(),

        "statistics": statistics,

        "integrity": integrity,

        "security": {
            "read_only": True,
            "automatic_approval": False,
            "database_modified": False,
        },
    }


# ============================================================
# COMMAND LINE ARGUMENT PARSER
# ============================================================

def build_parser():
    """
    Build CLI parser.
    """

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER QUERY API"
        )
    )

    subparsers = parser.add_subparsers(
        dest="command"
    )

    # --------------------------------------------------------
    # SEARCH
    # --------------------------------------------------------

    search_parser = subparsers.add_parser(
        "search",
        help="查询变频器参数",
    )

    search_parser.add_argument(
        "--brand",
    )

    search_parser.add_argument(
        "--series",
    )

    search_parser.add_argument(
        "--model",
    )

    search_parser.add_argument(
        "--code",
    )

    search_parser.add_argument(
        "--keyword",
    )

    search_parser.add_argument(
        "--source",
    )

    search_parser.add_argument(
        "--status",
    )

    search_parser.add_argument(
        "--limit",
        type=int,
        default=100,
    )

    search_parser.add_argument(
        "--export",
        nargs="?",
        const="AUTO",
        default=None,
    )

    # --------------------------------------------------------
    # DETAIL
    # --------------------------------------------------------

    detail_parser = subparsers.add_parser(
        "detail",
        help="查询参数详情",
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
        "--code",
        required=True,
    )

    # --------------------------------------------------------
    # STATS
    # --------------------------------------------------------

    subparsers.add_parser(
        "stats",
        help="查看数据库统计",
    )

    # --------------------------------------------------------
    # CHECK
    # --------------------------------------------------------

    subparsers.add_parser(
        "check",
        help="检查数据库完整性",
    )

    # --------------------------------------------------------
    # REPORT
    # --------------------------------------------------------

    subparsers.add_parser(
        "report",
        help="生成数据库报告",
    )

    return parser


# ============================================================
# RUN SEARCH COMMAND
# ============================================================

def run_search(args):
    """
    Execute search command.
    """

    results = search_parameters(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.code,
        keyword=args.keyword,
        source_keyword=args.source,
        review_status=args.status,
        limit=args.limit,
    )

    display_search_results(results)

    if args.export:

        output = export_search_results(
            results,
            args.export,
        )

        print()
        print(
            f"查询结果已导出: {output}"
        )

    return 0


# ============================================================
# RUN DETAIL COMMAND
# ============================================================

def run_detail(args):
    """
    Execute detail command.
    """

    record = get_parameter_detail(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.code,
    )

    if record is None:

        print(
            "没有找到符合条件的参数记录。"
        )

        return 1

    display_parameter(record)

    return 0


# ============================================================
# RUN STATS COMMAND
# ============================================================

def run_stats():
    """
    Display database statistics.
    """

    result = get_database_statistics()

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=4,
        )
    )

    return 0


# ============================================================
# RUN CHECK COMMAND
# ============================================================

def run_check():
    """
    Display database integrity.
    """

    result = get_database_integrity()

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=4,
        )
    )

    passed = result.get(
        "passed",
        False,
    )

    return 0 if passed else 1


# ============================================================
# RUN REPORT COMMAND
# ============================================================

def run_report():
    """
    Generate and save database report.
    """

    report = generate_database_report()

    export_dir = ensure_export_directory()

    output_file = (
        export_dir
        / "parameter_database_report.json"
    )

    saved_path = save_json_file(
        report,
        output_file,
    )

    print(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4,
        )
    )

    print()
    print(
        f"数据库报告已保存: {saved_path}"
    )

    return 0


# ============================================================
# MAIN ENTRY
# ============================================================

def main(argv=None):
    """
    Main CLI entry.
    """

    parser = build_parser()

    args = parser.parse_args(argv)

    if args.command is None:

        parser.print_help()

        return 0

    try:

        if args.command == "search":
            return run_search(args)

        if args.command == "detail":
            return run_detail(args)

        if args.command == "stats":
            return run_stats()

        if args.command == "check":
            return run_check()

        if args.command == "report":
            return run_report()

        parser.print_help()

        return 0

    except Exception as exc:

        print(
            f"执行失败: {exc}",
            file=sys.stderr,
        )

        return 1


# ============================================================
# PROGRAM ENTRY
# ============================================================

if __name__ == "__main__":

    sys.exit(
        main()
    )

