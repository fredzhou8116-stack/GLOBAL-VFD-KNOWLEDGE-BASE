
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER DATABASE MANAGER
# VERSION: V1.0
#
# Functions:
# 1. Import manually approved parameters
# 2. Validate approval evidence
# 3. Prevent duplicate parameter records
# 4. Search by brand / series / model / code
# 5. Update approved parameter records
# 6. Remove records with explicit confirmation
# 7. Database statistics and integrity checks
#
# SECURITY:
# - No automatic approval
# - No unreviewed records imported
# - No incomplete approval evidence imported
# - No silent overwriting of existing records
# ============================================================

import json
import argparse
import hashlib

from pathlib import Path
from datetime import datetime, timezone
from copy import deepcopy


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_DIR = PROJECT_ROOT / "database"
REPORT_DIR = PROJECT_ROOT / "reports"

PARAMETER_FILE = DATABASE_DIR / "parameters.json"

REVIEW_FILE = (
    REPORT_DIR / "parameter_review_records.json"
)

IMPORT_REPORT_FILE = (
    REPORT_DIR / "parameter_database_import_report.json"
)

DATABASE_REPORT_FILE = (
    REPORT_DIR / "parameter_database_report.json"
)


DATABASE_VERSION = "1.0"


REQUIRED_PARAMETER_FIELDS = [
    "brand",
    "series",
    "model",
    "parameter_code",
    "parameter_name",
]

REQUIRED_SOURCE_FIELDS = [
    "document_sha256",
    "page_number",
]

REQUIRED_REVIEW_FIELDS = [
    "reviewer",
    "reviewed_at",
    "review_notes",
]


# ============================================================
# BASIC UTILITIES
# ============================================================

def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


def ensure_directories():

    DATABASE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def normalize_text(value):

    if value is None:
        return ""

    return str(value).strip()


def load_json(path, default=None):

    path = Path(path)

    if not path.exists():
        return deepcopy(default)

    try:

        with path.open(
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except json.JSONDecodeError as exc:

        raise ValueError(
            f"JSON 文件格式错误: {path}: {exc}"
        )


def save_json(path, data):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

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
            indent=2
        )

    temporary_path.replace(path)


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def empty_database():

    return {
        "database_version": DATABASE_VERSION,
        "database_type": "parameters",
        "last_updated": None,
        "total": 0,
        "records": [],
    }


def load_database():

    database = load_json(
        PARAMETER_FILE,
        default=empty_database()
    )

    if not isinstance(database, dict):

        raise ValueError(
            "正式参数数据库必须是 JSON 对象"
        )

    records = database.get(
        "records",
        []
    )

    if not isinstance(records, list):

        raise ValueError(
            "正式参数数据库 records 必须是列表"
        )

    database.setdefault(
        "database_version",
        DATABASE_VERSION
    )

    database.setdefault(
        "database_type",
        "parameters"
    )

    database.setdefault(
        "last_updated",
        None
    )

    database["total"] = len(records)

    return database


def save_database(database):

    if not isinstance(database, dict):
        raise ValueError("数据库格式错误")

    records = database.get("records", [])

    if not isinstance(records, list):
        raise ValueError("records 必须是列表")

    database["database_version"] = DATABASE_VERSION

    database["database_type"] = "parameters"

    database["last_updated"] = current_time()

    database["total"] = len(records)

    save_json(
        PARAMETER_FILE,
        database
    )


# ============================================================
# PARAMETER IDENTITY
# ============================================================

def parameter_identity(record):

    """
    Unique business identity:

    Brand + Series + Model + Parameter Code

    A parameter with the same code in another model
    is treated as a different parameter.
    """

    return (
        normalize_text(record.get("brand")).lower(),
        normalize_text(record.get("series")).lower(),
        normalize_text(record.get("model")).lower(),
        normalize_text(record.get("parameter_code")).lower(),
    )


def calculate_record_id(record):

    raw = "|".join(
        parameter_identity(record)
    )

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()[:24]


# ============================================================
# RECORD VALIDATION
# ============================================================

