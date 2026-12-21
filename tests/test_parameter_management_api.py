
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER MANAGEMENT API TESTS
# VERSION: V1.0
# ============================================================

import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch, MagicMock

from processors import parameter_management_api as api


# ============================================================
# TEST DATA
# ============================================================

def create_parameter():

    return {
        "database_record_id": "TEST-001",
        "record_id": "TEST-001",
        "brand": "INVT",
        "series": "GD200A",
        "model": "GD200A-4T5.5G",
        "parameter_code": "P00.01",
        "parameter_name": "运行频率",
        "description": "设置变频器运行频率",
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
        "review_status": "approved",
        "approved": True,
        "last_review": {
            "reviewer": "tester",
            "review_time": "2026-12-21T00:00:00+00:00",
            "review_notes": "已核对官方手册",
            "evidence": {
                "verified_against_official_manual": True,
            },
        },
        "database_change_history": [],
    }


# ============================================================
# MOCK DATABASE MANAGER
# ============================================================

class MockDatabaseManager:

    def __init__(self, records=None):

        self.records = (
            records
            if records is not None
            else [create_parameter()]
        )

        self.update_called = False
        self.delete_called = False

        self.update_arguments = None
        self.delete_arguments = None

    def load_database(self):

        return {
            "database_version": "1.0",
            "records": self.records,
        }

    def update_parameter(
        self,
        database_record_id,
        updates,
        reviewer,
        update_notes,
    ):

        self.update_called = True

        self.update_arguments = {
            "database_record_id": database_record_id,
            "updates": updates,
            "reviewer": reviewer,
            "update_notes": update_notes,
        }

        for record in self.records:

            if record.get(
                "database_record_id"
            ) == database_record_id:

                record.update(updates)

                return record

        raise ValueError("记录不存在")

    def delete_parameter(
        self,
        database_record_id,
        confirm=False,
    ):

        self.delete_called = True

        self.delete_arguments = {
            "database_record_id": database_record_id,
            "confirm": confirm,
        }

        if confirm is not True:

            raise ValueError("删除未确认")

        self.records = [
            record
            for record in self.records
            if record.get("database_record_id")
            != database_record_id
        ]

        return {
            "success": True,
            "deleted": True,
        }

    def database_statistics(self):

        return {
            "total_records": len(self.records),
            "approved_records": len(self.records),
        }

    def check_database_integrity(self):

        return {
            "passed": True,
            "errors": [],
        }


# ============================================================
# TEST BASE
# ============================================================

class ManagementTestBase(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.temp_dir.cleanup
        )

        self.log_file = (
            Path(self.temp_dir.name)
            / "parameter_management_logs.json"
        )

        self.manager = MockDatabaseManager()

        self.manager_patch = patch.object(
            api,
            "get_database_manager",
            return_value=self.manager,
        )

        self.manager_patch.start()

        self.addCleanup(
            self.manager_patch.stop
        )

        self.log_patch = patch.object(
            api,
            "OPERATION_LOG_FILE",
            self.log_file,
        )

        self.log_patch.start()

        self.addCleanup(
            self.log_patch.stop
        )

        self.report_patch = patch.object(
            api,
            "REPORT_DIR",
            Path(self.temp_dir.name),
        )

        self.report_patch.start()

        self.addCleanup(
            self.report_patch.stop
        )


# ============================================================
# 1. CONFIGURATION TESTS
# ============================================================

class TestConfiguration(unittest.TestCase):

    def test_project_name(self):

        self.assertEqual(
            api.PROJECT_NAME,
            "GLOBAL VFD KNOWLEDGE BASE",
        )

    def test_version(self):

        self.assertEqual(
            api.VERSION,
            "V1.0",
        )

    def test_module_name(self):

        self.assertEqual(
            api.MODULE_NAME,
            "PARAMETER MANAGEMENT API",
        )

    def test_allowed_update_fields(self):

        self.assertIn(
            "description",
            api.ALLOWED_UPDATE_FIELDS,
        )

        self.assertIn(
            "parameter_name",
            api.ALLOWED_UPDATE_FIELDS,
        )

    def test_identity_fields_not_allowed(self):

        forbidden = {
            "brand",
            "series",
            "model",
            "parameter_code",
            "database_record_id",
        }

        self.assertTrue(
            forbidden.isdisjoint(
                api.ALLOWED_UPDATE_FIELDS
            )
        )

    def test_source_fields_not_allowed(self):

        forbidden = {
            "source",
            "source_url",
            "manual_version",
            "document_sha256",
            "page_number",
        }

        self.assertTrue(
            forbidden.isdisjoint(
                api.ALLOWED_UPDATE_FIELDS
            )
        )

    def test_review_fields_not_allowed(self):

        forbidden = {
            "approved",
            "review_status",
            "last_review",
            "reviewer",
        }

        self.assertTrue(
            forbidden.isdisjoint(
                api.ALLOWED_UPDATE_FIELDS
            )
        )


