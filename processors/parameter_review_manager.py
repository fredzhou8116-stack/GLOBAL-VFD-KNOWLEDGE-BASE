
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER REVIEW MANAGER
# VERSION: V1.0
#
# Functions:
# 1. Load extracted parameter candidates
# 2. List pending review records
# 3. Filter records by brand / series / model
# 4. Approve / reject / request more information
# 5. Record reviewer, time, evidence and review notes
# 6. Export approved records only
#
# IMPORTANT:
# No automatic approval.
# Approval requires official manual verification evidence.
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

DEFAULT_CANDIDATE_FILE = (
    REPORT_DIR / "parameter_candidates.json"
)

REVIEW_FILE = (
    REPORT_DIR / "parameter_review_records.json"
)

REVIEW_REPORT_FILE = (
    REPORT_DIR / "parameter_review_report.json"
)

APPROVED_EXPORT_FILE = (
    REPORT_DIR / "approved_parameters.json"
)


REVIEW_STATUSES = {
    "pending",
    "approved",
    "rejected",
    "needs_more_info",
}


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


REQUIRED_EVIDENCE_FIELDS = [
    "source_url",
    "manual_version",
]


# ============================================================
# BASIC UTILITIES
# ============================================================

def current_time():
    return datetime.now(timezone.utc).isoformat()


def ensure_directories():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)


def load_json(path, default=None):
    path = Path(path)

    if not path.exists():
        return deepcopy(default)

    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"JSON 文件格式错误: {path}: {exc}"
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
            indent=2
        )

    temporary_path.replace(path)


def normalize_text(value):
    if value is None:
        return ""

    return str(value).strip()


def calculate_record_id(record):
    """
    Generate a stable ID from source and parameter identity.
    """

    source = record.get("source", {})

    raw = "|".join([
        normalize_text(record.get("brand")),
        normalize_text(record.get("series")),
        normalize_text(record.get("model")),
        normalize_text(record.get("parameter_code")),
        normalize_text(source.get("document_sha256")),
        normalize_text(source.get("page_number")),
    ])

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()[:20]


# ============================================================
# DATA LOADING
# ============================================================

def load_candidates(candidate_file=None):

    path = Path(
        candidate_file or DEFAULT_CANDIDATE_FILE
    )

    data = load_json(
        path,
        default={"records": []}
    )

    if isinstance(data, list):
        records = data

    elif isinstance(data, dict):
        records = data.get("records", [])

    else:
        raise ValueError(
            "候选参数文件必须是 JSON 列表或包含 records 的对象"
        )

    if not isinstance(records, list):
        raise ValueError(
            "候选参数 records 必须是列表"
        )

    return records


def load_review_records():

    data = load_json(
        REVIEW_FILE,
        default={
            "version": "1.0",
            "last_updated": None,
            "total": 0,
            "records": [],
        }
    )

    if not isinstance(data, dict):
        raise ValueError(
            "审核记录文件格式错误"
        )

    records = data.get("records", [])

    if not isinstance(records, list):
        raise ValueError(
            "审核记录 records 必须是列表"
        )

    return records


def save_review_records(records):

    data = {
        "version": "1.0",
        "last_updated": current_time(),
        "total": len(records),
        "records": records,
    }

    save_json(REVIEW_FILE, data)


# ============================================================
# CANDIDATE NORMALIZATION
# ============================================================

def normalize_candidate(candidate):

    if not isinstance(candidate, dict):
        raise ValueError(
            "参数候选记录必须是 JSON 对象"
        )

    record = deepcopy(candidate)

    record.setdefault("source", {})
    record.setdefault("extraction", {})

    if not isinstance(record["source"], dict):
        record["source"] = {}

    if not isinstance(record["extraction"], dict):
        record["extraction"] = {}

    record_id = (
        record.get("review_id")
        or calculate_record_id(record)
    )

    record["review_id"] = record_id

    record.setdefault(
        "review_status",
        "pending"
    )

    record.setdefault(
        "review_history",
        []
    )

    record.setdefault(
        "approved",
        False
    )

    # Extracted records must never be
    # automatically treated as approved.

    if record["review_status"] not in REVIEW_STATUSES:
        record["review_status"] = "pending"

    if record["review_status"] != "approved":
        record["approved"] = False

    return record


