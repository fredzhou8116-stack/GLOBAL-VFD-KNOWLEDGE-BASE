
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER SERVICE
# VERSION: V1.0
# ============================================================
#
# 功能：
# 1. 统一参数查询入口
# 2. 统一参数详情入口
# 3. 统一参数来源及审核信息查询
# 4. 统一参数修改入口
# 5. 统一参数删除入口
# 6. 统一修改历史及操作日志查询
# 7. 统一数据库统计及完整性检查
# 8. 统一查询结果导出
# 9. 生成综合服务报告
# 10. 提供统一命令行接口
#
# 架构：
#
# parameter_service.py
#          |
#    ----------------
#    |              |
# parameter      parameter
# query_api      management_api
#    |              |
#    ----------------
#           |
# parameter_database_manager
#           |
#    parameters.json
#
# SECURITY:
# - 不直接修改正式数据库
# - 不自动批准任何参数
# - 不绕过人工审核
# - 不允许普通更新修改参数身份
# - 不允许普通更新修改官方来源
# - 不允许普通更新修改审核状态
# - 删除必须经过二次确认
# - 所有修改和删除操作记录管理日志
#
# ============================================================


import argparse
import json
import sys

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from importlib import import_module


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"

VERSION = "V1.0"

MODULE_NAME = "PARAMETER SERVICE"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REPORT_DIR = PROJECT_ROOT / "reports"

SERVICE_REPORT_FILE = (
    REPORT_DIR / "parameter_service_report.json"
)

DEFAULT_EXPORT_DIR = (
    REPORT_DIR / "parameter_service_exports"
)


# ============================================================
# 2. SECURITY CONFIGURATION
# ============================================================

AUTOMATIC_APPROVAL = False

DIRECT_DATABASE_WRITE = False

MANUAL_REVIEW_REQUIRED = True

DELETE_CONFIRMATION_REQUIRED = True

# 允许普通参数更新的字段。
#
# 最终仍由 parameter_management_api
# 和 parameter_database_manager 执行二次验证。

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


# ============================================================
# 3. BASIC UTILITIES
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
    创建服务报告目录。
    """

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    DEFAULT_EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def safe_filename(value):
    """
    生成安全文件名。
    """

    value = normalize_text(value)

    result = []

    for char in value:

        if char.isalnum() or char in ("-", "_", "."):

            result.append(char)

        else:

            result.append("_")

    filename = "".join(result).strip("._")

    return filename[:100] or "parameter_service"


def save_json_file(data, file_path):
    """
    安全保存 JSON 文件。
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
            indent=4,
            default=str
        )

    temporary_path.replace(path)

    return str(path)