# ============================================================
# 2. BASIC UTILITY TESTS
# ============================================================

class TestUtilities(unittest.TestCase):

    def test_normalize_text(self):

        self.assertEqual(
            api.normalize_text(" INVT "),
            "INVT",
        )

    def test_normalize_none(self):

        self.assertEqual(
            api.normalize_text(None),
            "",
        )

    def test_current_time(self):

        result = api.current_time()

        self.assertIn(
            "T",
            result,
        )

    def test_save_and_load_json(self):

        with tempfile.TemporaryDirectory() as temp:

            path = Path(temp) / "test.json"

            api.save_json_file(
                path,
                {"success": True},
            )

            result = api.load_json_file(path)

            self.assertTrue(
                result["success"]
            )

    def test_load_missing_json(self):

        with tempfile.TemporaryDirectory() as temp:

            path = Path(temp) / "missing.json"

            result = api.load_json_file(
                path,
                default={"records": []},
            )

            self.assertEqual(
                result,
                {"records": []},
            )

    def test_load_invalid_json(self):

        with tempfile.TemporaryDirectory() as temp:

            path = Path(temp) / "invalid.json"

            path.write_text(
                "{invalid json",
                encoding="utf-8",
            )

            with self.assertRaises(ValueError):

                api.load_json_file(path)


# ============================================================
# 3. DATABASE ACCESS TESTS
# ============================================================

class TestDatabaseAccess(ManagementTestBase):

    def test_load_database(self):

        result = api.load_database()

        self.assertIn(
            "records",
            result,
        )

        self.assertEqual(
            len(result["records"]),
            1,
        )

    def test_load_database_invalid_format(self):

        self.manager.load_database = MagicMock(
            return_value=[]
        )

        with self.assertRaises(ValueError):

            api.load_database()

    def test_load_database_invalid_records(self):

        self.manager.load_database = MagicMock(
            return_value={
                "records": {}
            }
        )

        with self.assertRaises(ValueError):

            api.load_database()

    def test_get_parameter_by_id(self):

        result = api.get_parameter_by_id(
            "TEST-001"
        )

        self.assertEqual(
            result["parameter_code"],
            "P00.01",
        )

    def test_get_parameter_not_found(self):

        result = api.get_parameter_by_id(
            "UNKNOWN"
        )

        self.assertIsNone(result)

    def test_get_parameter_empty_id(self):

        with self.assertRaises(ValueError):

            api.get_parameter_by_id("")


# ============================================================
# 4. UPDATE VALIDATION TESTS
# ============================================================

class TestUpdateValidation(unittest.TestCase):

    def test_valid_update(self):

        result = api.validate_updates({
            "description": "更新后的参数说明",
        })

        self.assertTrue(result)

    def test_multiple_valid_updates(self):

        result = api.validate_updates({
            "description": "新说明",
            "default_value": "60.00",
            "unit": "Hz",
        })

        self.assertTrue(result)

    def test_empty_updates(self):

        with self.assertRaises(ValueError):

            api.validate_updates({})

    def test_updates_not_dict(self):

        with self.assertRaises(ValueError):

            api.validate_updates("description")

    def test_forbidden_brand_update(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "brand": "DELTA",
            })

    def test_forbidden_model_update(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "model": "OTHER-MODEL",
            })

    def test_forbidden_parameter_code_update(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "parameter_code": "P99.99",
            })

    def test_forbidden_source_update(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "source": {},
            })

    def test_forbidden_approval_update(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "approved": False,
            })

    def test_forbidden_review_status_update(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "review_status": "pending",
            })

    def test_forbidden_database_id_update(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "database_record_id": "NEW-ID",
            })

    def test_empty_string_value(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "description": "   ",
            })

    def test_nested_value_rejected(self):

        with self.assertRaises(ValueError):

            api.validate_updates({
                "description": {
                    "text": "new"
                },
            })


# ============================================================
# 5. UPDATE PARAMETER TESTS
# ============================================================