# ============================================================
# REVIEW QUEUE
# ============================================================

def build_review_queue(
    candidate_file=None,
    brand=None,
    series=None,
    model=None,
    status="pending",
):

    candidates = load_candidates(candidate_file)

    existing_reviews = load_review_records()

    review_map = {
        item.get("review_id"): item
        for item in existing_reviews
        if isinstance(item, dict)
    }

    results = []

    for candidate in candidates:

        record = normalize_candidate(candidate)

        record_id = record["review_id"]

        if record_id in review_map:

            old_record = review_map[record_id]

            # Keep existing human review history.
            record["review_history"] = deepcopy(
                old_record.get("review_history", [])
            )

            record["review_status"] = old_record.get(
                "review_status",
                "pending"
            )

            record["approved"] = (
                record["review_status"] == "approved"
            )

            record["last_review"] = deepcopy(
                old_record.get("last_review")
            )

        if brand and normalize_text(
            record.get("brand")
        ).lower() != normalize_text(brand).lower():
            continue

        if series and normalize_text(
            record.get("series")
        ).lower() != normalize_text(series).lower():
            continue

        if model and normalize_text(
            record.get("model")
        ).lower() != normalize_text(model).lower():
            continue

        if status and record.get(
            "review_status"
        ) != status:
            continue

        results.append(record)

    return results


def list_pending(
    candidate_file=None,
    brand=None,
    series=None,
    model=None,
):

    return build_review_queue(
        candidate_file=candidate_file,
        brand=brand,
        series=series,
        model=model,
        status="pending",
    )


# ============================================================
# REVIEW EVIDENCE VALIDATION
# ============================================================

def validate_approval_evidence(
    record,
    reviewer,
    review_notes,
    source_url,
    manual_version,
    page_number,
    document_sha256,
    verified_against_official_manual,
):

    errors = []

    for field in REQUIRED_PARAMETER_FIELDS:

        if not normalize_text(record.get(field)):
            errors.append(
                f"缺少参数字段: {field}"
            )

    source = record.get("source", {})

    if not isinstance(source, dict):
        source = {}

    for field in REQUIRED_SOURCE_FIELDS:

        value = source.get(field)

        if value is None or normalize_text(value) == "":
            errors.append(
                f"缺少原始来源字段: source.{field}"
            )

    if not normalize_text(reviewer):
        errors.append("必须填写审核人")

    if not normalize_text(review_notes):
        errors.append("必须填写审核意见")

    if not verified_against_official_manual:
        errors.append(
            "必须明确确认已对照官方手册核实"
        )

    if not normalize_text(source_url):
        errors.append("必须填写官方手册来源 URL")

    if not normalize_text(manual_version):
        errors.append("必须填写手册版本")

    if page_number is None or normalize_text(
        page_number
    ) == "":
        errors.append("必须填写手册页码")

    if not normalize_text(document_sha256):
        errors.append("必须填写文档 SHA256")

    original_hash = normalize_text(
        source.get("document_sha256")
    )

    if (
        original_hash
        and normalize_text(document_sha256).lower()
        != original_hash.lower()
    ):
        errors.append(
            "审核使用的文档 SHA256 与提取来源不一致"
        )

    original_page = normalize_text(
        source.get("page_number")
    )

    if (
        original_page
        and normalize_text(page_number)
        != original_page
    ):
        errors.append(
            "审核页码与原始提取页码不一致"
        )

    return errors


# ============================================================
# REVIEW ACTION
# ============================================================

