
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER QUERY API TESTS
# VERSION: V1.0
# ============================================================

import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch, MagicMock

from processors import parameter_query_api as api


# ============================================================
# TEST DATA
# ============================================================

def create_parameter(
    brand="INVT",
    series="GD200A",
    model="GD200A-4T5.5G",
    code="P00.01",
    name="运行频率",
    description="设置变频器运行频率",
    status="approved",
    approved=True,
):
    """
    创建测试参数记录。
    """

    return {
        "record_id": "TEST-001",
        "brand": brand,
        "series": series,
        "model": model,
        "parameter_code": code,
        "parameter_name": name,
        "description": description,
        "default_value": "50.00",
        "parameter_range": "0.00-400.00",
        "unit": "Hz",
        "source": {
            "source_url": "https://example.com/manual.pdf",
            "manual_name": "GD200A用户手册",
            "manual_version": "V1.0",
            "document_sha256": "a" * 64,
            "page_number": 100,
        },
        "review_status": status,
        "approved": approved,
        "last_review": {
            "reviewer": "tester",
            "review_time": "2026-12-21T00:00:00+00:00",
            "review_notes": "已核对官方手册",
            "evidence": {
                "verified_against_official_manual": True,
            },
        },
    }


TEST_RECORDS = [
    create_parameter(),

    create_parameter(
        code="P00.02",
        name="运行命令来源",
        description="设置运行命令来源",
    ),

    create_parameter(
        brand="DELTA",
        series="VFD-E",
        model="VFD007E43A",
        code="00-20",
        name="最高输出频率",
        description="设置最高输出频率",
    ),

    create_parameter(
        brand="INVT",
        series="GD200A",
        model="GD200A-4T5.5G",
        code="P00.03",
        name="最低运行频率",
        description="设置最低运行频率",
        status="pending",
        approved=False,
    ),
]


# ============================================================
# MOCK DATABASE MANAGER
# ============================================================

class MockDatabaseManager:
    """
    模拟正式数据库管理模块。
    """

    def __init__(self, records=None):
        self.records = (
            records
            if records is not None
            else TEST_RECORDS
        )

        self.load_called = False

        self.statistics = {
            "total_records": len(self.records),
            "approved_records": 3,
        }

        self.integrity = {
            "passed": True,
            "errors": [],
        }

    def load_database(self):
        self.load_called = True

        return {
            "database_version": "1.0",
            "records": self.records,
        }

    def database_statistics(self):
        return self.statistics

    def check_database_integrity(self):
        return self.integrity


# ============================================================
# 1. BASIC CONFIGURATION TESTS
# ============================================================

class TestConfiguration(unittest.TestCase):

    def test_project_name(self):

        self.assertEqual(
            api.PROJECT_NAME,
            "GLOBAL VFD KNOWLEDGE BASE"
        )

    def test_version(self):

        self.assertEqual(
            api.VERSION,
            "V1.0"
        )

    def test_module_name(self):

        self.assertEqual(
            api.MODULE_NAME,
            "PARAMETER QUERY API"
        )

    def test_normalize_text(self):

        self.assertEqual(
            api.normalize_text(" INVT "),
            "INVT"
        )

        self.assertEqual(
            api.normalize_text(None),
            ""
        )

    def test_normalize_keyword(self):

        self.assertEqual(
            api.normalize_keyword(" INVT "),
            "invt"
        )


# ============================================================
# 2. DATABASE ACCESS TESTS
# ============================================================

class TestDatabaseAccess(unittest.TestCase):

    def setUp(self):

        self.manager = MockDatabaseManager()

        self.patch_manager = patch.object(
            api,
            "get_database_manager",
            return_value=self.manager
        )

        self.patch_manager.start()

        self.addCleanup(
            self.patch_manager.stop
        )

    def test_get_all_parameters(self):

        records = api.get_all_parameters()

        self.assertEqual(
            len(records),
            4
        )

        self.assertTrue(
            self.manager.load_called
        )

    def test_database_format_invalid(self):

        self.manager.load_database = MagicMock(
            return_value=[]
        )

        with self.assertRaises(ValueError):

            api.get_all_parameters()

    def test_database_records_invalid(self):

        self.manager.load_database = MagicMock(
            return_value={
                "records": {}
            }
        )

        with self.assertRaises(ValueError):

            api.get_all_parameters()

    def test_get_database_statistics(self):

        result = api.get_database_statistics()

        self.assertEqual(
            result["total_records"],
            4
        )

    def test_get_database_integrity(self):

        result = api.get_database_integrity()

        self.assertTrue(
            result["passed"]
        )


# ============================================================
# 3. MATCHING TESTS
# ============================================================

