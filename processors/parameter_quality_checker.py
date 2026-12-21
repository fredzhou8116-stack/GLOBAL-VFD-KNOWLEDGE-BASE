# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER QUALITY CHECKER V1.0
# 变频器参数质量审核器
# =============================================

import json
import hashlib
import argparse
import logging

from pathlib import Path
from datetime import datetime, timezone


# =============================================
# 1. 系统配置
# =============================================

VERSION = "V1.0"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_REPORT_DIR = (
    PROJECT_ROOT / "reports" / "quality_checks"
)

REQUIRED_FIELDS = [
    "parameter_code",
    "brand",
    "series",
    "model",
    "source",
    "extraction"
]

MIN_CONFIDENCE = 0.50

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# =============================================
# 2. 基础工具
# =============================================

def is_non_empty(value):
    """检查字段是否有有效内容。"""

    if value is None:
        return False

    if isinstance(value, str):
        return bool(value.strip())

    if isinstance(value, (list, dict)):
        return bool(value)

    return True


def normalize_code(code):
    """统一参数编号格式。"""

    if not isinstance(code, str):
        return ""

    return (
        code.strip()
        .replace(" ", "")
        .upper()
    )


def make_record_key(record):
    """生成参数记录唯一检查键。"""

    source = record.get("source") or {}

    return (
        record.get("brand"),
        record.get("series"),
        record.get("model"),
        normalize_code(record.get("parameter_code")),
        source.get("document_sha256"),
        source.get("page_number"),
        source.get("table_number")
    )


def valid_sha256(value):
    """检查 SHA256 格式。"""

    if not isinstance(value, str):
        return False

    if len(value) != 64:
        return False

    try:
        int(value, 16)
        return True
    except ValueError:
        return False


# =============================================
# 3. 单条参数质量检查
# =============================================

def check_parameter_record(record):
    """检查单条参数记录。"""

    errors = []
    warnings = []

    if not isinstance(record, dict):

        return {
            "passed": False,
            "errors": ["参数记录必须是 JSON 对象"],
            "warnings": []
        }

    # -----------------------------------------
    # 3.1 必需字段
    # -----------------------------------------

    for field in REQUIRED_FIELDS:

        if not is_non_empty(record.get(field)):

            errors.append(
                f"缺少必需字段：{field}"
            )

    # -----------------------------------------
    # 3.2 参数编号
    # -----------------------------------------

    code = normalize_code(
        record.get("parameter_code")
    )

    if not code:

        errors.append("参数编号为空")

    elif len(code) > 40:

        errors.append("参数编号长度异常")

    # -----------------------------------------
    # 3.3 品牌、系列、型号
    # -----------------------------------------

    for field in ["brand", "series", "model"]:

        value = record.get(field)

        if not is_non_empty(value):

            errors.append(
                f"未绑定{field}信息"
            )

    # -----------------------------------------
    # 3.4 来源检查
    # -----------------------------------------

    source = record.get("source")

    if isinstance(source, dict):

        document_hash = source.get(
            "document_sha256"
        )

        if not valid_sha256(document_hash):

            errors.append(
                "来源文件 SHA256 缺失或格式错误"
            )

        page_number = source.get(
            "page_number"
        )

        if (
            not isinstance(page_number, int)
            or isinstance(page_number, bool)
            or page_number < 1
        ):

            errors.append(
                "来源页码缺失或无效"
            )

    # -----------------------------------------
    # 3.5 提取质量
    # -----------------------------------------

    extraction = record.get("extraction")

    if isinstance(extraction, dict):

        confidence = extraction.get(
            "confidence"
        )

        if (
            not isinstance(confidence, (int, float))
            or isinstance(confidence, bool)
            or not 0 <= confidence <= 1
        ):

            errors.append(
                "提取置信度必须是 0 到 1 之间的数字"
            )

        elif confidence < MIN_CONFIDENCE:

            warnings.append(
                "提取置信度低于质量标准"
            )

        approved = extraction.get(
            "approved"
        )

        if approved is not False:

            warnings.append(
                "参数已标记为审核通过或缺少审核状态，"
                "需要确认人工审核记录"
            )

        if extraction.get(
            "needs_manual_review"
        ) is not True:

            warnings.append(
                "缺少人工复核标记"
            )

    # -----------------------------------------
    # 3.6 参数内容完整性
    # -----------------------------------------

    if not is_non_empty(
        record.get("parameter_name")
    ):

        warnings.append(
            "缺少参数名称"
        )

    if not is_non_empty(
        record.get("parameter_range")
    ):

        warnings.append(
            "缺少参数设定范围"
        )

    if not is_non_empty(
        record.get("default_value")
    ):

        warnings.append(
            "缺少参数出厂值"
        )

    if not is_non_empty(
        record.get("description")
    ):

        warnings.append(
            "缺少参数功能说明"
        )

    # -----------------------------------------
    # 3.7 结果
    # -----------------------------------------

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings
    }


# =============================================
# 4. 重复参数检查
# =============================================

def check_duplicates(records):
    """检查同型号、同文档、同页的重复记录。"""

    seen = {}
    duplicates = []

    for index, record in enumerate(records):

        if not isinstance(record, dict):
            continue

        key = make_record_key(record)

        if key in seen:

            duplicates.append({
                "first_index": seen[key],
                "duplicate_index": index,
                "parameter_code": record.get(
                    "parameter_code"
                ),
                "model": record.get("model")
            })

        else:

            seen[key] = index

    return duplicates


