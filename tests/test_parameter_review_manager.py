
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER REVIEW MANAGER TESTS
# VERSION: V1.0
#
# Test coverage:
# 1. Candidate loading
# 2. Pending review queue
# 3. Brand / series / model filtering
# 4. Approval evidence validation
# 5. Approve / reject / needs_more_info
# 6. Review history
# 7. Approved-only export
# 8. Database merge protection
# 9. Review report
# 10. Duplicate export prevention
#
# All tests use temporary directories.
# Production database is not modified.
# ============================================================

import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from processors import parameter_review_manager as manager


class TestParameterReviewManager(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.root = Path(self.temp_dir.name)

        self.report_dir = self.root / "reports"
        self.database_dir = self.root / "database"

        self.report_dir.mkdir()
        self.database_dir.mkdir()

        self.candidate_file = (
            self.report_dir / "parameter_candidates.json"
        )

        self.review_file = (
            self.report_dir / "parameter_review_records.json"
        )

        self.review_report_file = (
            self.report_dir / "parameter_review_report.json"
        )

        self.approved_export_file = (
            self.report_dir / "approved_parameters.json"
        )

        self.parameter_file = (
            self.database_dir / "parameters.json"
        )

        self.records = [
            self.make_candidate(
                brand="INVT",
                series="GD200A",
                model="GD200A-2R2G",
                parameter_code="P00.01",
                parameter_name="运行指令通道",
                page_number=35,
            ),
            self.make_candidate(
                brand="Delta",
                series="C2000",
                model="VFD220C43A",
                parameter_code="00-20",
                parameter_name="运行指令来源",
                page_number=48,
            ),
            self.make_candidate(
                brand="Inovance",
                series="MD500",
                model="MD500T2.2GB",
                parameter_code="F0-02",
                parameter_name="控制方式",
                page_number=62,
            ),
        ]

        self.write_json(
            self.candidate_file,
            {
                "records": self.records
            }
        )

        self.write_json(
            self.review_file,
            {
                "version": "1.0",
                "last_updated": None,
                "total": 0,
                "records": [],
            }
        )

        self.write_json(
            self.parameter_file,
            {
                "database_version": "1.0",
                "database_type": "parameters",
                "last_updated": None,
                "total": 0,
                "records": [],
            }
        )

        self.path_patches = [
            patch.object(
                manager,
                "REPORT_DIR",
                self.report_dir
            ),
            patch.object(
                manager,
                "DATABASE_DIR",
                self.database_dir
            ),
            patch.object(
                manager,
                "PARAMETER_FILE",
                self.parameter_file
            ),
            patch.object(
                manager,
                "DEFAULT_CANDIDATE_FILE",
                self.candidate_file
            ),
            patch.object(
                manager,
                "REVIEW_FILE",
                self.review_file
            ),
            patch.object(
                manager,
                "REVIEW_REPORT_FILE",
                self.review_report_file
            ),
            patch.object(
                manager,
                "APPROVED_EXPORT_FILE",
                self.approved_export_file
            ),
        ]

        for item in self.path_patches:
            item.start()

    def tearDown(self):

        for item in reversed(self.path_patches):
            item.stop()

        self.temp_dir.cleanup()

    # --------------------------------------------------------
    # TEST DATA
    # --------------------------------------------------------

    def make_candidate(
        self,
        brand,
        series,
        model,
        parameter_code,
        parameter_name,
        page_number,
    ):

        return {
            "brand": brand,
            "series": series,
            "model": model,
            "parameter_code": parameter_code,
            "parameter_name": parameter_name,
            "parameter_range": "0-1",
            "default_value": "0",
            "description": "测试参数说明",
            "source": {
                "document_sha256": (
                    "a" * 64
                ),
                "page_number": page_number,
            },
            "extraction": {
                "confidence": 0.95,
                "approved": False,
            },
            "approved": False,
        }

    def write_json(self, path, data):

        path = Path(path)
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
                indent=2
            )

    def read_json(self, path):

        with Path(path).open(
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    def get_candidate_id(self, index=0):

        candidate = manager.normalize_candidate(
            self.records[index]
        )

        return candidate["review_id"]

    def approve_candidate(self, index=0):

        record = self.records[index]

        return manager.review_parameter(
            review_id=self.get_candidate_id(index),
            action="approve",
            reviewer="test_reviewer",
            review_notes="已对照官方手册核实测试记录",
            candidate_file=self.candidate_file,
            source_url=(
                "https://example.com/official-manual.pdf"
            ),
            manual_version="V1.0",
            page_number=record["source"]["page_number"],
            document_sha256=(
                record["source"]["document_sha256"]
            ),
            verified_against_official_manual=True,
        )

    # --------------------------------------------------------
    # 1. CANDIDATE LOADING
    # --------------------------------------------------------

    def test_load_candidates(self):

        records = manager.load_candidates(
            self.candidate_file
        )

        self.assertEqual(len(records), 3)

    def test_normalize_candidate_generates_review_id(self):

        record = manager.normalize_candidate(
            self.records[0]
        )

        self.assertTrue(
            record["review_id"]
        )

    def test_normalized_candidate_is_not_approved(self):

        record = manager.normalize_candidate(
            self.records[0]
        )

        self.assertFalse(
            record["approved"]
        )

        self.assertEqual(
            record["review_status"],
            "pending"
        )

    # --------------------------------------------------------
    # 2. REVIEW QUEUE
    # --------------------------------------------------------

    def test_pending_queue_returns_all_candidates(self):

        records = manager.list_pending(
            candidate_file=self.candidate_file
        )

        self.assertEqual(
            len(records),
            3
        )

    def test_filter_by_brand(self):

        records = manager.list_pending(
            candidate_file=self.candidate_file,
            brand="INVT",
        )

        self.assertEqual(len(records), 1)

        self.assertEqual(
            records[0]["brand"],
            "INVT"
        )

    def test_filter_by_series(self):

        records = manager.list_pending(
            candidate_file=self.candidate_file,
            series="C2000",
        )

        self.assertEqual(len(records), 1)

        self.assertEqual(
            records[0]["series"],
            "C2000"
        )

    def test_filter_by_model(self):

        records = manager.list_pending(
            candidate_file=self.candidate_file,
            model="MD500T2.2GB",
        )

        self.assertEqual(len(records), 1)

        self.assertEqual(
            records[0]["model"],
            "MD500T2.2GB"
        )

    def test_filter_with_no_match(self):

        records = manager.list_pending(
            candidate_file=self.candidate_file,
            brand="UNKNOWN",
        )

        self.assertEqual(
            len(records),
            0
        )

    # --------------------------------------------------------
    # 3. APPROVAL EVIDENCE
    # --------------------------------------------------------

    def test_approval_without_evidence_is_rejected(self):

        review_id = self.get_candidate_id()

        with self.assertRaises(ValueError):

            manager.review_parameter(
                review_id=review_id,
                action="approve",
                reviewer="tester",
                review_notes="测试",
                candidate_file=self.candidate_file,
            )

    def test_approval_without_reviewer_is_rejected(self):

        review_id = self.get_candidate_id()

        with self.assertRaises(ValueError):

            manager.review_parameter(
                review_id=review_id,
                action="approve",
                reviewer="",
                review_notes="测试",
                candidate_file=self.candidate_file,
                source_url="https://example.com/manual.pdf",
                manual_version="V1.0",
                page_number=35,
                document_sha256="a" * 64,
                verified_against_official_manual=True,
            )

    def test_approval_without_review_notes_is_rejected(self):

        review_id = self.get_candidate_id()

        with self.assertRaises(ValueError):

            manager.review_parameter(
                review_id=review_id,
                action="approve",
                reviewer="tester",
                review_notes="",
                candidate_file=self.candidate_file,
                source_url="https://example.com/manual.pdf",
                manual_version="V1.0",
                page_number=35,
                document_sha256="a" * 64,
                verified_against_official_manual=True,
            )

    def test_approval_without_manual_confirmation_is_rejected(self):

        review_id = self.get_candidate_id()

        with self.assertRaises(ValueError):

            manager.review_parameter(
                review_id=review_id,
                action="approve",
                reviewer="tester",
                review_notes="已检查",
                candidate_file=self.candidate_file,
                source_url="https://example.com/manual.pdf",
                manual_version="V1.0",
                page_number=35,
                document_sha256="a" * 64,
                verified_against_official_manual=False,
            )

    def test_approval_with_wrong_hash_is_rejected(self):

        review_id = self.get_candidate_id()

        with self.assertRaises(ValueError):

            manager.review_parameter(
                review_id=review_id,
                action="approve",
                reviewer="tester",
                review_notes="已检查",
                candidate_file=self.candidate_file,
                source_url="https://example.com/manual.pdf",
                manual_version="V1.0",
                page_number=35,
                document_sha256="b" * 64,
                verified_against_official_manual=True,
            )

    def test_approval_with_wrong_page_is_rejected(self):

        review_id = self.get_candidate_id()

        with self.assertRaises(ValueError):

            manager.review_parameter(
                review_id=review_id,
                action="approve",
                reviewer="tester",
                review_notes="已检查",
                candidate_file=self.candidate_file,
                source_url="https://example.com/manual.pdf",
                manual_version="V1.0",
                page_number=99,
                document_sha256="a" * 64,
                verified_against_official_manual=True,
            )

    # --------------------------------------------------------
    # 4. REVIEW ACTIONS
    # --------------------------------------------------------

    def test_approve_parameter(self):

        record = self.approve_candidate()

        self.assertEqual(
            record["review_status"],
            "approved"
        )

        self.assertTrue(
            record["approved"]
        )

    def test_reject_parameter(self):

        record = manager.review_parameter(
            review_id=self.get_candidate_id(),
            action="reject",
            reviewer="tester",
            review_notes="参数编号与手册不一致",
            candidate_file=self.candidate_file,
        )

        self.assertEqual(
            record["review_status"],
            "rejected"
        )

        self.assertFalse(
            record["approved"]
        )

    def test_request_more_information(self):

        record = manager.review_parameter(
            review_id=self.get_candidate_id(),
            action="needs_more_info",
            reviewer="tester",
            review_notes="需要补充手册版本",
            candidate_file=self.candidate_file,
        )

        self.assertEqual(
            record["review_status"],
            "needs_more_info"
        )

        self.assertFalse(
            record["approved"]
        )

    def test_invalid_action_is_rejected(self):

        with self.assertRaises(ValueError):

            manager.review_parameter(
                review_id=self.get_candidate_id(),
                action="unknown",
                reviewer="tester",
                review_notes="测试",
                candidate_file=self.candidate_file,
            )

    def test_unknown_review_id_is_rejected(self):

        with self.assertRaises(ValueError):

            manager.review_parameter(
                review_id="unknown_id",
                action="reject",
                reviewer="tester",
                review_notes="测试",
                candidate_file=self.candidate_file,
            )

    # --------------------------------------------------------
    # 5. REVIEW HISTORY
    # --------------------------------------------------------

    def test_review_history_is_saved(self):

        record = self.approve_candidate()

        self.assertEqual(
            len(record["review_history"]),
            1
        )

        history = record["review_history"][0]

        self.assertEqual(
            history["reviewer"],
            "test_reviewer"
        )

        self.assertTrue(
            history["evidence"][
                "verified_against_official_manual"
            ]
        )

    def test_multiple_reviews_are_preserved(self):

        review_id = self.get_candidate_id()

        manager.review_parameter(
            review_id=review_id,
            action="needs_more_info",
            reviewer="reviewer_1",
            review_notes="需要补充资料",
            candidate_file=self.candidate_file,
        )

        manager.review_parameter(
            review_id=review_id,
            action="reject",
            reviewer="reviewer_2",
            review_notes="核对后发现编号错误",
            candidate_file=self.candidate_file,
        )

        records = manager.load_review_records()

        self.assertEqual(
            len(records[0]["review_history"]),
            2
        )

    def test_rejection_after_approval_removes_approval(self):

        review_id = self.get_candidate_id()

        self.approve_candidate()

        record = manager.review_parameter(
            review_id=review_id,
            action="reject",
            reviewer="reviewer_2",
            review_notes="复核发现问题",
            candidate_file=self.candidate_file,
        )

        self.assertEqual(
            record["review_status"],
            "rejected"
        )

        self.assertFalse(
            record["approved"]
        )

    # --------------------------------------------------------
    # 6. APPROVED RECORDS
    # --------------------------------------------------------

    def test_only_approved_records_are_returned(self):

        self.approve_candidate(0)

        manager.review_parameter(
            review_id=self.get_candidate_id(1),
            action="reject",
            reviewer="tester",
            review_notes="不符合要求",
            candidate_file=self.candidate_file,
        )

        approved = manager.get_approved_records()

        self.assertEqual(
            len(approved),
            1
        )

        self.assertEqual(
            approved[0]["brand"],
            "INVT"
        )

    def test_unreviewed_records_are_not_exported(self):

        result = manager.export_approved_parameters()

        self.assertEqual(
            result["total"],
            0
        )

    def test_approved_export_contains_approval_evidence(self):

        self.approve_candidate()

        result = manager.export_approved_parameters()

        self.assertEqual(
            result["total"],
            1
        )

        exported = result["records"][0]

        self.assertTrue(
            exported["approved"]
        )

        self.assertTrue(
            exported["last_review"]["evidence"][
                "verified_against_official_manual"
            ]
        )

    def test_export_does_not_merge_by_default(self):

        self.approve_candidate()

        result = manager.export_approved_parameters()

        database = self.read_json(
            self.parameter_file
        )

        self.assertFalse(
            result["merged_into_database"]
        )

        self.assertEqual(
            database["total"],
            0
        )

    def test_explicit_merge_adds_approved_records(self):

        self.approve_candidate()

        result = manager.export_approved_parameters(
            merge_into_database=True
        )

        database = self.read_json(
            self.parameter_file
        )

        self.assertTrue(
            result["merged_into_database"]
        )

        self.assertEqual(
            database["total"],
            1
        )

    def test_repeated_merge_does_not_duplicate_records(self):

        self.approve_candidate()

        manager.export_approved_parameters(
            merge_into_database=True
        )

        manager.export_approved_parameters(
            merge_into_database=True
        )

        database = self.read_json(
            self.parameter_file
        )

        self.assertEqual(
            database["total"],
            1
        )

    # --------------------------------------------------------
    # 7. REVIEW REPORT
    # --------------------------------------------------------

    def test_review_report_counts_statuses(self):

        self.approve_candidate(0)

        manager.review_parameter(
            review_id=self.get_candidate_id(1),
            action="reject",
            reviewer="tester",
            review_notes="编号错误",
            candidate_file=self.candidate_file,
        )

        manager.review_parameter(
            review_id=self.get_candidate_id(2),
            action="needs_more_info",
            reviewer="tester",
            review_notes="需要补充资料",
            candidate_file=self.candidate_file,
        )

        report = manager.generate_review_report()

        self.assertEqual(
            report["total"],
            3
        )

        self.assertEqual(
            report["approved"],
            1
        )

        self.assertEqual(
            report["rejected"],
            1
        )

        self.assertEqual(
            report["needs_more_info"],
            1
        )

        self.assertEqual(
            report["pending"],
            0
        )

        self.assertFalse(
            report["automatic_approval"]
        )

    def test_review_report_file_is_created(self):

        manager.generate_review_report()

        self.assertTrue(
            self.review_report_file.exists()
        )

    # --------------------------------------------------------
    # 8. DATABASE SAFETY
    # --------------------------------------------------------

    def test_database_is_unchanged_without_explicit_merge(self):

        before = self.read_json(
            self.parameter_file
        )

        self.approve_candidate()

        manager.export_approved_parameters()

        after = self.read_json(
            self.parameter_file
        )

        self.assertEqual(
            before,
            after
        )

    def test_rejected_record_never_enters_database(self):

        manager.review_parameter(
            review_id=self.get_candidate_id(),
            action="reject",
            reviewer="tester",
            review_notes="测试驳回",
            candidate_file=self.candidate_file,
        )

        manager.export_approved_parameters(
            merge_into_database=True
        )

        database = self.read_json(
            self.parameter_file
        )

        self.assertEqual(
            database["total"],
            0
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