class TestUpdateParameter(ManagementTestBase):

    def test_update_success(self):

        result = api.update_parameter(
            database_record_id="TEST-001",
            updates={
                "description": "修正后的参数说明",
            },
            operator="admin",
            update_notes="修正文字错误",
        )

        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            result["action"],
            "update",
        )

        self.assertTrue(
            self.manager.update_called
        )

    def test_update_passes_operator(self):

        api.update_parameter(
            database_record_id="TEST-001",
            updates={
                "description": "新说明",
            },
            operator="admin",
            update_notes="修改原因",
        )

        self.assertEqual(
            self.manager.update_arguments["reviewer"],
            "admin",
        )

    def test_update_passes_notes(self):

        api.update_parameter(
            database_record_id="TEST-001",
            updates={
                "description": "新说明",
            },
            operator="admin",
            update_notes="修复错误",
        )

        self.assertEqual(
            self.manager.update_arguments["update_notes"],
            "修复错误",
        )

    def test_update_empty_operator(self):

        with self.assertRaises(ValueError):

            api.update_parameter(
                "TEST-001",
                {"description": "新说明"},
                "",
                "修改原因",
            )

    def test_update_empty_notes(self):

        with self.assertRaises(ValueError):

            api.update_parameter(
                "TEST-001",
                {"description": "新说明"},
                "admin",
                "",
            )

    def test_update_missing_record(self):

        with self.assertRaises(ValueError):

            api.update_parameter(
                "UNKNOWN",
                {"description": "新说明"},
                "admin",
                "修改原因",
            )

        self.assertFalse(
            self.manager.update_called
        )

    def test_update_forbidden_field(self):

        with self.assertRaises(ValueError):

            api.update_parameter(
                "TEST-001",
                {"approved": False},
                "admin",
                "修改审核状态",
            )

        self.assertFalse(
            self.manager.update_called
        )

    def test_update_creates_operation_log(self):

        api.update_parameter(
            "TEST-001",
            {"description": "新说明"},
            "admin",
            "修改说明",
        )

        logs = api.get_operation_logs(
            action="update"
        )

        self.assertEqual(
            len(logs),
            1,
        )

    def test_update_log_contains_fields(self):

        api.update_parameter(
            "TEST-001",
            {"description": "新说明"},
            "admin",
            "修改说明",
        )

        logs = api.get_operation_logs()

        self.assertIn(
            "description",
            logs[0]["details"]["updated_fields"],
        )


# ============================================================
# 6. CHANGE HISTORY TESTS
# ============================================================

class TestChangeHistory(ManagementTestBase):

    def test_get_change_history(self):

        result = api.get_parameter_change_history(
            "TEST-001"
        )

        self.assertEqual(
            result["database_record_id"],
            "TEST-001",
        )

        self.assertEqual(
            result["total_changes"],
            0,
        )

    def test_change_history_missing_record(self):

        with self.assertRaises(ValueError):

            api.get_parameter_change_history(
                "UNKNOWN"
            )

    def test_change_history_invalid_format(self):

        self.manager.records[0][
            "database_change_history"
        ] = {}

        with self.assertRaises(ValueError):

            api.get_parameter_change_history(
                "TEST-001"
            )


# ============================================================
# 7. DELETE CONFIRMATION TESTS
# ============================================================

