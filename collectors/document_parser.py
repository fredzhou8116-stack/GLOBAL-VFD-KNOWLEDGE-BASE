# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# DOCUMENT PARSER V1.0
# PDF 文档解析器
# =============================================

import os
import re
import json
import hashlib
import argparse
import logging

from pathlib import Path
from datetime import datetime, timezone

import pdfplumber
from pypdf import PdfReader


# =============================================
# 1. 系统配置
# =============================================

VERSION = "V1.0"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_OUTPUT_DIR = (
    PROJECT_ROOT / "reports" / "parsed_documents"
)

MIN_TEXT_LENGTH = 30

MAX_TABLE_CELLS = 10000

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# =============================================
# 2. 基础工具
# =============================================

def get_file_sha256(file_path):
    """计算文件 SHA256。"""

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def clean_text(text):
    """清理 PDF 提取文本。"""

    if not text:
        return ""

    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def safe_filename(name):
    """生成安全文件名。"""

    name = re.sub(
        r'[\\/:*?"<>|]',
        "_",
        str(name)
    )

    return name.strip(" ._")


def get_document_metadata(pdf_path):
    """读取 PDF 基础信息。"""

    try:

        reader = PdfReader(str(pdf_path))

        metadata = reader.metadata or {}

        return {
            "title": str(
                metadata.get("/Title") or ""
            ),
            "author": str(
                metadata.get("/Author") or ""
            ),
            "subject": str(
                metadata.get("/Subject") or ""
            ),
            "creator": str(
                metadata.get("/Creator") or ""
            ),
            "producer": str(
                metadata.get("/Producer") or ""
            ),
            "creation_date": str(
                metadata.get("/CreationDate") or ""
            ),
            "modification_date": str(
                metadata.get("/ModDate") or ""
            )
        }

    except Exception as error:

        logger.warning(
            "读取 PDF 元数据失败：%s",
            error
        )

        return {}


# =============================================
# 3. PDF 文本解析
# =============================================

def extract_page_text(pdf_path):
    """
    使用 pdfplumber 提取 PDF 每页文本。

    如果某页提取失败，则尝试使用 pypdf。
    不执行 OCR。
    """

    pages = []

    fallback_reader = None

    try:

        fallback_reader = PdfReader(
            str(pdf_path)
        )

    except Exception as error:

        logger.warning(
            "pypdf 初始化失败：%s",
            error
        )

    try:

        with pdfplumber.open(str(pdf_path)) as pdf:

            for page_index, page in enumerate(
                pdf.pages,
                start=1
            ):

                text = ""

                try:

                    text = page.extract_text(
                        layout=True
                    ) or ""

                except Exception as error:

                    logger.warning(
                        "第 %s 页文本提取失败：%s",
                        page_index,
                        error
                    )

                text = clean_text(text)

                # 备用解析
                if (
                    len(text) < MIN_TEXT_LENGTH
                    and fallback_reader
                    and page_index <= len(
                        fallback_reader.pages
                    )
                ):

                    try:

                        fallback_text = (
                            fallback_reader
                            .pages[page_index - 1]
                            .extract_text() or ""
                        )

                        fallback_text = clean_text(
                            fallback_text
                        )

                        if len(fallback_text) > len(text):
                            text = fallback_text

                    except Exception as error:

                        logger.warning(
                            "第 %s 页备用解析失败：%s",
                            page_index,
                            error
                        )

                pages.append({
                    "page_number": page_index,
                    "text": text,
                    "text_length": len(text),
                    "extraction_status": (
                        "text_extracted"
                        if len(text) >= MIN_TEXT_LENGTH
                        else "needs_manual_review"
                    )
                })

    except Exception as error:

        raise RuntimeError(
            f"PDF 解析失败：{error}"
        )

    return pages


# =============================================
# 4. PDF 表格解析
# =============================================

