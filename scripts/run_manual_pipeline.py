# -*- coding: utf-8 -*-
"""End-to-end, review-only pipeline for user-supplied VFD manuals."""
import argparse
import json
import re
import sys
from pathlib import Path
from datetime import datetime, timezone

# Make the repository root importable when this file is executed as a script.
# This also supports namespace-package imports in GitHub Actions.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from collectors.document_parser import parse_pdf
from collectors.parameter_extractor import extract_from_parsed_document
from processors.parameter_candidate_auditor import audit_candidates


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--brand", required=True)
    ap.add_argument("--series", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--output-dir", default="reports/automated_pipeline")
    args = ap.parse_args()

    pdf = Path(args.pdf)
    if not pdf.is_file() or pdf.suffix.lower() != ".pdf":
        raise SystemExit(f"Input PDF not found or invalid: {pdf}")

    out = Path(args.output_dir)
    parsed_dir = out / "parsed"
    candidate_dir = out / "candidates"
    audit_dir = out / "audit"
    for directory in (parsed_dir, candidate_dir, audit_dir):
        directory.mkdir(parents=True, exist_ok=True)

    parsed_path = parsed_dir / (pdf.stem + "_parsed.json")
    parsed = parse_pdf(pdf, parsed_path)
    if not parsed.get("pages"):
        raise SystemExit("PDF parser returned no pages")

    extracted_path = candidate_dir / (pdf.stem + "_all_candidates.json")
    extracted = extract_from_parsed_document(
        parsed_path, extracted_path,
        brand=args.brand, series=args.series, model=args.model
    )

    records = extracted.get("parameters", [])
    mentions = extracted.get("parameter_mentions", [])
    quarantined = extracted.get("quarantined_table_candidates", [])
    # Keep source references and uncertain table rows visible, but never mix them
    # into the parameter candidate list that reviewers may approve.
    for item in records:
        code = str(item.get("parameter_code") or "").upper()
        match = re.match(r"^P(\d{2})[.-]", code)
        item["parameter_group"] = "P" + match.group(1) if match else "OTHER"

    groups = {}
    for item in records:
        group = item["parameter_group"]
        groups[group] = groups.get(group, 0) + 1

    candidate_payload = {
        "pipeline_version": "1.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_document": {
            "file_name": parsed["file"]["file_name"],
            "document_sha256": parsed["file"]["file_sha256"],
            "page_count": parsed["statistics"]["page_count"],
            "parser_quality": parsed.get("quality", {}),
            "source_status": "user_supplied_manual_copy_pending_official_version_verification"
        },
        "device": {"brand": args.brand, "series": args.series, "model": args.model},
        "statistics": {"candidate_count": len(records), "parameter_groups": groups},
        "records": records,
        "parameter_mentions": mentions,
        "quarantined_table_candidates": quarantined,
        "quality_control": {
            "automatic_approval": False,
            "database_write": False,
            "manual_review_required": True,
            "approved_for_database": False,
            "candidate_source_policy": "table_header_mapped_only",
            "body_parameter_codes_are_references_only": True
        }
    }
    candidate_path = candidate_dir / (pdf.stem + "_review_candidates.json")
    candidate_path.write_text(json.dumps(candidate_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    audit = audit_candidates(
        candidate_payload,
        expected_brand=args.brand,
        expected_series=args.series,
        expected_model=args.model
    )
    audit_path = audit_dir / (pdf.stem + "_audit.json")
    audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "pipeline_version": "1.0",
        "input_pdf": str(pdf),
        "pdf_pages": parsed["statistics"]["page_count"],
        "table_page_count": parsed["statistics"]["table_page_count"],
        "candidate_count": len(records),
        "parameter_mention_count": len(mentions),
        "quarantined_table_candidate_count": len(quarantined),
        "parameter_groups": groups,
        "audit_statistics": audit["statistics"],
        "database_write": False,
        "automatic_approval": False,
        "review_candidates": str(candidate_path),
        "audit_report": str(audit_path)
    }
    summary_path = out / "pipeline_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    # Missing provenance or invalid candidate shape fails CI; warnings remain review items.
    if audit["statistics"]["error_count"] > 0:
        raise SystemExit("Candidate audit found errors; inspect audit report.")
    if not records:
        raise SystemExit("No parameter candidates were extracted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
