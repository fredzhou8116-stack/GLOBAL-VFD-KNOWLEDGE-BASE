
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER SERVICE TESTS
# VERSION: V1.0
# ============================================================

import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO

from processors import parameter_service


# ============================================================
# 1. TEST DATA
# ============================================================

def create_parameter():

    return {
        "database_record_id": "TEST-001",
        "record_id": "TEST-001",

        "brand": "INVT",
        "series": "GD200A",
        "model": "GD200A-001",
        "parameter_code": "P00.01",

        "parameter_name": "运行指令通道",
        "description": "运行指令来源选择",
        "default_value": "0",
        "parameter_range": "0-2",
        "unit": "",

        "source": {
            "source_url": "https://example.com/manual.pdf",
            "manual_name": "GD200A User Manual",
            "manual_version": "V1.0",
            "document_sha256": "a" * 64,
            "page_number": 10,
        },

        "review_status": "approved",
        "approved": True,

        "last_review": {
            "reviewer": "tester",
            "review_time": "2026-12-21T10:00:00+00:00",
            "reviewed_at": "2026-12-21T10:00:00+00:00",
            "review_notes": "已核对官方手册",
            "evidence": {
                "verified_against_official_manual": True,
            },
        },

        "database_change_history": [],
    }


# ============================================================
# 2. MOCK QUERY API
# ============================================================

class MockQueryAPI:

    def __init__(self):

        self.record = create_parameter()

        self.search_calls = []

        self.export_calls = []

    def search_parameters(self, **kwargs):

        self.search_calls.append(kwargs)

        return [self.record]

    def get_parameter_detail(
        self,
        brand,
        series,
        model,
        parameter_code,
    ):

        if (
            brand == self.record["brand"]
            and series == self.record["series"]
            and model == self.record["model"]
            and parameter_code == self.record["parameter_code"]
        ):

            return self.record

        return None

    def format_parameter(self, record):

        return {
            "brand": record.get("brand"),
            "series": record.get("series"),
            "model": record.get("model"),
            "parameter_code": record.get("parameter_code"),
        }

    def get_parameter_source(self, record):

        return record.get("source", {})

    def get_parameter_review(self, record):

        return record.get("last_review", {})

    def get_database_statistics(self):

        return {
            "total_parameters": 1,
            "brand_count": 1,
            "series_count": 1,
            "model_count": 1,
        }

    def get_database_integrity(self):

        return {
            "passed": True,
            "error_count": 0,
            "total_records": 1,
        }

    def export_search_results(
        self,
        records,
        output_file=None,
    ):

        self.export_calls.append({
            "records": records,
            "output_file": output_file,
        })

        return "test_export.json"

    def generate_database_report(self):

        return {
            "statistics": self.get_database_statistics(),
            "integrity": self.get_database_integrity(),
        }


# ============================================================
# 3. MOCK MANAGEMENT API
# ============================================================

