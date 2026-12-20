# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# AUTOMATED TEST V1.0
# 自动测试程序
# =============================================

import unittest
import json
import sys

from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

# 导入数据检查程序
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from processors import data_validator as validator


class TestDatabaseStructure(unittest.TestCase):

    def setUp(self):
        validator.ERRORS.clear()
        validator.WARNINGS.clear()
        validator.CHECKED_FILES = 0
        validator.TOTAL_RECORDS = 0

    # =========================================
    # 1. 检查品牌数据库
    # =========================================

    def test_brands_database(self):

        path = ROOT_DIR / "database" / "brands.json"

        self.assertTrue(
            path.exists(),
            "brands.json 文件不存在"
        )

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertEqual(data["database_type"], "brands")
        self.assertIsInstance(data["records"], list)

        self.assertEqual(
            len(data["records"]),
            10,
            "首批品牌数量应为 10"
        )

    # =========================================
    # 2. 检查全部数据库文件
    # =========================================

    def test_all_database_files_exist(self):

        for name, filename in validator.DATABASE_FILES.items():

            path = ROOT_DIR / "database" / filename

            self.assertTrue(
                path.exists(),
                f"数据库文件缺失: {filename}"
            )

    # =========================================
    # 3. 检查 JSON 格式
    # =========================================

    def test_all_json_files_valid(self):

        for filename in validator.DATABASE_FILES.values():

            path = ROOT_DIR / "database" / filename

            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            self.assertIsInstance(
                data,
                dict,
                f"{filename} 根节点必须是对象"
            )

    # =========================================
    # 4. 检查数据库顶层结构
    # =========================================

    def test_database_structure(self):

        for name, filename in validator.DATABASE_FILES.items():

            path = ROOT_DIR / "database" / filename

            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            self.assertEqual(
                data.get("database_type"),
                name,
                f"{filename} 数据类型不匹配"
            )

            self.assertIn("database_version", data)
            self.assertIn("records", data)
            self.assertIn("total", data)

            self.assertEqual(
                data["total"],
                len(data["records"]),
                f"{filename} 记录数量不一致"
            )

    # =========================================
    # 5. 检查品牌唯一编号
    # =========================================

    def test_brand_codes_unique(self):

        path = ROOT_DIR / "database" / "brands.json"

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        codes = [
            item["brand_code"]
            for item in data["records"]
        ]

        self.assertEqual(
            len(codes),
            len(set(codes)),
            "品牌编号存在重复"
        )

    # =========================================
    # 6. 检查首批品牌
    # =========================================

    def test_required_brands_present(self):

        path = ROOT_DIR / "database" / "brands.json"

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        actual = {
            item["brand_code"]
            for item in data["records"]
        }

        expected = {
            "INVT",
            "DELTA",
            "ABB",
            "SIEMENS",
            "SCHNEIDER",
            "MITSUBISHI",
            "INOVANCE",
            "DANFOSS",
            "FUJI",
            "YASKAWA",
        }

        self.assertEqual(
            actual,
            expected,
            "首批品牌名单不完整或存在错误"
        )

    # =========================================
    # 7. 检查数据检查器
    # =========================================

    def test_validator_execution(self):

        output = StringIO()

        with redirect_stdout(output):
            result = validator.run_validation()

        self.assertTrue(
            result,
            "数据检查程序未通过"
        )

        self.assertEqual(
            validator.ERRORS,
            [],
            "数据检查发现错误"
        )

        self.assertEqual(
            validator.CHECKED_FILES,
            6,
            "未成功检查全部 6 个数据库文件"
        )

    # =========================================
    # 8. 检查参数记录字段规则
    # =========================================

    def test_parameter_required_fields(self):

        record = {
            "parameter_id": "TEST001",
            "model_id": "TEST_MODEL",
            "parameter_code": "P00.01",
            "parameter_name": "测试参数",
            "function_description": "测试说明",
            "source_url": "https://example.com/manual.pdf",
            "manual_version": "V1.0",
            "page_number": 1
        }

        validator.validate_fields(
            "parameters",
            [record]
        )

        self.assertEqual(
            validator.ERRORS,
            [],
            "合法参数记录不应产生错误"
        )

    # =========================================
    # 9. 检查重复编号识别
    # =========================================

    def test_duplicate_detection(self):

        records = [
            {"parameter_id": "P001"},
            {"parameter_id": "P001"}
        ]

        validator.validate_duplicates(
            "parameters",
            records
        )

        self.assertGreater(
            len(validator.ERRORS),
            0,
            "未能识别重复参数编号"
        )


# =============================================
# 10. 测试入口
# =============================================

if __name__ == "__main__":

    print("=" * 50)
    print("GLOBAL VFD KNOWLEDGE BASE")
    print("AUTOMATED TEST V1.0")
    print("=" * 50)

    unittest.main(verbosity=2)
