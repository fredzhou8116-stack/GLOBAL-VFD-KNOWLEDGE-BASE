
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER SERVICE CLI TESTS
# VERSION: V1.0
# ============================================================

import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch
from contextlib import redirect_stdout
from io import StringIO

from processors import parameter_service_cli as cli


# ============================================================
# 1. TEST DATA
# ============================================================

def create_parameter():

    return {
        "database_record_id": "TEST-001",
        "brand": "INVT",
        "series": "GD200A",
        "model": "GD200A-001",
        "parameter_code": "P00.01",
        "parameter_name": "运行指令通道",
        "description": "运行指令来源选择",
        "default_value": "0",
        "parameter_range": "0-2",
        "unit": "",
        "approved": True,
        "review_status": "approved",
    }


def create_mock_service():

    service = MagicMock()

    service.get_service_info.return_value = {
        "project": "GLOBAL VFD KNOWLEDGE BASE",
        "module": "PARAMETER SERVICE",
        "version": "V1.0",
        "automatic_approval": False,
        "direct_database_write": False,
        "manual_review_required": True,
        "delete_confirmation_required": True,
    }

    service.search_parameters.return_value = [
        create_parameter()
    ]

    service.get_parameter_detail.return_value = (
        create_parameter()
    )

    service.get_parameter_by_id.return_value = (
        create_parameter()
    )

    service.update_parameter.return_value = {
        "success": True,
        "database_record_id": "TEST-001",
    }

    service.delete_parameter.return_value = {
        "success": True,
        "deleted": True,
    }

    service.get_parameter_change_history.return_value = {
        "database_record_id": "TEST-001",
        "total_changes": 1,
        "history": [],
    }

    service.get_operation_logs.return_value = [
        {
            "action": "update",
            "operator": "tester",
        }
    ]

    service.get_review_status.return_value = [
        {
            "database_record_id": "TEST-001",
            "review_status": "approved",
        }
    ]

    service.get_database_statistics.return_value = {
        "total_parameters": 1,
        "brand_count": 1,
    }

    service.get_database_integrity.return_value = {
        "passed": True,
        "error_count": 0,
    }

    service.export_search_results.return_value = (
        "test_export.json"
    )

    service.generate_database_report.return_value = {
        "report_type": "database",
    }

    service.generate_management_report.return_value = {
        "report_type": "management",
    }

    service.generate_service_report.return_value = {
        "report_type": "service",
    }

    return service


# ============================================================
# 2. TEST BASE
# ============================================================

class ParameterServiceCLITestBase(unittest.TestCase):

    def setUp(self):

        self.service = create_mock_service()

        self.output = StringIO()

        self.patcher = patch.object(
            cli,
            "get_parameter_service",
            return_value=self.service,
        )

        self.patcher.start()

    def tearDown(self):

        self.patcher.stop()

    def run_cli(self, arguments):

        self.output = StringIO()

        with redirect_stdout(self.output):

            result = cli.main(arguments)

        return result, self.output.getvalue()


# ============================================================
# 3. PROJECT INFORMATION TESTS
# ============================================================

class TestCLIInformation(ParameterServiceCLITestBase):

    def test_project_name(self):

        self.assertEqual(
            cli.PROJECT_NAME,
            "GLOBAL VFD KNOWLEDGE BASE",
        )

    def test_version(self):

        self.assertEqual(
            cli.VERSION,
            "V1.0",
        )

    def test_module_name(self):

        self.assertEqual(
            cli.MODULE_NAME,
            "PARAMETER SERVICE CLI",
        )

    def test_info_command(self):

        result, output = self.run_cli([
            "info",
        ])

        self.assertEqual(result, 0)

        self.assertIn(
            "PARAMETER SERVICE",
            output,
        )

        self.service.get_service_info.assert_called_once()

    def test_info_security_configuration(self):

        result, output = self.run_cli([
            "info",
        ])

        self.assertEqual(result, 0)

        data = json.loads(output)

        self.assertFalse(
            data["automatic_approval"]
        )

        self.assertFalse(
            data["direct_database_write"]
        )

        self.assertTrue(
            data["manual_review_required"]
        )


