
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# MAIN PROGRAM V1.1
# 全球变频器参数资料库主程序
# ============================================================

import argparse
import json
import logging
import re
import sys

from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.1"

ROOT_DIR = Path(__file__).resolve().parent

DATABASE_DIR = ROOT_DIR / "database"
MANUALS_DIR = ROOT_DIR / "manuals"
REPORTS_DIR = ROOT_DIR / "reports"

TASK_DIR = REPORTS_DIR / "collection_tasks"
PARSED_DIR = REPORTS_DIR / "parsed_documents"
EXTRACTED_DIR = REPORTS_DIR / "extracted_parameters"
QUALITY_DIR = REPORTS_DIR / "quality_checks"

DEFAULT_CANDIDATE_FILE = (
    REPORTS_DIR / "parameter_candidates.json"
)

LOG_FILE = REPORTS_DIR / "main.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# ============================================================
# 2. COMMON UTILITIES
# ============================================================

def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


def ensure_directories():

    directories = [
        DATABASE_DIR,
        MANUALS_DIR,
        REPORTS_DIR,
        TASK_DIR,
        PARSED_DIR,
        EXTRACTED_DIR,
        QUALITY_DIR
    ]

    for directory in directories:

        directory.mkdir(
            parents=True,
            exist_ok=True
        )


def save_json(path, data):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_path = path.with_suffix(
        path.suffix + ".tmp"
    )

    with open(
        temp_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )

    temp_path.replace(path)


def load_json(path, default=None):

    path = Path(path)

    if not path.exists():

        return default

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def print_json(data):

    print(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            default=str
        )
    )


def safe_name(value):

    value = str(value or "unknown").strip()

    value = re.sub(
        r'[\\/:*?"<>|]+',
        "_",
        value
    )

    value = re.sub(
        r"\s+",
        "_",
        value
    )

    return value[:100] or "unknown"


# ============================================================
# 3. LOAD PROJECT MODULES
# ============================================================

def load_project_modules():

    from collectors import official_sources
    from collectors import pdf_downloader
    from collectors import document_parser
    from collectors import parameter_extractor

    from processors import parameter_quality_checker
    from processors import parameter_review_manager
    from processors import parameter_database_manager

    return {
        "sources": official_sources,
        "downloader": pdf_downloader,
        "parser": document_parser,
        "extractor": parameter_extractor,
        "quality": parameter_quality_checker,
        "review": parameter_review_manager,
        "database": parameter_database_manager
    }


# ============================================================
# 4. PROJECT STATUS
# ============================================================

def project_status():

    required_files = [

        "main.py",
        "config.py",
        "requirements.txt",

        "collectors/official_sources.py",
        "collectors/pdf_downloader.py",
        "collectors/document_parser.py",
        "collectors/parameter_extractor.py",

        "processors/data_validator.py",
        "processors/parameter_quality_checker.py",
        "processors/parameter_review_manager.py",
        "processors/parameter_database_manager.py",

        "database/brands.json",
        "database/models.json",
        "database/parameters.json",
        "database/fault_codes.json",
        "database/commissioning.json",
        "database/parameter_mapping.json"

    ]

    results = []

    for relative_path in required_files:

        file_path = ROOT_DIR / relative_path

        results.append({

            "file": relative_path,

            "exists": file_path.exists()

        })

    existing = sum(
        1 for item in results
        if item["exists"]
    )

    return {

        "project": PROJECT_NAME,

        "version": VERSION,

        "checked_at": current_time(),

        "file_count": len(results),

        "existing_files": existing,

        "missing_files": len(results) - existing,

        "files": results

    }


# ============================================================
# 5. OFFICIAL SOURCE MANAGEMENT
# ============================================================

def run_sources():

    modules = load_project_modules()

    source_module = modules["sources"]

    print("=" * 60)
    print("OFFICIAL SOURCES")
    print("=" * 60)

    for brand_code in source_module.get_all_brands():

        source = source_module.get_brand_source(
            brand_code
        )

        print(
            brand_code,
            "|",
            source["brand_name"],
            "|",
            source["download_url"]
        )

    print("=" * 60)

    return 0


def run_source_check():

    modules = load_project_modules()

    errors = modules["sources"].validate_sources()

    if errors:

        print("官方来源配置检查失败：")

        for error in errors:

            print("[ERROR]", error)

        return 1

    print("官方来源配置检查通过")

    return 0