def extract_page_tables(pdf_path):
    """
    尝试提取 PDF 表格。

    注意：
    PDF 表格识别结果不保证完全准确，
    参数表必须经过人工核对。
    """

    page_tables = []

    try:

        with pdfplumber.open(str(pdf_path)) as pdf:

            for page_index, page in enumerate(
                pdf.pages,
                start=1
            ):

                tables = []

                try:

                    extracted_tables = (
                        page.extract_tables() or []
                    )

                    for table_index, table in enumerate(
                        extracted_tables,
                        start=1
                    ):

                        if not table:
                            continue

                        cleaned_rows = []

                        cell_count = 0

                        for row in table:

                            cleaned_row = [
                                clean_text(str(cell or ""))
                                for cell in row
                            ]

                            if not any(cleaned_row):
                                continue

                            cell_count += len(cleaned_row)

                            if cell_count > MAX_TABLE_CELLS:
                                logger.warning(
                                    "第 %s 页表格过大，停止提取",
                                    page_index
                                )
                                break

                            cleaned_rows.append(
                                cleaned_row
                            )

                        if cleaned_rows:

                            tables.append({
                                "table_number": table_index,
                                "rows": cleaned_rows,
                                "row_count": len(
                                    cleaned_rows
                                )
                            })

                except Exception as error:

                    logger.warning(
                        "第 %s 页表格提取失败：%s",
                        page_index,
                        error
                    )

                if tables:

                    page_tables.append({
                        "page_number": page_index,
                        "tables": tables
                    })

    except Exception as error:

        logger.warning(
            "PDF 表格解析失败：%s",
            error
        )

    return page_tables


# =============================================
# 5. 文档质量检查
# =============================================

def assess_document_quality(pages):
    """评估 PDF 文本提取质量。"""

    if not pages:

        return {
            "document_status": "parse_failed",
            "needs_ocr": True,
            "needs_manual_review": True,
            "text_page_count": 0,
            "empty_page_count": 0,
            "quality_message": "没有成功提取页面"
        }

    text_pages = sum(
        1 for page in pages
        if page["text_length"] >= MIN_TEXT_LENGTH
    )

    empty_pages = len(pages) - text_pages

    average_length = round(
        sum(
            page["text_length"]
            for page in pages
        ) / len(pages),
        2
    )

    text_ratio = round(
        text_pages / len(pages),
        4
    )

    needs_ocr = (
        text_pages == 0
        or text_ratio < 0.5
    )

    needs_manual_review = (
        needs_ocr
        or empty_pages > 0
    )

    if text_pages == 0:

        status = "needs_ocr"

        message = (
            "未提取到有效文本，可能是扫描版 PDF。"
            "需要 OCR 或人工检查。"
        )

    elif needs_ocr:

        status = "partial_extraction"

        message = (
            "部分页面未提取到有效文本，"
            "需要检查扫描页或复杂排版。"
        )

    else:

        status = "parsed"

        message = (
            "文本提取完成，仍需核对关键参数和表格。"
        )

    return {
        "document_status": status,
        "needs_ocr": needs_ocr,
        "needs_manual_review": needs_manual_review,
        "text_page_count": text_pages,
        "empty_page_count": empty_pages,
        "average_text_length": average_length,
        "text_page_ratio": text_ratio,
        "quality_message": message
    }


# =============================================
# 6. PDF 完整解析
# =============================================

