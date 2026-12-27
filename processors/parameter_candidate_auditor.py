# -*- coding: utf-8 -*-
"""
GLOBAL VFD KNOWLEDGE BASE
Parameter Candidate Auditor V1.0

只审计自动提取候选，不批准、不写入正式数据库。
"""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
CODE_RE = re.compile(r"^(?:P\\d{1,3}[.-]\\d{1,3}|F\\d{1,3}[.-]\\d{1,3}|H\\d{1,3}[.-]\\d{1,3}|PR?\\.?\\d{1,3}[.-]\\d{1,3}|[AC]\\d{3,4})$", re.I)


def _records(data):
    if isinstance(data, list):
        return data, {}
    if not isinstance(data, dict):
        raise ValueError("候选文件顶层必须是 JSON 对象或数组")
    records = data.get("records")
    if records is None:
        records = data.get("parameters", [])
    if not isinstance(records, list):
        raise ValueError("records/parameters 必须是数组")
    return records, data


def audit_candidates(data, expected_brand=None, expected_series=None,
                     expected_model=None, page_min=None, page_max=None):
    records, metadata = _records(data)
    issues = []
    seen = defaultdict(list)
    counts = defaultdict(int)

    for index, record in enumerate(records):
        prefix = f"records[{index}]"
        if not isinstance(record, dict):
            issues.append({"index": index, "severity": "error",
                           "code": "record_not_object", "message": f"{prefix} 不是对象"})
            counts["error"] += 1
            continue

        code = str(record.get("parameter_code") or "").strip().upper()
        source = record.get("source") if isinstance(record.get("source"), dict) else {}
        extraction = record.get("extraction") if isinstance(record.get("extraction"), dict) else {}

        def add(severity, code_name, message):
            issues.append({"index": index, "parameter_code": code or None,
                           "severity": severity, "code": code_name, "message": message})
            counts[severity] += 1

        if not code:
            add("error", "missing_parameter_code", "缺少参数编号")
        elif not CODE_RE.fullmatch(code):
            add("warning", "unrecognized_parameter_code", f"参数编号格式未被当前规则识别：{code}")

        for field, expected in (("brand", expected_brand), ("series", expected_series), ("model", expected_model)):
            actual = record.get(field)
            if not actual:
                add("error", f"missing_{field}", f"缺少 {field}")
            elif expected and str(actual).casefold() != str(expected).casefold():
                add("error", f"{field}_mismatch", f"{field} 与本次审计目标不一致：{actual}")

        digest = source.get("document_sha256")
        if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
            add("error", "invalid_document_hash", "来源缺少有效的 64 位 SHA256")

        page = source.get("page_number")
        if not isinstance(page, int) or isinstance(page, bool) or page < 1:
            add("error", "invalid_page_number", "来源页码必须是正整数")
        elif page_min is not None and page < page_min:
            add("warning", "page_before_scope", f"页码 {page} 早于指定范围 {page_min}-{page_max}")
        elif page_max is not None and page > page_max:
            add("warning", "page_after_scope", f"页码 {page} 晚于指定范围 {page_min}-{page_max}")

        if not (source.get("context") or source.get("raw_row")):
            add("warning", "missing_source_excerpt", "缺少原文上下文或原始表格行，难以人工追溯")

        for field in ("parameter_name", "parameter_range", "default_value", "description"):
            if record.get(field) in (None, ""):
                add("warning", f"missing_{field}", f"未提取到 {field}，需回看手册原文")

        confidence = extraction.get("confidence")
        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= confidence <= 1:
            add("error", "invalid_confidence", "提取置信度必须是 0 到 1 之间的数值")

        if extraction.get("approved") is not False:
            add("error", "approval_guard", "候选必须保持 approved=false")
        if extraction.get("needs_manual_review") is not True:
            add("error", "manual_review_guard", "候选必须保持 needs_manual_review=true")

        if code and page and digest:
            key = (str(record.get("brand")), str(record.get("model")), code, page, digest)
            seen[key].append(index)

    for key, indexes in seen.items():
        if len(indexes) > 1:
            for index in indexes[1:]:
                issues.append({"index": index, "parameter_code": key[2],
                               "severity": "warning", "code": "duplicate_candidate",
                               "message": f"同一型号、同一文档、同一页出现重复候选；首次索引 {indexes[0]}"})
                counts["warning"] += 1

    return {
        "auditor_version": "1.0",
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "source_document": metadata.get("source_document", {}),
        "target": {"brand": expected_brand, "series": expected_series, "model": expected_model},
        "statistics": {
            "candidate_count": len(records),
            "error_count": counts["error"],
            "warning_count": counts["warning"],
            "passed_candidate_count": max(0, len(records) - len({i["index"] for i in issues if i["severity"] == "error"}))
        },
        "quality_control": {
            "automatic_approval": False,
            "database_write": False,
            "manual_review_required": True,
            "approved_for_database": False
        },
        "issues": issues
    }


def main():
    parser = argparse.ArgumentParser(description="Audit extracted VFD parameter candidates (read-only)")
    parser.add_argument("input", help="候选参数 JSON 文件")
    parser.add_argument("--output", help="审计报告 JSON 输出路径")
    parser.add_argument("--brand")
    parser.add_argument("--series")
    parser.add_argument("--model")
    parser.add_argument("--page-min", type=int)
    parser.add_argument("--page-max", type=int)
    args = parser.parse_args()

    if args.page_min and args.page_max and args.page_min > args.page_max:
        parser.error("--page-min 不能大于 --page-max")

    with open(args.input, "r", encoding="utf-8") as stream:
        data = json.load(stream)
    report = audit_candidates(data, args.brand, args.series, args.model,
                              args.page_min, args.page_max)
    output = Path(args.output) if args.output else Path(args.input).with_name(Path(args.input).stem + "_audit.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["statistics"], ensure_ascii=False, indent=2))
    print(f"审计报告：{output}")


if __name__ == "__main__":
    main()