# ============================================================
# 6. COLLECTION TASK MANAGEMENT
# ============================================================

def create_collection_task(
    brand,
    series=None,
    model=None
):

    modules = load_project_modules()

    source_module = modules["sources"]

    brand = brand.upper().strip()

    if brand not in source_module.get_all_brands():

        raise ValueError(
            f"未配置品牌：{brand}"
        )

    if not model:

        raise ValueError(
            "必须指定具体型号，才能创建正式采集任务"
        )

    task = source_module.create_collection_task(
        brand,
        model
    )

    if not task:

        raise ValueError(
            "创建采集任务失败"
        )

    task["series"] = series

    task["model_name"] = model

    task["task_id"] = (
        datetime.now(
            timezone.utc
        ).strftime("%Y%m%d%H%M%S")
        + "_"
        + brand
        + "_"
        + safe_name(model)
    )

    task["created_at"] = current_time()

    task["task_status"] = "pending"

    task["safety"] = {

        "model_required": True,

        "official_source_only": True,

        "manual_verification_required": True,

        "automatic_database_import": False

    }

    output_path = (
        TASK_DIR
        / (
            safe_name(task["task_id"])
            + ".json"
        )
    )

    save_json(
        output_path,
        task
    )

    print("采集任务创建成功：")

    print_json(task)

    print("任务文件：", output_path)

    return 0


# ============================================================
# 7. OFFICIAL PDF DISCOVERY
# ============================================================

def run_discover(brand):

    modules = load_project_modules()

    source_module = modules["sources"]

    downloader = modules["downloader"]

    brand = brand.upper().strip()

    if brand not in source_module.get_all_brands():

        raise ValueError(
            f"未配置品牌：{brand}"
        )

    links = downloader.discover_pdf_links(
        brand
    )

    output = {

        "project": PROJECT_NAME,

        "version": VERSION,

        "brand_code": brand,

        "discovered_at": current_time(),

        "total": len(links),

        "downloaded": False,

        "links": links

    }

    output_path = (
        REPORTS_DIR
        / "discovered_sources"
        / f"{brand}_pdf_links.json"
    )

    save_json(
        output_path,
        output
    )

    print("PDF 资料发现完成")

    print("发现数量：", len(links))

    print("结果文件：", output_path)

    print_json(output)

    return 0


# ============================================================
# 8. MODEL-RESTRICTED PDF DOWNLOAD
# ============================================================

def run_collect(
    brand,
    model,
    max_files=20
):

    modules = load_project_modules()

    source_module = modules["sources"]

    downloader = modules["downloader"]

    brand = brand.upper().strip()

    if brand not in source_module.get_all_brands():

        raise ValueError(
            f"未配置品牌：{brand}"
        )

    if not model or not model.strip():

        raise ValueError(
            "必须提供具体型号，禁止无型号批量下载"
        )

    model = model.strip()

    # 先发现官方 PDF 链接
    links = downloader.discover_pdf_links(
        brand
    )

    # 仅保留标题或 URL 中明确包含型号关键词的链接
    model_key = model.lower()

    matched_links = []

    for item in links:

        title = str(
            item.get("title") or ""
        ).lower()

        url = str(
            item.get("url") or ""
        ).lower()

        if model_key in title or model_key in url:

            matched_links.append(item)

    if not matched_links:

        print(
            f"没有发现标题或 URL 明确匹配型号 {model} 的 PDF。"
        )

        print(
            "本次不下载任何文件，请检查官方资料入口或型号关键词。"
        )

        return 0

    manifest = downloader.load_manifest()

    results = []

    for item in matched_links[:max_files]:

        result = downloader.download_pdf(

            brand_code=brand,

            model_name=model,

            pdf_url=item["url"],

            title=item.get("title", ""),

            manifest=manifest

        )

        results.append({

            "brand_code": brand,

            "model_name": model,

            "url": item["url"],

            "status": result.get("status"),

            "reason": result.get("reason"),

            "record": result.get("record"),

            "sha256": result.get("sha256")

        })

        # 下载器成功时会保存 manifest
        manifest = downloader.load_manifest()

    # 修复原下载器报告函数中的全局变量缺失
    downloader.PROJECT_NAME = PROJECT_NAME

    downloader.VERSION = VERSION

    downloader.save_report(results)

    success_count = sum(
        1 for item in results
        if item["status"] == "success"
    )

    print("=" * 60)

    print("PDF 下载任务完成")

    print("品牌：", brand)

    print("型号：", model)

    print("匹配数量：", len(matched_links))

    print("成功数量：", success_count)

    print("报告：", REPORTS_DIR / "download_report.json")

    print("=" * 60)

    return 0