def parse_pdf(pdf_path, output_path=None):
    """
    解析单个 PDF 文件。

    输出：
    1. PDF 元数据
    2. 每页文本
    3. 每页表格
    4. 文档质量检查
    5. SHA256 文件校验值
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():

        raise FileNotFoundError(
            f"文件不存在：{pdf_path}"
        )

    if not pdf_path.is_file():

        raise ValueError(
            "指定路径不是文件"
        )

    if pdf_path.suffix.lower() != ".pdf":

        raise ValueError(
            "仅支持 PDF 文件"
        )

    logger.info(
        "开始解析：%s",
        pdf_path.name
    )

    file_size = pdf_path.stat().st_size

    if file_size == 0:

        raise ValueError(
            "PDF 文件为空"
        )

    file_hash = get_file_sha256(pdf_path)

    metadata = get_document_metadata(
        pdf_path
    )

    pages = extract_page_text(
        pdf_path
    )

    tables = extract_page_tables(
        pdf_path
    )

    quality = assess_document_quality(
        pages
    )

    result = {

        "parser_version": VERSION,

        "document_id": file_hash[:16],

        "file": {
            "file_name": pdf_path.name,
            "file_size": file_size,
            "file_sha256": file_hash,
            "file_extension": ".pdf"
        },

        "metadata": metadata,

        "statistics": {
            "page_count": len(pages),
            "table_page_count": len(tables),
            "total_text_length": sum(
                page["text_length"]
                for page in pages
            )
        },

        "quality": quality,

        "pages": pages,

        "tables": tables,

        "verification": {
            "official_source_verified": False,
            "model_verified": False,
            "manual_version_verified": False,
            "parameter_data_verified": False,
            "approved_for_database": False
        },

        "parsed_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "source_file": str(pdf_path)

    }

    if output_path is None:

        DEFAULT_OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        output_name = (
            safe_filename(pdf_path.stem)
            + "_"
            + file_hash[:8]
            + ".json"
        )

        output_path = (
            DEFAULT_OUTPUT_DIR / output_name
        )

    else:

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=2
        )

    logger.info(
        "解析完成：%s",
        output_path
    )

    logger.info(
        "页面数量：%s",
        len(pages)
    )

    logger.info(
        "表格页面数量：%s",
        len(tables)
    )

    logger.info(
        "文档状态：%s",
        quality["document_status"]
    )

    return result


# =============================================
# 7. 批量解析
# =============================================

def parse_directory(input_dir, output_dir=None):
    """批量解析目录中的 PDF 文件。"""

    input_dir = Path(input_dir)

    if not input_dir.exists():

        raise FileNotFoundError(
            f"目录不存在：{input_dir}"
        )

    pdf_files = sorted(
        input_dir.rglob("*.pdf")
    )

    results = []

    logger.info(
        "发现 PDF 文件：%s 个",
        len(pdf_files)
    )

    for pdf_file in pdf_files:

        try:

            if output_dir:

                output_dir = Path(output_dir)

                output_path = (
                    output_dir
                    / (
                        safe_filename(pdf_file.stem)
                        + "_"
                        + get_file_sha256(pdf_file)[:8]
                        + ".json"
                    )
                )

            else:

                output_path = None

            result = parse_pdf(
                pdf_file,
                output_path
            )

            results.append({
                "file": str(pdf_file),
                "status": result["quality"][
                    "document_status"
                ],
                "success": True
            })

        except Exception as error:

            logger.error(
                "解析失败 %s：%s",
                pdf_file.name,
                error
            )

            results.append({
                "file": str(pdf_file),
                "status": "parse_failed",
                "success": False,
                "error": str(error)
            })

    return results


# =============================================
# 8. 命令行入口
# =============================================

def main():

    parser = argparse.ArgumentParser(
        description="GLOBAL VFD PDF Document Parser"
    )

    parser.add_argument(
        "input",
        nargs="?",
        help="PDF 文件或 PDF 文件目录"
    )

    parser.add_argument(
        "--output",
        help="指定 JSON 输出路径或目录"
    )

    args = parser.parse_args()

    if not args.input:

        print("=" * 45)
        print("GLOBAL VFD KNOWLEDGE BASE")
        print("DOCUMENT PARSER V1.0")
        print("=" * 45)
        print("PDF 文档解析器已准备就绪。")
        print("等待指定 PDF 文件或目录。")

        return

    input_path = Path(args.input)

    if input_path.is_file():

        parse_pdf(
            input_path,
            args.output
        )

    elif input_path.is_dir():

        parse_directory(
            input_path,
            args.output
        )

    else:

        raise FileNotFoundError(
            f"输入路径不存在：{input_path}"
        )


if __name__ == "__main__":

    main()
