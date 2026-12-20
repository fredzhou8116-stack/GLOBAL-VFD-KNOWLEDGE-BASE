# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# DATA VALIDATOR V1.0
# 数据格式、字段及完整性检查程序
# =============================================

import json
import sys
from pathlib import Path
from datetime import datetime, timezone


# =============================================
# 1. 项目路径
# =============================================

ROOT_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = ROOT_DIR / "database"

DATABASE_FILES = {
    "brands": "brands.json",
    "models": "models.json",
    "parameters": "parameters.json",
    "fault_codes": "fault_codes.json",
    "commissioning": "commissioning.json",
    "parameter_mapping": "parameter_mapping.json",
}


# =============================================
# 2. 必需字段定义
# =============================================

REQUIRED_FIELDS = {
    "brands": [
        "brand_code",
        "brand_name",
        "english_name",
        "country",
        "official_website",
        "status",
    ],

    "models": [
        "model_id",
        "brand_code",
        "series",
        "model_name",
        "source_url",
        "manual_version",
    ],

    "parameters": [
        "parameter_id",
        "model_id",
        "parameter_code",
        "parameter_name",
        "function_description",
        "source_url",
        "manual_version",
        "page_number",
    ],

    "fault_codes": [
        "fault_id",
        "model_id",
        "fault_code",
        "fault_name",
        "possible_causes",
        "solutions",
        "source_url",
        "manual_version",
        "page_number",
    ],

    "commissioning": [
        "procedure_id",
        "model_id",
        "title",
        "steps",
        "source_url",
        "manual_version",
        "page_number",
    ],

    "parameter_mapping": [
        "mapping_id",
        "function_category",
        "matches",
        "matching_status",
    ],
}


# =============================================
# 3. 唯一标识字段
# =============================================

UNIQUE_FIELDS = {
    "brands": "brand_code",
    "models": "model_id",
    "parameters": "parameter_id",
    "fault_codes": "fault_id",
    "commissioning": "procedure_id",
    "parameter_mapping": "mapping_id",
}


# =============================================
# 4. 检查结果统计
# =============================================

ERRORS = []
WARNINGS = []
CHECKED_FILES = 0
TOTAL_RECORDS = 0


def add_error(message):
    ERRORS.append(message)


def add_warning(message):
    WARNINGS.append(message)


# =============================================
# 5. JSON 文件读取
# =============================================

def load_json(file_path):

    if not file_path.exists():
        add_error(f"文件不存在: {file_path}")
        return None

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return data

    except json.JSONDecodeError as e:
        add_error(
            f"JSON 格式错误: {file_path} | "
            f"第 {e.lineno} 行: {e.msg}"
        )

    except Exception as e:
        add_error(f"文件读取失败: {file_path} | {e}")

    return None


# =============================================
# 6. 基础结构检查
# =============================================

def validate_structure(name, data):

    if not isinstance(data, dict):
        add_error(f"{name}: 根节点必须是 JSON 对象")
        return False

    for field in [
        "database_version",
        "database_type",
        "last_updated",
        "total",
        "records",
    ]:
        if field not in data:
            add_error(f"{name}: 缺少顶层字段 {field}")

    if data.get("database_type") != name:
        add_error(
            f"{name}: database_type 与文件类型不一致"
        )

    if not isinstance(data.get("records"), list):
        add_error(f"{name}: records 必须是数组")
        return False

    if not isinstance(data.get("total"), int):
        add_error(f"{name}: total 必须是整数")
    elif data["total"] != len(data["records"]):
        add_error(
            f"{name}: total={data['total']}，"
            f"但实际记录数={len(data['records'])}"
        )

    return True


# =============================================
# 7. 字段完整性检查
# =============================================

def validate_fields(name, records):

    required = REQUIRED_FIELDS[name]

    for index, record in enumerate(records):

        location = f"{name} 第 {index + 1} 条记录"

        if not isinstance(record, dict):
            add_error(f"{location}: 必须是 JSON 对象")
            continue

        for field in required:

            if field not in record:
                add_error(
                    f"{location}: 缺少必需字段 {field}"
                )
                continue

            value = record[field]

            if value is None or value == "":
                add_error(
                    f"{location}: 必需字段 {field} 不能为空"
                )

        # 特殊类型检查
        if name in ["parameters", "fault_codes"]:
            page = record.get("page_number")

            if page is not None and (
                not isinstance(page, int) or page <= 0
            ):
                add_error(
                    f"{location}: page_number 必须是正整数"
                )

        if name == "fault_codes":
            for field in ["possible_causes", "solutions"]:
                if field in record and not isinstance(
                    record[field], list
                ):
                    add_error(
                        f"{location}: {field} 必须是数组"
                    )

        if name == "commissioning":
            if "steps" in record and not isinstance(
                record["steps"], list
            ):
                add_error(
                    f"{location}: steps 必须是数组"
                )

        if name == "parameter_mapping":
            if "matches" in record and not isinstance(
                record["matches"], list
            ):
                add_error(
                    f"{location}: matches 必须是数组"
                )


