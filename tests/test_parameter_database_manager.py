
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER DATABASE MANAGER TESTS
# VERSION: V1.0
#
# Test coverage:
# 1. Database initialization
# 2. Approved-only import
# 3. Approval evidence validation
# 4. Duplicate detection
# 5. Parameter search
# 6. Parameter update
# 7. Protected field validation
# 8. Explicit deletion
# 9. Database statistics
# 10. Database integrity
#
# All tests use temporary directories.
# Production database is not modified.
# ============================================================

import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from processors import parameter_database_manager as manager


class TestParameterDatabaseManager(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.root = Path(self.temp_dir.name)

        self.database_dir = self.root / "database"
        self.report_dir = self.root / "reports"

        self.database_dir.mkdir()
        self.report_dir.mkdir()

        self.parameter_file = (
            self.database_dir / "parameters.json"
        )

        self.review_file = (
            self.report_dir / "parameter_review_records.json"
        )

        self.import_report_file = (
            self.report_dir / "parameter_database_import_report.json"
        )

        self.database_report_file = (
            self.report_dir / "parameter_database_report.json"
        )

        self.candidates = [
            self.make_approved_record(
                brand="INVT",
                series="GD200A",
                model="GD200A-2R2G",
                parameter_code="P00.01",
                parameter_name="运行指令通道",
                page_number=35,
            ),
            self.make_approved_record(
                brand="Delta",
                series="C2000",
                model="VFD220C43A",
                parameter_code="00-20",
                parameter_name="运行指令来源",
                page_number=48,
            ),
            self.make_approved_record(
                brand="Inovance",
                series="MD500",
                model="MD500T2.2GB",
                parameter_code="F0-02",
                parameter_name="控制方式",
                page_number=62,
            ),
        ]

        self.write_json(
            self.review_file,
            {
                "version": "1.0",
                "total": len(self.candidates),
                "records": self.candidates,
            }
        )

        self.write_json(
            self.parameter_file,
            manager.empty_database()
        )

        self.path_patches = [
            patch.object(
                manager,
                "PROJECT_ROOT",
                self.root
            ),
            patch.object(
                manager,
                "DATABASE_DIR",
                self.database_dir
            ),
            patch.object(
                manager,
                "REPORT_DIR",
                self.report_dir
            ),
            patch.object(
                manager,
                "PARAMETER_FILE",
                self.parameter_file
            ),
            patch.object(
                manager,
                "REVIEW_FILE",
                self.review_file
            ),
            patch.object(
                manager,
                "IMPORT_REPORT_FILE",
                self.import_report_file
            ),
            patch.object(
                manager,
                "DATABASE_REPORT_FILE",
                self.database_report_file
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

    def make_approved_record(
        self,
        brand,
        series,
        model,
        parameter_code,
        parameter_name,
        page_number,
    ):

        document_hash = "a" * 64

        return {
            "review_id": (
                f"{brand}-{series}-{model}-{parameter_code}"
            ),
            "brand": brand,
            "series": series,
            "model": model,
            "parameter_code": parameter_code,
            "parameter_name": parameter_name,
            "parameter_range": "0-1",
            "default_value": "0",
            "description": "测试参数说明",
            "source": {
                "document_sha256": document_hash,
                "page_number": page_number,
            },
            "extraction": {
                "confidence": 0.95,
            },
            "review_status": "approved",
            "approved": True,
            "last_review": {
                "reviewer": "test_reviewer",
                "reviewed_at": "2026-12-21T10:00:00+00:00",
                "review_notes": "已对照官方手册核实",
                "evidence": {
                    "verified_against_official_manual": True,
                    "source_url": (
                        "https://example.com/manual.pdf"
                    ),
                    "manual_version": "V1.0",
                    "page_number": page_number,
                    "document_sha256": document_hash,
                },
            },
            "review_history": [],
        }

    def write_json(self, path, data):

        path = Path(path)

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

    def import_records(self):

        return manager.import_approved_parameters()

    def get_database_records(self):

        return manager.load_database()["records"]

    def import_and_get_first(self):

        self.import_records()

        records = self.get_database_records()

        return records[0]

    # --------------------------------------------------------
    # 1. DATABASE INITIALIZATION
    # --------------------------------------------------------

    def test_empty_database_structure(self):

        database = manager.empty_database()

        self.assertEqual(
            database["database_version"],
            "1.0"
        )

        self.assertEqual(
            database["database_type"],
            "parameters"
        )

        self.assertEqual(
            database["total"],
            0
        )

        self.assertEqual(
            database["records"],
            []
        )

    def test_load_database(self):

        database = manager.load_database()

        self.assertEqual(
            database["total"],
            0
        )

    def test_save_database_updates_total(self):

        database = manager.empty_database()

        database["records"] = [
            {"parameter_code": "P00.01"}
        ]

        manager.save_database(database)

        saved = manager.load_database()

        self.assertEqual(
            saved["total"],
            1
        )

    def test_init_does_not_overwrite_existing_database(self):

        original = manager.load_database()

        original["records"] = [
            {"parameter_code": "KEEP"}
        ]

        manager.save_database(original)

        before = self.read_json(
            self.parameter_file
        )

        # Simulate CLI initialization behavior.
        if not manager.PARAMETER_FILE.exists():

            manager.save_database(
                manager.empty_database()
            )

        after = self.read_json(
            self.parameter_file
        )

        self.assertEqual(before, after)

    # --------------------------------------------------------
    # 2. APPROVED-ONLY IMPORT
    # --------------------------------------------------------

    def test_import_approved_parameters(self):

        report = self.import_records()

        self.assertEqual(
            report["imported"],
            3
        )

        self.assertEqual(
            report["database_total"],
            3
        )

    def test_imported_records_have_database_ids(self):

        self.import_records()

        records = self.get_database_records()

        for record in records:

            self.assertTrue(
                record["database_record_id"]
            )

    def test_imported_records_are_active(self):

        self.import_records()

        records = self.get_database_records()

        for record in records:

            self.assertEqual(
                record["database_status"],
                "active"
            )

    def test_unapproved_record_is_rejected(self):

        invalid = dict(self.candidates[0])

        invalid["review_status"] = "pending"
        invalid["approved"] = False

        self.write_json(
            self.review_file,
            {"records": [invalid]}
        )

        report = self.import_records()

        self.assertEqual(
            report["imported"],
            0
        )

        self.assertEqual(
            report["rejected"],
            1
        )

    def test_missing_approval_evidence_is_rejected(self):

        invalid = dict(self.candidates[0])

        invalid["last_review"] = {
            "reviewer": "tester",
            "reviewed_at": "2026-12-21T10:00:00+00:00",
            "review_notes": "测试",
            "evidence": {},
        }

        self.write_json(
            self.review_file,
            {"records": [invalid]}
        )

        report = self.import_records()

        self.assertEqual(
            report["imported"],
            0
        )

        self.assertEqual(
            report["rejected"],
            1
        )

    def test_wrong_document_hash_is_rejected(self):

        invalid = dict(self.candidates[0])

        invalid["last_review"]["evidence"][
            "document_sha256"
        ] = "b" * 64

        self.write_json(
            self.review_file,
            {"records": [invalid]}
        )

        report = self.import_records()

        self.assertEqual(
            report["imported"],
            0
        )

        self.assertEqual(
            report["rejected"],
            1
        )

    def test_wrong_manual_page_is_rejected(self):

        invalid = dict(self.candidates[0])

        invalid["last_review"]["evidence"][
            "page_number"
        ] = 999

        self.write_json(
            self.review_file,
            {"records": [invalid]}
        )

        report = self.import_records()

        self.assertEqual(
            report["imported"],
            0
        )

        self.assertEqual(
            report["rejected"],
            1
        )

    # --------------------------------------------------------
    # 3. DUPLICATE DETECTION
    # --------------------------------------------------------

    def test_duplicate_import_is_blocked(self):

        self.import_records()

        report = self.import_records()

        self.assertEqual(
            report["imported"],
            0
        )

        self.assertEqual(
            report["duplicates"],
            3
        )

        self.assertEqual(
            len(self.get_database_records()),
            3
        )

    def test_same_code_different_model_is_not_duplicate(self):

        self.import_records()

        new_record = self.make_approved_record(
            brand="INVT",
            series="GD200A",
            model="GD200A-4R0G",
            parameter_code="P00.01",
            parameter_name="运行指令通道",
            page_number=35,
        )

        existing = self.get_database_records()

        duplicate = manager.find_duplicate(
            existing,
            new_record
        )

        self.assertIsNone(duplicate)

    def test_same_identity_is_duplicate(self):

        existing = [
            self.candidates[0]
        ]

        duplicate = manager.find_duplicate(
            existing,
            self.candidates[0]
        )

        self.assertIsNotNone(duplicate)

    # --------------------------------------------------------
    # 4. PARAMETER SEARCH
    # --------------------------------------------------------

    def test_search_by_brand(self):

        self.import_records()

        results = manager.search_parameters(
            brand="INVT"
        )

        self.assertEqual(
            len(results),
            1
        )

    def test_search_by_series(self):

        self.import_records()

        results = manager.search_parameters(
            series="C2000"
        )

        self.assertEqual(
            len(results),
            1
        )

    def test_search_by_model(self):

        self.import_records()

        results = manager.search_parameters(
            model="MD500T2.2GB"
        )

        self.assertEqual(
            len(results),
            1
        )

    def test_search_by_parameter_code(self):

        self.import_records()

        results = manager.search_parameters(
            parameter_code="P00.01"
        )

        self.assertEqual(
            len(results),
            1
        )

    def test_search_by_keyword(self):

        self.import_records()

        results = manager.search_parameters(
            keyword="运行指令"
        )

        self.assertEqual(
            len(results),
            2
        )

    def test_search_with_no_match(self):

        self.import_records()

        results = manager.search_parameters(
            brand="UNKNOWN"
        )

        self.assertEqual(
            len(results),
            0
        )

    # --------------------------------------------------------
    # 5. PARAMETER UPDATE
    # --------------------------------------------------------

    def test_update_parameter(self):

        record = self.import_and_get_first()

        updated = manager.update_parameter(
            database_record_id=record[
                "database_record_id"
            ],
            updates={
                "parameter_name": "运行指令通道（更新）"
            },
            reviewer="tester",
            update_notes="修正参数名称",
        )

        self.assertEqual(
            updated["parameter_name"],
            "运行指令通道（更新）"
        )

    def test_update_history_is_saved(self):

        record = self.import_and_get_first()

        updated = manager.update_parameter(
            database_record_id=record[
                "database_record_id"
            ],
            updates={
                "description": "更新后的说明"
            },
            reviewer="tester",
            update_notes="更新说明",
        )

        self.assertEqual(
            len(updated["database_change_history"]),
            1
        )

        self.assertEqual(
            updated["database_change_history"][0][
                "reviewer"
            ],
            "tester"
        )

    def test_update_without_reviewer_is_rejected(self):

        record = self.import_and_get_first()

        with self.assertRaises(ValueError):

            manager.update_parameter(
                database_record_id=record[
                    "database_record_id"
                ],
                updates={
                    "parameter_name": "新名称"
                },
                reviewer="",
                update_notes="测试",
            )

    def test_update_without_notes_is_rejected(self):

        record = self.import_and_get_first()

        with self.assertRaises(ValueError):

            manager.update_parameter(
                database_record_id=record[
                    "database_record_id"
                ],
                updates={
                    "parameter_name": "新名称"
                },
                reviewer="tester",
                update_notes="",
            )

    def test_update_protected_approval_field_is_rejected(self):

        record = self.import_and_get_first()

        with self.assertRaises(ValueError):

            manager.update_parameter(
                database_record_id=record[
                    "database_record_id"
                ],
                updates={
                    "approved": False
                },
                reviewer="tester",
                update_notes="测试",
            )

    def test_update_protected_identity_field_is_rejected(self):

        record = self.import_and_get_first()

        with self.assertRaises(ValueError):

            manager.update_parameter(
                database_record_id=record[
                    "database_record_id"
                ],
                updates={
                    "model": "OTHER_MODEL"
                },
                reviewer="tester",
                update_notes="测试",
            )

    def test_update_unknown_record_is_rejected(self):

        with self.assertRaises(ValueError):

            manager.update_parameter(
                database_record_id="unknown",
                updates={
                    "description": "测试"
                },
                reviewer="tester",
                update_notes="测试",
            )

    # --------------------------------------------------------
    # 6. PARAMETER DELETION
    # --------------------------------------------------------

    def test_delete_requires_confirmation(self):

        record = self.import_and_get_first()

        with self.assertRaises(ValueError):

            manager.delete_parameter(
                database_record_id=record[
                    "database_record_id"
                ],
                confirm=False,
            )

    def test_delete_parameter(self):

        record = self.import_and_get_first()

        result = manager.delete_parameter(
            database_record_id=record[
                "database_record_id"
            ],
            confirm=True,
        )

        self.assertTrue(
            result["deleted"]
        )

        self.assertEqual(
            result["database_total"],
            2
        )

    def test_delete_unknown_record_is_rejected(self):

        with self.assertRaises(ValueError):

            manager.delete_parameter(
                database_record_id="unknown",
                confirm=True,
            )

    # --------------------------------------------------------
    # 7. DATABASE STATISTICS
    # --------------------------------------------------------

    def test_database_statistics(self):

        self.import_records()

        stats = manager.database_statistics()

        self.assertEqual(
            stats["total_parameters"],
            3
        )

        self.assertEqual(
            stats["brand_count"],
            3
        )

        self.assertEqual(
            stats["series_count"],
            3
        )

        self.assertEqual(
            stats["model_count"],
            3
        )

    def test_brand_statistics(self):

        self.import_records()

        stats = manager.database_statistics()

        self.assertEqual(
            stats["brand_statistics"]["INVT"],
            1
        )

    # --------------------------------------------------------
    # 8. DATABASE INTEGRITY
    # --------------------------------------------------------

    def test_integrity_check_passes(self):

        self.import_records()

        report = manager.check_database_integrity()

        self.assertTrue(
            report["passed"]
        )

        self.assertEqual(
            report["error_count"],
            0
        )

    def test_integrity_detects_duplicate_records(self):

        self.import_records()

        database = manager.load_database()

        duplicate = dict(
            database["records"][0]
        )

        database["records"].append(
            duplicate
        )

        manager.save_database(database)

        report = manager.check_database_integrity()

        self.assertFalse(
            report["passed"]
        )

        self.assertGreater(
            report["error_count"],
            0
        )

    def test_integrity_detects_unapproved_record(self):

        self.import_records()

        database = manager.load_database()

        database["records"][0]["approved"] = False

        manager.save_database(database)

        report = manager.check_database_integrity()

        self.assertFalse(
            report["passed"]
        )

    def test_integrity_report_file_is_created(self):

        self.import_records()

        manager.check_database_integrity()

        self.assertTrue(
            self.database_report_file.exists()
        )

    # --------------------------------------------------------
    # 9. IMPORT REPORT
    # --------------------------------------------------------

    def test_import_report_is_created(self):

        self.import_records()

        self.assertTrue(
            self.import_report_file.exists()
        )

    def test_import_report_disables_automatic_approval(self):

        report = self.import_records()

        self.assertFalse(
            report["automatic_approval"]
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
