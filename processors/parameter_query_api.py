
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER QUERY API
# VERSION: V1.0
# ============================================================
#
# 功能：
# 1. 参数数据库只读查询
# 2. 按品牌、系列、型号查询
# 3. 按参数编号查询
# 4. 按关键词查询
# 5. 参数详情查看
# 6. 官方手册来源及审核记录查看
# 7. 数据库统计及完整性检查
# 8. 查询结果 JSON 导出
#
# 安全原则：
# - 不直接修改正式数据库
# - 不自动批准参数
# - 不绕过人工审核
# - 仅展示正式数据库中已入库的参数
#
# ============================================================

import argparse
import json
import sys

from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.0"
MODULE_NAME = "PARAMETER QUERY API"

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_EXPORT_DIR = BASE_DIR / "reports" / "parameter_queries"


# ============================================================
# 1. DATABASE MANAGER
# ============================================================

def get_database_manager():
    """
    加载正式数据库管理模块。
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
                "无法加载 parameter_database_manager.py"
            ) from exc


# ============================================================
# 2. BASIC UTILITIES
# ============================================================

def current_time():
    """
    获取 UTC 时间。
    """

    return datetime.now(timezone.utc).isoformat()


def normalize_text(value):
    """
    标准化文本。
    """

    if value is None:
        return ""

    return str(value).strip()


def normalize_keyword(value):
    """
    标准化关键词，忽略大小写。
    """

    return normalize_text(value).casefold()


def safe_filename(value):
    """
    生成安全文件名。
    """

    value = normalize_text(value)

    result = []

    for char in value:
        if char.isalnum() or char in ("-", "_", "."):
            result.append(char)
        else:
            result.append("_")

    filename = "".join(result).strip("._")

    return filename[:100] or "query"


def ensure_export_directory():
    """
    创建查询结果导出目录。
    """

    DEFAULT_EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    return DEFAULT_EXPORT_DIR


def load_json_file(file_path):
    """
    安全读取 JSON 文件。
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"文件不存在：{path}"
        )

    with path.open(
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def save_json_file(data, file_path):
    """
    保存 JSON 文件。
    """

    path = Path(file_path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )

    return str(path)


# ============================================================
# 3. DATABASE ACCESS
# ============================================================

def get_all_parameters():
    """
    获取正式数据库全部参数。

    通过数据库管理模块读取。
    不直接修改数据库。
    """

    manager = get_database_manager()

    database = manager.load_database()

    if not isinstance(database, dict):
        raise ValueError(
            "正式参数数据库格式错误。"
        )

    records = database.get("records", [])

    if not isinstance(records, list):
        raise ValueError(
            "数据库 records 必须为列表。"
        )

    return records


def get_database_statistics():
    """
    获取数据库统计信息。
    """

    manager = get_database_manager()

    return manager.database_statistics()


def get_database_integrity():
    """
    获取数据库完整性检查结果。
    """

    manager = get_database_manager()

    return manager.check_database_integrity()


# ============================================================
# 4. RECORD FILTERING
# ============================================================

def match_exact(record_value, query_value):
    """
    精确匹配。
    """

    if not query_value:
        return True

    return (
        normalize_keyword(record_value)
        == normalize_keyword(query_value)
    )


def match_keyword(record, keyword):
    """
    对参数记录进行关键词搜索。
    """

    if not keyword:
        return True

    keyword = normalize_keyword(keyword)

    searchable_fields = [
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
    ]

    for field in searchable_fields:

        value = normalize_keyword(
            record.get(field, "")
        )

        if keyword in value:
            return True

    return False


def match_source(record, keyword):
    """
    搜索官方手册来源信息。
    """

    if not keyword:
        return True

    keyword = normalize_keyword(keyword)

    source = record.get("source", {})

    if not isinstance(source, dict):
        return False

    searchable_fields = [
        "source_url",
        "url",
        "manual_name",
        "manual_version",
        "document_name",
        "file_name",
        "document_sha256",
    ]

    for field in searchable_fields:

        value = normalize_keyword(
            source.get(field, "")
        )

        if keyword in value:
            return True

    return False


def match_review_status(record, status):
    """
    按审核状态筛选。
    """

    if not status:
        return True

    actual_status = normalize_keyword(
        record.get("review_status", "")
    )

    return actual_status == normalize_keyword(status)


# ============================================================
# 5. PARAMETER SEARCH API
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
    参数综合查询接口。

    参数：
        brand:
            品牌代码或品牌名称

        series:
            变频器系列

        model:
            具体型号

        parameter_code:
            参数编号

        keyword:
            参数名称或说明关键词

        source_keyword:
            官方手册来源关键词

        review_status:
            审核状态

        limit:
            最大返回数量

    返回：
        查询结果列表
    """

    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError(
            "limit 必须是大于0的整数。"
        )

    records = get_all_parameters()

    results = []

    for record in records:

        if not isinstance(record, dict):
            continue

        if not match_exact(
            record.get("brand"),
            brand
        ):
            continue

        if not match_exact(
            record.get("series"),
            series
        ):
            continue

        if not match_exact(
            record.get("model"),
            model
        ):
            continue

        if not match_exact(
            record.get("parameter_code"),
            parameter_code
        ):
            continue

        if not match_keyword(
            record,
            keyword
        ):
            continue

        if not match_source(
            record,
            source_keyword
        ):
            continue

        if not match_review_status(
            record,
            review_status
        ):
            continue

        results.append(record)

        if len(results) >= limit:
            break

    return results


# ============================================================
# 6. PARAMETER DETAIL API
# ============================================================

def get_parameter_detail(
    brand,
    series,
    model,
    parameter_code,
):
    """
    查询某型号的指定参数详情。

    必须同时匹配：
        品牌 + 系列 + 型号 + 参数编号

    防止不同型号参数编号混淆。
    """

    if not all([
        normalize_text(brand),
        normalize_text(series),
        normalize_text(model),
        normalize_text(parameter_code),
    ]):
        raise ValueError(
            "品牌、系列、型号和参数编号均不能为空。"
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
            "发现多条相同型号参数记录，请检查数据库唯一性。"
        )

    return results[0]


# ============================================================
# 7. SOURCE INFORMATION
# ============================================================

def get_parameter_source(record):
    """
    获取参数官方来源信息。
    """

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
# 8. REVIEW INFORMATION
# ============================================================

def get_parameter_review(record):
    """
    获取参数人工审核信息。
    """

    last_review = record.get(
        "last_review",
        {}
    )

    if not isinstance(last_review, dict):
        last_review = {}

    evidence = last_review.get(
        "evidence",
        {}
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
        "verified_against_official_manual": evidence.get(
            "verified_against_official_manual"
        ),
    }


# ============================================================
# 9. DISPLAY FORMAT
# ============================================================

def format_parameter(record):
    """
    生成标准化参数详情。
    """

    if not isinstance(record, dict):
        raise ValueError(
            "参数记录必须为字典。"
        )

    return {
        "parameter_id": record.get(
            "record_id"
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
        "unit": record.get(
            "unit"
        ),
        "source": get_parameter_source(
            record
        ),
        "review": get_parameter_review(
            record
        ),
    }


def display_parameter(record):
    """
    在终端显示参数详情。
    """

    data = format_parameter(record)

    print("\n" + "=" * 60)

    print("变频器参数详情")

    print("=" * 60)

    print(
        f"品牌：{data['brand']}"
    )

    print(
        f"系列：{data['series']}"
    )

    print(
        f"型号：{data['model']}"
    )

    print(
        f"参数编号：{data['parameter_code']}"
    )

    print(
        f"参数名称：{data['parameter_name']}"
    )

    print(
        f"参数说明：{data['description']}"
    )

    print(
        f"默认值：{data['default_value']}"
    )

    print(
        f"参数范围：{data['parameter_range']}"
    )

    print(
        f"单位：{data['unit']}"
    )

    print("\n官方手册来源")

    print("-" * 60)

    print(
        f"手册名称：{data['source']['manual_name']}"
    )

    print(
        f"手册版本：{data['source']['manual_version']}"
    )

    print(
        f"来源URL：{data['source']['source_url']}"
    )

    print(
        f"手册页码：{data['source']['page_number']}"
    )

    print("\n人工审核信息")

    print("-" * 60)

    print(
        f"审核状态：{data['review']['review_status']}"
    )

    print(
        f"是否批准：{data['review']['approved']}"
    )

    print(
        f"审核人员：{data['review']['reviewer']}"
    )

    print(
        f"审核时间：{data['review']['review_time']}"
    )

    print(
        f"官方手册核实："
        f"{data['review']['verified_against_official_manual']}"
    )

    print("=" * 60)

    return data


# ============================================================
# 10. SEARCH RESULT DISPLAY
# ============================================================

def display_search_results(records):
    """
    显示查询结果列表。
    """

    if not records:

        print("\n没有找到符合条件的参数。")

        return 0

    print("\n" + "=" * 80)

    print(
        f"查询成功，共找到 {len(records)} 条参数记录。"
    )

    print("=" * 80)

    for index, record in enumerate(
        records,
        start=1
    ):

        print(
            f"\n[{index}] "
            f"{record.get('brand', '')} "
            f"{record.get('series', '')} "
            f"{record.get('model', '')}"
        )

        print(
            f"参数编号："
            f"{record.get('parameter_code', '')}"
        )

        print(
            f"参数名称："
            f"{record.get('parameter_name') or record.get('name', '')}"
        )

        print(
            f"默认值："
            f"{record.get('default_value', '')}"
        )

        print(
            f"范围："
            f"{record.get('parameter_range', '')}"
        )

        print(
            f"单位："
            f"{record.get('unit', '')}"
        )

        print(
            f"审核状态："
            f"{record.get('review_status', '')}"
        )

    print("\n" + "=" * 80)

    return len(records)


# ============================================================
# 11. EXPORT SEARCH RESULTS
# ============================================================

def export_search_results(
    records,
    output_file=None,
):
    """
    将查询结果导出为 JSON。
    """

    if output_file is None:

        ensure_export_directory()

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S")

        output_file = (
            DEFAULT_EXPORT_DIR
            / f"parameter_query_{timestamp}.json"
        )

    export_data = {
        "project": PROJECT_NAME,
        "module": MODULE_NAME,
        "version": VERSION,
        "export_time": current_time(),
        "statistics": {
            "total_records": len(records),
        },
        "records": [
            format_parameter(record)
            for record in records
        ],
        "security": {
            "read_only": True,
            "automatic_approval": False,
            "database_modified": False,
        },
    }

    return save_json_file(
        export_data,
        output_file
    )


# ============================================================
# 12. DATABASE REPORT
# ============================================================

def generate_database_report():
    """
    生成数据库统计和完整性报告。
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
    }