class MockManagementAPI:

    def __init__(self):

        self.record = create_parameter()

        self.update_calls = []

        self.delete_calls = []

        self.review_calls = []

        self.history_calls = []

        self.log_calls = []

    def require_parameter(self, database_record_id):

        if database_record_id != "TEST-001":

            raise ValueError("记录不存在")

        return self.record

    def update_parameter(
        self,
        database_record_id,
        updates,
        operator,
        update_notes,
    ):

        self.update_calls.append({
            "database_record_id": database_record_id,
            "updates": updates,
            "operator": operator,
            "update_notes": update_notes,
        })

        self.record.update(updates)

        return {
            "success": True,
            "database_record_id": database_record_id,
            "database_updated_at": "2026-12-21T10:00:00+00:00",
            "record": self.record,
        }

    def delete_parameter(
        self,
        database_record_id,
        operator,
        delete_notes,
        confirm=False,
        confirmation_text=None,
    ):

        self.delete_calls.append({
            "database_record_id": database_record_id,
            "operator": operator,
            "delete_notes": delete_notes,
            "confirm": confirm,
            "confirmation_text": confirmation_text,
        })

        return {
            "success": True,
            "deleted": True,
        }

    def get_parameter_change_history(
        self,
        database_record_id,
    ):

        self.history_calls.append(database_record_id)

        return {
            "database_record_id": database_record_id,
            "total_changes": 1,
            "history": [
                {
                    "updated_fields": ["description"],
                    "notes": "测试修改",
                }
            ],
        }

    def get_operation_logs(
        self,
        database_record_id=None,
        action=None,
        operator=None,
        limit=100,
    ):

        self.log_calls.append({
            "database_record_id": database_record_id,
            "action": action,
            "operator": operator,
            "limit": limit,
        })

        return [
            {
                "action": "update",
                "operator": "tester",
            }
        ]

    def get_review_status(
        self,
        database_record_id=None,
    ):

        self.review_calls.append(database_record_id)

        return [
            {
                "database_record_id": "TEST-001",
                "review_status": "approved",
                "approved": True,
            }
        ]

    def generate_management_report(self):

        return {
            "operation_log_count": 2,
            "statistics": {
                "total_parameters": 1,
            },
        }


# ============================================================
# 4. TEST BASE
# ============================================================

class ParameterServiceTestBase(unittest.TestCase):

    def setUp(self):

        self.query_api = MockQueryAPI()

        self.management_api = MockManagementAPI()

        self.service = parameter_service.ParameterService(
            query_api=self.query_api,
            management_api=self.management_api,
        )

        self.temp_dir = TemporaryDirectory()

        self.temp_path = Path(
            self.temp_dir.name
        )

    def tearDown(self):

        self.temp_dir.cleanup()


# ============================================================
# 5. SERVICE INFORMATION TESTS
# ============================================================

class TestServiceInformation(ParameterServiceTestBase):

    def test_service_info(self):

        result = self.service.get_service_info()

        self.assertEqual(
            result["project"],
            "GLOBAL VFD KNOWLEDGE BASE"
        )

        self.assertEqual(
            result["module"],
            "PARAMETER SERVICE"
        )

        self.assertEqual(
            result["version"],
            "V1.0"
        )

    def test_automatic_approval_disabled(self):

        result = self.service.get_service_info()

        self.assertFalse(
            result["automatic_approval"]
        )

    def test_direct_database_write_disabled(self):

        result = self.service.get_service_info()

        self.assertFalse(
            result["direct_database_write"]
        )

    def test_manual_review_required(self):

        result = self.service.get_service_info()

        self.assertTrue(
            result["manual_review_required"]
        )

    def test_delete_confirmation_required(self):

        result = self.service.get_service_info()

        self.assertTrue(
            result["delete_confirmation_required"]
        )


# ============================================================
# 6. SEARCH TESTS
# ============================================================

class TestParameterSearch(ParameterServiceTestBase):

    def test_search_parameters(self):

        result = self.service.search_parameters()

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["parameter_code"],
            "P00.01"
        )

    def test_search_filters_forwarded(self):

        self.service.search_parameters(
            brand="INVT",
            series="GD200A",
            model="GD200A-001",
            parameter_code="P00.01",
            keyword="运行指令",
            source_keyword="manual",
            review_status="approved",
            limit=20,
        )

        call = self.query_api.search_calls[-1]

        self.assertEqual(
            call["brand"],
            "INVT"
        )

        self.assertEqual(
            call["series"],
            "GD200A"
        )

        self.assertEqual(
            call["model"],
            "GD200A-001"
        )

        self.assertEqual(
            call["parameter_code"],
            "P00.01"
        )

        self.assertEqual(
            call["limit"],
            20
        )

    def test_parameter_detail(self):

        result = self.service.get_parameter_detail(
            brand="INVT",
            series="GD200A",
            model="GD200A-001",
            parameter_code="P00.01",
        )

        self.assertIsNotNone(result)

        self.assertEqual(
            result["parameter_code"],
            "P00.01"
        )

    def test_parameter_detail_not_found(self):

        result = self.service.get_parameter_detail(
            brand="ABB",
            series="ACS580",
            model="ACS580-01",
            parameter_code="P00.01",
        )

        self.assertIsNone(result)

    def test_get_parameter_by_id(self):

        result = self.service.get_parameter_by_id(
            "TEST-001"
        )

        self.assertEqual(
            result["database_record_id"],
            "TEST-001"
        )

    def test_format_parameter(self):

        result = self.service.format_parameter(
            create_parameter()
        )

        self.assertEqual(
            result["parameter_code"],
            "P00.01"
        )


