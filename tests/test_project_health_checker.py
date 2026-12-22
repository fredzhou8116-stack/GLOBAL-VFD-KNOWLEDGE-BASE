
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PROJECT HEALTH CHECKER TESTS
# VERSION: V1.0
# ============================================================

import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch, MagicMock

from processors import project_health_checker as checker


# ============================================================
# TEST UTILITIES
# ============================================================

class ProjectHealthCheckerTestBase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.test_root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_file(self, relative_path, content="test"):
        path = self.test_root / relative_path

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        path.write_text(
            content,
            encoding="utf-8",
        )

        return path

    def create_json(self, relative_path, data):
        return self.create_file(
            relative_path,
            json.dumps(
                data,
                ensure_ascii=False,
            ),
        )


# ============================================================
# TEST 1: BASIC UTILITIES
# ============================================================

class TestBasicUtilities(ProjectHealthCheckerTestBase):

    def test_current_time(self):
        result = checker.current_time()

        self.assertIsInstance(result, str)
        self.assertIn("+00:00", result)

    def test_calculate_sha256(self):
        path = self.create_file(
            "test.txt",
            "GLOBAL VFD",
        )

        result = checker.calculate_sha256(path)

        self.assertIsInstance(result, str)
        self.assertEqual(len(result), 64)

    def test_calculate_sha256_missing_file(self):
        result = checker.calculate_sha256(
            self.test_root / "missing.txt"
        )

        self.assertIsNone(result)

    def test_load_json_file(self):
        path = self.create_json(
            "test.json",
            {"records": []},
        )

        result = checker.load_json_file(path)

        self.assertEqual(
            result,
            {"records": []},
        )

    def test_load_json_file_missing(self):
        with self.assertRaises(FileNotFoundError):
            checker.load_json_file(
                self.test_root / "missing.json"
            )

    def test_save_json_file(self):
        output = self.test_root / "reports" / "test.json"

        result = checker.save_json_file(
            {"success": True},
            output,
        )

        self.assertEqual(result, str(output))
        self.assertTrue(output.exists())

        with output.open(
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        self.assertTrue(data["success"])

    def test_make_check_passed(self):
        result = checker.make_check(
            "test",
            True,
            "success",
        )

        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["passed"])

    def test_make_check_failed(self):
        result = checker.make_check(
            "test",
            False,
            "failed",
        )

        self.assertEqual(result["status"], "failed")
        self.assertFalse(result["passed"])


# ============================================================
# TEST 2: PROJECT DIRECTORIES
# ============================================================

class TestProjectDirectories(ProjectHealthCheckerTestBase):

    @patch.object(
        checker,
        "REQUIRED_DIRECTORIES",
        ["database", "processors"],
    )
    def test_all_directories_exist(self):
        (self.test_root / "database").mkdir()
        (self.test_root / "processors").mkdir()

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            results = checker.check_project_directories()

        self.assertEqual(len(results), 2)

        self.assertTrue(
            all(item["passed"] for item in results)
        )

    @patch.object(
        checker,
        "REQUIRED_DIRECTORIES",
        ["database", "processors"],
    )
    def test_missing_directory(self):
        (self.test_root / "database").mkdir()

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            results = checker.check_project_directories()

        self.assertTrue(results[0]["passed"])
        self.assertFalse(results[1]["passed"])


# ============================================================
# TEST 3: REQUIRED FILES
# ============================================================

class TestRequiredFiles(ProjectHealthCheckerTestBase):

    @patch.object(
        checker,
        "REQUIRED_FILES",
        ["README.md", "config.py"],
    )
    def test_all_files_exist(self):
        self.create_file("README.md", "# Project")
        self.create_file("config.py", "VERSION = '1.0'")

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            results = checker.check_required_files()

        self.assertEqual(len(results), 2)

        self.assertTrue(
            all(item["passed"] for item in results)
        )

    @patch.object(
        checker,
        "REQUIRED_FILES",
        ["README.md", "missing.py"],
    )
    def test_missing_file(self):
        self.create_file("README.md", "# Project")

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            results = checker.check_required_files()

        self.assertTrue(results[0]["passed"])
        self.assertFalse(results[1]["passed"])

    @patch.object(
        checker,
        "REQUIRED_FILES",
        ["empty.py"],
    )
    def test_empty_file(self):
        self.create_file("empty.py", "")

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            results = checker.check_required_files()

        self.assertFalse(results[0]["passed"])