# ============================================================
# 9. PDF DOCUMENT PARSING
# ============================================================

def run_parse(
    input_path,
    output_dir=None
):

    modules = load_project_modules()

    parser_module = modules["parser"]

    input_path = Path(input_path)

    if not input_path.exists():

        raise FileNotFoundError(
            f"输入路径不存在：{input_path}"
        )

    if input_path.is_file():

        output_path = None

        if output_dir:

            output_dir = Path(output_dir)

            output_path = (
                output_dir
                / (
                    safe_name(input_path.stem)
                    + "_parsed.json"
                )
            )

        result = parser_module.parse_pdf(
            input_path,
            output_path
        )

        print("PDF 解析完成")

        print_json({

            "document_id": result["document_id"],

            "file": result["file"]["file_name"],

            "page_count": result["statistics"]["page_count"],

            "table_page_count": result["statistics"]["table_page_count"],

            "quality": result["quality"]

        })

        return 0

    if input_path.is_dir():

        results = parser_module.parse_directory(
            input_path,
            output_dir
        )

        print("批量 PDF 解析完成")

        print_json(results)

        return 0

    raise ValueError(
        "输入路径必须是 PDF 文件或目录"
    )


# ============================================================
# 10. PARAMETER EXTRACTION
# ============================================================

def run_extract(
    input_path,
    brand,
    series,
    model,
    output_path=None
):

    modules = load_project_modules()

    extractor = modules["extractor"]

    input_path = Path(input_path)

    if not input_path.exists():

        raise FileNotFoundError(
            f"解析 JSON 不存在：{input_path}"
        )

    if not brand or not series or not model:

        raise ValueError(
            "提取参数必须指定品牌、系列和具体型号"
        )

    brand = brand.upper().strip()

    output = None

    if output_path:

        output = Path(output_path)

    else:

        output = (
            EXTRACTED_DIR
            / (
                safe_name(model)
                + "_parameters.json"
            )
        )

    result = extractor.extract_from_parsed_document(

        input_path=input_path,

        output_path=output,

        brand=brand,

        series=series,

        model=model

    )

    candidates = result.get(
        "parameters",
        []
    )

    # 统一保存人工审核模块需要的 records 格式
    candidate_data = {

        "version": VERSION,

        "source_document": result.get(
            "source_document",
            {}
        ),

        "device": result.get(
            "device",
            {}
        ),

        "statistics": result.get(
            "statistics",
            {}
        ),

        "records": candidates,

        "quality_control": {

            "automatic_approval": False,

            "manual_verification_required": True,

            "database_import_allowed": False

        },

        "created_at": current_time()

    }

    candidate_path = DEFAULT_CANDIDATE_FILE

    save_json(
        candidate_path,
        candidate_data
    )

    print("=" * 60)

    print("参数提取完成")

    print("品牌：", brand)

    print("系列：", series)

    print("型号：", model)

    print("参数候选数量：", len(candidates))

    print("提取结果：", output)

    print("审核候选文件：", candidate_path)

    print("=" * 60)

    return 0


# ============================================================
# 11. PARAMETER QUALITY AUDIT
# ============================================================

def run_quality_audit(
    input_path,
    output_path=None
):

    modules = load_project_modules()

    checker = modules["quality"]

    input_path = Path(input_path)

    if not input_path.exists():

        raise FileNotFoundError(
            f"质量检查输入文件不存在：{input_path}"
        )

    if output_path is None:

        output_path = (
            QUALITY_DIR
            / (
                safe_name(input_path.stem)
                + "_quality_report.json"
            )
        )

    result = checker.audit_file(

        input_path=str(input_path),

        output_path=str(output_path)

    )

    print("质量检查完成")

    print("输入文件：", input_path)

    print("检查报告：", output_path)

    if isinstance(result, dict):

        print_json(
            result.get(
                "statistics",
                result
            )
        )

    return 0


# ============================================================
# 12. BUILD HUMAN REVIEW QUEUE
# ============================================================