# ============================================================
# 7. SOURCE AND REVIEW TESTS
# ============================================================

class TestSourceAndReview(ParameterServiceTestBase):

    def test_get_parameter_source(self):

        record = create_parameter()

        result = self.service.get_parameter_source(
            record
        )

        self.assertEqual(
            result["manual_version"],
            "V1.0"
        )

    def test_get_parameter_review(self):

        record = create_parameter()

        result = self.service.get_parameter_review(
            record
        )

        self.assertEqual(
            result["reviewer"],
            "tester"
        )

    def test_get_review_status(self):

        result = self.service.get_review_status(
            "TEST-001"
        )

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["review_status"],
            "approved"
        )

        self.assertEqual(
            self.management_api.review_calls,
            ["TEST-001"]
        )

    def test_get_all_review_status(self):

        self.service.get_review_status()

        self.assertIsNone(
            self.management_api.review_calls[-1]
        )


# ============================================================
# 8. UPDATE VALIDATION TESTS
# ============================================================

class TestUpdateValidation(ParameterServiceTestBase):

    def test_valid_update(self):

        result = self.service.validate_updates({
            "description": "新的参数说明",
        })

        self.assertTrue(result)

    def test_empty_updates_rejected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({})

    def test_non_dict_updates_rejected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates(
                ["description"]
            )

    def test_identity_field_protected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({
                "parameter_code": "P00.02",
            })

    def test_brand_protected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({
                "brand": "ABB",
            })

    def test_model_protected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({
                "model": "OTHER-MODEL",
            })

    def test_source_protected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({
                "source": {},
            })

    def test_review_status_protected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({
                "review_status": "pending",
            })

    def test_approved_protected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({
                "approved": False,
            })

    def test_invalid_value_type_rejected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({
                "description": [],
            })

    def test_empty_string_rejected(self):

        with self.assertRaises(ValueError):

            self.service.validate_updates({
                "description": "   ",
            })


# ============================================================
# 9. UPDATE PARAMETER TESTS
# ============================================================

class TestUpdateParameter(ParameterServiceTestBase):

    def test_update_parameter(self):

        result = self.service.update_parameter(
            database_record_id="TEST-001",
            updates={
                "description": "更新后的说明",
            },
            operator="tester",
            update_notes="测试修改",
        )

        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            len(self.management_api.update_calls),
            1
        )

    def test_update_operator_required(self):

        with self.assertRaises(ValueError):

            self.service.update_parameter(
                database_record_id="TEST-001",
                updates={
                    "description": "更新说明",
                },
                operator="",
                update_notes="测试",
            )

    def test_update_notes_required(self):

        with self.assertRaises(ValueError):

            self.service.update_parameter(
                database_record_id="TEST-001",
                updates={
                    "description": "更新说明",
                },
                operator="tester",
                update_notes="",
            )

    def test_update_id_required(self):

        with self.assertRaises(ValueError):

            self.service.update_parameter(
                database_record_id="",
                updates={
                    "description": "更新说明",
                },
                operator="tester",
                update_notes="测试",
            )

    def test_forbidden_update_never_reaches_manager(self):

        with self.assertRaises(ValueError):

            self.service.update_parameter(
                database_record_id="TEST-001",
                updates={
                    "approved": False,
                },
                operator="tester",
                update_notes="非法修改",
            )

        self.assertEqual(
            len(self.management_api.update_calls),
            0
        )

    def test_update_fields_forwarded(self):

        self.service.update_parameter(
            database_record_id="TEST-001",
            updates={
                "description": "修改说明",
                "default_value": "1",
            },
            operator="tester",
            update_notes="测试修改",
        )

        call = self.management_api.update_calls[-1]

        self.assertEqual(
            call["updates"]["default_value"],
            "1"
        )


