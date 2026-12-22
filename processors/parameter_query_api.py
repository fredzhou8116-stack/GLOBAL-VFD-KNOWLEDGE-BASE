
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER QUERY API TESTS
# VERSION: V1.0
# ============================================================

import json
import tempfile
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from contextlib import redirect_stdout
from io import StringIO

from processors import parameter_query_api as api


# ============================================================
# TEST DATA
# ============================================================

def make_record(
    brand="INVT",
    series="GD200A",
    model="GD200A-4T-1.5G",
    parameter_code="P00.01",
    parameter_name="运行命令来源",
    description="设置变频器运行命令来源",
    review_status="approved",
    approved=True,
):
    return {
        "record_id": "record_001",
        "brand": brand,
        "series": series,
        "model": model,
        "parameter_code": parameter_code,
        "parameter_name": parameter_name,
        "description": description,
        "default_value": "0",
        "parameter_range": "0-2",
        "unit": "",
        "source": {
            "source_url": "https://example.com/manual.pdf",
            "manual_name": "GD200A用户手册",
            "manual_version": "V1.0",
            "document_sha256": "a" * 64,
            "page_number": 25,
        },
        "review_status": review_status,
        "approved": approved,
        "last_review": {
            "reviewer": "tester",
            "review_time": "2026-12-22T10:00:00+00:00",
            "review_notes": "已对照官方手册核实",
            "evidence": {
                "verified_against_official_manual": True,
            },
        },
    }


def make_records():
    return [
        make_record(),

        make_record(
            brand="INVT",
            series="GD200A",
            model="GD200A-4T-2.2G",
            parameter_code="P00.02",
            parameter_name="频率设定来源",
            description="设置频率给定方式",
        ),

        make_record(
            brand="Delta",
            series="VFD-EL",
            model="VFD015EL43A",
            parameter_code="00-20",
            parameter_name="运行指令来源",
            description="运行命令来源设置",
        ),

        make_record(
            brand="ABB",
            series="ACS580",
            model="ACS580-01-04A1-4",
            parameter_code="99.04",
            parameter_name="电机控制模式",
            description="电机控制模式选择",
            review_status="pending",
            approved=False,
        ),
    ]


# ============================================================
# TEST BASE
# ============================================================

class ParameterQueryTestBase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.test_root = Path(
            self.temp_dir.name
        )

        self.records = make_records()

    def tearDown(self):
        self.temp_dir.cleanup()

    def patch_records(self):
        return patch.object(
            api,
            "get_all_parameters",
            return_value=self.records,
        )


# ============================================================
# TEST 1: BASIC UTILITIES
# ============================================================