# ============================================================
# 4. ARGUMENT PARSER TESTS
# ============================================================

class TestCLIParser(unittest.TestCase):

    def setUp(self):

        self.parser = cli.build_parser()

    def test_parser_creation(self):

        self.assertIsNotNone(
            self.parser
        )

    def test_search_parser(self):

        args = self.parser.parse_args([
            "search",
            "--brand",
            "INVT",
        ])

        self.assertEqual(
            args.command,
            "search",
        )

        self.assertEqual(
            args.brand,
            "INVT",
        )

    def test_detail_parser(self):

        args = self.parser.parse_args([
            "detail",
            "--brand", "INVT",
            "--series", "GD200A",
            "--model", "GD200A-001",
            "--parameter-code", "P00.01",
        ])

        self.assertEqual(
            args.parameter_code,
            "P00.01",
        )

    def test_id_parser(self):

        args = self.parser.parse_args([
            "id",
            "--record-id",
            "TEST-001",
        ])

        self.assertEqual(
            args.record_id,
            "TEST-001",
        )

    def test_update_parser(self):

        args = self.parser.parse_args([
            "update",
            "--record-id", "TEST-001",
            "--updates", '{"description":"test"}',
            "--operator", "admin",
            "--notes", "test update",
        ])

        self.assertEqual(
            args.command,
            "update",
        )

        self.assertEqual(
            args.operator,
            "admin",
        )

    def test_delete_parser(self):

        args = self.parser.parse_args([
            "delete",
            "--record-id", "TEST-001",
            "--operator", "admin",
            "--notes", "test delete",
            "--confirm",
            "--confirmation-text",
            "DELETE:TEST-001",
        ])

        self.assertTrue(
            args.confirm
        )

        self.assertEqual(
            args.confirmation_text,
            "DELETE:TEST-001",
        )

    def test_report_parser(self):

        args = self.parser.parse_args([
            "report",
            "--type",
            "service",
        ])

        self.assertEqual(
            args.type,
            "service",
        )

    def test_default_report_type(self):

        args = self.parser.parse_args([
            "report",
        ])

        self.assertEqual(
            args.type,
            "service",
        )

    def test_default_search_limit(self):

        args = self.parser.parse_args([
            "search",
        ])

        self.assertEqual(
            args.limit,
            100,
        )


# ============================================================
# 5. SEARCH TESTS
# ============================================================

class TestCLISearch(ParameterServiceCLITestBase):

    def test_search(self):

        result, output = self.run_cli([
            "search",
            "--brand",
            "INVT",
        ])

        self.assertEqual(result, 0)

        self.assertIn(
            "P00.01",
            output,
        )

        self.service.search_parameters.assert_called_once()

    def test_search_filters(self):

        result, output = self.run_cli([
            "search",
            "--brand", "INVT",
            "--series", "GD200A",
            "--model", "GD200A-001",
            "--parameter-code", "P00.01",
            "--keyword", "运行指令",
            "--source-keyword", "manual",
            "--review-status", "approved",
            "--limit", "20",
        ])

        self.assertEqual(result, 0)

        kwargs = (
            self.service.search_parameters.call_args.kwargs
        )

        self.assertEqual(kwargs["brand"], "INVT")
        self.assertEqual(kwargs["series"], "GD200A")
        self.assertEqual(kwargs["model"], "GD200A-001")
        self.assertEqual(kwargs["parameter_code"], "P00.01")
        self.assertEqual(kwargs["keyword"], "运行指令")
        self.assertEqual(kwargs["source_keyword"], "manual")
        self.assertEqual(kwargs["review_status"], "approved")
        self.assertEqual(kwargs["limit"], 20)

    def test_search_empty_results(self):

        self.service.search_parameters.return_value = []

        result, output = self.run_cli([
            "search",
        ])

        self.assertEqual(result, 0)

        data = json.loads(output)

        self.assertEqual(
            data["total"],
            0,
        )

    def test_search_export_output(self):

        with TemporaryDirectory() as temp_dir:

            output_file = str(
                Path(temp_dir) / "search.json"
            )

            result, output = self.run_cli([
                "search",
                "--output",
                output_file,
            ])

            self.assertEqual(result, 0)

            self.assertTrue(
                Path(output_file).exists()
            )

            self.assertIn(
                "Search results saved",
                output,
            )