# ============================================================
# 13. COMMAND LINE
# ============================================================

def build_parser():
    """
    创建命令行参数。
    """

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER QUERY API V1.0"
        )
    )

    subparsers = parser.add_subparsers(
        dest="command"
    )

    # 查询参数
    search_parser = subparsers.add_parser(
        "search",
        help="查询变频器参数"
    )

    search_parser.add_argument(
        "--brand"
    )

    search_parser.add_argument(
        "--series"
    )

    search_parser.add_argument(
        "--model"
    )

    search_parser.add_argument(
        "--code"
    )

    search_parser.add_argument(
        "--keyword"
    )

    search_parser.add_argument(
        "--source"
    )

    search_parser.add_argument(
        "--status"
    )

    search_parser.add_argument(
        "--limit",
        type=int,
        default=100
    )

    search_parser.add_argument(
        "--export",
        nargs="?",
        const="AUTO"
    )

    # 参数详情
    detail_parser = subparsers.add_parser(
        "detail",
        help="查询指定参数详情"
    )

    detail_parser.add_argument(
        "--brand",
        required=True
    )

    detail_parser.add_argument(
        "--series",
        required=True
    )

    detail_parser.add_argument(
        "--model",
        required=True
    )

    detail_parser.add_argument(
        "--code",
        required=True
    )

    # 数据库统计
    subparsers.add_parser(
        "stats",
        help="查看数据库统计"
    )

    # 完整性检查
    subparsers.add_parser(
        "check",
        help="检查数据库完整性"
    )

    # 完整报告
    subparsers.add_parser(
        "report",
        help="生成数据库报告"
    )

    return parser