class TestDeleteConfirmation(ManagementTestBase):

    def test_delete_without_confirm(self):

        with self.assertRaises(ValueError):

            api.delete_parameter(
                database_record_id="TEST-001",
                operator="admin",
                delete_notes="测试删除",
                confirm=False,
                confirmation_text="DELETE:TEST-001",
            )

        self.assertFalse(
            self.manager.delete_called
        )

    def test_delete_without_confirmation_text(self):

        with self.assertRaises(ValueError):

            api.delete_parameter(
                database_record_id="TEST-001",
                operator="admin",
                delete_notes="测试删除",
                confirm=True,
                confirmation_text=None,
            )

        self.assertFalse(
            self.manager.delete_called
        )

    def test_delete_wrong_confirmation_text(self):

        with self.assertRaises(ValueError):

            api.delete_parameter(
                database_record_id="TEST-001",
                operator="admin",
                delete_notes="测试删除",
                confirm=True,
                confirmation_text="DELETE:WRONG",
            )

        self.assertFalse(
            self.manager.delete_called
        )

    def test_delete_without_operator(self):

        with self.assertRaises(ValueError):

            api.delete_parameter(
                "TEST-001",
                "",
                "删除原因",
                True,
                "DELETE:TEST-001",
            )

        self.assertFalse(
            self.manager.delete_called
        )

    def test_delete_without_notes(self):

        with self.assertRaises(ValueError):

            api.delete_parameter(
                "TEST-001",
                "admin",
                "",
                True,
                "DELETE:TEST-001",
            )

        self.assertFalse(
            self.manager.delete_called
        )

    def test_delete_missing_record(self):

        with self.assertRaises(ValueError):

            api.delete_parameter(
                "UNKNOWN",
                "admin",
                "删除原因",
                True,
                "DELETE:UNKNOWN",
            )

        self.assertFalse(
            self.manager.delete_called
        )

    def test_delete_success(self):

        result = api.delete_parameter(
            database_record_id="TEST-001",
            operator="admin",
            delete_notes="测试删除",
            confirm=True,
            confirmation_text="DELETE:TEST-001",
        )

        self.assertTrue(
            result["success"]
        )

        self.assertTrue(
            self.manager.delete_called
        )

    def test_delete_records_log(self):

        api.delete_parameter(
            "TEST-001",
            "admin",
            "测试删除",
            True,
            "DELETE:TEST-001",
        )

        logs = api.get_operation_logs(
            action="delete"
        )

        self.assertEqual(
            len(logs),
            1,
        )

    def test_delete_log_preserves_parameter_identity(self):

        api.delete_parameter(
            "TEST-001",
            "admin",
            "测试删除",
            True,
            "DELETE:TEST-001",
        )

        logs = api.get_operation_logs()

        deleted = logs[0]["details"][
            "deleted_parameter"
        ]

        self.assertEqual(
            deleted["parameter_code"],
            "P00.01",
        )


# ============================================================
# 8. OPERATION LOG TESTS
# ============================================================

class TestOperationLogs(ManagementTestBase):

    def test_write_operation_log(self):

        result = api.write_operation_log(
            action="test",
            database_record_id="TEST-001",
            operator="admin",
            notes="测试日志",
        )

        self.assertEqual(
            result["action"],
            "test",
        )

    def test_load_operation_logs(self):

        api.write_operation_log(
            "test",
            "TEST-001",
            "admin",
            "测试日志",
        )

        result = api.load_operation_logs()

        self.assertEqual(
            len(result["records"]),
            1,
        )

    def test_get_operation_logs_by_id(self):

        api.write_operation_log(
            "update",
            "TEST-001",
            "admin",
            "测试",
        )

        result = api.get_operation_logs(
            database_record_id="TEST-001"
        )

        self.assertEqual(
            len(result),
            1,
        )

    def test_get_operation_logs_by_action(self):

        api.write_operation_log(
            "update",
            "TEST-001",
            "admin",
            "测试",
        )

        result = api.get_operation_logs(
            action="update"
        )

        self.assertEqual(
            len(result),
            1,
        )

    def test_get_operation_logs_by_operator(self):

        api.write_operation_log(
            "update",
            "TEST-001",
            "admin",
            "测试",
        )

        result = api.get_operation_logs(
            operator="admin"
        )

        self.assertEqual(
            len(result),
            1,
        )

    def test_empty_operator_rejected(self):

        with self.assertRaises(ValueError):

            api.write_operation_log(
                "update",
                "TEST-001",
                "",
                "测试",
            )

    def test_empty_notes_rejected(self):

        with self.assertRaises(ValueError):

            api.write_operation_log(
                "update",
                "TEST-001",
                "admin",
                "",
            )

    def test_invalid_limit_rejected(self):

        with self.assertRaises(ValueError):

            api.get_operation_logs(
                limit=0
            )

    def test_string_limit_rejected(self):

        with self.assertRaises(ValueError):

            api.get_operation_logs(
                limit="10"
            )


# ============================================================
# 9. REVIEW STATUS TESTS
# ============================================================

class TestReviewStatus(ManagementTestBase):

    def test_get_review_status(self):

        result = api.get_review_status()

        self.assertEqual(
            len(result),
            1,
        )

        self.assertEqual(
            result[0]["review_status"],
            "approved",
        )

    def test_get_review_status_by_id(self):

        result = api.get_review_status(
            "TEST-001"
        )

        self.assertEqual(
            len(result),
            1,
        )

    def test_get_review_status_missing_id(self):

        result = api.get_review_status(
            "UNKNOWN"
        )

        self.assertEqual(
            result,
            [],
        )

    def test_pending_status_is_not_changed(self):

        self.manager.records[0][
            "review_status"
        ] = "pending"

        self.manager.records[0][
            "approved"
        ] = False

        result = api.get_review_status()

        self.assertEqual(
            result[0]["review_status"],
            "pending",
        )

        self.assertFalse(
            result[0]["approved"]
        )