# =============================================
# 8. 重复记录检查
# =============================================

def validate_duplicates(name, records):

    unique_field = UNIQUE_FIELDS[name]
    seen = set()

    for index, record in enumerate(records):

        if not isinstance(record, dict):
            continue

        value = record.get(unique_field)

        if value is None:
            continue

        if value in seen:
            add_error(
                f"{name}: 发现重复的 {unique_field}: {value}"
            )

        seen.add(value)


# =============================================
# 9. 品牌与型号关联检查
# =============================================

def validate_references(database):

    brand_records = database.get("brands", [])
    model_records = database.get("models", [])

    brand_codes = {
        item.get("brand_code")
        for item in brand_records
        if isinstance(item, dict)
    }

    model_ids = {
        item.get("model_id")
        for item in model_records
        if isinstance(item, dict)
    }

    # 检查型号关联的品牌
    for model in model_records:

        if not isinstance(model, dict):
            continue

        brand_code = model.get("brand_code")

        if brand_code and brand_code not in brand_codes:
            add_error(
                f"型号 {model.get('model_id')}: "
                f"找不到品牌 {brand_code}"
            )

    # 检查参数、故障和调试记录关联的型号
    related_types = [
        "parameters",
        "fault_codes",
        "commissioning",
    ]

    for name in related_types:

        for record in database.get(name, []):

            if not isinstance(record, dict):
                continue

            model_id = record.get("model_id")

            if model_id and model_id not in model_ids:
                add_error(
                    f"{name}: 找不到关联型号 {model_id}"
                )


# =============================================
# 10. 参数对照完整性检查
# =============================================

def validate_mappings(records):

    allowed_status = [
        "exact",
        "partial",
        "not_equivalent",
        "unverified",
    ]

    for index, record in enumerate(records):

        if not isinstance(record, dict):
            continue

        status = record.get("matching_status")

        if status and status not in allowed_status:
            add_error(
                f"parameter_mapping 第 {index + 1} 条: "
                f"matching_status 不合法: {status}"
            )

        matches = record.get("matches")

        if isinstance(matches, list):

            for item in matches:

                if not isinstance(item, dict):
                    add_error(
                        "parameter_mapping: matches 中的记录必须是对象"
                    )
                    continue

                for field in [
                    "brand_code",
                    "model_id",
                    "parameter_code",
                ]:
                    if not item.get(field):
                        add_error(
                            "parameter_mapping: "
                            f"matches 缺少字段 {field}"
                        )


# =============================================
# 11. 单个数据库检查
# =============================================

def validate_database_file(name, filename):

    global CHECKED_FILES
    global TOTAL_RECORDS

    path = DATABASE_DIR / filename

    print(f"\n检查文件: {path}")

    data = load_json(path)

    if data is None:
        return None

    if not validate_structure(name, data):
        return None

    CHECKED_FILES += 1

    records = data["records"]
    TOTAL_RECORDS += len(records)

    validate_fields(name, records)
    validate_duplicates(name, records)

    print(f"记录数量: {len(records)}")
    print("基础格式检查完成")

    return records


# =============================================
# 12. 执行全部检查
# =============================================

def run_validation():

    print("=" * 50)
    print("GLOBAL VFD KNOWLEDGE BASE")
    print("DATA VALIDATOR V1.0")
    print("=" * 50)

    database = {}

    for name, filename in DATABASE_FILES.items():

        records = validate_database_file(
            name,
            filename
        )

        if records is not None:
            database[name] = records

    # 所有文件都成功读取后再检查关联关系
    if len(database) == len(DATABASE_FILES):

        validate_references(database)

        validate_mappings(
            database.get("parameter_mapping", [])
        )

    # =========================================
    # 13. 输出报告
    # =========================================

    print("\n" + "=" * 50)
    print("数据检查报告")
    print("=" * 50)

    print(f"成功检查文件: {CHECKED_FILES}")
    print(f"数据库记录总数: {TOTAL_RECORDS}")
    print(f"错误数量: {len(ERRORS)}")
    print(f"警告数量: {len(WARNINGS)}")

    for warning in WARNINGS:
        print("[WARNING]", warning)

    for error in ERRORS:
        print("[ERROR]", error)

    print("=" * 50)

    if ERRORS:
        print("检查结果: FAILED")
        return False

    print("检查结果: PASSED")
    return True


# =============================================
# 14. 程序入口
# =============================================

if __name__ == "__main__":

    success = run_validation()

    sys.exit(0 if success else 1)