def validate_parameter_record(record):

    errors = []

    if not isinstance(record, dict):

        return [
            "参数记录必须是 JSON 对象"
        ]

    for field in REQUIRED_PARAMETER_FIELDS:

        if not normalize_text(
            record.get(field)
        ):

            errors.append(
                f"缺少必需字段: {field}"
            )

    source = record.get(
        "source",
        {}
    )

    if not isinstance(source, dict):

        errors.append(
            "source 必须是 JSON 对象"
        )

        source = {}

    for field in REQUIRED_SOURCE_FIELDS:

        if not normalize_text(
            source.get(field)
        ):

            errors.append(
                f"缺少来源字段: source.{field}"
            )

    review_status = record.get(
        "review_status"
    )

    if review_status != "approved":

        errors.append(
            "审核状态不是 approved"
        )

    if record.get("approved") is not True:

        errors.append(
            "approved 必须为 True"
        )

    last_review = record.get(
        "last_review",
        {}
    )

    if not isinstance(last_review, dict):

        errors.append(
            "last_review 必须是 JSON 对象"
        )

        last_review = {}

    for field in REQUIRED_REVIEW_FIELDS:

        if not normalize_text(
            last_review.get(field)
        ):

            errors.append(
                f"缺少审核记录字段: last_review.{field}"
            )

    evidence = last_review.get(
        "evidence",
        {}
    )

    if not isinstance(evidence, dict):

        errors.append(
            "审核证据必须是 JSON 对象"
        )

        evidence = {}

    if evidence.get(
        "verified_against_official_manual"
    ) is not True:

        errors.append(
            "没有确认已对照官方手册核实"
        )

    if not normalize_text(
        evidence.get("source_url")
    ):

        errors.append(
            "缺少官方手册来源 URL"
        )

    if not normalize_text(
        evidence.get("manual_version")
    ):

        errors.append(
            "缺少手册版本"
        )

    if not normalize_text(
        evidence.get("page_number")
    ):

        errors.append(
            "缺少审核手册页码"
        )

    if not normalize_text(
        evidence.get("document_sha256")
    ):

        errors.append(
            "缺少审核文档 SHA256"
        )

    if source.get("document_sha256"):

        if (
            normalize_text(
                source.get("document_sha256")
            ).lower()
            != normalize_text(
                evidence.get("document_sha256")
            ).lower()
        ):

            errors.append(
                "审核文档 SHA256 与原始提取来源不一致"
            )

    if source.get("page_number"):

        if (
            normalize_text(
                source.get("page_number")
            )
            != normalize_text(
                evidence.get("page_number")
            )
        ):

            errors.append(
                "审核页码与原始提取页码不一致"
            )

    return errors


# ============================================================
# DUPLICATE DETECTION
# ============================================================

def find_duplicate(
    records,
    target_record,
    exclude_record_id=None
):

    target_identity = parameter_identity(
        target_record
    )

    for existing in records:

        if not isinstance(existing, dict):
            continue

        existing_id = existing.get(
            "database_record_id"
        )

        if (
            exclude_record_id
            and existing_id == exclude_record_id
        ):
            continue

        if parameter_identity(
            existing
        ) == target_identity:

            return existing

    return None


# ============================================================
# APPROVED REVIEW RECORDS
# ============================================================

def load_approved_review_records():

    data = load_json(
        REVIEW_FILE,
        default={
            "records": []
        }
    )

    if not isinstance(data, dict):

        raise ValueError(
            "审核记录文件格式错误"
        )

    records = data.get(
        "records",
        []
    )

    if not isinstance(records, list):

        raise ValueError(
            "审核记录 records 必须是列表"
        )

    approved = []

    rejected = []

    for record in records:

        if not isinstance(record, dict):
            rejected.append({
                "reason": "记录格式错误"
            })
            continue

        errors = validate_parameter_record(
            record
        )

        if errors:

            rejected.append({
                "review_id": record.get("review_id"),
                "parameter_code": record.get(
                    "parameter_code"
                ),
                "errors": errors,
            })

            continue

        approved.append(
            deepcopy(record)
        )

    return approved, rejected


# ============================================================
# IMPORT APPROVED PARAMETERS
# ============================================================

def import_approved_parameters():

    ensure_directories()

    approved, rejected = (
        load_approved_review_records()
    )

    database = load_database()

    records = database["records"]

    imported = []

    duplicates = []

    for record in approved:

        duplicate = find_duplicate(
            records,
            record
        )

        if duplicate:

            duplicates.append({
                "parameter_code": record.get(
                    "parameter_code"
                ),
                "brand": record.get("brand"),
                "series": record.get("series"),
                "model": record.get("model"),
                "existing_record_id": duplicate.get(
                    "database_record_id"
                ),
                "reason": "参数唯一标识已存在",
            })

            continue

        new_record = deepcopy(record)

        new_record["database_record_id"] = (
            calculate_record_id(new_record)
        )

        new_record["database_created_at"] = (
            current_time()
        )

        new_record["database_updated_at"] = (
            new_record["database_created_at"]
        )

        new_record["database_status"] = "active"

        records.append(new_record)

        imported.append({
            "database_record_id": (
                new_record["database_record_id"]
            ),
            "brand": new_record.get("brand"),
            "series": new_record.get("series"),
            "model": new_record.get("model"),
            "parameter_code": new_record.get(
                "parameter_code"
            ),
        })

    if imported:

        save_database(database)

    report = {
        "version": DATABASE_VERSION,
        "generated_at": current_time(),
        "automatic_approval": False,
        "source": str(REVIEW_FILE),
        "approved_candidates": len(approved),
        "imported": len(imported),
        "duplicates": len(duplicates),
        "rejected": len(rejected),
        "imported_records": imported,
        "duplicate_records": duplicates,
        "rejected_records": rejected,
        "database_total": len(records),
    }

    save_json(
        IMPORT_REPORT_FILE,
        report
    )

    return report