# ============================================================
# 6. DETAIL AND ID TESTS
# ============================================================

class TestCLIDetail(ParameterServiceCLITestBase):

    def test_detail(self):

        result, output = self.run_cli([
            "detail",
            "--brand", "INVT",
            "--series", "GD200A",
            "--model", "GD200A-001",
            "--parameter-code", "P00.01",
        ])

        self.assertEqual(result, 0)

        self.assertIn(
            "P00.01",
            output,
        )

        self.service.get_parameter_detail.assert_called_once_with(
            brand="INVT",
            series="GD200A",
            model="GD200A-001",
            parameter_code="P00.01",
        )

    def test_detail_not_found(self):

        self.service.get_parameter_detail.return_value = None

        result, output = self.run_cli([
            "detail",
            "--brand", "INVT",
            "--series", "GD200A",
            "--model", "GD200A-001",
            "--parameter-code", "P99.99",
        ])

        self.assertEqual(result, 1)

        self.assertIn(
            "not found",
            output,
        )

    def test_id(self):

        result, output = self.run_cli([
            "id",
            "--record-id",
            "TEST-001",
        ])

        self.assertEqual(result, 0)

        self.service.get_parameter_by_id.assert_called_once_with(
            "TEST-001"
        )

    def test_id_not_found(self):

        self.service.get_parameter_by_id.return_value = None

        result, output = self.run_cli([
            "id",
            "--record-id",
            "UNKNOWN",
        ])

        self.assertEqual(result, 1)


# ============================================================
# 7. UPDATE TESTS
# ============================================================

class TestCLIUpdate(ParameterServiceCLITestBase):

    def test_update(self):

        result, output = self.run_cli([
            "update",
            "--record-id", "TEST-001",
            "--updates", '{"description":"new description"}',
            "--operator", "admin",
            "--notes", "test update",
        ])

        self.assertEqual(result, 0)

        self.service.update_parameter.assert_called_once_with(
            database_record_id="TEST-001",
            updates={
                "description": "new description",
            },
            operator="admin",
            update_notes="test update",
        )

    def test_update_multiple_fields(self):

        result, output = self.run_cli([
            "update",
            "--record-id", "TEST-001",
            "--updates",
            '{"description":"new","default_value":"1"}',
            "--operator", "admin",
            "--notes", "multiple field update",
        ])

        self.assertEqual(result, 0)

        kwargs = (
            self.service.update_parameter.call_args.kwargs
        )

        self.assertEqual(
            kwargs["updates"]["default_value"],
            "1",
        )

    def test_update_invalid_json(self):

        result, output = self.run_cli([
            "update",
            "--record-id", "TEST-001",
            "--updates", "{invalid json}",
            "--operator", "admin",
            "--notes", "test",
        ])

        self.assertEqual(result, 1)

        self.service.update_parameter.assert_not_called()

        self.assertIn(
            "Invalid JSON",
            output,
        )

    def test_update_non_object_json(self):

        result, output = self.run_cli([
            "update",
            "--record-id", "TEST-001",
            "--updates", '["description"]',
            "--operator", "admin",
            "--notes", "test",
        ])

        self.assertEqual(result, 1)

        self.service.update_parameter.assert_not_called()

    def test_update_service_rejection(self):

        self.service.update_parameter.side_effect = ValueError(
            "字段不允许修改"
        )

        result, output = self.run_cli([
            "update",
            "--record-id", "TEST-001",
            "--updates", '{"approved":false}',
            "--operator", "admin",
            "--notes", "illegal update",
        ])

        self.assertEqual(result, 1)

        self.assertIn(
            "字段不允许修改",
            output,
        )