def load_json_file(file_path):
    """
    读取 JSON 文件。
    """

    path = Path(file_path)

    if not path.exists():

        raise FileNotFoundError(
            f"文件不存在：{path}"
        )

    with path.open(
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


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
# 4. MODULE LOADING
# ============================================================

def load_module(module_name):
    """
    加载项目内部模块。

    同时兼容：

    1. python -m processors.parameter_service
    2. 从项目根目录运行
    3. 单独导入 parameter_service
    """

    errors = []

    module_paths = [
        f"processors.{module_name}",
        module_name,
    ]

    for import_name in module_paths:

        try:

            return import_module(import_name)

        except ImportError as exc:

            errors.append(
                f"{import_name}: {exc}"
            )

    raise RuntimeError(
        f"无法加载模块 {module_name}。\n"
        + "\n".join(errors)
    )


def get_query_api():
    """
    获取参数查询 API。
    """

    return load_module(
        "parameter_query_api"
    )


def get_management_api():
    """
    获取参数管理 API。
    """

    return load_module(
        "parameter_management_api"
    )


def get_database_manager():
    """
    获取正式数据库管理模块。
    """

    return load_module(
        "parameter_database_manager"
    )


# ============================================================
# 5. PARAMETER SERVICE CLASS
# ============================================================

class ParameterService:
    """
    变频器参数统一服务入口。

    统一封装查询、管理、统计和数据库检查功能。

    不直接修改正式数据库。
    """

    def __init__(
        self,
        query_api=None,
        management_api=None,
        database_manager=None,
    ):

        self._query_api = query_api

        self._management_api = management_api

        self._database_manager = database_manager

    @property
    def query_api(self):

        if self._query_api is None:

            self._query_api = get_query_api()

        return self._query_api

    @property
    def management_api(self):

        if self._management_api is None:

            self._management_api = get_management_api()

        return self._management_api

    @property
    def database_manager(self):

        if self._database_manager is None:

            self._database_manager = get_database_manager()

        return self._database_manager

    # ========================================================
    # 5.1 SERVICE INFORMATION
    # ========================================================

    def get_service_info(self):
        """
        获取服务基本信息。
        """

        return {
            "project": PROJECT_NAME,
            "module": MODULE_NAME,
            "version": VERSION,
            "service_status": "available",
            "automatic_approval": AUTOMATIC_APPROVAL,
            "direct_database_write": DIRECT_DATABASE_WRITE,
            "manual_review_required": MANUAL_REVIEW_REQUIRED,
            "delete_confirmation_required": (
                DELETE_CONFIRMATION_REQUIRED
            ),
            "allowed_update_fields": sorted(
                ALLOWED_UPDATE_FIELDS
            ),
            "generated_at": current_time(),
        }

    # ========================================================
    # 5.2 PARAMETER SEARCH
    # ========================================================

    def search_parameters(
        self,
        brand=None,
        series=None,
        model=None,
        parameter_code=None,
        keyword=None,
        source_keyword=None,
        review_status=None,
        limit=100,
    ):
        """
        综合查询参数。

        支持：
        - 品牌
        - 系列
        - 型号
        - 参数编号
        - 参数关键词
        - 手册来源关键词
        - 审核状态
        - 返回数量限制
        """

        return self.query_api.search_parameters(
            brand=brand,
            series=series,
            model=model,
            parameter_code=parameter_code,
            keyword=keyword,
            source_keyword=source_keyword,
            review_status=review_status,
            limit=limit,
        )

    # ========================================================
    # 5.3 PARAMETER DETAIL
    # ========================================================

    def get_parameter_detail(
        self,
        brand,
        series,
        model,
        parameter_code,
    ):
        """
        按品牌、系列、型号和参数编号
        查询唯一参数详情。
        """

        return self.query_api.get_parameter_detail(
            brand=brand,
            series=series,
            model=model,
            parameter_code=parameter_code,
        )

    def get_parameter_by_id(
        self,
        database_record_id,
    ):
        """
        按正式数据库记录 ID 查询参数。
        """

        return self.management_api.require_parameter(
            database_record_id
        )

    def format_parameter(self, record):
        """
        格式化参数详情。
        """

        return self.query_api.format_parameter(
            record
        )

    # ========================================================
    # 5.4 SOURCE INFORMATION
    # ========================================================

    def get_parameter_source(self, record):
        """
        查询官方手册来源信息。
        """

        return self.query_api.get_parameter_source(
            record
        )

    # ========================================================
    # 5.5 REVIEW INFORMATION
    # ========================================================

    def get_parameter_review(self, record):
        """
        查询人工审核信息。
        """

        return self.query_api.get_parameter_review(
            record
        )

    def get_review_status(
        self,
        database_record_id=None,
    ):
        """
        查询正式参数审核状态。
        """

        return self.management_api.get_review_status(
            database_record_id=database_record_id
        )

    # ========================================================
    # 5.6 UPDATE VALIDATION
    # ========================================================

    def validate_updates(self, updates):
        """
        服务层预检查。

        最终安全验证仍由管理 API 和数据库管理模块执行。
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

            if not isinstance(
                value,
                (str, int, float, bool)
            ):

                raise ValueError(
                    f"字段 {key} 只允许文本或基本数值。"
                )

            if isinstance(value, str) and not value.strip():

                raise ValueError(
                    f"字段 {key} 不能设置为空字符串。"
                )

        return True

    # ========================================================
    # 5.7 UPDATE PARAMETER
    # ========================================================

    def update_parameter(
        self,
        database_record_id,
        updates,
        operator,
        update_notes,
    ):
        """
        修改正式参数。

        由 parameter_management_api 执行实际操作。

        自动保留：
        - 修改历史
        - 操作人员
        - 修改原因
        - 管理操作日志
        """

        if not normalize_text(database_record_id):

            raise ValueError(
                "database_record_id 不能为空。"
            )

        if not normalize_text(operator):

            raise ValueError(
                "操作人员不能为空。"
            )

        if not normalize_text(update_notes):

            raise ValueError(
                "修改原因不能为空。"
            )

        self.validate_updates(updates)

        return self.management_api.update_parameter(
            database_record_id=database_record_id,
            updates=deepcopy(updates),
            operator=operator,
            update_notes=update_notes,
        )

    # ========================================================
    # 5.8 PARAMETER CHANGE HISTORY
    # ========================================================

    def get_parameter_change_history(
        self,
        database_record_id,
    ):
        """
        查询参数修改历史。
        """

        return (
            self.management_api.get_parameter_change_history(
                database_record_id
            )
        )

    # ========================================================
    # 5.9 DELETE PARAMETER
    # ========================================================

    def delete_parameter(
        self,
        database_record_id,
        operator,
        delete_notes,
        confirm=False,
        confirmation_text=None,
    ):
        """
        删除正式参数。

        必须同时满足：

        1. confirm is True
        2. confirmation_text 精确等于：

           DELETE:<database_record_id>

        服务层不提供自动删除功能。
        """

        if confirm is not True:

            raise ValueError(
                "删除操作必须显式设置 confirm=True。"
            )

        if not normalize_text(database_record_id):

            raise ValueError(
                "数据库记录 ID 不能为空。"
            )

        if not normalize_text(operator):

            raise ValueError(
                "删除操作人员不能为空。"
            )

        if not normalize_text(delete_notes):

            raise ValueError(
                "必须填写删除原因。"
            )

        expected_text = (
            "DELETE:"
            + normalize_text(database_record_id)
        )

        if confirmation_text != expected_text:

            raise ValueError(
                "二次确认文本不正确，删除已取消。"
            )

        return self.management_api.delete_parameter(
            database_record_id=database_record_id,
            operator=operator,
            delete_notes=delete_notes,
            confirm=True,
            confirmation_text=confirmation_text,
        )

    # ========================================================
    # 5.10 OPERATION LOGS
    # ========================================================

    def get_operation_logs(
        self,
        database_record_id=None,
        action=None,
        operator=None,
        limit=100,
    ):
        """
        查询管理操作日志。
        """

        return self.management_api.get_operation_logs(
            database_record_id=database_record_id,
            action=action,
            operator=operator,
            limit=limit,
        )

    # ========================================================
    # 5.11 DATABASE STATISTICS
    # ========================================================

    def get_database_statistics(self):
        """
        查询正式数据库统计。
        """

        return self.query_api.get_database_statistics()

    # ========================================================
    # 5.12 DATABASE INTEGRITY
    # ========================================================

    def get_database_integrity(self):
        """
        检查正式数据库完整性。
        """

        return self.query_api.get_database_integrity()

    # ========================================================
    # 5.13 EXPORT SEARCH RESULTS
    # ========================================================

    def export_search_results(
        self,
        records,
        output_file=None,
    ):
        """
        导出参数查询结果。

        使用原查询 API 的导出逻辑。
        """

        if not isinstance(records, list):

            raise ValueError(
                "records 必须是列表。"
            )

        return self.query_api.export_search_results(
            records=records,
            output_file=output_file,
        )

    # ========================================================
    # 5.14 DATABASE REPORT
    # ========================================================

    def generate_database_report(self):
        """
        生成数据库统计及完整性报告。
        """

        return self.query_api.generate_database_report()

    # ========================================================
    # 5.15 MANAGEMENT REPORT
    # ========================================================

    def generate_management_report(self):
        """
        生成参数管理报告。
        """

        return self.management_api.generate_management_report()

    # ========================================================
    # 5.16 SERVICE REPORT
    # ========================================================

    def generate_service_report(self):
        """
        生成综合服务报告。

        包含：
        - 服务基本信息
        - 数据库统计
        - 数据库完整性
        - 管理操作日志数量
        - 安全配置
        """

        statistics = self.get_database_statistics()

        integrity = self.get_database_integrity()

        management_report = (
            self.generate_management_report()
        )

        report = {
            "project": PROJECT_NAME,
            "module": MODULE_NAME,
            "version": VERSION,
            "generated_at": current_time(),

            "service": self.get_service_info(),

            "database": {
                "statistics": statistics,
                "integrity": integrity,
            },

            "management": {
                "operation_log_count": (
                    management_report.get(
                        "operation_log_count",
                        0
                    )
                ),
            },

            "security": {
                "automatic_approval": False,
                "direct_database_write": False,
                "manual_review_required": True,
                "identity_fields_protected": True,
                "source_fields_protected": True,
                "review_fields_protected": True,
                "delete_confirmation_required": True,
                "operation_logging_enabled": True,
            },
        }

        return report

    # ========================================================
    # 5.17 SAVE SERVICE REPORT
    # ========================================================

    def save_service_report(
        self,
        output_file=None,
    ):
        """
        生成并保存综合服务报告。
        """

        report = self.generate_service_report()

        if output_file is None:

            output_file = SERVICE_REPORT_FILE

        saved_path = save_json_file(
            report,
            output_file
        )

        return {
            "success": True,
            "output_file": saved_path,
            "report": report,
        }


# ============================================================
# 6. DEFAULT SERVICE INSTANCE
# ============================================================

_service_instance = None


def get_service():
    """
    获取统一服务实例。
    """

    global _service_instance

    if _service_instance is None:

        _service_instance = ParameterService()

    return _service_instance


def reset_service():
    """
    重置服务实例。

    主要用于测试或重新加载模块。
    """

    global _service_instance

    _service_instance = None


# ============================================================
# 7. MODULE-LEVEL SERVICE FUNCTIONS
# ============================================================
#
# 允许其他程序直接调用：
#
# from processors import parameter_service
#
# parameter_service.search_parameters(...)
#
# ============================================================

def search_parameters(**kwargs):

    return get_service().search_parameters(
        **kwargs
    )


def get_parameter_detail(
    brand,
    series,
    model,
    parameter_code,
):

    return get_service().get_parameter_detail(
        brand=brand,
        series=series,
        model=model,
        parameter_code=parameter_code,
    )


def get_parameter_by_id(database_record_id):

    return get_service().get_parameter_by_id(
        database_record_id
    )


def update_parameter(
    database_record_id,
    updates,
    operator,
    update_notes,
):

    return get_service().update_parameter(
        database_record_id=database_record_id,
        updates=updates,
        operator=operator,
        update_notes=update_notes,
    )


def delete_parameter(
    database_record_id,
    operator,
    delete_notes,
    confirm=False,
    confirmation_text=None,
):

    return get_service().delete_parameter(
        database_record_id=database_record_id,
        operator=operator,
        delete_notes=delete_notes,
        confirm=confirm,
        confirmation_text=confirmation_text,
    )


def get_parameter_change_history(database_record_id):

    return get_service().get_parameter_change_history(
        database_record_id
    )


def get_operation_logs(**kwargs):

    return get_service().get_operation_logs(
        **kwargs
    )


def get_review_status(database_record_id=None):

    return get_service().get_review_status(
        database_record_id=database_record_id
    )


def get_database_statistics():

    return get_service().get_database_statistics()


def get_database_integrity():

    return get_service().get_database_integrity()


def export_search_results(
    records,
    output_file=None,
):

    return get_service().export_search_results(
        records=records,
        output_file=output_file,
    )


def generate_service_report():

    return get_service().generate_service_report()


def save_service_report(output_file=None):

    return get_service().save_service_report(
        output_file=output_file
    )


# ============================================================
# 8. COMMAND LINE PARSER
# ============================================================

def build_parser():
    """
    创建统一命令行参数。
    """

    parser = argparse.ArgumentParser(
        description=(
            "GLOBAL VFD KNOWLEDGE BASE "
            "PARAMETER SERVICE V1.0"
        )
    )

    subparsers = parser.add_subparsers(
        dest="command"
    )

    # --------------------------------------------------------
    # SEARCH
    # --------------------------------------------------------

    search_parser = subparsers.add_parser(
        "search",
        help="综合查询参数"
    )

    search_parser.add_argument("--brand")

    search_parser.add_argument("--series")

    search_parser.add_argument("--model")

    search_parser.add_argument("--code")

    search_parser.add_argument("--keyword")

    search_parser.add_argument("--source")

    search_parser.add_argument("--status")

    search_parser.add_argument(
        "--limit",
        type=int,
        default=100
    )

    search_parser.add_argument(
        "--export",
        nargs="?",
        const="AUTO"
    )

    # --------------------------------------------------------
    # DETAIL
    # --------------------------------------------------------

    detail_parser = subparsers.add_parser(
        "detail",
        help="查询指定参数详情"
    )

    detail_parser.add_argument(
        "--brand",
        required=True
    )

    detail_parser.add_argument(
        "--series",
        required=True
    )

    detail_parser.add_argument(
        "--model",
        required=True
    )

    detail_parser.add_argument(
        "--code",
        required=True
    )

    # --------------------------------------------------------
    # ID
    # --------------------------------------------------------

    id_parser = subparsers.add_parser(
        "id",
        help="通过数据库 ID 查询参数"
    )

    id_parser.add_argument(
        "--id",
        required=True
    )

    # --------------------------------------------------------
    # UPDATE
    # --------------------------------------------------------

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
        required=True
    )

    # --------------------------------------------------------
    # DELETE
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # HISTORY
    # --------------------------------------------------------

    history_parser = subparsers.add_parser(
        "history",
        help="查询参数修改历史"
    )

    history_parser.add_argument(
        "--id",
        required=True
    )

    # --------------------------------------------------------
    # LOGS
    # --------------------------------------------------------

    logs_parser = subparsers.add_parser(
        "logs",
        help="查询管理操作日志"
    )

    logs_parser.add_argument("--id")

    logs_parser.add_argument("--action")

    logs_parser.add_argument("--operator")

    logs_parser.add_argument(
        "--limit",
        type=int,
        default=100
    )

    # --------------------------------------------------------
    # REVIEW STATUS
    # --------------------------------------------------------

    review_parser = subparsers.add_parser(
        "review-status",
        help="查询参数审核状态"
    )

    review_parser.add_argument("--id")

    # --------------------------------------------------------
    # STATS
    # --------------------------------------------------------

    subparsers.add_parser(
        "stats",
        help="数据库统计"
    )

    # --------------------------------------------------------
    # CHECK
    # --------------------------------------------------------

    subparsers.add_parser(
        "check",
        help="数据库完整性检查"
    )

    # --------------------------------------------------------
    # REPORT
    # --------------------------------------------------------

    subparsers.add_parser(
        "report",
        help="生成综合服务报告"
    )

    # --------------------------------------------------------
    # INFO
    # --------------------------------------------------------

    subparsers.add_parser(
        "info",
        help="查看服务信息"
    )

    return parser


# ============================================================
# 9. COMMAND EXECUTION
# ============================================================

def run_search(args, service):
    """
    执行综合查询。
    """

    records = service.search_parameters(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.code,
        keyword=args.keyword,
        source_keyword=args.source,
        review_status=args.status,
        limit=args.limit,
    )

    print_json({
        "total": len(records),
        "records": records,
    })

    if args.export is not None:

        output_file = (
            None
            if args.export == "AUTO"
            else args.export
        )

        saved_path = service.export_search_results(
            records=records,
            output_file=output_file,
        )

        print(
            f"\n查询结果已导出：{saved_path}"
        )

    return 0


def run_detail(args, service):
    """
    执行参数详情查询。
    """

    record = service.get_parameter_detail(
        brand=args.brand,
        series=args.series,
        model=args.model,
        parameter_code=args.code,
    )

    if record is None:

        print("没有找到指定参数。")

        return 1

    print_json(
        service.format_parameter(record)
    )

    return 0


def run_id(args, service):
    """
    根据数据库 ID 查询。
    """

    record = service.get_parameter_by_id(
        args.id
    )

    print_json(record)

    return 0


def run_update(args, service):
    """
    执行参数修改。
    """

    try:

        updates = json.loads(
            args.updates
        )

    except json.JSONDecodeError as exc:

        raise ValueError(
            f"updates JSON 格式错误：{exc}"
        ) from exc

    result = service.update_parameter(
        database_record_id=args.id,
        updates=updates,
        operator=args.operator,
        update_notes=args.notes,
    )

    print_json(result)

    return 0


def run_delete(args, service):
    """
    执行二次确认删除。
    """

    result = service.delete_parameter(
        database_record_id=args.id,
        operator=args.operator,
        delete_notes=args.notes,
        confirm=args.confirm,
        confirmation_text=args.confirmation_text,
    )

    print_json(result)

    return 0


def run_history(args, service):
    """
    查询修改历史。
    """

    result = service.get_parameter_change_history(
        args.id
    )

    print_json(result)

    return 0


def run_logs(args, service):
    """
    查询管理日志。
    """

    records = service.get_operation_logs(
        database_record_id=args.id,
        action=args.action,
        operator=args.operator,
        limit=args.limit,
    )

    print_json({
        "total": len(records),
        "records": records,
    })

    return 0


def run_review_status(args, service):
    """
    查询审核状态。
    """

    records = service.get_review_status(
        database_record_id=args.id
    )

    print_json({
        "total": len(records),
        "records": records,
    })

    return 0


def run_stats(service):
    """
    数据库统计。
    """

    print_json(
        service.get_database_statistics()
    )

    return 0


def run_check(service):
    """
    数据库完整性检查。
    """

    print_json(
        service.get_database_integrity()
    )

    return 0


def run_report(service):
    """
    生成综合服务报告。
    """

    result = service.save_service_report()

    print_json(result)

    print(
        f"\n综合服务报告已保存："
        f"{result['output_file']}"
    )

    return 0


def run_info(service):
    """
    查看服务信息。
    """

    print_json(
        service.get_service_info()
    )

    return 0


# ============================================================
# 10. MAIN
# ============================================================

def main(argv=None):
    """
    统一服务命令行入口。
    """

    print("=" * 60)

    print(PROJECT_NAME)

    print(MODULE_NAME)

    print(f"VERSION: {VERSION}")

    print("MODE: UNIFIED PARAMETER SERVICE")

    print("=" * 60)

    parser = build_parser()

    args = parser.parse_args(argv)

    if not args.command:

        parser.print_help()

        return 0

    try:

        ensure_directories()

        service = get_service()

        if args.command == "search":

            return run_search(
                args,
                service
            )

        if args.command == "detail":

            return run_detail(
                args,
                service
            )

        if args.command == "id":

            return run_id(
                args,
                service
            )

        if args.command == "update":

            return run_update(
                args,
                service
            )

        if args.command == "delete":

            return run_delete(
                args,
                service
            )

        if args.command == "history":

            return run_history(
                args,
                service
            )

        if args.command == "logs":

            return run_logs(
                args,
                service
            )

        if args.command == "review-status":

            return run_review_status(
                args,
                service
            )

        if args.command == "stats":

            return run_stats(service)

        if args.command == "check":

            return run_check(service)

        if args.command == "report":

            return run_report(service)

        if args.command == "info":

            return run_info(service)

        parser.print_help()

        return 1

    except Exception as exc:

        print(
            f"\n执行失败：{exc}",
            file=sys.stderr
        )

        return 1


# ============================================================
# 11. ENTRY POINT
# ============================================================

if __name__ == "__main__":

    sys.exit(main())


# ============================================================
# END OF PARAMETER SERVICE V1.0
# ============================================================