class TestMatching(unittest.TestCase):

    def setUp(self):

        self.record = TEST_RECORDS[0]

    def test_match_exact_success(self):

        self.assertTrue(
            api.match_exact(
                "INVT",
                "INVT"
            )
        )

    def test_match_exact_case_insensitive(self):

        self.assertTrue(
            api.match_exact(
                "INVT",
                "invt"
            )
        )

    def test_match_exact_failure(self):

        self.assertFalse(
            api.match_exact(
                "INVT",
                "DELTA"
            )
        )

    def test_match_exact_empty_query(self):

        self.assertTrue(
            api.match_exact(
                "INVT",
                None
            )
        )

    def test_match_keyword_success(self):

        self.assertTrue(
            api.match_keyword(
                self.record,
                "运行频率"
            )
        )

    def test_match_keyword_description(self):

        self.assertTrue(
            api.match_keyword(
                self.record,
                "变频器运行"
            )
        )

    def test_match_keyword_case_insensitive(self):

        self.assertTrue(
            api.match_keyword(
                self.record,
                "invt"
            )
        )

    def test_match_keyword_failure(self):

        self.assertFalse(
            api.match_keyword(
                self.record,
                "不存在的关键词"
            )
        )

    def test_match_source_success(self):

        self.assertTrue(
            api.match_source(
                self.record,
                "GD200A用户手册"
            )
        )

    def test_match_source_url(self):

        self.assertTrue(
            api.match_source(
                self.record,
                "example.com"
            )
        )

    def test_match_source_failure(self):

        self.assertFalse(
            api.match_source(
                self.record,
                "不存在的手册"
            )
        )

    def test_match_review_status(self):

        self.assertTrue(
            api.match_review_status(
                self.record,
                "approved"
            )
        )

    def test_match_review_status_failure(self):

        self.assertFalse(
            api.match_review_status(
                self.record,
                "pending"
            )
        )


# ============================================================
# 4. SEARCH API TESTS
# ============================================================

class TestSearchParameters(unittest.TestCase):

    def setUp(self):

        self.manager = MockDatabaseManager()

        self.patch_manager = patch.object(
            api,
            "get_database_manager",
            return_value=self.manager
        )

        self.patch_manager.start()

        self.addCleanup(
            self.patch_manager.stop
        )

    def test_search_all(self):

        result = api.search_parameters()

        self.assertEqual(
            len(result),
            4
        )

    def test_search_by_brand(self):

        result = api.search_parameters(
            brand="INVT"
        )

        self.assertEqual(
            len(result),
            3
        )

    def test_search_by_series(self):

        result = api.search_parameters(
            series="GD200A"
        )

        self.assertEqual(
            len(result),
            3
        )

    def test_search_by_model(self):

        result = api.search_parameters(
            model="GD200A-4T5.5G"
        )

        self.assertEqual(
            len(result),
            3
        )

    def test_search_by_parameter_code(self):

        result = api.search_parameters(
            parameter_code="P00.01"
        )

        self.assertEqual(
            len(result),
            1
        )

    def test_search_by_keyword(self):

    result = api.search_parameters(
        keyword="运行频率"
    )

    self.assertEqual(
        len(result),
        2
    )

    for record in result:
        self.assertTrue(
            "运行频率" in str(
                record.get("parameter_name", "")
            )
            or "运行频率" in str(
                record.get("description", "")
            )
            or "运行频率" in str(
                record.get("function", "")
            )
            or "运行频率" in str(
                record.get("remark", "")
            )
        )

    def test_search_by_source_keyword(self):

        result = api.search_parameters(
            source_keyword="GD200A用户手册"
        )

        self.assertEqual(
            len(result),
            4
        )

    def test_search_by_review_status(self):

        result = api.search_parameters(
            review_status="pending"
        )

        self.assertEqual(
            len(result),
            1
        )

    def test_search_combined_conditions(self):

        result = api.search_parameters(
            brand="INVT",
            series="GD200A",
            model="GD200A-4T5.5G",
            parameter_code="P00.01",
        )

        self.assertEqual(
            len(result),
            1
        )

    def test_search_no_results(self):

        result = api.search_parameters(
            brand="UNKNOWN"
        )

        self.assertEqual(
            result,
            []
        )

    def test_search_limit(self):

        result = api.search_parameters(
            limit=2
        )

        self.assertEqual(
            len(result),
            2
        )

    def test_search_invalid_limit_zero(self):

        with self.assertRaises(ValueError):

            api.search_parameters(
                limit=0
            )

    def test_search_invalid_limit_negative(self):

        with self.assertRaises(ValueError):

            api.search_parameters(
                limit=-1
            )

    def test_search_invalid_limit_type(self):

        with self.assertRaises(ValueError):

            api.search_parameters(
                limit="10"
            )