class TestBasicUtilities(ParameterQueryTestBase):

    def test_current_time(self):
        result = api.current_time()

        self.assertIsInstance(result, str)
        self.assertIn("+00:00", result)

    def test_normalize_text(self):
        self.assertEqual(
            api.normalize_text("  INVT  "),
            "INVT",
        )

    def test_normalize_text_none(self):
        self.assertEqual(
            api.normalize_text(None),
            "",
        )

    def test_normalize_keyword(self):
        self.assertEqual(
            api.normalize_keyword("  InVT  "),
            "invt",
        )

    def test_safe_filename(self):
        result = api.safe_filename(
            "GD200A 参数/手册"
        )

        self.assertNotIn("/", result)
        self.assertNotIn(" ", result)

    def test_safe_filename_empty(self):
        self.assertEqual(
            api.safe_filename(""),
            "query",
        )

    def test_safe_filename_max_length(self):
        result = api.safe_filename(
            "A" * 150
        )

        self.assertLessEqual(
            len(result),
            100,
        )

    def test_load_json_file(self):
        path = self.test_root / "test.json"

        path.write_text(
            '{"records": []}',
            encoding="utf-8",
        )

        result = api.load_json_file(path)

        self.assertEqual(
            result,
            {"records": []},
        )

    def test_load_json_file_missing(self):
        with self.assertRaises(FileNotFoundError):
            api.load_json_file(
                self.test_root / "missing.json"
            )

    def test_save_json_file(self):
        path = (
            self.test_root
            / "reports"
            / "test.json"
        )

        result = api.save_json_file(
            {"success": True},
            path,
        )

        self.assertEqual(
            result,
            str(path),
        )

        self.assertTrue(path.exists())

        with path.open(
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        self.assertTrue(data["success"])

    def test_ensure_export_directory(self):
        with patch.object(
            api,
            "DEFAULT_EXPORT_DIR",
            self.test_root / "exports",
        ):
            result = api.ensure_export_directory()

        self.assertTrue(result.exists())
        self.assertTrue(result.is_dir())


# ============================================================
# TEST 2: DATABASE ACCESS
# ============================================================

class TestDatabaseAccess(ParameterQueryTestBase):

    @patch.object(api, "get_database_manager")
    def test_get_all_parameters(self, mock_get_manager):
        manager = MagicMock()

        manager.load_database.return_value = {
            "records": self.records,
        }

        mock_get_manager.return_value = manager

        result = api.get_all_parameters()

        self.assertEqual(
            result,
            self.records,
        )

        manager.load_database.assert_called_once()

    @patch.object(api, "get_database_manager")
    def test_get_all_parameters_invalid_database(
        self,
        mock_get_manager,
    ):
        manager = MagicMock()

        manager.load_database.return_value = []

        mock_get_manager.return_value = manager

        with self.assertRaises(ValueError):
            api.get_all_parameters()

    @patch.object(api, "get_database_manager")
    def test_get_all_parameters_records_not_list(
        self,
        mock_get_manager,
    ):
        manager = MagicMock()

        manager.load_database.return_value = {
            "records": {},
        }

        mock_get_manager.return_value = manager

        with self.assertRaises(ValueError):
            api.get_all_parameters()

    @patch.object(api, "get_database_manager")
    def test_get_database_statistics(
        self,
        mock_get_manager,
    ):
        manager = MagicMock()

        manager.database_statistics.return_value = {
            "total": 10,
        }

        mock_get_manager.return_value = manager

        result = api.get_database_statistics()

        self.assertEqual(
            result["total"],
            10,
        )

    @patch.object(api, "get_database_manager")
    def test_get_database_integrity(
        self,
        mock_get_manager,
    ):
        manager = MagicMock()

        manager.check_database_integrity.return_value = {
            "passed": True,
        }

        mock_get_manager.return_value = manager

        result = api.get_database_integrity()

        self.assertTrue(result["passed"])


# ============================================================
# TEST 3: EXACT MATCHING
# ============================================================

class TestExactMatching(ParameterQueryTestBase):

    def test_match_exact_success(self):
        self.assertTrue(
            api.match_exact(
                "INVT",
                "INVT",
            )
        )

    def test_match_exact_case_insensitive(self):
        self.assertTrue(
            api.match_exact(
                "INVT",
                "invt",
            )
        )

    def test_match_exact_whitespace(self):
        self.assertTrue(
            api.match_exact(
                " INVT ",
                "INVT",
            )
        )

    def test_match_exact_failure(self):
        self.assertFalse(
            api.match_exact(
                "INVT",
                "Delta",
            )
        )

    def test_match_exact_empty_query(self):
        self.assertTrue(
            api.match_exact(
                "INVT",
                None,
            )
        )


# ============================================================
# TEST 4: KEYWORD MATCHING
# ============================================================

class TestKeywordMatching(ParameterQueryTestBase):

    def setUp(self):
        super().setUp()

        self.record = self.records[0]

    def test_match_parameter_code(self):
        self.assertTrue(
            api.match_keyword(
                self.record,
                "P00.01",
            )
        )

    def test_match_parameter_name(self):
        self.assertTrue(
            api.match_keyword(
                self.record,
                "运行命令来源",
            )
        )

    def test_match_description(self):
        self.assertTrue(
            api.match_keyword(
                self.record,
                "变频器运行命令",
            )
        )

    def test_match_brand(self):
        self.assertTrue(
            api.match_keyword(
                self.record,
                "invt",
            )
        )

    def test_match_keyword_case_insensitive(self):
        self.assertTrue(
            api.match_keyword(
                self.record,
                "gd200a",
            )
        )

    def test_match_keyword_failure(self):
        self.assertFalse(
            api.match_keyword(
                self.record,
                "不存在的关键词",
            )
        )

    def test_match_keyword_empty(self):
        self.assertTrue(
            api.match_keyword(
                self.record,
                None,
            )
        )


# ============================================================
# TEST 5: SOURCE MATCHING
# ============================================================

class TestSourceMatching(ParameterQueryTestBase):

    def setUp(self):
        super().setUp()

        self.record = self.records[0]

    def test_match_source_url(self):
        self.assertTrue(
            api.match_source(
                self.record,
                "example.com",
            )
        )

    def test_match_source_manual_name(self):
        self.assertTrue(
            api.match_source(
                self.record,
                "GD200A用户手册",
            )
        )

    def test_match_source_version(self):
        self.assertTrue(
            api.match_source(
                self.record,
                "V1.0",
            )
        )

    def test_match_source_sha256(self):
        self.assertTrue(
            api.match_source(
                self.record,
                "a" * 64,
            )
        )

    def test_match_source_failure(self):
        self.assertFalse(
            api.match_source(
                self.record,
                "not-found",
            )
        )

    def test_match_source_empty(self):
        self.assertTrue(
            api.match_source(
                self.record,
                None,
            )
        )

    def test_match_source_invalid_source(self):
        record = {
            "source": "invalid",
        }

        self.assertFalse(
            api.match_source(
                record,
                "manual",
            )
        )


# ============================================================
# TEST 6: REVIEW STATUS MATCHING
# ============================================================

class TestReviewStatusMatching(ParameterQueryTestBase):

    def test_match_approved(self):
        self.assertTrue(
            api.match_review_status(
                self.records[0],
                "approved",
            )
        )

    def test_match_pending(self):
        self.assertTrue(
            api.match_review_status(
                self.records[3],
                "pending",
            )
        )

    def test_match_status_case_insensitive(self):
        self.assertTrue(
            api.match_review_status(
                self.records[0],
                "APPROVED",
            )
        )

    def test_match_status_failure(self):
        self.assertFalse(
            api.match_review_status(
                self.records[0],
                "pending",
            )
        )

    def test_match_status_empty(self):
        self.assertTrue(
            api.match_review_status(
                self.records[0],
                None,
            )
        )


# ============================================================
# TEST 7: PARAMETER SEARCH
# ============================================================

class TestParameterSearch(ParameterQueryTestBase):

    def test_search_all(self):
        with self.patch_records():
            result = api.search_parameters()

        self.assertEqual(
            len(result),
            4,
        )

    def test_search_by_brand(self):
        with self.patch_records():
            result = api.search_parameters(
                brand="INVT",
            )

        self.assertEqual(
            len(result),
            2,
        )

    def test_search_by_series(self):
        with self.patch_records():
            result = api.search_parameters(
                series="GD200A",
            )

        self.assertEqual(
            len(result),
            2,
        )

    def test_search_by_model(self):
        with self.patch_records():
            result = api.search_parameters(
                model="GD200A-4T-1.5G",
            )

        self.assertEqual(
            len(result),
            1,
        )

    def test_search_by_parameter_code(self):
        with self.patch_records():
            result = api.search_parameters(
                parameter_code="P00.01",
            )

        self.assertEqual(
            len(result),
            1,
        )

    def test_search_by_keyword(self):
        with self.patch_records():
            result = api.search_parameters(
                keyword="频率设定来源",
            )

        self.assertEqual(
            len(result),
            1,
        )

    def test_search_by_source_keyword(self):
        with self.patch_records():
            result = api.search_parameters(
                source_keyword="GD200A用户手册",
            )

        self.assertEqual(
            len(result),
            2,
        )

    def test_search_by_review_status(self):
        with self.patch_records():
            result = api.search_parameters(
                review_status="pending",
            )

        self.assertEqual(
            len(result),
            1,
        )

    def test_search_multiple_conditions(self):
        with self.patch_records():
            result = api.search_parameters(
                brand="INVT",
                series="GD200A",
                model="GD200A-4T-1.5G",
                parameter_code="P00.01",
            )

        self.assertEqual(
            len(result),
            1,
        )

        self.assertEqual(
            result[0]["parameter_code"],
            "P00.01",
        )

    def test_search_no_results(self):
        with self.patch_records():
            result = api.search_parameters(
                brand="UNKNOWN",
            )

        self.assertEqual(
            result,
            [],
        )

    def test_search_limit(self):
        with self.patch_records():
            result = api.search_parameters(
                limit=2,
            )

        self.assertEqual(
            len(result),
            2,
        )

    def test_search_limit_one(self):
        with self.patch_records():
            result = api.search_parameters(
                limit=1,
            )

        self.assertEqual(
            len(result),
            1,
        )

    def test_search_invalid_limit_zero(self):
        with self.patch_records():
            with self.assertRaises(ValueError):
                api.search_parameters(
                    limit=0,
                )

    def test_search_invalid_limit_negative(self):
        with self.patch_records():
            with self.assertRaises(ValueError):
                api.search_parameters(
                    limit=-1,
                )

    def test_search_invalid_limit_string(self):
        with self.patch_records():
            with self.assertRaises(ValueError):
                api.search_parameters(
                    limit="10",
                )

    def test_search_invalid_limit_boolean(self):
        with self.patch_records():
            with self.assertRaises(ValueError):
                api.search_parameters(
                    limit=True,
                )

    def test_search_skips_non_dictionary_records(self):
        records = [
            self.records[0],
            None,
            "invalid",
            self.records[1],
        ]

        with patch.object(
            api,
            "get_all_parameters",
            return_value=records,
        ):
            result = api.search_parameters()

        self.assertEqual(
            len(result),
            2,
        )


# ============================================================
# TEST 8: PARAMETER DETAIL
# ============================================================

class TestParameterDetail(ParameterQueryTestBase):

    def test_get_parameter_detail_success(self):
        with self.patch_records():
            result = api.get_parameter_detail(
                brand="INVT",
                series="GD200A",
                model="GD200A-4T-1.5G",
                parameter_code="P00.01",
            )

        self.assertIsNotNone(result)

        self.assertEqual(
            result["parameter_code"],
            "P00.01",
        )

    def test_get_parameter_detail_not_found(self):
        with self.patch_records():
            result = api.get_parameter_detail(
                brand="INVT",
                series="GD200A",
                model="GD200A-4T-1.5G",
                parameter_code="P99.99",
            )

        self.assertIsNone(result)

    def test_get_parameter_detail_missing_brand(self):
        with self.assertRaises(ValueError):
            api.get_parameter_detail(
                brand="",
                series="GD200A",
                model="GD200A-4T-1.5G",
                parameter_code="P00.01",
            )

    def test_get_parameter_detail_missing_series(self):
        with self.assertRaises(ValueError):
            api.get_parameter_detail(
                brand="INVT",
                series="",
                model="GD200A-4T-1.5G",
                parameter_code="P00.01",
            )

    def test_get_parameter_detail_missing_model(self):
        with self.assertRaises(ValueError):
            api.get_parameter_detail(
                brand="INVT",
                series="GD200A",
                model="",
                parameter_code="P00.01",
            )

    def test_get_parameter_detail_missing_code(self):
        with self.assertRaises(ValueError):
            api.get_parameter_detail(
                brand="INVT",
                series="GD200A",
                model="GD200A-4T-1.5G",
                parameter_code="",
            )

    def test_get_parameter_detail_duplicate(self):
        duplicate = make_record()

        with patch.object(
            api,
            "get_all_parameters",
            return_value=[
                self.records[0],
                duplicate,
            ],
        ):
            with self.assertRaises(ValueError):
                api.get_parameter_detail(
                    brand="INVT",
                    series="GD200A",
                    model="GD200A-4T-1.5G",
                    parameter_code="P00.01",
                )


# ============================================================
# TEST 9: SOURCE INFORMATION
# ============================================================

class TestParameterSource(ParameterQueryTestBase):

    def test_get_parameter_source(self):
        result = api.get_parameter_source(
            self.records[0]
        )

        self.assertEqual(
            result["source_url"],
            "https://example.com/manual.pdf",
        )

        self.assertEqual(
            result["manual_name"],
            "GD200A用户手册",
        )

        self.assertEqual(
            result["manual_version"],
            "V1.0",
        )

        self.assertEqual(
            result["page_number"],
            25,
        )

    def test_get_parameter_source_invalid(self):
        record = {
            "source": "invalid",
        }

        result = api.get_parameter_source(record)

        self.assertIsNone(
            result["source_url"]
        )

    def test_get_parameter_source_alternative_fields(self):
        record = {
            "source": {
                "url": "https://example.com",
                "document_name": "manual.pdf",
                "file_sha256": "b" * 64,
            }
        }

        result = api.get_parameter_source(record)

        self.assertEqual(
            result["source_url"],
            "https://example.com",
        )

        self.assertEqual(
            result["manual_name"],
            "manual.pdf",
        )

        self.assertEqual(
            result["document_sha256"],
            "b" * 64,
        )


# ============================================================
# TEST 10: REVIEW INFORMATION
# ============================================================

class TestParameterReview(ParameterQueryTestBase):

    def test_get_parameter_review(self):
        result = api.get_parameter_review(
            self.records[0]
        )

        self.assertEqual(
            result["review_status"],
            "approved",
        )

        self.assertTrue(
            result["approved"]
        )

        self.assertEqual(
            result["reviewer"],
            "tester",
        )

        self.assertTrue(
            result["verified_against_official_manual"]
        )

    def test_get_parameter_review_invalid(self):
        record = {
            "review_status": "pending",
            "last_review": "invalid",
        }

        result = api.get_parameter_review(record)

        self.assertEqual(
            result["review_status"],
            "pending",
        )

        self.assertIsNone(
            result["reviewer"]
        )

    def test_get_parameter_review_invalid_evidence(self):
        record = {
            "last_review": {
                "reviewer": "tester",
                "evidence": "invalid",
            }
        }

        result = api.get_parameter_review(record)

        self.assertEqual(
            result["reviewer"],
            "tester",
        )

        self.assertIsNone(
            result["verified_against_official_manual"]
        )


# ============================================================
# TEST 11: PARAMETER FORMATTING
# ============================================================

class TestParameterFormatting(ParameterQueryTestBase):

    def test_format_parameter(self):
        result = api.format_parameter(
            self.records[0]
        )

        self.assertEqual(
            result["parameter_id"],
            "record_001",
        )

        self.assertEqual(
            result["brand"],
            "INVT",
        )

        self.assertEqual(
            result["parameter_code"],
            "P00.01",
        )

        self.assertEqual(
            result["parameter_name"],
            "运行命令来源",
        )

        self.assertIn(
            "source",
            result,
        )

        self.assertIn(
            "review",
            result,
        )

    def test_format_parameter_alternative_name(self):
        record = {
            "parameter_id": "parameter_001",
            "name": "运行频率",
        }

        result = api.format_parameter(record)

        self.assertEqual(
            result["parameter_name"],
            "运行频率",
        )

    def test_format_parameter_invalid(self):
        with self.assertRaises(ValueError):
            api.format_parameter("invalid")

    def test_display_parameter(self):
        output = StringIO()

        with redirect_stdout(output):
            result = api.display_parameter(
                self.records[0]
            )

        content = output.getvalue()

        self.assertIn(
            "变频器参数详情",
            content,
        )

        self.assertIn(
            "GD200A",
            content,
        )

        self.assertIn(
            "官方手册来源",
            content,
        )

        self.assertIn(
            "人工审核信息",
            content,
        )

        self.assertEqual(
            result["parameter_code"],
            "P00.01",
        )

    def test_display_search_results_empty(self):
        output = StringIO()

        with redirect_stdout(output):
            result = api.display_search_results([])

        self.assertEqual(result, 0)

        self.assertIn(
            "没有找到",
            output.getvalue(),
        )

    def test_display_search_results(self):
        output = StringIO()

        with redirect_stdout(output):
            result = api.display_search_results(
                self.records
            )

        self.assertEqual(
            result,
            4,
        )

        self.assertIn(
            "查询成功",
            output.getvalue(),
        )


# ============================================================
# TEST 12: EXPORT SEARCH RESULTS
# ============================================================

class TestExportSearchResults(ParameterQueryTestBase):

    def test_export_search_results_custom_path(self):
        output_file = (
            self.test_root
            / "exports"
            / "query.json"
        )

        result = api.export_search_results(
            self.records[:2],
            output_file,
        )

        self.assertEqual(
            result,
            str(output_file),
        )

        self.assertTrue(
            output_file.exists()
        )

        with output_file.open(
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        self.assertEqual(
            data["statistics"]["total_records"],
            2,
        )

        self.assertEqual(
            len(data["records"]),
            2,
        )

        self.assertTrue(
            data["security"]["read_only"]
        )

        self.assertFalse(
            data["security"]["automatic_approval"]
        )

        self.assertFalse(
            data["security"]["database_modified"]
        )

    def test_export_search_results_empty(self):
        output_file = (
            self.test_root
            / "exports"
            / "empty.json"
        )

        api.export_search_results(
            [],
            output_file,
        )

        with output_file.open(
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        self.assertEqual(
            data["statistics"]["total_records"],
            0,
        )

        self.assertEqual(
            data["records"],
            [],
        )

    def test_export_search_results_auto_path(self):
        export_dir = (
            self.test_root
            / "automatic_exports"
        )

        with patch.object(
            api,
            "DEFAULT_EXPORT_DIR",
            export_dir,
        ):
            result = api.export_search_results(
                self.records[:1]
            )

        self.assertTrue(
            Path(result).exists()
        )

        self.assertTrue(
            str(result).startswith(str(export_dir))
        )


# ============================================================
# TEST 13: DATABASE REPORT
# ============================================================

class TestDatabaseReport(ParameterQueryTestBase):

    @patch.object(api, "get_database_statistics")
    @patch.object(api, "get_database_integrity")
    def test_generate_database_report(
        self,
        mock_integrity,
        mock_statistics,
    ):
        mock_statistics.return_value = {
            "total": 10,
        }

        mock_integrity.return_value = {
            "passed": True,
        }

        result = api.generate_database_report()

        self.assertEqual(
            result["statistics"]["total"],
            10,
        )

        self.assertTrue(
            result["integrity"]["passed"]
        )

        self.assertEqual(
            result["module"],
            "PARAMETER QUERY API",
        )

        mock_statistics.assert_called_once()
        mock_integrity.assert_called_once()


# ============================================================
# TEST 14: COMMAND LINE PARSER
# ============================================================

class TestCommandLineParser(ParameterQueryTestBase):

    def test_build_parser(self):
        parser = api.build_parser()

        self.assertIsNotNone(parser)

    def test_parser_search(self):
        parser = api.build_parser()

        args = parser.parse_args([
            "search",
            "--brand",
            "INVT",
            "--series",
            "GD200A",
            "--model",
            "GD200A-4T-1.5G",
            "--code",
            "P00.01",
            "--keyword",
            "运行命令",
            "--source",
            "manual",
            "--status",
            "approved",
            "--limit",
            "10",
        ])

        self.assertEqual(
            args.command,
            "search",
        )

        self.assertEqual(
            args.brand,
            "INVT",
        )

        self.assertEqual(
            args.limit,
            10,
        )

    def test_parser_search_export(self):
        parser = api.build_parser()

        args = parser.parse_args([
            "search",
            "--export",
        ])

        self.assertEqual(
            args.export,
            "AUTO",
        )

    def test_parser_search_custom_export(self):
        parser = api.build_parser()

        args = parser.parse_args([
            "search",
            "--export",
            "reports/custom.json",
        ])

        self.assertEqual(
            args.export,
            "reports/custom.json",
        )

    def test_parser_detail(self):
        parser = api.build_parser()

        args = parser.parse_args([
            "detail",
            "--brand",
            "INVT",
            "--series",
            "GD200A",
            "--model",
            "GD200A-4T-1.5G",
            "--code",
            "P00.01",
        ])

        self.assertEqual(
            args.command,
            "detail",
        )

        self.assertEqual(
            args.code,
            "P00.01",
        )

    def test_parser_stats(self):
        parser = api.build_parser()

        args = parser.parse_args([
            "stats",
        ])

        self.assertEqual(
            args.command,
            "stats",
        )

    def test_parser_check(self):
        parser = api.build_parser()

        args = parser.parse_args([
            "check",
        ])

        self.assertEqual(
            args.command,
            "check",
        )

    def test_parser_report(self):
        parser = api.build_parser()

        args = parser.parse_args([
            "report",
        ])

        self.assertEqual(
            args.command,
            "report",
        )


# ============================================================
# TEST 15: COMMAND EXECUTION
# ============================================================

class TestCommandExecution(ParameterQueryTestBase):

    def test_run_search(self):
        args = SimpleNamespace(
            brand="INVT",
            series=None,
            model=None,
            code=None,
            keyword=None,
            source=None,
            status=None,
            limit=100,
            export=None,
        )

        with self.patch_records():
            with patch.object(
                api,
                "display_search_results",
                return_value=2,
            ):
                result = api.run_search(args)

        self.assertEqual(result, 0)

    def test_run_search_with_export(self):
        args = SimpleNamespace(
            brand="INVT",
            series=None,
            model=None,
            code=None,
            keyword=None,
            source=None,
            status=None,
            limit=100,
            export="AUTO",
        )

        with self.patch_records():
            with patch.object(
                api,
                "display_search_results",
            ):
                with patch.object(
                    api,
                    "export_search_results",
                    return_value="reports/query.json",
                ) as mock_export:
                    result = api.run_search(args)

        self.assertEqual(result, 0)

        mock_export.assert_called_once()

    def test_run_detail_success(self):
        args = SimpleNamespace(
            brand="INVT",
            series="GD200A",
            model="GD200A-4T-1.5G",
            code="P00.01",
        )

        with self.patch_records():
            with patch.object(
                api,
                "display_parameter",
            ):
                result = api.run_detail(args)

        self.assertEqual(result, 0)

    def test_run_detail_not_found(self):
        args = SimpleNamespace(
            brand="INVT",
            series="GD200A",
            model="GD200A-4T-1.5G",
            code="P99.99",
        )

        with self.patch_records():
            output = StringIO()

            with redirect_stdout(output):
                result = api.run_detail(args)

        self.assertEqual(result, 1)

        self.assertIn(
            "没有找到",
            output.getvalue(),
        )

    @patch.object(api, "get_database_statistics")
    def test_run_stats(self, mock_statistics):
        mock_statistics.return_value = {
            "total": 10,
        }

        output = StringIO()

        with redirect_stdout(output):
            result = api.run_stats()

        self.assertEqual(result, 0)

        self.assertIn(
            "total",
            output.getvalue(),
        )

    @patch.object(api, "get_database_integrity")
    def test_run_check(self, mock_integrity):
        mock_integrity.return_value = {
            "passed": True,
        }

        output = StringIO()

        with redirect_stdout(output):
            result = api.run_check()

        self.assertEqual(result, 0)

        self.assertIn(
            "passed",
            output.getvalue(),
        )

    @patch.object(api, "generate_database_report")
    @patch.object(api, "ensure_export_directory")
    @patch.object(api, "save_json_file")
    def test_run_report(
        self,
        mock_save,
        mock_directory,
        mock_report,
    ):
        mock_report.return_value = {
            "statistics": {
                "total": 10,
            }
        }

        mock_directory.return_value = (
            self.test_root
        )

        mock_save.return_value = (
            str(self.test_root / "database_report.json")
        )

        output = StringIO()

        with redirect_stdout(output):
            result = api.run_report()

        self.assertEqual(result, 0)

        mock_save.assert_called_once()


# ============================================================
# TEST 16: MAIN ENTRY
# ============================================================

class TestMain(ParameterQueryTestBase):

    def test_main_no_command(self):
        output = StringIO()

        with redirect_stdout(output):
            result = api.main([])

        self.assertEqual(result, 0)

        self.assertIn(
            "usage:",
            output.getvalue(),
        )

    @patch.object(api, "run_search", return_value=0)
    def test_main_search(self, mock_run):
        result = api.main([
            "search",
            "--brand",
            "INVT",
        ])

        self.assertEqual(result, 0)
        mock_run.assert_called_once()

    @patch.object(api, "run_detail", return_value=0)
    def test_main_detail(self, mock_run):
        result = api.main([
            "detail",
            "--brand",
            "INVT",
            "--series",
            "GD200A",
            "--model",
            "GD200A-4T-1.5G",
            "--code",
            "P00.01",
        ])

        self.assertEqual(result, 0)
        mock_run.assert_called_once()

    @patch.object(api, "run_stats", return_value=0)
    def test_main_stats(self, mock_run):
        result = api.main([
            "stats",
        ])

        self.assertEqual(result, 0)
        mock_run.assert_called_once()

    @patch.object(api, "run_check", return_value=0)
    def test_main_check(self, mock_run):
        result = api.main([
            "check",
        ])

        self.assertEqual(result, 0)
        mock_run.assert_called_once()

    @patch.object(api, "run_report", return_value=0)
    def test_main_report(self, mock_run):
        result = api.main([
            "report",
        ])

        self.assertEqual(result, 0)
        mock_run.assert_called_once()

    @patch.object(
        api,
        "run_search",
        side_effect=RuntimeError("Test error"),
    )
    def test_main_exception(self, mock_run):
        output = StringIO()

        with redirect_stdout(StringIO()):
            with redirect_stdout(output):
                with patch("sys.stderr", output):
                    result = api.main([
                        "search",
                    ])

        self.assertEqual(result, 1)

        self.assertIn(
            "执行失败",
            output.getvalue(),
        )


# ============================================================
# TEST 17: READ ONLY SECURITY
# ============================================================

class TestReadOnlySecurity(ParameterQueryTestBase):

    def test_query_module_has_no_database_write_api(self):
        self.assertFalse(
            hasattr(
                api,
                "update_parameter",
            )
        )

        self.assertFalse(
            hasattr(
                api,
                "delete_parameter",
            )
        )

        self.assertFalse(
            hasattr(
                api,
                "import_approved_parameters",
            )
        )

    def test_search_does_not_modify_records(self):
        original = json.dumps(
            self.records,
            ensure_ascii=False,
            sort_keys=True,
        )

        with self.patch_records():
            api.search_parameters(
                brand="INVT",
            )

        after = json.dumps(
            self.records,
            ensure_ascii=False,
            sort_keys=True,
        )

        self.assertEqual(
            original,
            after,
        )

    def test_format_does_not_modify_record(self):
        record = self.records[0]

        original = json.dumps(
            record,
            ensure_ascii=False,
            sort_keys=True,
        )

        api.format_parameter(record)

        after = json.dumps(
            record,
            ensure_ascii=False,
            sort_keys=True,
        )

        self.assertEqual(
            original,
            after,
        )

    def test_export_marks_database_unmodified(self):
        output_file = (
            self.test_root
            / "query.json"
        )

        api.export_search_results(
            self.records[:1],
            output_file,
        )

        with output_file.open(
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        self.assertTrue(
            data["security"]["read_only"]
        )

        self.assertFalse(
            data["security"]["database_modified"]
        )


# ============================================================
# TEST ENTRY POINT
# ============================================================

if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