def run_pending_review(
    candidate_file=None,
    brand=None,
    series=None,
    model=None
):

    modules = load_project_modules()

    review = modules["review"]

    if candidate_file is None:

        candidate_file = DEFAULT_CANDIDATE_FILE

    pending = review.list_pending(

        candidate_file=str(candidate_file),

        brand=brand,

        series=series,

        model=model

    )

    print("=" * 60)

    print("人工审核队列")

    print("待审核数量：", len(pending))

    print("=" * 60)

    print_json(pending)

    return 0


# ============================================================
# 13. HUMAN REVIEW ACTION
# ============================================================

def run_review_action(
    review_id,
    action,
    reviewer,
    review_notes,
    candidate_file=None,
    source_url=None,
    manual_version=None,
    page_number=None,
    document_sha256=None,
    verified=False
):

    modules = load_project_modules()

    review = modules["review"]

    if not review_id:

        raise ValueError(
            "必须指定 review_id"
        )

    if not reviewer:

        raise ValueError(
            "必须指定审核人"
        )

    if not review_notes:

        raise ValueError(
            "必须填写审核意见"
        )

    result = review.review_parameter(

        review_id=review_id,

        action=action,

        reviewer=reviewer,

        review_notes=review_notes,

        candidate_file=candidate_file,

        source_url=source_url,

        manual_version=manual_version,

        page_number=page_number,

        document_sha256=document_sha256,

        verified_against_official_manual=verified

    )

    print("人工审核操作完成")

    print_json(result)

    return 0


# ============================================================
# 14. REVIEW REPORT
# ============================================================

def run_review_report():

    modules = load_project_modules()

    result = modules["review"].generate_review_report()

    print("审核报告生成完成")

    print_json(result)

    return 0


# ============================================================
# 15. EXPORT APPROVED PARAMETERS
# ============================================================

def run_export_approved(
    output_file=None,
    merge_into_database=False
):

    modules = load_project_modules()

    result = modules["review"].export_approved_parameters(

        output_file=output_file,

        merge_into_database=merge_into_database

    )

    print("已批准参数导出完成")

    print_json(result)

    return 0


# ============================================================
# 16. IMPORT APPROVED PARAMETERS
# ============================================================

def run_database_import():

    modules = load_project_modules()

    result = modules["database"].import_approved_parameters()

    print("正式数据库导入操作完成")

    print_json(result)

    return 0


# ============================================================
# 17. DATABASE SEARCH
# ============================================================

def run_database_search(
    brand=None,
    series=None,
    model=None,
    parameter_code=None,
    keyword=None
):

    modules = load_project_modules()

    results = modules["database"].search_parameters(

        brand=brand,

        series=series,

        model=model,

        parameter_code=parameter_code,

        keyword=keyword

    )

    print("查询结果：")

    print_json(results)

    return 0


# ============================================================
# 18. DATABASE STATISTICS
# ============================================================

def run_database_statistics():

    modules = load_project_modules()

    result = modules["database"].database_statistics()

    print("数据库统计：")

    print_json(result)

    return 0


# ============================================================
# 19. DATABASE INTEGRITY CHECK
# ============================================================

def run_database_check():

    modules = load_project_modules()

    result = modules["database"].check_database_integrity()

    print("数据库完整性检查：")

    print_json(result)

    return 0


# ============================================================
# 20. COMPLETE LOCAL PDF PIPELINE
# ============================================================