# ============================================================
# 8. DELETE SECURITY TESTS
# ============================================================

class TestCLIDelete(ParameterServiceCLITestBase):

    def test_delete_without_confirm_rejected(self):

        result, output = self.run_cli([
            "delete",
            "--record-id", "TEST-001",
            "--operator", "admin",
            "--notes", "test delete",
        ])

        self.assertEqual(result, 1)

        self.service.delete_parameter.assert_not_called()

        self.assertIn(
            "--confirm is required",
            output,
        )

    def test_delete_wrong_confirmation_rejected(self):

        result, output = self.run_cli([
            "delete",
            "--record-id", "TEST-001",
            "--operator", "admin",
            "--notes", "test delete",
            "--confirm",
            "--confirmation-text",
            "DELETE:WRONG",
        ])

        self.assertEqual(result, 1)

        self.service.delete_parameter.assert_not_called()

    def test_delete_success(self):

        result, output = self.run_cli([
            "delete",
            "--record-id", "TEST-001",
            "--operator", "admin",
            "--notes", "confirmed delete",
            "--confirm",
            "--confirmation-text",
            "DELETE:TEST-001",
        ])

        self.assertEqual(result, 0)

        self.service.delete_parameter.assert_called_once_with(
            database_record_id="TEST-001",
            operator="admin",
            delete_notes="confirmed delete",
            confirm=True,
            confirmation_text="DELETE:TEST-001",
        )

    def test_delete_confirmation_case_sensitive(self):

        result, output = self.run_cli([
            "delete",
            "--record-id", "TEST-001",
            "--operator", "admin",
            "--notes", "test",
            "--confirm",
            "--confirmation-text",
            "delete:TEST-001",
        ])

        self.assertEqual(result, 1)

        self.service.delete_parameter.assert_not_called()

    def test_delete_service_rejection(self):

        self.service.delete_parameter.side_effect = ValueError(
            "删除操作被拒绝"
        )

        result, output = self.run_cli([
            "delete",
            "--record-id", "TEST-001",
            "--operator", "admin",
            "--notes", "test",
            "--confirm",
            "--confirmation-text",
            "DELETE:TEST-001",
        ])

        self.assertEqual(result, 1)

        self.assertIn(
            "删除操作被拒绝",
            output,
        )


# ============================================================
# 9. HISTORY AND LOG TESTS
# ============================================================

class TestCLIHistoryAndLogs(ParameterServiceCLITestBase):

    def test_history(self):

        result, output = self.run_cli([
            "history",
            "--record-id",
            "TEST-001",
        ])

        self.assertEqual(result, 0)

        self.service.get_parameter_change_history.assert_called_once_with(
            "TEST-001"
        )

    def test_logs(self):

        result, output = self.run_cli([
            "logs",
            "--record-id", "TEST-001",
            "--action", "update",
            "--operator", "admin",
            "--limit", "20",
        ])

        self.assertEqual(result, 0)

        kwargs = (
            self.service.get_operation_logs.call_args.kwargs
        )

        self.assertEqual(
            kwargs["database_record_id"],
            "TEST-001",
        )

        self.assertEqual(
            kwargs["action"],
            "update",
        )

        self.assertEqual(
            kwargs["operator"],
            "admin",
        )

        self.assertEqual(
            kwargs["limit"],
            20,
        )

    def test_logs_result_count(self):

        result, output = self.run_cli([
            "logs",
        ])

        self.assertEqual(result, 0)

        data = json.loads(output)

        self.assertEqual(
            data["total"],
            1,
        )