def review_parameter(
    review_id,
    action,
    reviewer,
    review_notes,
    candidate_file=None,
    source_url=None,
    manual_version=None,
    page_number=None,
    document_sha256=None,
    verified_against_official_manual=False,
):

    action = normalize_text(action).lower()

    action_map = {
        "approve": "approved",
        "approved": "approved",
        "reject": "rejected",
        "rejected": "rejected",
        "needs_more_info": "needs_more_info",
    }

    if action not in action_map:
        raise ValueError(
            "不支持的审核操作。"
            "可选: approve / reject / needs_more_info"
        )

    new_status = action_map[action]

    candidates = load_candidates(candidate_file)

    records = load_review_records()

    review_map = {
        item.get("review_id"): item
        for item in records
        if isinstance(item, dict)
    }

    candidate_record = None

    for candidate in candidates:

        normalized = normalize_candidate(candidate)

        if normalized["review_id"] == review_id:
            candidate_record = normalized
            break

    if candidate_record is None:
        raise ValueError(
            f"找不到参数候选记录: {review_id}"
        )

    old_record = review_map.get(
        review_id,
        candidate_record
    )

    record = deepcopy(candidate_record)

    record["review_history"] = deepcopy(
        old_record.get("review_history", [])
    )

    record["last_review"] = deepcopy(
        old_record.get("last_review")
    )

    if new_status == "approved":

        errors = validate_approval_evidence(
            record=record,
            reviewer=reviewer,
            review_notes=review_notes,
            source_url=source_url,
            manual_version=manual_version,
            page_number=page_number,
            document_sha256=document_sha256,
            verified_against_official_manual=(
                verified_against_official_manual
            ),
        )

        if errors:
            raise ValueError(
                "禁止批准该参数，审核证据不完整:\n- "
                + "\n- ".join(errors)
            )

    else:

        if not normalize_text(reviewer):
            raise ValueError(
                "必须填写审核人"
            )

        if not normalize_text(review_notes):
            raise ValueError(
                "必须填写审核意见"
            )

    review_time = current_time()

    evidence = {
        "verified_against_official_manual": bool(
            verified_against_official_manual
        ),
        "source_url": normalize_text(source_url),
        "manual_version": normalize_text(manual_version),
        "page_number": page_number,
        "document_sha256": normalize_text(
            document_sha256
        ),
    }

    history_item = {
        "status": new_status,
        "reviewer": normalize_text(reviewer),
        "reviewed_at": review_time,
        "review_notes": normalize_text(review_notes),
        "evidence": evidence,
    }

    record["review_status"] = new_status

    record["approved"] = (
        new_status == "approved"
    )

    record["last_review"] = history_item

    record["review_history"].append(
        history_item
    )

    # A previous approval must not survive
    # a rejection or a request for more information.

    if new_status != "approved":
        record["approved"] = False

    review_map[review_id] = record

    updated_records = list(
        review_map.values()
    )

    save_review_records(updated_records)

    return record


# ============================================================
# APPROVED RECORD FILTER
# ============================================================

def get_approved_records():

    records = load_review_records()

    approved = []

    for record in records:

        if not isinstance(record, dict):
            continue

        if (
            record.get("review_status") == "approved"
            and record.get("approved") is True
        ):
            approved.append(deepcopy(record))

    return approved


# ============================================================
# APPROVED DATABASE EXPORT
# ============================================================