def run_pipeline(
    pdf_path,
    brand,
    series,
    model
):

    modules = load_project_modules()

    parser_module = modules["parser"]

    extractor = modules["extractor"]

    checker = modules["quality"]

    review = modules["review"]

    pdf_path = Path(pdf_path)

    if not pdf_path.exists() or not pdf_path.is_file():

        raise FileNotFoundError(
            f"PDF 文件不存在：{pdf_path}"
        )

    if pdf_path.suffix.lower() != ".pdf":

        raise ValueError(
            "pipeline 只接受 PDF 文件"
        )

    if not brand or not series or not model:

        raise ValueError(
            "pipeline 必须指定品牌、系列和具体型号"
        )

    brand = brand.upper().strip()

    # --------------------------------------------------------
    # STEP 1. PDF PARSING
    # --------------------------------------------------------

    parsed_output = (
        PARSED_DIR
        / (
            safe_name(pdf_path.stem)
            + "_parsed.json"
        )
    )

    parsed = parser_module.parse_pdf(

        pdf_path,

        parsed_output

    )

    print("STEP 1：PDF 解析完成")

    print(
        "文档质量：",
        parsed["quality"]["document_status"]
    )

    # --------------------------------------------------------
    # STEP 2. PARAMETER EXTRACTION
    # --------------------------------------------------------

    extracted_output = (
        EXTRACTED_DIR
        / (
            safe_name(model)
            + "_parameters.json"
        )
    )

    extracted = extractor.extract_from_parsed_document(

        input_path=parsed_output,

        output_path=extracted_output,

        brand=brand,

        series=series,

        model=model

    )

    candidates = extracted.get(
        "parameters",
        []
    )

    print("STEP 2：参数提取完成")

    print(
        "候选数量：",
        len(candidates)
    )

    # --------------------------------------------------------
    # STEP 3. QUALITY AUDIT
    # --------------------------------------------------------

    quality_report_path = (
        QUALITY_DIR
        / (
            safe_name(model)
            + "_quality_report.json"
        )
    )

    quality_report = checker.audit_file(

        input_path=str(extracted_output),

        output_path=str(quality_report_path)

    )

    print("STEP 3：参数质量检查完成")

    # --------------------------------------------------------
    # STEP 4. SAVE REVIEW CANDIDATES
    # --------------------------------------------------------

    candidate_data = {

        "version": VERSION,

        "source_document": extracted.get(
            "source_document",
            {}
        ),

        "device": extracted.get(
            "device",
            {}
        ),

        "records": candidates,

        "quality_report": quality_report_path.as_posix(),

        "quality_control": {

            "automatic_approval": False,

            "manual_verification_required": True,

            "database_import_allowed": False

        },

        "created_at": current_time()

    }

    save_json(
        DEFAULT_CANDIDATE_FILE,
        candidate_data
    )

    print("STEP 4：审核候选记录保存完成")

    # --------------------------------------------------------
    # STEP 5. BUILD REVIEW QUEUE
    # --------------------------------------------------------

    pending = review.list_pending(

        candidate_file=str(DEFAULT_CANDIDATE_FILE),

        brand=brand,

        series=series,

        model=model

    )

    print("STEP 5：人工审核队列生成完成")

    print("待审核数量：", len(pending))

    print("=" * 60)

    print("PIPELINE COMPLETED")

    print("原始 PDF：", pdf_path)

    print("解析文件：", parsed_output)

    print("提取文件：", extracted_output)

    print("质量报告：", quality_report_path)

    print("审核候选：", DEFAULT_CANDIDATE_FILE)

    print("注意：参数尚未批准，未写入正式数据库。")

    print("=" * 60)

    return 0


# ============================================================
# 21. LEGACY WORKFLOW
# ============================================================

def run_workflow(candidate_file=None):

    ensure_directories()

    if candidate_file is None:

        candidate_file = DEFAULT_CANDIDATE_FILE

    candidate_file = Path(candidate_file)

    modules = load_project_modules()

    review = modules["review"]

    if candidate_file.exists():

        run_quality_audit(
            candidate_file
        )

        run_pending_review(
            candidate_file
        )

    else:

        print(
            "尚无参数候选文件，跳过质量检查和审核队列。"
        )

    report = review.generate_review_report()

    print("审核报告：")

    print_json(report)

    print("WORKFLOW COMPLETED")

    return 0


# ============================================================
# 22. COMMAND LINE ARGUMENTS
# ============================================================