# ============================================================
# 14. COMMAND EXECUTION
# ============================================================

def run_search(args):
    """
    执行查询命令。
    """

    records = search_parameters(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.code,
        keyword=args.keyword,
        source_keyword=args.source,
        review_status=args.status,
        limit=args.limit,
    )

    display_search_results(records)

    if args.export is not None:

        output_file = (
            None
            if args.export == "AUTO"
            else args.export
        )

        saved_path = export_search_results(
            records,
            output_file
        )

        print(
            f"\n查询结果已导出：{saved_path}"
        )

    return 0


def run_detail(args):
    """
    执行参数详情查询。
    """

    record = get_parameter_detail(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.code,
    )

    if record is None:

        print("\n没有找到指定参数。")

        return 1

    display_parameter(record)

    return 0


def run_stats():
    """
    执行数据库统计。
    """

    result = get_database_statistics()

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=4
        )
    )

    return 0


def run_check():
    """
    执行数据库完整性检查。
    """

    result = get_database_integrity()

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=4
        )
    )

    return 0


def run_report():
    """
    生成并保存数据库报告。
    """

    report = generate_database_report()

    ensure_export_directory()

    output_file = (
        DEFAULT_EXPORT_DIR
        / "database_report.json"
    )

    saved_path = save_json_file(
        report,
        output_file
    )

    print(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        )
    )

    print(
        f"\n报告已保存：{saved_path}"
    )

    return 0


# ============================================================
# 15. MAIN
# ============================================================

def main(argv=None):
    """
    主程序入口。
    """

    print("=" * 60)

    print(PROJECT_NAME)

    print(MODULE_NAME)

    print(f"VERSION: {VERSION}")

    print("MODE: READ ONLY")

    print("=" * 60)

    parser = build_parser()

    args = parser.parse_args(argv)

    if not args.command:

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

        return 1

    except Exception as exc:

        print(
            f"\n执行失败：{exc}",
            file=sys.stderr
        )

        return 1


if __name__ == "__main__":

    sys.exit(main())