def export_approved_parameters(
    output_file=None,
    merge_into_database=False,
):

    approved_records = get_approved_records()

    clean_records = []

    for record in approved_records:

        # Export only records with explicit
        # human approval and evidence.

        last_review = record.get(
            "last_review",
            {}
        )

        evidence = last_review.get(
            "evidence",
            {}
        )

        if not isinstance(evidence, dict):
            continue

        if not evidence.get(
            "verified_against_official_manual"
        ):
            continue

        if not last_review.get("reviewer"):
            continue

        if not last_review.get("review_notes"):
            continue

        clean_record = deepcopy(record)

        clean_record["approved"] = True

        clean_records.append(clean_record)

    output = {
        "database_version": "1.0",
        "database_type": "approved_parameters",
        "last_updated": current_time(),
        "total": len(clean_records),
        "records": clean_records,
    }

    destination = Path(
        output_file or APPROVED_EXPORT_FILE
    )

    save_json(destination, output)

    if merge_into_database:

        database = load_json(
            PARAMETER_FILE,
            default={
                "database_version": "1.0",
                "database_type": "parameters",
                "last_updated": None,
                "total": 0,
                "records": [],
            }
        )

        existing = database.get(
            "records",
            []
        )

        if not isinstance(existing, list):
            raise ValueError(
                "正式参数数据库 records 格式错误"
            )

        existing_ids = {
            calculate_record_id(item)
            for item in existing
            if isinstance(item, dict)
        }

        added = 0

        for record in clean_records:

            record_id = calculate_record_id(
                record
            )

            if record_id in existing_ids:
                continue

            existing.append(
                deepcopy(record)
            )

            existing_ids.add(record_id)

            added += 1

        database["records"] = existing

        database["total"] = len(existing)

        database["last_updated"] = current_time()

        save_json(
            PARAMETER_FILE,
            database
        )

        output["merged_into_database"] = True

        output["new_records_added"] = added

    else:

        output["merged_into_database"] = False

    return output


# ============================================================
# REVIEW REPORT
# ============================================================

def generate_review_report():

    records = load_review_records()

    report = {
        "generated_at": current_time(),
        "total": len(records),
        "pending": 0,
        "approved": 0,
        "rejected": 0,
        "needs_more_info": 0,
        "approved_for_export": 0,
        "automatic_approval": False,
        "records": [],
    }

    for record in records:

        status = record.get(
            "review_status",
            "pending"
        )

        if status in report:
            report[status] += 1

        if (
            status == "approved"
            and record.get("approved") is True
        ):
            report["approved_for_export"] += 1

        report["records"].append({
            "review_id": record.get("review_id"),
            "brand": record.get("brand"),
            "series": record.get("series"),
            "model": record.get("model"),
            "parameter_code": record.get(
                "parameter_code"
            ),
            "parameter_name": record.get(
                "parameter_name"
            ),
            "review_status": status,
        })

    save_json(
        REVIEW_REPORT_FILE,
        report
    )

    return report


# ============================================================
# CLI
# ============================================================

def print_records(records):

    if not records:
        print("没有符合条件的参数记录。")
        return

    for index, record in enumerate(records, 1):

        print("=" * 60)

        print(f"序号: {index}")

        print(
            f"审核 ID: {record.get('review_id')}"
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
            f"审核状态: {record.get('review_status')}"
        )

        print(
            f"审核意见: {record.get('last_review', {}).get('review_notes', '')}"
        )


def main():

    ensure_directories()

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER REVIEW MANAGER V1.0"
        )
    )

    subparsers = parser.add_subparsers(
        dest="command"
    )

    # List pending records

    pending_parser = subparsers.add_parser(
        "pending"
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

    pending_parser.add_argument(
        "--candidate-file"
    )

    # Show all review records

    subparsers.add_parser(
        "report"
    )

    # Export approved records

    export_parser = subparsers.add_parser(
        "export"
    )

    export_parser.add_argument(
        "--merge",
        action="store_true"
    )

    export_parser.add_argument(
        "--output"
    )

    args = parser.parse_args()

    if args.command == "pending":

        records = list_pending(
            candidate_file=args.candidate_file,
            brand=args.brand,
            series=args.series,
            model=args.model,
        )

        print_records(records)

    elif args.command == "report":

        report = generate_review_report()

        print(
            json.dumps(
                report,
                ensure_ascii=False,
                indent=2
            )
        )

    elif args.command == "export":

        result = export_approved_parameters(
            output_file=args.output,
            merge_into_database=args.merge,
        )

        print(
            json.dumps(
                result,
                ensure_ascii=False,
                indent=2
            )
        )

    else:

        parser.print_help()


if __name__ == "__main__":

    main()