def build_parser():

    parser = argparse.ArgumentParser(

        description=(
            "GLOBAL VFD KNOWLEDGE BASE MAIN PROGRAM V1.1"
        )

    )

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION
    )

    subparsers = parser.add_subparsers(
        dest="command"
    )

    # --------------------------------------------------------
    # STATUS
    # --------------------------------------------------------

    subparsers.add_parser(
        "status",
        help="检查项目文件状态"
    )

    # --------------------------------------------------------
    # SOURCES
    # --------------------------------------------------------

    subparsers.add_parser(
        "sources",
        help="查看全部品牌官方资料来源"
    )

    # --------------------------------------------------------
    # SOURCE CHECK
    # --------------------------------------------------------

    subparsers.add_parser(
        "source-check",
        help="检查官方来源配置"
    )

    # --------------------------------------------------------
    # CREATE TASK
    # --------------------------------------------------------

    task_parser = subparsers.add_parser(
        "create-task",
        help="创建品牌型号资料采集任务"
    )

    task_parser.add_argument(
        "--brand",
        required=True
    )

    task_parser.add_argument(
        "--series"
    )

    task_parser.add_argument(
        "--model",
        required=True
    )

    # --------------------------------------------------------
    # DISCOVER
    # --------------------------------------------------------

    discover_parser = subparsers.add_parser(
        "discover",
        help="发现官方 PDF 资料"
    )

    discover_parser.add_argument(
        "--brand",
        required=True
    )

    # --------------------------------------------------------
    # COLLECT
    # --------------------------------------------------------

    collect_parser = subparsers.add_parser(
        "collect",
        help="按具体型号下载官方 PDF"
    )

    collect_parser.add_argument(
        "--brand",
        required=True
    )

    collect_parser.add_argument(
        "--model",
        required=True
    )

    collect_parser.add_argument(
        "--max-files",
        type=int,
        default=20
    )

    # --------------------------------------------------------
    # PARSE
    # --------------------------------------------------------

    parse_parser = subparsers.add_parser(
        "parse",
        help="解析 PDF 文件或目录"
    )

    parse_parser.add_argument(
        "input"
    )

    parse_parser.add_argument(
        "--output-dir"
    )

    # --------------------------------------------------------
    # EXTRACT
    # --------------------------------------------------------

    extract_parser = subparsers.add_parser(
        "extract",
        help="提取参数候选"
    )

    extract_parser.add_argument(
        "input"
    )

    extract_parser.add_argument(
        "--brand",
        required=True
    )

    extract_parser.add_argument(
        "--series",
        required=True
    )

    extract_parser.add_argument(
        "--model",
        required=True
    )

    extract_parser.add_argument(
        "--output"
    )

    # --------------------------------------------------------
    # PIPELINE
    # --------------------------------------------------------

    pipeline_parser = subparsers.add_parser(
        "pipeline",
        help="执行 PDF 解析、参数提取、质量检查和审核排队"
    )

    pipeline_parser.add_argument(
        "pdf"
    )

    pipeline_parser.add_argument(
        "--brand",
        required=True
    )

    pipeline_parser.add_argument(
        "--series",
        required=True
    )

    pipeline_parser.add_argument(
        "--model",
        required=True
    )

    # --------------------------------------------------------
    # AUDIT
    # --------------------------------------------------------

    audit_parser = subparsers.add_parser(
        "audit",
        help="执行参数质量检查"
    )

    audit_parser.add_argument(
        "input"
    )

    audit_parser.add_argument(
        "--output"
    )

    # --------------------------------------------------------
    # PENDING
    # --------------------------------------------------------

    pending_parser = subparsers.add_parser(
        "pending",
        help="查看待审核参数"
    )

    pending_parser.add_argument(
        "--file"
    )

    pending_parser.add_argument(
        "--brand"
    )

    pending_parser.add_argument(
        "--series"
    )

    pending_parser.add_argument(
        "--model"
    )

    # --------------------------------------------------------
    # REVIEW
    # --------------------------------------------------------

    review_parser = subparsers.add_parser(
        "review",
        help="审核单条参数"
    )

    review_parser.add_argument(
        "--id",
        required=True
    )

    review_parser.add_argument(
        "--action",
        required=True,
        choices=[
            "approve",
            "reject",
            "needs_more_info"
        ]
    )

    review_parser.add_argument(
        "--reviewer",
        required=True
    )

    review_parser.add_argument(
        "--notes",
        required=True
    )

    review_parser.add_argument(
        "--file"
    )

    review_parser.add_argument(
        "--source-url"
    )

    review_parser.add_argument(
        "--manual-version"
    )

    review_parser.add_argument(
        "--page-number",
        type=int
    )

    review_parser.add_argument(
        "--document-sha256"
    )

    review_parser.add_argument(
        "--verified",
        action="store_true"
    )

    # --------------------------------------------------------
    # REVIEW REPORT
    # --------------------------------------------------------

    subparsers.add_parser(
        "review-report",
        help="生成审核报告"
    )

    # --------------------------------------------------------
    # EXPORT APPROVED
    # --------------------------------------------------------

    export_parser = subparsers.add_parser(
        "export-approved",
        help="导出已批准参数"
    )

    export_parser.add_argument(
        "--output"
    )

    export_parser.add_argument(
        "--merge-into-database",
        action="store_true"
    )

    # --------------------------------------------------------
    # IMPORT APPROVED
    # --------------------------------------------------------

    subparsers.add_parser(
        "import-approved",
        help="将已批准参数导入正式数据库"
    )

    # --------------------------------------------------------
    # SEARCH
    # --------------------------------------------------------

    search_parser = subparsers.add_parser(
        "search",
        help="查询正式参数数据库"
    )

    search_parser.add_argument(
        "--brand"
    )

    search_parser.add_argument(
        "--series"
    )

    search_parser.add_argument(
        "--model"
    )

    search_parser.add_argument(
        "--code"
    )

    search_parser.add_argument(
        "--keyword"
    )

    # --------------------------------------------------------
    # STATS
    # --------------------------------------------------------

    subparsers.add_parser(
        "stats",
        help="查看数据库统计"
    )

    # --------------------------------------------------------
    # CHECK
    # --------------------------------------------------------

    subparsers.add_parser(
        "check",
        help="检查正式数据库完整性"
    )

    # --------------------------------------------------------
    # WORKFLOW
    # --------------------------------------------------------

    workflow_parser = subparsers.add_parser(
        "workflow",
        help="执行原有审核工作流"
    )

    workflow_parser.add_argument(
        "--file"
    )

    return parser