# ============================================================
# TEST 4: JSON DATABASE VALIDATION
# ============================================================

class TestDatabaseValidation(ProjectHealthCheckerTestBase):

    def test_valid_database(self):
        self.create_json(
            "database/parameters.json",
            {
                "records": [
                    {"parameter_code": "P00.01"}
                ]
            },
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.validate_database_file(
                "parameters",
                "database/parameters.json",
            )

        self.assertTrue(result["passed"])
        self.assertEqual(
            result["details"]["record_count"],
            1,
        )

    def test_empty_database(self):
        self.create_json(
            "database/parameters.json",
            {"records": []},
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.validate_database_file(
                "parameters",
                "database/parameters.json",
            )

        self.assertTrue(result["passed"])
        self.assertEqual(
            result["details"]["record_count"],
            0,
        )

    def test_missing_database(self):
        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.validate_database_file(
                "parameters",
                "database/parameters.json",
            )

        self.assertFalse(result["passed"])

    def test_invalid_json(self):
        self.create_file(
            "database/parameters.json",
            "{invalid json",
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.validate_database_file(
                "parameters",
                "database/parameters.json",
            )

        self.assertFalse(result["passed"])
        self.assertIn(
            "line",
            result["details"],
        )

    def test_wrong_root_type(self):
        self.create_file(
            "database/parameters.json",
            json.dumps([]),
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.validate_database_file(
                "parameters",
                "database/parameters.json",
            )

        self.assertFalse(result["passed"])

    def test_missing_records_field(self):
        self.create_json(
            "database/parameters.json",
            {"version": "1.0"},
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.validate_database_file(
                "parameters",
                "database/parameters.json",
            )

        self.assertFalse(result["passed"])

    def test_records_not_list(self):
        self.create_json(
            "database/parameters.json",
            {"records": {}},
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.validate_database_file(
                "parameters",
                "database/parameters.json",
            )

        self.assertFalse(result["passed"])

    @patch.dict(
        checker.DATABASE_FILES,
        {"parameters": "database/parameters.json"},
        clear=True,
    )
    def test_check_json_databases(self):
        self.create_json(
            "database/parameters.json",
            {"records": []},
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            results = checker.check_json_databases()

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["passed"])


# ============================================================
# TEST 5: CORE MODULE IMPORTS
# ============================================================

class TestModuleImports(ProjectHealthCheckerTestBase):

    @patch.object(
        checker,
        "CORE_MODULES",
        ["test_module"],
    )
    @patch.object(checker.importlib, "import_module")
    def test_module_import_success(self, mock_import):
        mock_import.return_value = MagicMock()

        results = checker.check_module_imports()

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["passed"])

    @patch.object(
        checker,
        "CORE_MODULES",
        ["test_module"],
    )
    @patch.object(checker.importlib, "import_module")
    def test_module_import_failure(self, mock_import):
        mock_import.side_effect = ImportError(
            "Module not found"
        )

        results = checker.check_module_imports()

        self.assertEqual(len(results), 1)
        self.assertFalse(results[0]["passed"])
        self.assertIn(
            "ImportError",
            results[0]["details"]["error_type"],
        )


# ============================================================
# TEST 6: PARAMETER DATABASE INTEGRITY
# ============================================================

class TestParameterDatabaseIntegrity(
    ProjectHealthCheckerTestBase
):

    @patch.object(
        checker.importlib,
        "import_module",
    )
    def test_integrity_success(self, mock_import):
        module = MagicMock()

        module.check_database_integrity.return_value = {
            "passed": True,
            "duplicates": [],
        }

        mock_import.return_value = module

        result = checker.check_parameter_database_integrity()

        self.assertTrue(result["passed"])

    @patch.object(
        checker.importlib,
        "import_module",
    )
    def test_integrity_failure(self, mock_import):
        module = MagicMock()

        module.check_database_integrity.return_value = {
            "passed": False,
            "duplicates": ["duplicate"],
        }

        mock_import.return_value = module

        result = checker.check_parameter_database_integrity()

        self.assertFalse(result["passed"])

    @patch.object(
        checker.importlib,
        "import_module",
    )
    def test_integrity_function_missing(self, mock_import):
        module = MagicMock(
            spec=[]
        )

        mock_import.return_value = module

        result = checker.check_parameter_database_integrity()

        self.assertFalse(result["passed"])

    @patch.object(
        checker.importlib,
        "import_module",
    )
    def test_integrity_exception(self, mock_import):
        mock_import.side_effect = RuntimeError(
            "Database error"
        )

        result = checker.check_parameter_database_integrity()

        self.assertFalse(result["passed"])


# ============================================================
# TEST 7: DATA VALIDATOR
# ============================================================

class TestDataValidator(ProjectHealthCheckerTestBase):

    @patch.object(
        checker.importlib,
        "import_module",
    )
    def test_validator_success(self, mock_import):
        module = MagicMock()

        module.validate_database.return_value = True

        mock_import.return_value = module

        result = checker.check_data_validator()

        self.assertTrue(result["passed"])

    @patch.object(
        checker.importlib,
        "import_module",
    )
    def test_validator_failure(self, mock_import):
        module = MagicMock()

        module.validate_database.return_value = False

        mock_import.return_value = module

        result = checker.check_data_validator()

        self.assertFalse(result["passed"])

    @patch.object(
        checker.importlib,
        "import_module",
    )
    def test_validator_function_missing(self, mock_import):
        module = MagicMock(
            spec=[]
        )

        mock_import.return_value = module

        result = checker.check_data_validator()

        self.assertFalse(result["passed"])

    @patch.object(
        checker.importlib,
        "import_module",
    )
    def test_validator_exception(self, mock_import):
        mock_import.side_effect = RuntimeError(
            "Validator error"
        )

        result = checker.check_data_validator()

        self.assertFalse(result["passed"])


# ============================================================
# TEST 8: SECURITY CONFIGURATION
# ============================================================

class TestSecurityConfiguration(ProjectHealthCheckerTestBase):

    def setUp(self):
        super().setUp()

        self.security_files = [
            "processors/parameter_quality_checker.py",
            "processors/parameter_review_manager.py",
            "processors/parameter_database_manager.py",
            "processors/parameter_management_api.py",
            "processors/parameter_service.py",
            "processors/parameter_service_acceptance.py",
        ]

        for relative_path in self.security_files:
            self.create_file(
                relative_path,
                """
automatic_approval = False
automatic_database_import = False
automatic_delete = False
manual_review_required = True
manual_verification_required = True
""",
            )

    @patch.object(
        checker,
        "SAFETY_SOURCE_FILES",
        [
            "processors/parameter_quality_checker.py",
            "processors/parameter_review_manager.py",
            "processors/parameter_database_manager.py",
            "processors/parameter_management_api.py",
            "processors/parameter_service.py",
            "processors/parameter_service_acceptance.py",
        ],
    )
    def test_security_indicators(self):
        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            with patch.object(
                checker,
                "__file__",
                str(
                    self.create_file(
                        "processors/project_health_checker.py",
                        "# read only checker",
                    )
                ),
            ):
                results = checker.check_security_configuration()

        security_results = {
            item["name"]: item
            for item in results
        }

        self.assertTrue(
            security_results[
                "security:automatic_approval_disabled"
            ]["passed"]
        )

        self.assertTrue(
            security_results[
                "security:automatic_delete_disabled"
            ]["passed"]
        )

        self.assertTrue(
            security_results[
                "security:manual_review_required"
            ]["passed"]
        )

        self.assertTrue(
            security_results[
                "security:health_checker_read_only"
            ]["passed"]
        )

    @patch.object(
        checker,
        "SAFETY_SOURCE_FILES",
        ["processors/missing.py"],
    )
    def test_missing_security_source(self):
        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            with patch.object(
                checker,
                "__file__",
                str(
                    self.create_file(
                        "processors/project_health_checker.py",
                        "# read only checker",
                    )
                ),
            ):
                results = checker.check_security_configuration()

        self.assertFalse(results[0]["passed"])


# ============================================================
# TEST 9: GITHUB ACTIONS
# ============================================================

class TestGitHubActions(ProjectHealthCheckerTestBase):

    def test_valid_workflow(self):
        self.create_file(
            ".github/workflows/auto_test.yml",
            """
name: Test
steps:
  - uses: actions/setup-python
  - run: pip install -r requirements.txt
  - run: python -m unittest discover
""",
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.check_github_actions()

        self.assertTrue(result["passed"])

    def test_missing_workflow(self):
        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.check_github_actions()

        self.assertFalse(result["passed"])

    def test_incomplete_workflow(self):
        self.create_file(
            ".github/workflows/auto_test.yml",
            "name: incomplete",
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.check_github_actions()

        self.assertFalse(result["passed"])


# ============================================================
# TEST 10: REQUIREMENTS
# ============================================================

class TestRequirements(ProjectHealthCheckerTestBase):

    def test_valid_requirements(self):
        self.create_file(
            "requirements.txt",
            "requests\npandas\n",
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.check_requirements()

        self.assertTrue(result["passed"])
        self.assertEqual(
            result["details"]["package_count"],
            2,
        )

    def test_empty_requirements(self):
        self.create_file(
            "requirements.txt",
            "# dependencies",
        )

        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.check_requirements()

        self.assertFalse(result["passed"])

    def test_missing_requirements(self):
        with patch.object(
            checker,
            "PROJECT_ROOT",
            self.test_root,
        ):
            result = checker.check_requirements()

        self.assertFalse(result["passed"])


# ============================================================
# TEST 11: HEALTH REPORT
# ============================================================

class TestHealthReport(ProjectHealthCheckerTestBase):

    @patch.object(
        checker,
        "check_project_directories",
        return_value=[
            checker.make_check(
                "directory:test",
                True,
                "OK",
            )
        ],
    )
    @patch.object(
        checker,
        "check_required_files",
        return_value=[],
    )
    @patch.object(
        checker,
        "check_json_databases",
        return_value=[],
    )
    @patch.object(
        checker,
        "check_module_imports",
        return_value=[],
    )
    @patch.object(
        checker,
        "check_parameter_database_integrity",
        return_value=checker.make_check(
            "integrity",
            True,
            "OK",
        ),
    )
    @patch.object(
        checker,
        "check_data_validator",
        return_value=checker.make_check(
            "validator",
            True,
            "OK",
        ),
    )
    @patch.object(
        checker,
        "check_security_configuration",
        return_value=[],
    )
    @patch.object(
        checker,
        "check_github_actions",
        return_value=checker.make_check(
            "github_actions",
            True,
            "OK",
        ),
    )
    @patch.object(
        checker,
        "check_requirements",
        return_value=checker.make_check(
            "requirements",
            True,
            "OK",
        ),
    )
    def test_run_health_checks(
        self,
        *mocks,
    ):
        report = checker.run_health_checks()

        self.assertIn("summary", report)
        self.assertIn("checks", report)
        self.assertIn("security", report)

        self.assertEqual(
            report["summary"]["total_checks"],
            4,
        )

        self.assertEqual(
            report["summary"]["failed"],
            0,
        )

        self.assertTrue(
            report["summary"]["success"]
        )

    @patch.object(
        checker,
        "run_health_checks",
    )
    def test_generate_report_without_saving(
        self,
        mock_run,
    ):
        mock_run.return_value = {
            "summary": {
                "success": True,
            },
            "checks": [],
        }

        report = checker.generate_health_report(
            save_report=False,
        )

        self.assertIsNone(report["report_file"])
        mock_run.assert_called_once()

    @patch.object(
        checker,
        "run_health_checks",
    )
    def test_generate_report_with_saving(
        self,
        mock_run,
    ):
        mock_run.return_value = {
            "summary": {
                "success": True,
            },
            "checks": [],
        }

        output = self.test_root / "report.json"

        report = checker.generate_health_report(
            output_file=output,
            save_report=True,
        )

        self.assertTrue(output.exists())

        with output.open(
            "r",
            encoding="utf-8",
        ) as file:
            saved = json.load(file)

        self.assertEqual(
            saved["report_file"],
            str(output),
        )

        self.assertEqual(
            report["report_file"],
            str(output),
        )


# ============================================================
# TEST 12: REPORT DISPLAY
# ============================================================

class TestReportDisplay(ProjectHealthCheckerTestBase):

    def test_display_report(self):
        report = {
            "version": "V1.0",
            "check_time": "2026-12-22T00:00:00+00:00",
            "summary": {
                "total_checks": 2,
                "passed": 2,
                "failed": 0,
                "health_rate": 100,
                "success": True,
            },
            "checks": [
                checker.make_check(
                    "test_one",
                    True,
                    "OK",
                ),
                checker.make_check(
                    "test_two",
                    True,
                    "OK",
                ),
            ],
            "report_file": None,
        }

        from io import StringIO

        from contextlib import redirect_stdout

        output = StringIO()

        with redirect_stdout(output):
            checker.display_report(report)

        content = output.getvalue()

        self.assertIn(
            "PROJECT STATUS: HEALTHY",
            content,
        )

        self.assertIn(
            "READ ONLY",
            content,
        )


# ============================================================
# TEST 13: COMMAND LINE
# ============================================================

class TestCommandLine(ProjectHealthCheckerTestBase):

    def test_build_parser_defaults(self):
        parser = checker.build_parser()

        args = parser.parse_args([])

        self.assertIsNone(args.output)
        self.assertFalse(args.json)
        self.assertFalse(args.no_save)

    def test_build_parser_custom_arguments(self):
        parser = checker.build_parser()

        args = parser.parse_args([
            "--output",
            "reports/custom.json",
            "--json",
            "--no-save",
        ])

        self.assertEqual(
            args.output,
            "reports/custom.json",
        )

        self.assertTrue(args.json)
        self.assertTrue(args.no_save)

    @patch.object(
        checker,
        "generate_health_report",
    )
    @patch.object(
        checker,
        "display_report",
    )
    def test_main_success(
        self,
        mock_display,
        mock_generate,
    ):
        mock_generate.return_value = {
            "summary": {
                "success": True,
            },
            "checks": [],
        }

        result = checker.main([
            "--no-save",
        ])

        self.assertEqual(result, 0)
        mock_display.assert_called_once()

    @patch.object(
        checker,
        "generate_health_report",
    )
    @patch.object(
        checker,
        "display_report",
    )
    def test_main_failure(
        self,
        mock_display,
        mock_generate,
    ):
        mock_generate.return_value = {
            "summary": {
                "success": False,
            },
            "checks": [],
        }

        result = checker.main([
            "--no-save",
        ])

        self.assertEqual(result, 1)
        mock_display.assert_called_once()


# ============================================================
# TEST 14: SECURITY DEFAULTS
# ============================================================

class TestSecurityDefaults(unittest.TestCase):

    def test_safety_rules(self):
        self.assertFalse(
            checker.SAFETY_RULES[
                "production_database_mutation"
            ]
        )

        self.assertFalse(
            checker.SAFETY_RULES[
                "automatic_approval"
            ]
        )

        self.assertFalse(
            checker.SAFETY_RULES[
                "automatic_delete"
            ]
        )

        self.assertTrue(
            checker.SAFETY_RULES[
                "manual_review_required"
            ]
        )

    def test_report_security_configuration(self):
        with patch.object(
            checker,
            "check_project_directories",
            return_value=[],
        ):
            with patch.object(
                checker,
                "check_required_files",
                return_value=[],
            ):
                with patch.object(
                    checker,
                    "check_json_databases",
                    return_value=[],
                ):
                    with patch.object(
                        checker,
                        "check_module_imports",
                        return_value=[],
                    ):
                        with patch.object(
                            checker,
                            "check_parameter_database_integrity",
                            return_value=checker.make_check(
                                "integrity",
                                True,
                                "OK",
                            ),
                        ):
                            with patch.object(
                                checker,
                                "check_data_validator",
                                return_value=checker.make_check(
                                    "validator",
                                    True,
                                    "OK",
                                ),
                            ):
                                with patch.object(
                                    checker,
                                    "check_security_configuration",
                                    return_value=[],
                                ):
                                    with patch.object(
                                        checker,
                                        "check_github_actions",
                                        return_value=checker.make_check(
                                            "workflow",
                                            True,
                                            "OK",
                                        ),
                                    ):
                                        with patch.object(
                                            checker,
                                            "check_requirements",
                                            return_value=checker.make_check(
                                                "requirements",
                                                True,
                                                "OK",
                                            ),
                                        ):
                                            report = checker.run_health_checks()

        self.assertFalse(
            report["security"][
                "production_database_mutation"
            ]
        )

        self.assertFalse(
            report["security"][
                "automatic_approval"
            ]
        )

        self.assertFalse(
            report["security"][
                "automatic_delete"
            ]
        )

        self.assertTrue(
            report["security"][
                "manual_review_required"
            ]
        )

        self.assertEqual(
            report["security"]["inspection_mode"],
            "read_only",
        )


# ============================================================
# TEST ENTRY POINT
# ============================================================

if __name__ == "__main__":
    unittest.main(verbosity=2)