# ============================================================
# 5. PARAMETER DETAIL TESTS
# ============================================================

class TestParameterDetail(unittest.TestCase):

    def setUp(self):

        self.manager = MockDatabaseManager()

        self.patch_manager = patch.object(
            api,
            "get_database_manager",
            return_value=self.manager
        )

        self.patch_manager.start()

        self.addCleanup(
            self.patch_manager.stop
        )

    def test_get_parameter_detail_success(self):

        result = api.get_parameter_detail(
            brand="INVT",
            series="GD200A",
            model="GD200A-4T5.5G",
            parameter_code="P00.01",
        )

        self.assertIsNotNone(result)

        self.assertEqual(
            result["parameter_code"],
            "P00.01"
        )

    def test_get_parameter_detail_not_found(self):

        result = api.get_parameter_detail(
            brand="INVT",
            series="GD200A",
            model="GD200A-4T5.5G",
            parameter_code="P99.99",
        )

        self.assertIsNone(result)

    def test_get_parameter_detail_missing_information(self):

        with self.assertRaises(ValueError):

            api.get_parameter_detail(
                brand="INVT",
                series="",
                model="GD200A-4T5.5G",
                parameter_code="P00.01",
            )

    def test_get_parameter_detail_duplicate_records(self):

        duplicate_records = [
            create_parameter(),
            create_parameter(),
        ]

        manager = MockDatabaseManager(
            duplicate_records
        )

        with patch.object(
            api,
            "get_database_manager",
            return_value=manager
        ):

            with self.assertRaises(ValueError):

                api.get_parameter_detail(
                    brand="INVT",
                    series="GD200A",
                    model="GD200A-4T5.5G",
                    parameter_code="P00.01",
                )


# ============================================================
# 6. SOURCE AND REVIEW TESTS
# ============================================================

class TestSourceAndReview(unittest.TestCase):

    def setUp(self):

        self.record = create_parameter()

    def test_get_parameter_source(self):

        result = api.get_parameter_source(
            self.record
        )

        self.assertEqual(
            result["manual_name"],
            "GD200A用户手册"
        )

        self.assertEqual(
            result["page_number"],
            100
        )

    def test_get_parameter_review(self):

        result = api.get_parameter_review(
            self.record
        )

        self.assertEqual(
            result["review_status"],
            "approved"
        )

        self.assertTrue(
            result["approved"]
        )

        self.assertEqual(
            result["reviewer"],
            "tester"
        )

    def test_format_parameter(self):

        result = api.format_parameter(
            self.record
        )

        self.assertEqual(
            result["brand"],
            "INVT"
        )

        self.assertEqual(
            result["parameter_code"],
            "P00.01"
        )

        self.assertIn(
            "source",
            result
        )

        self.assertIn(
            "review",
            result
        )

    def test_format_parameter_invalid(self):

        with self.assertRaises(ValueError):

            api.format_parameter(None)


# ============================================================
# 7. EXPORT TESTS
# ============================================================