# =============================================
# 5. 型号一致性检查
# =============================================

def check_model_consistency(records):
    """检查同一型号的参数是否来自多个不同型号标识。"""

    groups = {}

    for record in records:

        if not isinstance(record, dict):
            continue

        brand = record.get("brand")
        series = record.get("series")
        model = record.get("model")

        if not all([
            is_non_empty(brand),
            is_non_empty(series),
            is_non_empty(model)
        ]):
            continue

        key = (
            str(brand).strip(),
            str(series).strip(),
            str(model).strip()
        )

        groups.setdefault(key, 0)
        groups[key] += 1

    return [
        {
            "brand": key[0],
            "series": key[1],
            "model": key[2],
            "parameter_count": count
        }
        for key, count in groups.items()
    ]


# =============================================
# 6. 整体质量审核
# =============================================

def audit_parameters(data):
    """审核整个参数提取文件。"""

    if isinstance(data, list):

        records = data
        document_info = {}

    elif isinstance(data, dict):

        records = data.get(
            "parameters",
            []
        )

        document_info = data.get(
            "source_document",
            {}
        )

    else:

        raise ValueError(
            "输入数据必须是 JSON 对象或列表"
        )

    if not isinstance(records, list):

        raise ValueError(
            "parameters 必须是列表"
        )

    record_results = []

    passed_count = 0
    failed_count = 0
    warning_count = 0

    for index, record in enumerate(records):

        result = check_parameter_record(
            record
        )

        record_results.append({
            "index": index,
            "parameter_code": (
                record.get("parameter_code")
                if isinstance(record, dict)
                else None
            ),
            "model": (
                record.get("model")
                if isinstance(record, dict)
                else None
            ),
            **result
        })

        if result["passed"]:
            passed_count += 1
        else:
            failed_count += 1

        if result["warnings"]:
            warning_count += 1

    duplicates = check_duplicates(
        records
    )

    model_groups = check_model_consistency(
        records
    )

    # 重复记录也不允许进入正式数据库
    duplicate_count = len(duplicates)

    eligible_count = sum(
        1
        for item in record_results
        if item["passed"]
    )

    return {

        "checker_version": VERSION,

        "audit_time": datetime.now(
            timezone.utc
        ).isoformat(),

        "source_document": document_info,

        "statistics": {
            "total_records": len(records),
            "passed_records": passed_count,
            "failed_records": failed_count,
            "records_with_warnings": warning_count,
            "duplicate_records": duplicate_count,
            "model_groups": len(model_groups)
        },

        "quality_control": {
            "automatic_database_import": False,
            "manual_review_required": True,
            "duplicate_check_passed": (
                duplicate_count == 0
            )
        },

        "database_eligibility": {
            "eligible_count_before_manual_review": (
                eligible_count
            ),
            "approved_for_database": False,
            "reason": (
                "所有提取参数均须经过人工审核，"
                "本程序不自动批准入库"
            )
        },

        "records": record_results,

        "duplicates": duplicates,

        "model_groups": model_groups

    }


# =============================================
# 7. JSON 文件读取与审核
# =============================================

def audit_file(
    input_path,
    output_path=None
):
    """读取 JSON 文件并执行质量审核。"""

    input_path = Path(input_path)

    if not input_path.exists():

        raise FileNotFoundError(
            f"输入文件不存在：{input_path}"
        )

    with open(
        input_path,
        "r",
        encoding="utf-8"
    ) as file:

        data = json.load(file)

    result = audit_parameters(data)

    if output_path is None:

        DEFAULT_REPORT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path = (
            DEFAULT_REPORT_DIR
            / (
                input_path.stem
                + "_quality_report.json"
            )
        )

    else:

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=2
        )

    logger.info(
        "质量审核完成：%s",
        output_path
    )

    logger.info(
        "总记录：%s",
        result["statistics"]["total_records"]
    )

    logger.info(
        "通过：%s",
        result["statistics"]["passed_records"]
    )

    logger.info(
        "失败：%s",
        result["statistics"]["failed_records"]
    )

    logger.info(
        "重复：%s",
        result["statistics"]["duplicate_records"]
    )

    return result


# =============================================
# 8. 命令行入口
# =============================================

def main():

    parser = argparse.ArgumentParser(
        description="GLOBAL VFD Parameter Quality Checker"
    )

    parser.add_argument(
        "input",
        nargs="?",
        help="参数提取结果 JSON 文件"
    )

    parser.add_argument(
        "--output",
        help="质量审核报告输出路径"
    )

    args = parser.parse_args()

    if not args.input:

        print("=" * 45)
        print("GLOBAL VFD KNOWLEDGE BASE")
        print("PARAMETER QUALITY CHECKER V1.0")
        print("=" * 45)
        print("参数质量审核器已准备就绪。")
        print("等待参数提取结果 JSON 文件。")

        return

    result = audit_file(
        args.input,
        args.output
    )

    print(
        json.dumps(
            result["statistics"],
            ensure_ascii=False,
            indent=2
        )
    )


if __name__ == "__main__":

    main()
