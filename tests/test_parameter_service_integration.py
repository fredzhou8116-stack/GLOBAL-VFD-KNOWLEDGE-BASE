
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER SERVICE INTEGRATION TESTS
# VERSION: V1.0
#
# Test coverage:
# 1. Basic utilities
# 2. Database file validation
# 3. Service loading
# 4. Query API
# 5. Management API
# 6. Database manager
# 7. Database consistency
# 8. Search and detail integration
# 9. Security configuration
# 10. Report generation
# 11. CLI argument parsing
# 12. Integration report aggregation
#
# All external operations are mocked or isolated.
# No production database mutation.
# ============================================================

import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch, MagicMock

from processors import parameter_service_integration as integration


# ============================================================
# 1. BASIC UTILITIES
# ============================================================

class TestBasicUtilities(unittest.TestCase):

    def test_current_time_returns_string(self):

        value = integration.current_time()

        self.assertIsInstance(value, str)

        self.assertIn("T", value)

    def test_save_and_load_json(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            path = Path(temp_dir) / "test.json"

            data = {
                "name": "GLOBAL VFD",
                "version": "V1.0",
            }

            integration.save_json(
                data,
                path,
            )

            loaded = integration.load_json(path)

            self.assertEqual(
                loaded,
                data,
            )

    def test_load_json_missing_file(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            path = Path(temp_dir) / "missing.json"

            with self.assertRaises(FileNotFoundError):

                integration.load_json(path)

    def test_save_json_creates_parent_directory(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            path = (
                Path(temp_dir)
                / "nested"
                / "folder"
                / "test.json"
            )

            integration.save_json(
                {"ok": True},
                path,
            )

            self.assertTrue(path.exists())


# ============================================================
# 2. DATABASE FILE CHECK
# ============================================================

class TestDatabaseFileCheck(unittest.TestCase):

    def test_database_file_valid(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            path = Path(temp_dir) / "parameters.json"

            data = {
                "records": [
                    {"parameter_code": "P00.00"},
                    {"parameter_code": "P00.01"},
                ]
            }

            path.write_text(
                json.dumps(data),
                encoding="utf-8",
            )

            with patch.object(
                integration,
                "get_database_path",
                return_value=path,
            ):

                result = integration.check_database_file()

            self.assertTrue(result["passed"])

            self.assertEqual(
                result["record_count"],
                2,
            )

    def test_database_file_missing(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            path = Path(temp_dir) / "missing.json"

            with patch.object(
                integration,
                "get_database_path",
                return_value=path,
            ):

                result = integration.check_database_file()

            self.assertFalse(result["passed"])

            self.assertTrue(result["errors"])

    def test_database_records_must_be_list(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            path = Path(temp_dir) / "parameters.json"

            path.write_text(
                json.dumps({"records": {}}),
                encoding="utf-8",
            )

            with patch.object(
                integration,
                "get_database_path",
                return_value=path,
            ):

                result = integration.check_database_file()

            self.assertFalse(result["passed"])

            self.assertTrue(result["errors"])


# ============================================================
# 3. SERVICE LOADING CHECK
# ============================================================

class TestServiceLoading(unittest.TestCase):

    def test_service_loading_success(self):

        service = MagicMock()

        service.get_service_info.return_value = {
            "version": "V1.0",
        }

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_service_loading()

        self.assertTrue(result["passed"])

        self.assertEqual(
            result["service_class"],
            service.__class__.__name__,
        )

    def test_service_loading_failure(self):

        with patch.object(
            integration,
            "load_module",
            side_effect=ImportError("Module unavailable"),
        ):

            result = integration.check_service_loading()

        self.assertFalse(result["passed"])

        self.assertTrue(result["errors"])


# ============================================================
# 4. QUERY API CHECK
# ============================================================

class TestQueryAPICheck(unittest.TestCase):

    def test_query_api_success(self):

        module = MagicMock()

        module.get_database_statistics.return_value = {
            "total_parameters": 3,
        }

        module.get_database_integrity.return_value = {
            "passed": True,
        }

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_query_api()

        self.assertTrue(result["passed"])

        self.assertEqual(
            result["statistics"]["total_parameters"],
            3,
        )

    def test_query_api_invalid_statistics(self):

        module = MagicMock()

        module.get_database_statistics.return_value = []

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_query_api()

        self.assertFalse(result["passed"])

        self.assertTrue(result["errors"])

    def test_query_api_exception(self):

        with patch.object(
            integration,
            "load_module",
            side_effect=RuntimeError("Query failure"),
        ):

            result = integration.check_query_api()

        self.assertFalse(result["passed"])


# ============================================================
# 5. MANAGEMENT API CHECK
# ============================================================

class TestManagementAPICheck(unittest.TestCase):

    def test_management_api_success(self):

        module = MagicMock()

        module.get_database_statistics.return_value = {
            "total_parameters": 5,
        }

        module.get_database_integrity.return_value = {
            "passed": True,
        }

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_management_api()

        self.assertTrue(result["passed"])

    def test_management_api_invalid_integrity(self):

        module = MagicMock()

        module.get_database_statistics.return_value = {}

        module.get_database_integrity.return_value = None

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_management_api()

        self.assertFalse(result["passed"])

    def test_management_api_exception(self):

        with patch.object(
            integration,
            "load_module",
            side_effect=RuntimeError("Management failure"),
        ):

            result = integration.check_management_api()

        self.assertFalse(result["passed"])


# ============================================================
# 6. DATABASE MANAGER CHECK
# ============================================================

class TestDatabaseManagerCheck(unittest.TestCase):

    def test_database_manager_success(self):

        module = MagicMock()

        module.load_database.return_value = {
            "records": [
                {"parameter_code": "P00.00"},
            ]
        }

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_database_manager()

        self.assertTrue(result["passed"])

        self.assertEqual(
            result["record_count"],
            1,
        )

    def test_database_manager_invalid_records(self):

        module = MagicMock()

        module.load_database.return_value = {
            "records": {},
        }

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_database_manager()

        self.assertFalse(result["passed"])

    def test_database_manager_exception(self):

        with patch.object(
            integration,
            "load_module",
            side_effect=RuntimeError("Database failure"),
        ):

            result = integration.check_database_manager()

        self.assertFalse(result["passed"])


# ============================================================
# 7. DATABASE CONSISTENCY CHECK
# ============================================================

class TestDatabaseConsistency(unittest.TestCase):

    def test_database_consistency_success(self):

        query_module = MagicMock()

        query_module.get_database_statistics.return_value = {
            "total_parameters": 2,
        }

        management_module = MagicMock()

        management_module.get_database_statistics.return_value = {
            "total_parameters": 2,
        }

        manager_module = MagicMock()

        manager_module.load_database.return_value = {
            "records": [
                {"parameter_code": "P00.00"},
                {"parameter_code": "P00.01"},
            ]
        }

        modules = {
            "parameter_query_api": query_module,
            "parameter_management_api": management_module,
            "parameter_database_manager": manager_module,
        }

        with patch.object(
            integration,
            "load_module",
            side_effect=lambda name: modules[name],
        ):

            result = integration.check_database_consistency()

        self.assertTrue(result["passed"])

        self.assertEqual(
            result["actual_record_count"],
            2,
        )

    def test_database_consistency_count_mismatch(self):

        query_module = MagicMock()

        query_module.get_database_statistics.return_value = {
            "total_parameters": 5,
        }

        management_module = MagicMock()

        management_module.get_database_statistics.return_value = {
            "total_parameters": 2,
        }

        manager_module = MagicMock()

        manager_module.load_database.return_value = {
            "records": [
                {"parameter_code": "P00.00"},
                {"parameter_code": "P00.01"},
            ]
        }

        modules = {
            "parameter_query_api": query_module,
            "parameter_management_api": management_module,
            "parameter_database_manager": manager_module,
        }

        with patch.object(
            integration,
            "load_module",
            side_effect=lambda name: modules[name],
        ):

            result = integration.check_database_consistency()

        self.assertFalse(result["passed"])

        self.assertTrue(result["errors"])

    def test_database_consistency_exception(self):

        with patch.object(
            integration,
            "load_module",
            side_effect=RuntimeError("Consistency failure"),
        ):

            result = integration.check_database_consistency()

        self.assertFalse(result["passed"])


# ============================================================
# 8. SEARCH AND DETAIL INTEGRATION
# ============================================================

class TestSearchIntegration(unittest.TestCase):

    def test_search_and_detail_success(self):

        record = {
            "brand": "INVT",
            "series": "GD200A",
            "model": "GD200A-4T",
            "parameter_code": "P00.00",
        }

        service = MagicMock()

        service.search_parameters.return_value = [
            record
        ]

        service.get_parameter_detail.return_value = record

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_search_integration()

        self.assertTrue(result["passed"])

        self.assertTrue(
            result["detail_lookup_performed"]
        )

        self.assertTrue(
            result["detail_lookup_passed"]
        )

    def test_search_empty_result(self):

        service = MagicMock()

        service.search_parameters.return_value = []

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_search_integration()

        self.assertTrue(result["passed"])

        self.assertEqual(
            result["search_result_count"],
            0,
        )

    def test_search_detail_not_found(self):

        record = {
            "brand": "INVT",
            "series": "GD200A",
            "model": "GD200A-4T",
            "parameter_code": "P00.00",
        }

        service = MagicMock()

        service.search_parameters.return_value = [
            record
        ]

        service.get_parameter_detail.return_value = None

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_search_integration()

        self.assertFalse(result["passed"])

    def test_search_exception(self):

        service = MagicMock()

        service.search_parameters.side_effect = RuntimeError(
            "Search failure"
        )

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_search_integration()

        self.assertFalse(result["passed"])


# ============================================================
# 9. SECURITY CONFIGURATION CHECK
# ============================================================

class TestSecurityConfiguration(unittest.TestCase):

    def test_security_configuration_success(self):

        service = MagicMock()

        service.get_service_info.return_value = {
            "automatic_approval": False,
            "direct_database_write": False,
            "manual_review_required": True,
            "delete_confirmation_required": True,
        }

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_security_configuration()

        self.assertTrue(result["passed"])

    def test_security_configuration_failure(self):

        service = MagicMock()

        service.get_service_info.return_value = {
            "automatic_approval": True,
            "direct_database_write": False,
            "manual_review_required": True,
            "delete_confirmation_required": True,
        }

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_security_configuration()

        self.assertFalse(result["passed"])

        self.assertTrue(result["errors"])

    def test_security_configuration_exception(self):

        with patch.object(
            integration,
            "load_module",
            side_effect=RuntimeError("Security failure"),
        ):

            result = integration.check_security_configuration()

        self.assertFalse(result["passed"])


# ============================================================
# 10. REPORT GENERATION CHECK
# ============================================================

class TestReportGeneration(unittest.TestCase):

    def test_report_generation_success(self):

        service = MagicMock()

        service.generate_service_report.return_value = {
            "service": {},
            "database": {},
            "management": {},
            "security": {},
        }

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_report_generation()

        self.assertTrue(result["passed"])

        self.assertEqual(
            len(result["report_sections"]),
            4,
        )

    def test_report_generation_missing_section(self):

        service = MagicMock()

        service.generate_service_report.return_value = {
            "service": {},
            "database": {},
        }

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_report_generation()

        self.assertFalse(result["passed"])

        self.assertTrue(result["errors"])

    def test_report_generation_invalid_type(self):

        service = MagicMock()

        service.generate_service_report.return_value = []

        module = MagicMock()

        module.get_service.return_value = service

        with patch.object(
            integration,
            "load_module",
            return_value=module,
        ):

            result = integration.check_report_generation()

        self.assertFalse(result["passed"])


# ============================================================
# 11. INTEGRATION REPORT AGGREGATION
# ============================================================

class TestIntegrationReport(unittest.TestCase):

    def test_all_checks_pass(self):

        successful_result = {
            "name": "test",
            "passed": True,
            "errors": [],
        }

        checks = [
            patch.object(
                integration,
                name,
                return_value=successful_result,
            )
            for name in [
                "check_database_file",
                "check_service_loading",
                "check_query_api",
                "check_management_api",
                "check_database_manager",
                "check_database_consistency",
                "check_search_integration",
                "check_security_configuration",
                "check_report_generation",
            ]
        ]

        for item in checks:
            item.start()

        try:

            report = integration.run_integration_checks()

        finally:

            for item in checks:
                item.stop()

        self.assertTrue(
            report["summary"]["success"]
        )

        self.assertEqual(
            report["summary"]["total_checks"],
            9,
        )

        self.assertEqual(
            report["summary"]["failed"],
            0,
        )

    def test_one_check_fails(self):

        failed_result = {
            "name": "test",
            "passed": False,
            "errors": ["Test error"],
        }

        with patch.object(
            integration,
            "check_database_file",
            return_value=failed_result,
        ):

            with patch.object(
                integration,
                "check_service_loading",
                return_value={
                    "name": "test",
                    "passed": True,
                    "errors": [],
                },
            ):

                with patch.multiple(
                    integration,
                    check_query_api=MagicMock(return_value={"passed": True}),
                    check_management_api=MagicMock(return_value={"passed": True}),
                    check_database_manager=MagicMock(return_value={"passed": True}),
                    check_database_consistency=MagicMock(return_value={"passed": True}),
                    check_search_integration=MagicMock(return_value={"passed": True}),
                    check_security_configuration=MagicMock(return_value={"passed": True}),
                    check_report_generation=MagicMock(return_value={"passed": True}),
                ):

                    report = integration.run_integration_checks()

        self.assertFalse(
            report["summary"]["success"]
        )

        self.assertEqual(
            report["summary"]["failed"],
            1,
        )

    def test_generate_integration_report(self):

        report_data = {
            "project": "GLOBAL VFD KNOWLEDGE BASE",
            "summary": {
                "success": True,
            },
        }

        with tempfile.TemporaryDirectory() as temp_dir:

            output = Path(temp_dir) / "report.json"

            with patch.object(
                integration,
                "run_integration_checks",
                return_value=report_data,
            ):

                report = integration.generate_integration_report(
                    output_file=output
                )

            self.assertTrue(output.exists())

            self.assertEqual(
                report["report_file"],
                str(output),
            )

            saved = json.loads(
                output.read_text(encoding="utf-8")
            )

            self.assertEqual(
                saved,
                report_data,
            )


# ============================================================
# 12. CLI ARGUMENT PARSING
# ============================================================

class TestCommandLine(unittest.TestCase):

    def test_default_arguments(self):

        parser = integration.build_parser()

        args = parser.parse_args([])

        self.assertIsNone(args.output)

        self.assertFalse(args.json)

        self.assertFalse(args.no_save)

    def test_custom_arguments(self):

        parser = integration.build_parser()

        args = parser.parse_args([
            "--output",
            "reports/test.json",
            "--json",
            "--no-save",
        ])

        self.assertEqual(
            args.output,
            "reports/test.json",
        )

        self.assertTrue(args.json)

        self.assertTrue(args.no_save)

    def test_main_no_save_success(self):

        report = {
            "summary": {
                "success": True,
                "total_checks": 9,
                "passed": 9,
                "failed": 0,
            },
            "checks": [],
        }

        with patch.object(
            integration,
            "run_integration_checks",
            return_value=report,
        ):

            with patch.object(
                integration,
                "display_report",
            ):

                result = integration.main([
                    "--no-save"
                ])

        self.assertEqual(result, 0)

    def test_main_failure_returns_one(self):

        report = {
            "summary": {
                "success": False,
                "total_checks": 9,
                "passed": 8,
                "failed": 1,
            },
            "checks": [],
        }

        with patch.object(
            integration,
            "run_integration_checks",
            return_value=report,
        ):

            with patch.object(
                integration,
                "display_report",
            ):

                result = integration.main([
                    "--no-save"
                ])

        self.assertEqual(result, 1)


# ============================================================
# 13. TEST ENTRY POINT
# ============================================================

if __name__ == "__main__":

    unittest.main(verbosity=2)