# ============================================================
# 10. CHANGE HISTORY TESTS
# ============================================================

class TestChangeHistory(ParameterServiceTestBase):

    def test_get_change_history(self):

        result = self.service.get_parameter_change_history(
            "TEST-001"
        )

        self.assertEqual(
            result["database_record_id"],
            "TEST-001"
        )

        self.assertEqual(
            result["total_changes"],
            1
        )

    def test_history_id_forwarded(self):

        self.service.get_parameter_change_history(
            "TEST-001"
        )

        self.assertEqual(
            self.management_api.history_calls,
            ["TEST-001"]
        )


# ============================================================
# 11. DELETE SECURITY TESTS
# ============================================================

class TestDeleteParameter(ParameterServiceTestBase):

    def test_delete_without_confirmation_rejected(self):

        with self.assertRaises(ValueError):

            self.service.delete_parameter(
                database_record_id="TEST-001",
                operator="tester",
                delete_notes="测试删除",
                confirm=False,
                confirmation_text="DELETE:TEST-001",
            )

        self.assertEqual(
            len(self.management_api.delete_calls),
            0
        )

    def test_delete_wrong_confirmation_rejected(self):

        with self.assertRaises(ValueError):

            self.service.delete_parameter(
                database_record_id="TEST-001",
                operator="tester",
                delete_notes="测试删除",
                confirm=True,
                confirmation_text="DELETE:WRONG",
            )

        self.assertEqual(
            len(self.management_api.delete_calls),
            0
        )

    def test_delete_operator_required(self):

        with self.assertRaises(ValueError):

            self.service.delete_parameter(
                database_record_id="TEST-001",
                operator="",
                delete_notes="测试删除",
                confirm=True,
                confirmation_text="DELETE:TEST-001",
            )

    def test_delete_notes_required(self):

        with self.assertRaises(ValueError):

            self.service.delete_parameter(
                database_record_id="TEST-001",
                operator="tester",
                delete_notes="",
                confirm=True,
                confirmation_text="DELETE:TEST-001",
            )

    def test_delete_success(self):

        result = self.service.delete_parameter(
            database_record_id="TEST-001",
            operator="tester",
            delete_notes="测试删除",
            confirm=True,
            confirmation_text="DELETE:TEST-001",
        )

        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            len(self.management_api.delete_calls),
            1
        )

    def test_delete_confirmation_forwarded(self):

        self.service.delete_parameter(
            database_record_id="TEST-001",
            operator="tester",
            delete_notes="测试删除",
            confirm=True,
            confirmation_text="DELETE:TEST-001",
        )

        call = self.management_api.delete_calls[-1]

        self.assertTrue(
            call["confirm"]
        )

        self.assertEqual(
            call["confirmation_text"],
            "DELETE:TEST-001"
        )


# ============================================================
# 12. OPERATION LOG TESTS
# ============================================================

class TestOperationLogs(ParameterServiceTestBase):

    def test_get_operation_logs(self):

        result = self.service.get_operation_logs()

        self.assertEqual(
            len(result),
            1
        )

    def test_operation_log_filters_forwarded(self):

        self.service.get_operation_logs(
            database_record_id="TEST-001",
            action="update",
            operator="tester",
            limit=10,
        )

        call = self.management_api.log_calls[-1]

        self.assertEqual(
            call["database_record_id"],
            "TEST-001"
        )

        self.assertEqual(
            call["action"],
            "update"
        )

        self.assertEqual(
            call["operator"],
            "tester"
        )

        self.assertEqual(
            call["limit"],
            10
        )


# ============================================================
# 13. DATABASE STATISTICS TESTS
# ============================================================