# ============================================================
# QUERY PARAMETERS
# ============================================================

def search_parameters(
    brand=None,
    series=None,
    model=None,
    parameter_code=None,
    keyword=None,
):

    database = load_database()

    results = []

    for record in database["records"]:

        if not isinstance(record, dict):
            continue

        if brand and (
            normalize_text(
                record.get("brand")
            ).lower()
            != normalize_text(brand).lower()
        ):
            continue

        if series and (
            normalize_text(
                record.get("series")
            ).lower()
            != normalize_text(series).lower()
        ):
            continue

        if model and (
            normalize_text(
                record.get("model")
            ).lower()
            != normalize_text(model).lower()
        ):
            continue

        if parameter_code and (
            normalize_text(
                record.get("parameter_code")
            ).lower()
            != normalize_text(parameter_code).lower()
        ):
            continue

        if keyword:

            searchable = " ".join([
                normalize_text(record.get("brand")),
                normalize_text(record.get("series")),
                normalize_text(record.get("model")),
                normalize_text(record.get("parameter_code")),
                normalize_text(record.get("parameter_name")),
                normalize_text(record.get("description")),
            ]).lower()

            if normalize_text(
                keyword
            ).lower() not in searchable:

                continue

        results.append(
            deepcopy(record)
        )

    return results


# ============================================================
# UPDATE PARAMETER
# ============================================================

def update_parameter(
    database_record_id,
    updates,
    reviewer,
    update_notes,
):

    if not normalize_text(reviewer):
        raise ValueError("必须填写更新人员")

    if not normalize_text(update_notes):
        raise ValueError("必须填写更新说明")

    if not isinstance(updates, dict):
        raise ValueError("updates 必须是 JSON 对象")

    protected_fields = {
        "database_record_id",
        "review_status",
        "approved",
        "review_history",
        "last_review",
        "source",
        "brand",
        "series",
        "model",
        "parameter_code",
    }

    forbidden = protected_fields.intersection(
        updates.keys()
    )

    if forbidden:

        raise ValueError(
            "不允许通过普通更新修改受保护字段: "
            + ", ".join(sorted(forbidden))
        )

    database = load_database()

    target = None

    for record in database["records"]:

        if (
            record.get("database_record_id")
            == database_record_id
        ):

            target = record
            break

    if target is None:

        raise ValueError(
            f"找不到数据库记录: {database_record_id}"
        )

    for key, value in updates.items():

        target[key] = value

    target["database_updated_at"] = current_time()

    target.setdefault(
        "database_change_history",
        []
    )

    target["database_change_history"].append({
        "updated_at": current_time(),
        "reviewer": normalize_text(reviewer),
        "notes": normalize_text(update_notes),
        "updated_fields": list(updates.keys()),
    })

    save_database(database)

    return deepcopy(target)


# ============================================================
# DELETE PARAMETER
# ============================================================

def delete_parameter(
    database_record_id,
    confirm=False,
):

    if confirm is not True:

        raise ValueError(
            "删除操作必须显式设置 confirm=True"
        )

    database = load_database()

    original_count = len(
        database["records"]
    )

    database["records"] = [
        record
        for record in database["records"]
        if record.get("database_record_id")
        != database_record_id
    ]

    if len(database["records"]) == original_count:

        raise ValueError(
            f"找不到数据库记录: {database_record_id}"
        )

    save_database(database)

    return {
        "deleted": True,
        "database_record_id": database_record_id,
        "database_total": len(
            database["records"]
        ),
    }


# ============================================================
# DATABASE STATISTICS
# ============================================================