# ============================================================
# 10. DATABASE REPORT TESTS
# ============================================================

class TestDatabaseReports(ManagementTestBase):

    def test_database_statistics(self):

        result = api.get_database_statistics()

        self.assertEqual(
            result["total_records"],
            1,
        )

    def test_database_integrity(self):

        result = api.get_database_integrity()

        self.assertTrue(
            result["passed"]
        )

    def test_management_report(self):

        result = api.generate_management_report()

        self.assertEqual(
            result["version"],
            "V1.0",
        )

        self.assertIn(
            "statistics",
            result,
        )

        self.assertIn(
            "integrity",
            result,
        )

        self.assertIn(
            "security",
            result,
        )

    def test_management_report_security(self):

        result = api.generate_management_report()

        self.assertFalse(
            result["security"]["automatic_approval"]
        )

        self.assertTrue(
            result["security"]["identity_fields_protected"]
        )

        self.assertTrue(
            result["security"]["source_fields_protected"]
        )


# ============================================================
# 11. COMMAND LINE TESTS
# ============================================================

class TestCommandLine(ManagementTestBase):

    def test_build_parser(self):

        parser = api.build_parser()

        self.assertIsNotNone(parser)

    def test_main_without_command(self):

        result = api.main([])

        self.assertEqual(
            result,
            0,
        )

    def test_detail_command(self):

        result = api.main([
            "detail",
            "--id",
            "TEST-001",
        ])

        self.assertEqual(
            result,
            0,
        )

    def test_history_command(self):

        result = api.main([
            "history",
            "--id",
            "TEST-001",
        ])

        self.assertEqual(
            result,
            0,
        )

    def test_review_status_command(self):

        result = api.main([
            "review-status",
        ])

        self.assertEqual(
            result,
            0,
        )

    def test_logs_command(self):

        result = api.main([
            "logs",
        ])

        self.assertEqual(
            result,
            0,
        )

    def test_stats_command(self):

        result = api.main([
            "stats",
        ])

        self.assertEqual(
            result,
            0,
        )

    def test_check_command(self):

        result = api.main([
            "check",
        ])

        self.assertEqual(
            result,
            0,
        )

    def test_update_command(self):

        result = api.main([
            "update",
            "--id",
            "TEST-001",
            "--operator",
            "admin",
            "--notes",
            "测试修改",
            "--updates",
            '{"description":"新说明"}',
        ])

        self.assertEqual(
            result,
            0,
        )

    def test_update_invalid_json(self):

        result = api.main([
            "update",
            "--id",
            "TEST-001",
            "--operator",
            "admin",
            "--notes",
            "测试",
            "--updates",
            "{invalid",
        ])

        self.assertEqual(
            result,
            1,
        )

    def test_delete_without_confirm(self):

        result = api.main([
            "delete",
            "--id",
            "TEST-001",
            "--operator",
            "admin",
            "--notes",
            "测试删除",
            "--confirmation-text",
            "DELETE:TEST-001",
        ])

        self.assertEqual(
            result,
            1,
        )


# ============================================================
# 12. READ-ONLY AND SAFETY TESTS
# ============================================================

class TestSafety(unittest.TestCase):

    def test_automatic_approval_disabled(self):

        self.assertFalse(
            api.ALLOWED_UPDATE_FIELDS.intersection({
                "approved",
                "review_status",
                "last_review",
            })
        )

    def test_identity_fields_protected(self):

        protected = {
            "brand",
            "series",
            "model",
            "parameter_code",
            "database_record_id",
        }

        self.assertTrue(
            protected.isdisjoint(
                api.ALLOWED_UPDATE_FIELDS
            )
        )

    def test_source_fields_protected(self):

        protected = {
            "source",
            "source_url",
            "manual_version",
            "document_sha256",
        }

        self.assertTrue(
            protected.isdisjoint(
                api.ALLOWED_UPDATE_FIELDS
            )
        )

    def test_no_import_api(self):

        self.assertFalse(
            hasattr(
                api,
                "import_approved_parameters"
            )
        )


# ============================================================
# TEST ENTRY
# ============================================================

if __name__ == "__main__":

    unittest.main(verbosity=2)