class TestDatabaseStatistics(ParameterServiceTestBase):

    def test_database_statistics(self):

        result = self.service.get_database_statistics()

        self.assertEqual(
            result["total_parameters"],
            1
        )

    def test_database_integrity(self):

        result = self.service.get_database_integrity()

        self.assertTrue(
            result["passed"]
        )

    def test_database_report(self):

        result = self.service.generate_database_report()

        self.assertIn(
            "statistics",
            result
        )

        self.assertIn(
            "integrity",
            result
        )


# ============================================================
# 14. EXPORT TESTS
# ============================================================

class TestExport(ParameterServiceTestBase):

    def test_export_search_results(self):

        records = [
            create_parameter()
        ]

        result = self.service.export_search_results(
            records=records,
            output_file="test.json",
        )

        self.assertEqual(
            result,
            "test_export.json"
        )

        self.assertEqual(
            len(self.query_api.export_calls),
            1
        )

    def test_export_requires_list(self):

        with self.assertRaises(ValueError):

            self.service.export_search_results(
                records={},
            )


# ============================================================
# 15. SERVICE REPORT TESTS
# ============================================================

class TestServiceReport(ParameterServiceTestBase):

    def test_generate_service_report(self):

        result = self.service.generate_service_report()

        self.assertEqual(
            result["project"],
            "GLOBAL VFD KNOWLEDGE BASE"
        )

        self.assertIn(
            "service",
            result
        )

        self.assertIn(
            "database",
            result
        )

        self.assertIn(
            "management",
            result
        )

        self.assertIn(
            "security",
            result
        )

    def test_report_security(self):

        result = self.service.generate_service_report()

        security = result["security"]

        self.assertFalse(
            security["automatic_approval"]
        )

        self.assertFalse(
            security["direct_database_write"]
        )

        self.assertTrue(
            security["manual_review_required"]
        )

        self.assertTrue(
            security["delete_confirmation_required"]
        )

    def test_save_service_report(self):

        output_file = (
            self.temp_path / "service_report.json"
        )

        result = self.service.save_service_report(
            output_file=output_file
        )

        self.assertTrue(
            result["success"]
        )

        self.assertTrue(
            output_file.exists()
        )

        with output_file.open(
            "r",
            encoding="utf-8"
        ) as file:

            saved = json.load(file)

        self.assertEqual(
            saved["version"],
            "V1.0"
        )


# ============================================================
# 16. MODULE LEVEL API TESTS
# ============================================================

class TestModuleLevelAPI(ParameterServiceTestBase):

    def test_get_service(self):

        with patch.object(
            parameter_service,
            "_service_instance",
            self.service,
        ):

            result = parameter_service.get_service()

            self.assertIs(
                result,
                self.service
            )

    def test_module_search_api(self):

        with patch.object(
            parameter_service,
            "_service_instance",
            self.service,
        ):

            result = parameter_service.search_parameters(
                brand="INVT"
            )

            self.assertEqual(
                len(result),
                1
            )

    def test_module_statistics_api(self):

        with patch.object(
            parameter_service,
            "_service_instance",
            self.service,
        ):

            result = parameter_service.get_database_statistics()

            self.assertEqual(
                result["total_parameters"],
                1
            )

    def test_reset_service(self):

        with patch.object(
            parameter_service,
            "_service_instance",
            self.service,
        ):

            parameter_service.reset_service()

            self.assertIsNone(
                parameter_service._service_instance
            )


# ============================================================
# 17. CLI TESTS
# ============================================================