def database_statistics():

    database = load_database()

    records = database["records"]

    brand_counts = {}

    series_counts = {}

    model_counts = {}

    for record in records:

        brand = normalize_text(
            record.get("brand")
        )

        series = normalize_text(
            record.get("series")
        )

        model = normalize_text(
            record.get("model")
        )

        brand_counts[brand] = (
            brand_counts.get(brand, 0) + 1
        )

        series_key = f"{brand} / {series}"

        series_counts[series_key] = (
            series_counts.get(series_key, 0) + 1
        )

        model_key = (
            f"{brand} / {series} / {model}"
        )

        model_counts[model_key] = (
            model_counts.get(model_key, 0) + 1
        )

    return {
        "database_version": database.get(
            "database_version"
        ),
        "total_parameters": len(records),
        "brand_count": len(brand_counts),
        "series_count": len(series_counts),
        "model_count": len(model_counts),
        "brand_statistics": brand_counts,
        "series_statistics": series_counts,
        "model_statistics": model_counts,
        "last_updated": database.get(
            "last_updated"
        ),
    }


# ============================================================
# DATABASE INTEGRITY CHECK
# ============================================================

def check_database_integrity():

    database = load_database()

    records = database["records"]

    errors = []

    seen = {}

    for index, record in enumerate(records):

        if not isinstance(record, dict):

            errors.append({
                "index": index,
                "error": "记录不是 JSON 对象",
            })

            continue

        identity = parameter_identity(
            record
        )

        if identity in seen:

            errors.append({
                "index": index,
                "error": "发现重复参数",
                "duplicate_of": seen[identity],
                "identity": identity,
            })

        else:

            seen[identity] = index

        if record.get("approved") is not True:

            errors.append({
                "index": index,
                "error": "正式数据库存在未批准记录",
            })

        validation_errors = (
            validate_parameter_record(record)
        )

        for error in validation_errors:

            errors.append({
                "index": index,
                "error": error,
            })

    report = {
        "generated_at": current_time(),
        "total_records": len(records),
        "error_count": len(errors),
        "passed": len(errors) == 0,
        "errors": errors,
    }

    save_json(
        DATABASE_REPORT_FILE,
        report
    )

    return report


# ============================================================
# CLI OUTPUT
# ============================================================

def print_records(records):

    if not records:

        print("没有找到符合条件的参数。")

        return

    for index, record in enumerate(
        records,
        1
    ):

        print("=" * 60)

        print(f"序号: {index}")

        print(
            f"数据库 ID: {record.get('database_record_id')}"
        )

        print(
            f"品牌: {record.get('brand')}"
        )

        print(
            f"系列: {record.get('series')}"
        )

        print(
            f"型号: {record.get('model')}"
        )

        print(
            f"参数编号: {record.get('parameter_code')}"
        )

        print(
            f"参数名称: {record.get('parameter_name')}"
        )

        print(
            f"参数范围: {record.get('parameter_range')}"
        )

        print(
            f"默认值: {record.get('default_value')}"
        )

        print(
            f"状态: {record.get('database_status')}"
        )


# ============================================================
# COMMAND LINE
# ============================================================

def main():

    ensure_directories()

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER DATABASE MANAGER V1.0"
        )
    )

    subparsers = parser.add_subparsers(
        dest="command"
    )

    subparsers.add_parser(
        "init",
        help="初始化正式参数数据库"
    )

    subparsers.add_parser(
        "import-approved",
        help="导入人工审核通过的参数"
    )

    search_parser = subparsers.add_parser(
        "search",
        help="查询正式参数"
    )

    search_parser.add_argument("--brand")
    search_parser.add_argument("--series")
    search_parser.add_argument("--model")
    search_parser.add_argument("--code")
    search_parser.add_argument("--keyword")

    subparsers.add_parser(
        "stats",
        help="数据库统计"
    )

    subparsers.add_parser(
        "check",
        help="检查数据库完整性"
    )

    args = parser.parse_args()

    if args.command == "init":

        if not PARAMETER_FILE.exists():

            save_database(
                empty_database()
            )

            print("正式参数数据库初始化完成。")

        else:

            print(
                "正式参数数据库已存在，未覆盖原文件。"
            )

    elif args.command == "import-approved":

        result = import_approved_parameters()

        print(
            json.dumps(
                result,
                ensure_ascii=False,
                indent=2
            )
        )

    elif args.command == "search":

        records = search_parameters(
            brand=args.brand,
            series=args.series,
            model=args.model,
            parameter_code=args.code,
            keyword=args.keyword,
        )

        print_records(records)

    elif args.command == "stats":

        print(
            json.dumps(
                database_statistics(),
                ensure_ascii=False,
                indent=2
            )
        )

    elif args.command == "check":

        report = check_database_integrity()

        print(
            json.dumps(
                report,
                ensure_ascii=False,
                indent=2
            )
        )

    else:

        parser.print_help()


if __name__ == "__main__":

    main()