# ============================================================
# 10. REVIEW STATUS TESTS
# ============================================================

class TestCLIReviewStatus(ParameterServiceCLITestBase):

    def test_review_status(self):

        result, output = self.run_cli([
            "review-status",
            "--record-id",
            "TEST-001",
        ])

        self.assertEqual(result, 0)

        self.service.get_review_status.assert_called_once_with(
            "TEST-001"
        )

    def test_all_review_status(self):

        result, output = self.run_cli([
            "review-status",
        ])

        self.assertEqual(result, 0)

        self.service.get_review_status.assert_called_once_with(
            None
        )


# ============================================================
# 11. DATABASE TESTS
# ============================================================

class TestCLIDatabase(ParameterServiceCLITestBase):

    def test_stats(self):

        result, output = self.run_cli([
            "stats",
        ])

        self.assertEqual(result, 0)

        self.service.get_database_statistics.assert_called_once()

        self.assertIn(
            "total_parameters",
            output,
        )

    def test_check(self):

        result, output = self.run_cli([
            "check",
        ])

        self.assertEqual(result, 0)

        self.service.get_database_integrity.assert_called_once()

        self.assertIn(
            "passed",
            output,
        )

    def test_check_failed(self):

        self.service.get_database_integrity.return_value = {
            "passed": False,
            "error_count": 2,
        }

        result, output = self.run_cli([
            "check",
        ])

        self.assertEqual(result, 1)

    def test_check_error_count(self):

        self.service.get_database_integrity.return_value = {
            "passed": True,
            "error_count": 1,
        }

        result, output = self.run_cli([
            "check",
        ])

        self.assertEqual(result, 1)


# ============================================================
# 12. EXPORT TESTS
# ============================================================

class TestCLIExport(ParameterServiceCLITestBase):

    def test_export(self):

        result, output = self.run_cli([
            "export",
            "--brand", "INVT",
            "--output", "parameters.json",
        ])

        self.assertEqual(result, 0)

        self.service.search_parameters.assert_called_once()

        self.service.export_search_results.assert_called_once()

    def test_export_filters(self):

        result, output = self.run_cli([
            "export",
            "--brand", "INVT",
            "--series", "GD200A",
            "--model", "GD200A-001",
            "--parameter-code", "P00.01",
            "--keyword", "运行指令",
            "--source-keyword", "manual",
            "--review-status", "approved",
            "--limit", "50",
            "--output", "parameters.json",
        ])

        self.assertEqual(result, 0)

        kwargs = (
            self.service.search_parameters.call_args.kwargs
        )

        self.assertEqual(
            kwargs["brand"],
            "INVT",
        )

        self.assertEqual(
            kwargs["limit"],
            50,
        )

    def test_export_output_path(self):

        result, output = self.run_cli([
            "export",
            "--output",
            "my_parameters.json",
        ])

        self.assertEqual(result, 0)

        kwargs = (
            self.service.export_search_results.call_args.kwargs
        )

        self.assertEqual(
            kwargs["output_file"],
            "my_parameters.json",
        )


# ============================================================
# 13. REPORT TESTS
# ============================================================

class TestCLIReports(ParameterServiceCLITestBase):

    def test_database_report(self):

        result, output = self.run_cli([
            "report",
            "--type",
            "database",
        ])

        self.assertEqual(result, 0)

        self.service.generate_database_report.assert_called_once()

    def test_management_report(self):

        result, output = self.run_cli([
            "report",
            "--type",
            "management",
        ])

        self.assertEqual(result, 0)

        self.service.generate_management_report.assert_called_once()

    def test_service_report(self):

        result, output = self.run_cli([
            "report",
            "--type",
            "service",
        ])

        self.assertEqual(result, 0)

        self.service.generate_service_report.assert_called_once()

    def test_report_saved(self):

        with TemporaryDirectory() as temp_dir:

            output_file = str(
                Path(temp_dir) / "report.json"
            )

            result, output = self.run_cli([
                "report",
                "--type", "service",
                "--output", output_file,
            ])

            self.assertEqual(result, 0)

            self.assertTrue(
                Path(output_file).exists()
            )

            with open(
                output_file,
                "r",
                encoding="utf-8",
            ) as file:

                data = json.load(file)

            self.assertEqual(
                data["report_type"],
                "service",
            )