# ============================================================
# 23. COMMAND DISPATCHER
# ============================================================

def main():

    ensure_directories()

    parser = build_parser()

    args = parser.parse_args()

    if not args.command:

        parser.print_help()

        return 0

    try:

        if args.command == "status":

            print_json(
                project_status()
            )

            return 0

        if args.command == "sources":

            return run_sources()

        if args.command == "source-check":

            return run_source_check()

        if args.command == "create-task":

            return create_collection_task(

                brand=args.brand,

                series=args.series,

                model=args.model

            )

        if args.command == "discover":

            return run_discover(
                args.brand
            )

        if args.command == "collect":

            if args.max_files < 1:

                raise ValueError(
                    "max-files 必须大于 0"
                )

            return run_collect(

                brand=args.brand,

                model=args.model,

                max_files=args.max_files

            )

        if args.command == "parse":

            return run_parse(

                input_path=args.input,

                output_dir=args.output_dir

            )

        if args.command == "extract":

            return run_extract(

                input_path=args.input,

                brand=args.brand,

                series=args.series,

                model=args.model,

                output_path=args.output

            )

        if args.command == "pipeline":

            return run_pipeline(

                pdf_path=args.pdf,

                brand=args.brand,

                series=args.series,

                model=args.model

            )

        if args.command == "audit":

            return run_quality_audit(

                input_path=args.input,

                output_path=args.output

            )

        if args.command == "pending":

            return run_pending_review(

                candidate_file=args.file,

                brand=args.brand,

                series=args.series,

                model=args.model

            )

        if args.command == "review":

            return run_review_action(

                review_id=args.id,

                action=args.action,

                reviewer=args.reviewer,

                review_notes=args.notes,

                candidate_file=args.file,

                source_url=args.source_url,

                manual_version=args.manual_version,

                page_number=args.page_number,

                document_sha256=args.document_sha256,

                verified=args.verified

            )

        if args.command == "review-report":

            return run_review_report()

        if args.command == "export-approved":

            return run_export_approved(

                output_file=args.output,

                merge_into_database=args.merge_into_database

            )

        if args.command == "import-approved":

            return run_database_import()

        if args.command == "search":

            return run_database_search(

                brand=args.brand,

                series=args.series,

                model=args.model,

                parameter_code=args.code,

                keyword=args.keyword

            )

        if args.command == "stats":

            return run_database_statistics()

        if args.command == "check":

            return run_database_check()

        if args.command == "workflow":

            return run_workflow(
                candidate_file=args.file
            )

        parser.print_help()

        return 0

    except KeyboardInterrupt:

        print(
            "\n操作已由用户中断"
        )

        return 130

    except Exception as error:

        logger.exception(
            "主程序运行失败"
        )

        print(
            "\n[ERROR]",
            str(error)
        )

        return 1


# ============================================================
# 24. PROGRAM ENTRY
# ============================================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )
