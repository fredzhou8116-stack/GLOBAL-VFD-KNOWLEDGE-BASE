
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER MANAGEMENT API
# VERSION: V1.0
# ============================================================
#
# 功能：
# 1. 查询正式参数详情
# 2. 修改正式参数
# 3. 保存参数修改历史
# 4. 删除正式参数（二次确认）
# 5. 查询参数修改历史
# 6. 查询管理操作日志
# 7. 查询数据库统计
# 8. 数据库完整性检查
#
# SECURITY:
# - 不允许自动批准参数
# - 不允许普通更新修改参数身份
# - 不允许普通更新修改官方来源
# - 不允许普通更新修改审核状态
# - 删除必须显式二次确认
# - 所有修改和删除操作记录日志
#
# ============================================================

import argparse
import json
import sys

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.0"
MODULE_NAME = "PARAMETER MANAGEMENT API"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REPORT_DIR = PROJECT_ROOT / "reports"

OPERATION_LOG_FILE = (
    REPORT_DIR / "parameter_management_logs.json"
)

# 允许通过普通管理接口修改的字段。
#
# 参数身份、官方来源、审核证据及批准状态
# 不允许通过本接口修改。

ALLOWED_UPDATE_FIELDS = {
    "parameter_name",
    "description",
    "default_value",
    "parameter_range",
    "unit",
    "remark",
    "remarks",
    "function",
}

# 删除操作必须提供的确认文本前缀。
DELETE_CONFIRM_PREFIX = "DELETE:"


# ============================================================
# 2. BASIC UTILITIES
# ============================================================

def current_time():
    """
    获取 UTC 时间。
    """

    return datetime.now(
        timezone.utc
    ).isoformat()


def normalize_text(value):
    """
    标准化文本。
    """

    if value is None:
        return ""

    return str(value).strip()


def ensure_directories():
    """
    创建报告目录。
    """

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def load_json_file(file_path, default=None):
    """
    读取 JSON 文件。
    """

    path = Path(file_path)

    if not path.exists():
        return deepcopy(default)

    try:

        with path.open(
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except json.JSONDecodeError as exc:

        raise ValueError(
            f"JSON 文件格式错误：{path}: {exc}"
        ) from exc


def save_json_file(file_path, data):
    """
    安全保存 JSON 文件。

    先写入临时文件，再替换目标文件。
    """

    path = Path(file_path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_path = path.with_suffix(
        path.suffix + ".tmp"
    )

    with temporary_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )

    temporary_path.replace(path)

    return str(path)


# ============================================================
# 3. DATABASE MANAGER
# ============================================================

def get_database_manager():
    """
    加载正式数据库管理模块。
    """

    try:

        from processors import parameter_database_manager

        return parameter_database_manager

    except ImportError:

        try:

            import parameter_database_manager

            return parameter_database_manager

        except ImportError as exc:

            raise RuntimeError(
                "无法加载 parameter_database_manager.py"
            ) from exc


def load_database():
    """
    加载正式参数数据库。
    """

    manager = get_database_manager()

    database = manager.load_database()

    if not isinstance(database, dict):

        raise ValueError(
            "正式数据库格式错误。"
        )

    records = database.get(
        "records",
        []
    )

    if not isinstance(records, list):

        raise ValueError(
            "数据库 records 必须是列表。"
        )

    return database


# ============================================================
# 4. RECORD IDENTIFICATION
# ============================================================

def get_parameter_by_id(database_record_id):
    """
    根据数据库记录 ID 查询参数。
    """

    database_record_id = normalize_text(
        database_record_id
    )

    if not database_record_id:

        raise ValueError(
            "数据库记录 ID 不能为空。"
        )

    database = load_database()

    for record in database["records"]:

        if not isinstance(record, dict):
            continue

        if (
            record.get("database_record_id")
            == database_record_id
        ):

            return deepcopy(record)

    return None


def require_parameter(database_record_id):
    """
    获取指定参数，不存在则报错。
    """

    record = get_parameter_by_id(
        database_record_id
    )

    if record is None:

        raise ValueError(
            f"找不到数据库记录：{database_record_id}"
        )

    return record


# ============================================================
# 5. OPERATION LOG
# ============================================================

def load_operation_logs():
    """
    读取管理操作日志。
    """

    data = load_json_file(
        OPERATION_LOG_FILE,
        default={
            "version": VERSION,
            "records": [],
        }
    )

    if not isinstance(data, dict):

        raise ValueError(
            "管理操作日志格式错误。"
        )

    records = data.get(
        "records",
        []
    )

    if not isinstance(records, list):

        raise ValueError(
            "管理操作日志 records 必须是列表。"
        )

    return data


def write_operation_log(
    action,
    database_record_id,
    operator,
    notes,
    details=None,
):
    """
    记录一次管理操作。
    """

    if not normalize_text(operator):

        raise ValueError(
            "操作人员不能为空。"
        )

    if not normalize_text(notes):

        raise ValueError(
            "操作说明不能为空。"
        )

    ensure_directories()

    data = load_operation_logs()

    entry = {
        "operation_id": (
            f"VFD-MGMT-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}"
        ),
        "operation_time": current_time(),
        "action": normalize_text(action),
        "database_record_id": normalize_text(
            database_record_id
        ),
        "operator": normalize_text(operator),
        "notes": normalize_text(notes),
        "details": deepcopy(details or {}),
    }

    data.setdefault(
        "version",
        VERSION
    )

    data["records"].append(entry)

    save_json_file(
        OPERATION_LOG_FILE,
        data
    )

    return deepcopy(entry)


def get_operation_logs(
    database_record_id=None,
    action=None,
    operator=None,
    limit=100,
):
    """
    查询管理操作日志。
    """

    if (
        not isinstance(limit, int)
        or isinstance(limit, bool)
        or limit < 1
    ):

        raise ValueError(
            "limit 必须是大于0的整数。"
        )

    data = load_operation_logs()

    records = data["records"]

    results = []

    for record in reversed(records):

        if not isinstance(record, dict):
            continue

        if database_record_id and (
            record.get("database_record_id")
            != database_record_id
        ):
            continue

        if action and (
            normalize_text(
                record.get("action")
            ).lower()
            != normalize_text(action).lower()
        ):
            continue

        if operator and (
            normalize_text(
                record.get("operator")
            ).lower()
            != normalize_text(operator).lower()
        ):
            continue

        results.append(
            deepcopy(record)
        )

        if len(results) >= limit:
            break

    return results


# ============================================================
# 6. UPDATE VALIDATION
# ============================================================

def validate_updates(updates):
    """
    检查参数修改内容。

    只允许修改 ALLOWED_UPDATE_FIELDS。
    """

    if not isinstance(updates, dict):

        raise ValueError(
            "updates 必须是 JSON 对象。"
        )

    if not updates:

        raise ValueError(
            "修改内容不能为空。"
        )

    forbidden = (
        set(updates.keys())
        - ALLOWED_UPDATE_FIELDS
    )

    if forbidden:

        raise ValueError(
            "包含不允许修改的字段："
            + ", ".join(sorted(forbidden))
        )

    for key, value in updates.items():

        if not isinstance(value, (str, int, float, bool)):

            raise ValueError(
                f"字段 {key} 只允许使用文本或基本数值。"
            )

        if isinstance(value, str) and not value.strip():

            raise ValueError(
                f"字段 {key} 不能设置为空字符串。"
            )

    return True


# ============================================================
# 7. UPDATE PARAMETER
# ============================================================

def update_parameter(
    database_record_id,
    updates,
    operator,
    update_notes,
):
    """
    修改正式参数。

    必须提供：
        database_record_id
        updates
        operator
        update_notes

    受保护字段不能通过本接口修改。
    """

    if not normalize_text(operator):

        raise ValueError(
            "必须填写操作人员。"
        )

    if not normalize_text(update_notes):

        raise ValueError(
            "必须填写修改原因。"
        )

    validate_updates(updates)

    original = require_parameter(
        database_record_id
    )

    # 修改前记录旧值。
    previous_values = {}

    for key in updates:

        previous_values[key] = deepcopy(
            original.get(key)
        )

    manager = get_database_manager()

    updated = manager.update_parameter(
        database_record_id=database_record_id,
        updates=updates,
        reviewer=operator,
        update_notes=update_notes,
    )

    # 管理日志。
    write_operation_log(
        action="update",
        database_record_id=database_record_id,
        operator=operator,
        notes=update_notes,
        details={
            "updated_fields": list(
                updates.keys()
            ),
            "previous_values": previous_values,
            "new_values": deepcopy(updates),
        },
    )

    return {
        "success": True,
        "action": "update",
        "database_record_id": database_record_id,
        "updated_at": updated.get(
            "database_updated_at"
        ),
        "updated_fields": list(
            updates.keys()
        ),
        "record": updated,
        "message": "参数修改成功，修改历史已保存。",
    }


# ============================================================
# 8. PARAMETER CHANGE HISTORY
# ============================================================

def get_parameter_change_history(
    database_record_id,
):
    """
    查询参数修改历史。
    """

    record = require_parameter(
        database_record_id
    )

    history = record.get(
        "database_change_history",
        []
    )

    if not isinstance(history, list):

        raise ValueError(
            "参数修改历史格式错误。"
        )

    return {
        "database_record_id": database_record_id,
        "total_changes": len(history),
        "history": deepcopy(history),
    }


# ============================================================
# 9. DELETE PARAMETER
# ============================================================

def delete_parameter(
    database_record_id,
    operator,
    delete_notes,
    confirm=False,
    confirmation_text=None,
):
    """
    删除正式参数。

    双重确认要求：

    1. confirm 必须严格等于 True。
    2. confirmation_text 必须严格等于：

       DELETE:<database_record_id>

    例如：

       DELETE:123456789abcdef

    注意：
    删除后不能通过本接口自动恢复。
    """

    if confirm is not True:

        raise ValueError(
            "删除操作必须显式设置 confirm=True。"
        )

    if not normalize_text(operator):

        raise ValueError(
            "必须填写删除操作人员。"
        )

    if not normalize_text(delete_notes):

        raise ValueError(
            "必须填写删除原因。"
        )

    expected_text = (
        DELETE_CONFIRM_PREFIX
        + normalize_text(database_record_id)
    )

    if confirmation_text != expected_text:

        raise ValueError(
            "二次确认文本不正确，删除已取消。"
        )

    # 删除前确认记录存在。
    original = require_parameter(
        database_record_id
    )

    manager = get_database_manager()

    result = manager.delete_parameter(
        database_record_id=database_record_id,
        confirm=True,
    )

    # 记录删除日志。
    write_operation_log(
        action="delete",
        database_record_id=database_record_id,
        operator=operator,
        notes=delete_notes,
        details={
            "deleted_parameter": {
                "brand": original.get("brand"),
                "series": original.get("series"),
                "model": original.get("model"),
                "parameter_code": original.get(
                    "parameter_code"
                ),
                "parameter_name": original.get(
                    "parameter_name"
                ),
            },
            "database_result": result,
        },
    )

    return {
        "success": True,
        "action": "delete",
        "database_record_id": database_record_id,
        "result": result,
        "message": "参数已删除，删除操作已记录。",
    }


# ============================================================
# 10. REVIEW STATUS QUERY
# ============================================================

def get_review_status(database_record_id=None):
    """
    查询正式数据库参数的审核状态。
    """

    database = load_database()

    results = []

    for record in database["records"]:

        if not isinstance(record, dict):
            continue

        if database_record_id and (
            record.get("database_record_id")
            != database_record_id
        ):
            continue

        last_review = record.get(
            "last_review",
            {}
        )

        if not isinstance(last_review, dict):
            last_review = {}

        results.append({
            "database_record_id": record.get(
                "database_record_id"
            ),
            "brand": record.get("brand"),
            "series": record.get("series"),
            "model": record.get("model"),
            "parameter_code": record.get(
                "parameter_code"
            ),
            "parameter_name": record.get(
                "parameter_name"
            ),
            "review_status": record.get(
                "review_status"
            ),
            "approved": record.get(
                "approved"
            ),
            "reviewer": last_review.get(
                "reviewer"
            ),
            "reviewed_at": last_review.get(
                "reviewed_at"
            ),
        })

    return results


# ============================================================
# 11. DATABASE STATISTICS
# ============================================================

def get_database_statistics():
    """
    获取正式数据库统计。
    """

    manager = get_database_manager()

    return manager.database_statistics()


def get_database_integrity():
    """
    检查正式数据库完整性。
    """

    manager = get_database_manager()

    return manager.check_database_integrity()


# ============================================================
# 12. DATABASE MANAGEMENT REPORT
# ============================================================

def generate_management_report():
    """
    生成管理报告。
    """

    return {
        "project": PROJECT_NAME,
        "module": MODULE_NAME,
        "version": VERSION,
        "generated_at": current_time(),
        "statistics": get_database_statistics(),
        "integrity": get_database_integrity(),
        "operation_log_count": len(
            load_operation_logs()["records"]
        ),
        "security": {
            "automatic_approval": False,
            "identity_fields_protected": True,
            "source_fields_protected": True,
            "review_fields_protected": True,
            "delete_confirmation_required": True,
        },
    }


# ============================================================
# 13. COMMAND LINE PARSER
# ============================================================

def build_parser():
    """
    创建命令行参数。
    """

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER MANAGEMENT API V1.0"
        )
    )

    subparsers = parser.add_subparsers(
        dest="command"
    )

    # 参数详情
    detail_parser = subparsers.add_parser(
        "detail",
        help="查看参数详情"
    )

    detail_parser.add_argument(
        "--id",
        required=True
    )

    # 修改参数
    update_parser = subparsers.add_parser(
        "update",
        help="修改正式参数"
    )

    update_parser.add_argument(
        "--id",
        required=True
    )

    update_parser.add_argument(
        "--operator",
        required=True
    )

    update_parser.add_argument(
        "--notes",
        required=True
    )

    update_parser.add_argument(
        "--updates",
        required=True,
        help="JSON 格式修改内容"
    )

    # 删除参数
    delete_parser = subparsers.add_parser(
        "delete",
        help="删除正式参数"
    )

    delete_parser.add_argument(
        "--id",
        required=True
    )

    delete_parser.add_argument(
        "--operator",
        required=True
    )

    delete_parser.add_argument(
        "--notes",
        required=True
    )

    delete_parser.add_argument(
        "--confirm",
        action="store_true"
    )

    delete_parser.add_argument(
        "--confirmation-text",
        required=True
    )

    # 修改历史
    history_parser = subparsers.add_parser(
        "history",
        help="查看参数修改历史"
    )

    history_parser.add_argument(
        "--id",
        required=True
    )

    # 操作日志
    logs_parser = subparsers.add_parser(
        "logs",
        help="查看管理操作日志"
    )

    logs_parser.add_argument(
        "--id"
    )

    logs_parser.add_argument(
        "--action"
    )

    logs_parser.add_argument(
        "--operator"
    )

    logs_parser.add_argument(
        "--limit",
        type=int,
        default=100
    )

    # 审核状态
    review_parser = subparsers.add_parser(
        "review-status",
        help="查看参数审核状态"
    )

    review_parser.add_argument(
        "--id"
    )

    # 统计
    subparsers.add_parser(
        "stats",
        help="数据库统计"
    )

    # 完整性
    subparsers.add_parser(
        "check",
        help="数据库完整性检查"
    )

    # 管理报告
    subparsers.add_parser(
        "report",
        help="生成数据库管理报告"
    )

    return parser


# ============================================================
# 14. OUTPUT
# ============================================================

def print_json(data):
    """
    格式化输出 JSON。
    """

    print(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=4,
            default=str
        )
    )


# ============================================================
# 15. COMMAND EXECUTION
# ============================================================

def run_command(args):

    if args.command == "detail":

        record = require_parameter(
            args.id
        )

        print_json(record)

        return 0

    if args.command == "update":

        try:

            updates = json.loads(
                args.updates
            )

        except json.JSONDecodeError as exc:

            raise ValueError(
                f"updates JSON 格式错误：{exc}"
            ) from exc

        result = update_parameter(
            database_record_id=args.id,
            updates=updates,
            operator=args.operator,
            update_notes=args.notes,
        )

        print_json(result)

        return 0

    if args.command == "delete":

        result = delete_parameter(
            database_record_id=args.id,
            operator=args.operator,
            delete_notes=args.notes,
            confirm=args.confirm,
            confirmation_text=args.confirmation_text,
        )

        print_json(result)

        return 0

    if args.command == "history":

        result = get_parameter_change_history(
            args.id
        )

        print_json(result)

        return 0

    if args.command == "logs":

        result = get_operation_logs(
            database_record_id=args.id,
            action=args.action,
            operator=args.operator,
            limit=args.limit,
        )

        print_json({
            "total": len(result),
            "records": result,
        })

        return 0

    if args.command == "review-status":

        result = get_review_status(
            database_record_id=args.id
        )

        print_json({
            "total": len(result),
            "records": result,
        })

        return 0

    if args.command == "stats":

        print_json(
            get_database_statistics()
        )

        return 0

    if args.command == "check":

        print_json(
            get_database_integrity()
        )

        return 0

    if args.command == "report":

        report = generate_management_report()

        ensure_directories()

        output_file = (
            REPORT_DIR
            / "parameter_management_report.json"
        )

        save_json_file(
            output_file,
            report
        )

        print_json(report)

        print(
            f"\n管理报告已保存：{output_file}"
        )

        return 0

    return 1


# ============================================================
# 16. MAIN
# ============================================================

def main(argv=None):
    """
    主程序入口。
    """

    print("=" * 60)

    print(PROJECT_NAME)

    print(MODULE_NAME)

    print(f"VERSION: {VERSION}")

    print("MODE: CONTROLLED MANAGEMENT")

    print("=" * 60)

    parser = build_parser()

    args = parser.parse_args(argv)

    if not args.command:

        parser.print_help()

        return 0

    try:

        return run_command(args)

    except Exception as exc:

        print(
            f"\n执行失败：{exc}",
            file=sys.stderr
        )

        return 1


if __name__ == "__main__":

    sys.exit(main())