class TestCommandLine(ParameterServiceTestBase):

    def test_cli_info(self):

        with patch.object(
            parameter_service,
            "get_service",
            return_value=self.service,
        ):

            output = StringIO()

            with redirect_stdout(output):

                result = parameter_service.main([
                    "info"
                ])

        self.assertEqual(
            result,
            0
        )

        self.assertIn(
            "PARAMETER SERVICE",
            output.getvalue()
        )

    def test_cli_search(self):

        with patch.object(
            parameter_service,
            "get_service",
            return_value=self.service,
        ):

            output = StringIO()

            with redirect_stdout(output):

                result = parameter_service.main([
                    "search",
                    "--brand",
                    "INVT",
                ])

        self.assertEqual(
            result,
            0
        )

        self.assertIn(
            "P00.01",
            output.getvalue()
        )

    def test_cli_stats(self):

        with patch.object(
            parameter_service,
            "get_service",
            return_value=self.service,
        ):

            output = StringIO()

            with redirect_stdout(output):

                result = parameter_service.main([
                    "stats"
                ])

        self.assertEqual(
            result,
            0
        )

        self.assertIn(
            "total_parameters",
            output.getvalue()
        )

    def test_cli_check(self):

        with patch.object(
            parameter_service,
            "get_service",
            return_value=self.service,
        ):

            output = StringIO()

            with redirect_stdout(output):

                result = parameter_service.main([
                    "check"
                ])

        self.assertEqual(
            result,
            0
        )

        self.assertIn(
            "passed",
            output.getvalue()
        )

    def test_cli_no_command(self):

        output = StringIO()

        with redirect_stdout(output):

            result = parameter_service.main([])

        self.assertEqual(
            result,
            0
        )


# ============================================================
# 18. SERVICE INSTANCE TESTS
# ============================================================

class TestServiceInstance(ParameterServiceTestBase):

    def test_custom_api_injection(self):

        service = parameter_service.ParameterService(
            query_api=self.query_api,
            management_api=self.management_api,
        )

        self.assertIs(
            service.query_api,
            self.query_api
        )

        self.assertIs(
            service.management_api,
            self.management_api
        )

    def test_database_manager_lazy_loading(self):

        fake_manager = object()

        service = parameter_service.ParameterService(
            query_api=self.query_api,
            management_api=self.management_api,
            database_manager=fake_manager,
        )

        self.assertIs(
            service.database_manager,
            fake_manager
        )


# ============================================================
# 19. SECURITY REGRESSION TESTS
# ============================================================

class TestSecurityRegression(ParameterServiceTestBase):

    def test_cannot_change_parameter_identity(self):

        forbidden_fields = [
            "brand",
            "series",
            "model",
            "parameter_code",
            "database_record_id",
        ]

        for field in forbidden_fields:

            with self.subTest(field=field):

                with self.assertRaises(ValueError):

                    self.service.validate_updates({
                        field: "changed",
                    })

    def test_cannot_change_source(self):

        forbidden_fields = [
            "source",
            "source_url",
            "document_sha256",
            "page_number",
            "manual_version",
        ]

        for field in forbidden_fields:

            with self.subTest(field=field):

                with self.assertRaises(ValueError):

                    self.service.validate_updates({
                        field: "changed",
                    })

    def test_cannot_change_review(self):

        forbidden_fields = [
            "approved",
            "review_status",
            "last_review",
            "review_history",
        ]

        for field in forbidden_fields:

            with self.subTest(field=field):

                with self.assertRaises(ValueError):

                    self.service.validate_updates({
                        field: "changed",
                    })

    def test_failed_delete_does_not_reach_management_api(self):

        with self.assertRaises(ValueError):

            self.service.delete_parameter(
                database_record_id="TEST-001",
                operator="tester",
                delete_notes="未确认删除",
                confirm=True,
                confirmation_text="WRONG",
            )

        self.assertEqual(
            len(self.management_api.delete_calls),
            0
        )

    def test_failed_update_does_not_reach_management_api(self):

        with self.assertRaises(ValueError):

            self.service.update_parameter(
                database_record_id="TEST-001",
                updates={
                    "approved": False,
                },
                operator="tester",
                update_notes="非法修改",
            )

        self.assertEqual(
            len(self.management_api.update_calls),
            0
        )


# ============================================================
# 20. TEST ENTRY
# ============================================================

if __name__ == "__main__":

    unittest.main(verbosity=2)