# ============================================================
# 14. OUTPUT UTILITY TESTS
# ============================================================

class TestCLIUtilities(unittest.TestCase):

    def test_json_default_path(self):

        result = cli.json_default(
            Path("reports/test.json")
        )

        self.assertEqual(
            result,
            "reports/test.json",
        )

    def test_json_default_datetime(self):

        from datetime import datetime, timezone

        value = datetime(
            2026,
            12,
            22,
            tzinfo=timezone.utc,
        )

        result = cli.json_default(value)

        self.assertIn(
            "2026-12-22",
            result,
        )

    def test_json_default_other(self):

        result = cli.json_default(
            object()
        )

        self.assertIsInstance(
            result,
            str,
        )

    def test_save_json(self):

        with TemporaryDirectory() as temp_dir:

            output_file = (
                Path(temp_dir)
                / "reports"
                / "test.json"
            )

            result = cli.save_json(
                {"test": True},
                output_file,
            )

            self.assertTrue(
                output_file.exists()
            )

            self.assertEqual(
                result,
                str(output_file),
            )

            with output_file.open(
                "r",
                encoding="utf-8",
            ) as file:

                data = json.load(file)

            self.assertTrue(
                data["test"]
            )


# ============================================================
# 15. ERROR HANDLING TESTS
# ============================================================

class TestCLIErrorHandling(ParameterServiceCLITestBase):

    def test_service_runtime_error(self):

        self.service.get_service_info.side_effect = RuntimeError(
            "service unavailable"
        )

        result, output = self.run_cli([
            "info",
        ])

        self.assertEqual(result, 1)

        self.assertIn(
            "service unavailable",
            output,
        )

    def test_service_value_error(self):

        self.service.get_service_info.side_effect = ValueError(
            "invalid configuration"
        )

        result, output = self.run_cli([
            "info",
        ])

        self.assertEqual(result, 1)

        self.assertIn(
            "invalid configuration",
            output,
        )

    def test_unexpected_error(self):

        self.service.get_service_info.side_effect = OSError(
            "test system error"
        )

        result, output = self.run_cli([
            "info",
        ])

        self.assertEqual(result, 1)

        self.assertIn(
            "Unexpected error",
            output,
        )

    def test_no_command(self):

        output = StringIO()

        with redirect_stdout(output):

            result = cli.main([])

        self.assertEqual(result, 0)

        self.assertIn(
            "usage:",
            output.getvalue(),
        )


# ============================================================
# 16. COMMAND DISPATCH TESTS
# ============================================================

class TestCommandDispatcher(ParameterServiceCLITestBase):

    def test_unknown_command(self):

        args = MagicMock()

        args.command = "unknown"

        with self.assertRaises(ValueError):

            cli.execute_command(
                self.service,
                args,
            )

    def test_info_dispatch(self):

        args = cli.build_parser().parse_args([
            "info",
        ])

        result = cli.execute_command(
            self.service,
            args,
        )

        self.assertEqual(result, 0)

    def test_stats_dispatch(self):

        args = cli.build_parser().parse_args([
            "stats",
        ])

        result = cli.execute_command(
            self.service,
            args,
        )

        self.assertEqual(result, 0)


# ============================================================
# 17. TEST ENTRY
# ============================================================

if __name__ == "__main__":

    unittest.main(verbosity=2)
