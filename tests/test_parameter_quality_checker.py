# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER QUALITY CHECKER TEST V1.0
# =============================================

import json
import sys
import tempfile
import unittest

from pathlib import Path

# Ensure project root is available to Python
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from processors.parameter_quality_checker import (
    is_non_empty,
    normalize_code,
    make_record_key,
    valid_sha256,
    check_parameter_record,
    check_duplicates,
    check_model_consistency,
    audit_parameters,
    audit_file
)


class TestParameterQualityChecker(unittest.TestCase):

    def setUp(self):

        self.document_hash = "a" * 64

        self.valid_record = {
            "parameter_id": "test-parameter-001",
            "parameter_code": "P00.01",
            "parameter_name": "运行指令通道",
            "parameter_range": "0～2",
            "default_value": "0",
            "unit": None,
            "description": "运行指令通道选择",
            "brand": "INVT",
            "series": "Goodrive",
            "model": "GD200A",
            "source": {
                "document_sha256": self.document_hash,
                "page_number": 10,
                "table_number": 1
            },
            "extraction": {
                "method": "rule_based",
                "confidence": 0.9,
                "needs_manual_review": True,
                "approved": False
            }
        }

    # -----------------------------------------
    # 1. 基础工具测试
    # -----------------------------------------

    def test_is_non_empty(self):

        self.assertTrue(is_non_empty("INVT"))
        self.assertTrue(is_non_empty(0))
        self.assertTrue(is_non_empty(False))
        self.assertFalse(is_non_empty(None))
        self.assertFalse(is_non_empty(""))
        self.assertFalse(is_non_empty("   "))

    def test_normalize_code(self):

        self.assertEqual(
            normalize_code(" p00.01 "),
            "P00.01"
        )

        self.assertEqual(
            normalize_code("f0-02"),
            "F0-02"
        )

        self.assertEqual(
            normalize_code(None),
            ""
        )

    def test_make_record_key(self):

        key = make_record_key(
            self.valid_record
        )

        self.assertEqual(
            key[0],
            "INVT"
        )

        self.assertEqual(
            key[2],
            "GD200A"
        )

        self.assertEqual(
            key[3],
            "P00.01"
        )

    def test_valid_sha256(self):

        self.assertTrue(
            valid_sha256(self.document_hash)
        )

        self.assertFalse(
            valid_sha256("invalid")
        )

        self.assertFalse(
            valid_sha256(None)
        )

        self.assertFalse(
            valid_sha256("z" * 64)
        )

    # -----------------------------------------
    # 2. 单条参数质量检查
    # -----------------------------------------

    def test_valid_parameter_record(self):

        result = check_parameter_record(
            self.valid_record
        )

        self.assertTrue(
            result["passed"]
        )

        self.assertEqual(
            result["errors"],
            []
        )

    def test_missing_parameter_code(self):

        record = {
            **self.valid_record,
            "parameter_code": ""
        }

        result = check_parameter_record(
            record
        )

        self.assertFalse(
            result["passed"]
        )

        self.assertTrue(
            len(result["errors"]) > 0
        )

    def test_missing_brand(self):

        record = {
            **self.valid_record,
            "brand": None
        }

        result = check_parameter_record(
            record
        )

        self.assertFalse(
            result["passed"]
        )

    def test_invalid_document_hash(self):

        record = {
            **self.valid_record,
            "source": {
                **self.valid_record["source"],
                "document_sha256": "invalid"
            }
        }

        result = check_parameter_record(
            record
        )

        self.assertFalse(
            result["passed"]
        )

        self.assertTrue(
            any(
                "SHA256" in error
                for error in result["errors"]
            )
        )

    def test_invalid_page_number(self):

        record = {
            **self.valid_record,
            "source": {
                **self.valid_record["source"],
                "page_number": 0
            }
        }

        result = check_parameter_record(
            record
        )

        self.assertFalse(
            result["passed"]
        )

    def test_invalid_confidence(self):

        record = {
            **self.valid_record,
            "extraction": {
                **self.valid_record["extraction"],
                "confidence": 1.5
            }
        }

        result = check_parameter_record(
            record
        )

        self.assertFalse(
            result["passed"]
        )

    def test_low_confidence_warning(self):

        record = {
            **self.valid_record,
            "extraction": {
                **self.valid_record["extraction"],
                "confidence": 0.3
            }
        }

        result = check_parameter_record(
            record
        )

        self.assertTrue(
            result["passed"]
        )

        self.assertTrue(
            any(
                "置信度" in warning
                for warning in result["warnings"]
            )
        )

    def test_missing_parameter_content_warning(self):

        record = {
            **self.valid_record,
            "parameter_name": None,
            "parameter_range": None,
            "default_value": None,
            "description": None
        }

        result = check_parameter_record(
            record
        )

        self.assertTrue(
            result["passed"]
        )

        self.assertGreaterEqual(
            len(result["warnings"]),
            4
        )

    def test_non_dictionary_record(self):

        result = check_parameter_record(
            "invalid"
        )

        self.assertFalse(
            result["passed"]
        )

    # -----------------------------------------
    # 3. 重复记录测试
    # -----------------------------------------

    def test_duplicate_detection(self):

        first = {
            **self.valid_record
        }

        second = {
            **self.valid_record
        }

        results = check_duplicates(
            [first, second]
        )

        self.assertEqual(
            len(results),
            1
        )

        self.assertEqual(
            results[0]["first_index"],
            0
        )

        self.assertEqual(
            results[0]["duplicate_index"],
            1
        )

    def test_different_models_not_duplicates(self):

        first = {
            **self.valid_record
        }

        second = {
            **self.valid_record,
            "model": "GD300"
        }

        results = check_duplicates(
            [first, second]
        )

        self.assertEqual(
            len(results),
            0
        )

    def test_different_documents_not_duplicates(self):

        first = {
            **self.valid_record
        }

        second = {
            **self.valid_record,
            "source": {
                **self.valid_record["source"],
                "document_sha256": "b" * 64
            }
        }

        results = check_duplicates(
            [first, second]
        )

        self.assertEqual(
            len(results),
            0
        )

    # -----------------------------------------
    # 4. 型号分组测试
    # -----------------------------------------

    def test_model_consistency(self):

        records = [
            self.valid_record,
            {
                **self.valid_record,
                "parameter_code": "P00.02"
            },
            {
                **self.valid_record,
                "model": "GD300"
            }
        ]

        groups = check_model_consistency(
            records
        )

        self.assertEqual(
            len(groups),
            2
        )

    # -----------------------------------------
    # 5. 整体审核测试
    # -----------------------------------------

    def test_audit_parameters(self):

        result = audit_parameters({
            "source_document": {
                "file_name": "test.pdf"
            },
            "parameters": [
                self.valid_record
            ]
        })

        stats = result["statistics"]

        self.assertEqual(
            stats["total_records"],
            1
        )

        self.assertEqual(
            stats["passed_records"],
            1
        )

        self.assertEqual(
            stats["failed_records"],
            0
        )

    def test_audit_detects_duplicates(self):

        result = audit_parameters({
            "parameters": [
                self.valid_record,
                {
                    **self.valid_record
                }
            ]
        })

        self.assertEqual(
            result["statistics"]["duplicate_records"],
            1
        )

        self.assertFalse(
            result["quality_control"]["duplicate_check_passed"]
        )

    def test_audit_rejects_invalid_input(self):

        with self.assertRaises(ValueError):

            audit_parameters("invalid")

    def test_audit_rejects_invalid_parameters_type(self):

        with self.assertRaises(ValueError):

            audit_parameters({
                "parameters": {}
            })

    def test_database_import_never_automatically_approved(self):

        result = audit_parameters({
            "parameters": [
                self.valid_record
            ]
        })

        self.assertFalse(
            result["quality_control"]["automatic_database_import"]
        )

        self.assertFalse(
            result["database_eligibility"]["approved_for_database"]
        )

    # -----------------------------------------
    # 6. JSON 文件测试
    # -----------------------------------------

    def test_audit_file(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            input_path = (
                Path(temp_dir) / "parameters.json"
            )

            output_path = (
                Path(temp_dir) / "quality_report.json"
            )

            data = {
                "source_document": {
                    "file_name": "test.pdf"
                },
                "parameters": [
                    self.valid_record
                ]
            }

            with open(
                input_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    data,
                    file,
                    ensure_ascii=False
                )

            result = audit_file(
                input_path,
                output_path
            )

            self.assertTrue(
                output_path.exists()
            )

            self.assertEqual(
                result["statistics"]["total_records"],
                1
            )

            with open(
                output_path,
                "r",
                encoding="utf-8"
            ) as file:

                saved_data = json.load(file)

            self.assertEqual(
                saved_data["checker_version"],
                "V1.0"
            )

    def test_missing_input_file(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            missing_path = (
                Path(temp_dir) / "missing.json"
            )

            with self.assertRaises(FileNotFoundError):

                audit_file(missing_path)


if __name__ == "__main__":

    unittest.main(verbosity=2)