class TestExport(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.temp_dir.cleanup
        )

        self.output_file = (
            Path(self.temp_dir.name)
            / "query.json"
        )

    def test_export_search_results(self):

        records = [
            create_parameter()
        ]

        result = api.export_search_results(
            records,
            self.output_file
        )

        self.assertTrue(
            Path(result).exists()
        )

    def test_export_json_content(self):

        records = [
            create_parameter()
        ]

        api.export_search_results(
            records,
            self.output_file
        )

        with self.output_file.open(
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        self.assertEqual(
            data["version"],
            "V1.0"
        )

        self.assertEqual(
            data["statistics"]["total_records"],
            1
        )

        self.assertEqual(
            len(data["records"]),
            1
        )

    def test_export_read_only_security(self):

        records = [
            create_parameter()
        ]

        api.export_search_results(
            records,
            self.output_file
        )

        with self.output_file.open(
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        self.assertTrue(
            data["security"]["read_only"]
        )

        self.assertFalse(
            data["security"]["automatic_approval"]
        )

        self.assertFalse(
            data["security"]["database_modified"]
        )

    def test_export_empty_results(self):

        result = api.export_search_results(
            [],
            self.output_file
        )

        self.assertTrue(
            Path(result).exists()
        )

    def test_save_json_file(self):

        result = api.save_json_file(
            {"test": True},
            self.output_file
        )

        self.assertTrue(
            Path(result).exists()
        )

    def test_load_json_file(self):

        api.save_json_file(
            {"test": True},
            self.output_file
        )

        result = api.load_json_file(
            self.output_file
        )

        self.assertTrue(
            result["test"]
        )

    def test_load_missing_json_file(self):

        missing_file = (
            Path(self.temp_dir.name)
            / "missing.json"
        )

        with self.assertRaises(FileNotFoundError):

            api.load_json_file(
                missing_file
            )


# ============================================================
# 8. DATABASE REPORT TESTS
# ============================================================

class TestDatabaseReport(unittest.TestCase):

    def setUp(self):

        self.manager = MockDatabaseManager()

        self.patch_manager = patch.object(
            api,
            "get_database_manager",
            return_value=self.manager
        )

        self.patch_manager.start()

        self.addCleanup(
            self.patch_manager.stop
        )

    def test_generate_database_report(self):

        result = api.generate_database_report()

        self.assertEqual(
            result["version"],
            "V1.0"
        )

        self.assertIn(
            "statistics",
            result
        )

        self.assertIn(
            "integrity",
            result
        )


# ============================================================
# 9. COMMAND LINE TESTS
# ============================================================

class TestCommandLine(unittest.TestCase):

    def test_build_parser(self):

        parser = api.build_parser()

        self.assertIsNotNone(
            parser
        )

    def test_help_without_command(self):

        result = api.main([])

        self.assertEqual(
            result,
            0
        )

    def test_search_command(self):

        manager = MockDatabaseManager()

        with patch.object(
            api,
            "get_database_manager",
            return_value=manager
        ):

            with patch.object(
                api,
                "display_search_results"
            ) as mock_display:

                result = api.main([
                    "search",
                    "--brand",
                    "INVT",
                ])

                self.assertEqual(
                    result,
                    0
                )

                mock_display.assert_called_once()

    def test_search_command_invalid_limit(self):

        with patch.object(
            api,
            "get_database_manager",
            return_value=MockDatabaseManager()
        ):

            result = api.main([
                "search",
                "--limit",
                "0",
            ])

            self.assertEqual(
                result,
                1
            )

    def test_detail_command(self):

        manager = MockDatabaseManager()

        with patch.object(
            api,
            "get_database_manager",
            return_value=manager
        ):

            with patch.object(
                api,
                "display_parameter"
            ):

                result = api.main([
                    "detail",
                    "--brand",
                    "INVT",
                    "--series",
                    "GD200A",
                    "--model",
                    "GD200A-4T5.5G",
                    "--code",
                    "P00.01",
                ])

                self.assertEqual(
                    result,
                    0
                )

    def test_stats_command(self):

        manager = MockDatabaseManager()

        with patch.object(
            api,
            "get_database_manager",
            return_value=manager
        ):

            result = api.main([
                "stats"
            ])

            self.assertEqual(
                result,
                0
            )

    def test_check_command(self):

        manager = MockDatabaseManager()

        with patch.object(
            api,
            "get_database_manager",
            return_value=manager
        ):

            result = api.main([
                "check"
            ])

            self.assertEqual(
                result,
                0
            )


# ============================================================
# 10. READ-ONLY SAFETY TESTS
# ============================================================

class TestReadOnlySafety(unittest.TestCase):

    def test_query_module_has_no_database_write_api(self):

        self.assertFalse(
            hasattr(
                api,
                "save_database"
            )
        )

        self.assertFalse(
            hasattr(
                api,
                "update_parameter"
            )
        )

        self.assertFalse(
            hasattr(
                api,
                "delete_parameter"
            )
        )

        self.assertFalse(
            hasattr(
                api,
                "import_approved_parameters"
            )
        )

    def test_search_does_not_change_records(self):

        records = [
            create_parameter()
        ]

        original = json.dumps(
            records,
            ensure_ascii=False,
            sort_keys=True
        )

        manager = MockDatabaseManager(
            records
        )

        with patch.object(
            api,
            "get_database_manager",
            return_value=manager
        ):

            api.search_parameters(
                brand="INVT"
            )

        current = json.dumps(
            records,
            ensure_ascii=False,
            sort_keys=True
        )

        self.assertEqual(
            original,
            current
        )

    def test_search_does_not_modify_approval(self):

        records = [
            create_parameter(
                status="pending",
                approved=False,
            )
        ]

        manager = MockDatabaseManager(
            records
        )

        with patch.object(
            api,
            "get_database_manager",
            return_value=manager
        ):

            result = api.search_parameters()

        self.assertFalse(
            result[0]["approved"]
        )

        self.assertEqual(
            result[0]["review_status"],
            "pending"
        )


# ============================================================
# 11. TEST ENTRY
# ============================================================

if __name__ == "__main__":

    unittest.main(verbosity=2)
