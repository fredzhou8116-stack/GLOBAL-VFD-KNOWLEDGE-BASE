# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER EXTRACTOR TEST V1.1
# =============================================

import json
import sys
import tempfile
import unittest

from pathlib import Path

# 确保 GitHub Actions 能找到项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collectors.parameter_extractor import (
    clean_text,
    normalize_parameter_code,
    find_parameter_codes,
    extract_range,
    extract_default_value,
    calculate_confidence,
    extract_parameter_candidates,
    extract_table_candidates,
    deduplicate_candidates,
    extract_from_parsed_document
)


class TestParameterExtractor(unittest.TestCase):

    def setUp(self):
        self.document_hash = "a" * 64

    def test_clean_text(self):
        result = clean_text(
            "参数    说明\r\n\r\n\r\n运行频率"
        )
        self.assertEqual(
            result,
            "参数 说明\n\n运行频率"
        )

    def test_clean_none(self):
        self.assertEqual(clean_text(None), "")

    def test_normalize_parameter_code(self):
        self.assertEqual(
            normalize_parameter_code(" p00.01 "),
            "P00.01"
        )
        self.assertEqual(
            normalize_parameter_code(" f0-02 "),
            "F0-02"
        )

    def test_find_p_parameter_code(self):
        results = find_parameter_codes(
            "P00.01 运行指令通道"
        )
        self.assertEqual(results[0]["code"], "P00.01")

    def test_find_f_parameter_code(self):
        results = find_parameter_codes("F0-02 参数说明")
        self.assertEqual(results[0]["code"], "F0-02")

    def test_find_a_parameter_code(self):
        results = find_parameter_codes("A001 Parameter")
        self.assertEqual(results[0]["code"], "A001")

    def test_find_multiple_parameter_codes(self):
        results = find_parameter_codes(
            "P00.01 参数一，F0-02 参数二"
        )
        codes = [item["code"] for item in results]
        self.assertEqual(codes, ["P00.01", "F0-02"])

    def test_find_no_parameter_code(self):
        self.assertEqual(
            find_parameter_codes("普通说明文字"),
            []
        )

    def test_extract_range(self):
        result = extract_range("设定范围：0～50Hz")
        self.assertIsNotNone(result)
        self.assertIn("0～50Hz", result)

    def test_extract_default_value(self):
        self.assertEqual(
            extract_default_value("出厂值：0"),
            "0"
        )

    def test_calculate_confidence(self):
        self.assertEqual(
            calculate_confidence(
                "P00.01",
                "运行指令通道",
                "0～2",
                "0"
            ),
            1.0
        )

    def test_extract_parameter_candidates(self):
        text = (
            "P00.01 运行指令通道\n"
            "设定范围：0～2\n"
            "出厂值：0\n"
        )

        results = extract_parameter_candidates(
            text=text,
            page_number=10,
            document_hash=self.document_hash,
            brand="INVT",
            series="Goodrive",
            model="GD200A"
        )

        self.assertEqual(len(results), 1)

        item = results[0]

        self.assertEqual(item["parameter_code"], "P00.01")
        self.assertEqual(item["brand"], "INVT")
        self.assertEqual(item["series"], "Goodrive")
        self.assertEqual(item["model"], "GD200A")
        self.assertEqual(item["source"]["page_number"], 10)
        self.assertFalse(item["extraction"]["approved"])
        self.assertTrue(
            item["extraction"]["needs_manual_review"]
        )

    def test_extract_table_candidates(self):
        tables = [{
            "page_number": 20,
            "tables": [{
                "table_number": 1,
                "rows": [
                    ["参数编号", "参数名称", "设定范围", "出厂值"],
                    ["P00.01", "运行指令通道", "0～2", "0"]
                ]
            }]
        }]

        results = extract_table_candidates(
            tables=tables,
            document_hash=self.document_hash,
            brand="INVT",
            series="Goodrive",
            model="GD200A"
        )

        self.assertEqual(len(results), 1)

        item = results[0]

        self.assertEqual(item["parameter_code"], "P00.01")
        self.assertEqual(item["parameter_name"], "运行指令通道")
        self.assertEqual(item["parameter_range"], "0～2")
        self.assertEqual(item["default_value"], "0")
        self.assertEqual(item["source"]["page_number"], 20)

    def test_table_extractor_uses_header_mapping_when_columns_reordered(self):
        tables = [{
            "page_number": 21,
            "tables": [{
                "table_number": 1,
                "rows": [
                    ["参数名称", "出厂值", "功能码", "单位", "设定范围"],
                    ["运行指令通道", "0", "P00.01", "", "0～2"]
                ]
            }]
        }]
        results = extract_table_candidates(
            tables, self.document_hash,
            brand="INVT", series="Goodrive", model="GD200A"
        )
        self.assertEqual(len(results), 1)
        item = results[0]
        self.assertEqual(item["parameter_name"], "运行指令通道")
        self.assertEqual(item["parameter_range"], "0～2")
        self.assertEqual(item["default_value"], "0")
        self.assertEqual(item["extraction"]["method"], "table_header_mapped")
        self.assertEqual(item["source"]["column_mapping"]["code"], 2)

    def test_unmapped_table_is_flagged_for_lower_confidence_review(self):
        tables = [{
            "page_number": 22,
            "tables": [{
                "table_number": 1,
                "rows": [["P00.01", "运行指令通道", "0～2", "0"]]
            }]
        }]
        results = extract_table_candidates(
            tables, self.document_hash,
            brand="INVT", series="Goodrive", model="GD200A"
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["extraction"]["method"], "table_fallback_unmapped")
        self.assertLessEqual(results[0]["extraction"]["confidence"], 0.65)
        self.assertTrue(results[0]["extraction"]["needs_manual_review"])

    def test_table_extractor_ignores_codes_mentioned_in_description(self):
        tables = [{
            "page_number": 23,
            "tables": [{
                "table_number": 1,
                "rows": [
                    ["功能码", "名称", "参数详细说明", "缺省值", "更改"],
                    ["P00.01", "运行指令通道", "设定范围：0～2。详见 P00.02 的说明。", "0", "○"],
                    ["", "", "P00.02 只是正文引用，不应成为一条参数记录。", "", ""]
                ]
            }]
        }]
        results = extract_table_candidates(
            tables, self.document_hash,
            brand="INVT", series="GD200A", model="GD200A"
        )
        self.assertEqual([item["parameter_code"] for item in results], ["P00.01"])
        self.assertEqual(results[0]["parameter_name"], "运行指令通道")
        self.assertIn("P00.02", results[0]["description"])

    def test_table_extractor_merges_split_name_and_continuation_rows(self):
        tables = [{
            "page_number": 24,
            "tables": [{
                "table_number": 1,
                "rows": [
                    ["功能码", "名称", "参数详细说明", "缺省值", "更改"],
                    ["", "A频率指令选", "", "", ""],
                    ["P00.06", "", "设定范围：0～2。选择频率指令来源。", "0", "○"],
                    ["", "择", "0：键盘数字设定。", "", ""],
                    ["P00.07", "辅助参数", "设定范围：0～10。", "1", "○"]
                ]
            }]
        }]
        results = extract_table_candidates(
            tables, self.document_hash,
            brand="INVT", series="GD200A", model="GD200A"
        )
        self.assertEqual(len(results), 2)
        first = results[0]
        self.assertEqual(first["parameter_code"], "P00.06")
        self.assertEqual(first["parameter_name"], "A频率指令选择")
        self.assertIn("选择频率指令来源", first["description"])
        self.assertEqual(first["default_value"], "0")
        self.assertTrue(first["extraction"]["needs_manual_review"])
        self.assertFalse(first["extraction"]["approved"])


    def test_table_extractor_stops_before_next_split_parameter_name(self):
        tables = [{
            "page_number": 25,
            "tables": [{
                "table_number": 1,
                "rows": [
                    ["功能码", "名称", "参数详细说明", "缺省值", "更改"],
                    ["P00.00", "速度控制模式", "当前参数的功能说明。", "2", "○"],
                    ["", "下一参数名称", "这段内容属于下一参数，不应进入P00.00。", "", ""],
                    ["P00.01", "运行指令通道", "运行指令说明。", "0", "○"]
                ]
            }]
        }]
        results = extract_table_candidates(
            tables, self.document_hash,
            brand="INVT", series="GD200A", model="GD200A"
        )
        self.assertEqual(len(results), 2)
        self.assertIn("当前参数的功能说明", results[0]["description"])
        self.assertNotIn("下一参数名称", results[0]["description"])
        self.assertNotIn("这段内容属于下一参数", results[0]["description"])

    def test_gd200a_split_names_do_not_inherit_previous_parameter_suffix(self):
        # Reproduces the real GD200A page 57 table layout:
        # name prefix, code row, name suffix, then the next name prefix.
        tables = [{
            "page_number": 57,
            "tables": [{
                "table_number": 2,
                "rows": [
                    ["功能码", "名称", "参数详细说明", "缺省值", "更改"],
                    ["", "异步电机1额定", "设置被控异步电机的参数。", "", ""],
                    ["P02.01", "", "", "机型确定", "◎"],
                    ["", "功率", "为了保证控制性能，请务必按照异步电机的铭牌参数", "", ""],
                    ["", "异步电机1额定", "正确设置P02.01~P02.05的值。", "", ""],
                    ["P02.02", "", "", "50.00Hz", "◎"],
                    ["", "频率", "提供参数自学习功能。", "", ""],
                    ["", "异步电机1额定", "来源于电机铭牌参数的正确设置。", "", ""],
                    ["P02.03", "", "", "机型确定", "◎"],
                    ["", "转速", "下一参数说明。", "", ""]
                ]
            }]
        }]
        results = extract_table_candidates(
            tables, self.document_hash,
            brand="INVT", series="GD200A", model="GD200A"
        )
        by_code = {item["parameter_code"]: item for item in results}
        self.assertEqual(by_code["P02.01"]["parameter_name"], "异步电机1额定功率")
        self.assertEqual(by_code["P02.02"]["parameter_name"], "异步电机1额定频率")
        self.assertEqual(by_code["P02.03"]["parameter_name"], "异步电机1额定转速")
        self.assertFalse(by_code["P02.02"]["extraction"]["approved"])
        self.assertTrue(by_code["P02.02"]["extraction"]["needs_manual_review"])

    def test_gd200a_code_specific_ranges_are_mapped_across_pages(self):
        # GD200A groups several parameter ranges in explanatory rows,
        # sometimes on the following PDF page. Never assign another code's range.
        tables = [
            {
                "page_number": 57,
                "tables": [{
                    "table_number": 2,
                    "rows": [
                        ["功能码", "名称", "参数详细说明", "缺省值", "更改"],
                        ["", "异步电机1额定", "设置被控异步电机的参数。", "", ""],
                        ["P02.05", "", "", "机型确定", "◎"],
                        ["", "电流", "P02.02设定范围：0.01Hz~P00.03（最大输出频率）", "", ""],
                        ["", "", "P02.05设定范围：0.8~6000.0A", "", ""],
                        ["P02.06", "", "", "机型确定", "○"]
                    ]
                }]
            },
            {
                "page_number": 58,
                "tables": [{
                    "table_number": 1,
                    "rows": [
                        ["功能码", "名称", "参数详细说明", "缺省值", "更改"],
                        ["", "", "P02.06设定范围：0.001~65.535Ω", "", ""]
                    ]
                }]
            }
        ]
        results = extract_table_candidates(
            tables, self.document_hash,
            brand="INVT", series="GD200A", model="GD200A"
        )
        by_code = {item["parameter_code"]: item for item in results}
        self.assertEqual(by_code["P02.05"]["parameter_range"], "设定范围：0.8~6000.0A")
        self.assertEqual(by_code["P02.06"]["parameter_range"], "设定范围：0.001~65.535Ω")

    def test_deduplicate_candidates(self):
        candidate = {
            "brand": "INVT",
            "series": "Goodrive",
            "model": "GD200A",
            "parameter_code": "P00.01",
            "source": {
                "document_sha256": self.document_hash,
                "page_number": 10,
                "table_number": 1
            },
            "extraction": {
                "confidence": 0.8
            }
        }

        duplicate = {
            **candidate,
            "extraction": {"confidence": 0.9}
        }

        results = deduplicate_candidates(
            [candidate, duplicate]
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["extraction"]["confidence"],
            0.9
        )

    def test_different_models_are_not_merged(self):
        first = {
            "brand": "INVT",
            "series": "Goodrive",
            "model": "GD200A",
            "parameter_code": "P00.01",
            "source": {
                "document_sha256": self.document_hash,
                "page_number": 10
            },
            "extraction": {"confidence": 0.8}
        }

        second = {
            **first,
            "model": "GD300"
        }

        results = deduplicate_candidates(
            [first, second]
        )

        self.assertEqual(len(results), 2)

    def test_extract_from_parsed_document(self):
        document = {
            "document_id": "test-document",
            "file": {
                "file_name": "test.pdf",
                "file_sha256": self.document_hash
            },
            "pages": [{
                "page_number": 1,
                "text": "注意：修改参数 P00.01 前请确认设备处于停机状态。"
            }],
            "tables": [{
                "page_number": 1,
                "tables": [{
                    "table_number": 1,
                    "rows": [
                        ["功能码", "名称", "参数详细说明", "缺省值", "更改"],
                        ["P00.01", "运行指令通道", "设定范围：0～2", "0", "○"]
                    ]
                }]
            }]
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "parsed.json"
            output_path = Path(temp_dir) / "parameters.json"

            with open(
                input_path,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    document,
                    file,
                    ensure_ascii=False
                )

            result = extract_from_parsed_document(
                input_path=input_path,
                output_path=output_path,
                brand="INVT",
                series="Goodrive",
                model="GD200A"
            )

            self.assertTrue(output_path.exists())
            self.assertEqual(
                result["statistics"]["candidate_count"],
                1
            )
            self.assertEqual(
                result["statistics"]["parameter_mention_count"],
                1
            )
            self.assertFalse(
                result["quality_control"]["automatic_approval"]
            )
            self.assertEqual(
                result["parameters"][0]["extraction"]["method"],
                "table_header_mapped"
            )
            self.assertEqual(
                result["parameter_mentions"][0]["parameter_code"],
                "P00.01"
            )

            with open(
                output_path,
                "r",
                encoding="utf-8"
            ) as file:
                saved_data = json.load(file)

            self.assertEqual(
                saved_data["parameters"][0]["parameter_code"],
                "P00.01"
            )

    def test_missing_input_file(self):
        with self.assertRaises(FileNotFoundError):
            extract_from_parsed_document(
                "not_existing_file.json"
            )

    def test_missing_document_hash(self):
        document = {
            "file": {},
            "pages": [],
            "tables": []
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "invalid.json"

            with open(
                input_path,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(document, file)

            with self.assertRaises(ValueError):
                extract_from_parsed_document(input_path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
