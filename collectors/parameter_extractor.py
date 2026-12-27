# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# PARAMETER EXTRACTOR V1.3
# 变频器参数智能提取器
# =============================================

import re
import json
import hashlib
import argparse
import logging

from pathlib import Path
from datetime import datetime, timezone


# =============================================
# 1. 系统配置
# =============================================

VERSION = "V1.2"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_OUTPUT_DIR = (
    PROJECT_ROOT / "reports" / "extracted_parameters"
)

MIN_PARAMETER_CONFIDENCE = 0.50

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# =============================================
# 2. 参数编号识别规则
# =============================================

PARAMETER_PATTERNS = [

    re.compile(
        r"(?<![A-Za-z0-9])"
        r"P\d{1,3}[.-]\d{1,3}"
        r"(?![A-Za-z0-9])",
        re.IGNORECASE
    ),

    re.compile(
        r"(?<![A-Za-z0-9])"
        r"F\d{1,3}[.-]\d{1,3}"
        r"(?![A-Za-z0-9])",
        re.IGNORECASE
    ),

    re.compile(
        r"(?<![A-Za-z0-9])"
        r"H\d{1,3}[.-]\d{1,3}"
        r"(?![A-Za-z0-9])",
        re.IGNORECASE
    ),

    re.compile(
        r"(?<![A-Za-z0-9])"
        r"Pr\.?\s*\d{1,3}[.-]\d{1,3}"
        r"(?![A-Za-z0-9])",
        re.IGNORECASE
    ),

    re.compile(
        r"(?<![A-Za-z0-9])"
        r"A\d{3,4}"
        r"(?![A-Za-z0-9])",
        re.IGNORECASE
    ),

    re.compile(
        r"(?<![A-Za-z0-9])"
        r"C\d{3,4}"
        r"(?![A-Za-z0-9])",
        re.IGNORECASE
    )
]


# =============================================
# 3. 参数字段识别规则
# =============================================

FIELD_PATTERNS = {

    "range": [
        r"设定范围",
        r"参数范围",
        r"取值范围",
        r"范围",
        r"Setting Range",
        r"Range"
    ],

    "default_value": [
        r"出厂值",
        r"出厂设定",
        r"默认值",
        r"缺省值",
        r"初始值",
        r"Factory Default",
        r"Default Value",
        r"Default"
    ],

    "unit": [
        r"单位",
        r"Unit"
    ],

    "description": [
        r"功能说明",
        r"参数说明",
        r"功能",
        r"说明",
        r"Description",
        r"Function"
    ]
}


# =============================================
# 4. 基础文本处理
# =============================================

def clean_text(text):
    """清理文本。"""

    if text is None:
        return ""

    text = str(text)

    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()


def normalize_parameter_code(code):
    """规范参数编号格式。"""

    code = clean_text(code)

    code = re.sub(
        r"\s+",
        "",
        code
    )

    return code.upper()


def generate_parameter_id(
    brand,
    series,
    model,
    parameter_code,
    document_hash
):
    """生成绑定品牌、型号和文档的参数ID。"""

    raw = "|".join([
        str(brand or ""),
        str(series or ""),
        str(model or ""),
        str(parameter_code or ""),
        str(document_hash or "")
    ])

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()[:20]


# =============================================
# 5. 参数编号识别
# =============================================

def find_parameter_codes(text):
    """从文本中查找参数编号。"""

    text = clean_text(text)

    results = []

    for pattern in PARAMETER_PATTERNS:

        for match in pattern.finditer(text):

            code = normalize_parameter_code(
                match.group(0)
            )

            results.append({
                "code": code,
                "start": match.start(),
                "end": match.end()
            })

    unique = {}

    for item in results:

        key = (
            item["start"],
            item["end"],
            item["code"]
        )

        unique[key] = item

    return sorted(
        unique.values(),
        key=lambda item: item["start"]
    )


# =============================================
# 6. 参数字段提取
# =============================================

def extract_labeled_value(text, patterns):
    """提取带有明确标签的字段。"""

    for pattern in patterns:

        regex = re.compile(
            r"(?:"
            + pattern
            + r")\s*[:：]?\s*"
            r"([^\n；;]{1,100})",
            re.IGNORECASE
        )

        match = regex.search(text)

        if match:

            value = clean_text(
                match.group(1)
            )

            value = value.strip(
                " ,，:：;；"
            )

            if value:
                return value

    return None


def extract_range(text):
    """提取参数设定范围。"""

    patterns = [

        r"(?:设定范围|参数范围|取值范围|范围|Range)"
        r"\s*[:：]?\s*"
        r"([^\n；;]{1,80})",

        r"-?\d+(?:\.\d+)?"
        r"\s*(?:~|～|至|到)"
        r"\s*-?\d+(?:\.\d+)?"
        r"\s*[A-Za-z%℃°]*"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            return clean_text(
                match.group(0)
            )

    return extract_labeled_value(
        text,
        FIELD_PATTERNS["range"]
    )




def _collect_code_specific_ranges(tables):
    """跨表格/跨页收集明确绑定到参数代码的设定范围。"""
    code_ranges = {}
    range_pattern = re.compile(
        r"(?P<code>P\\d{1,3}[.-]\\d{1,3})\\s*"
        r"(?:参数)?设定范围\\s*[:：]\\s*"
        r"(?P<value>[^\\n；;]{1,100})",
        re.IGNORECASE
    )

    for page_item in tables:
        for table in page_item.get("tables", []):
            for row in table.get("rows", []):
                for cell in row:
                    text = clean_text(cell)
                    for match in range_pattern.finditer(text):
                        code = normalize_parameter_code(match.group("code"))
                        value = clean_text(match.group("value")).strip(" ,，:：;；")
                        if value:
                            # 同一代码出现多次时保留首个明确范围，冲突交由人工复核。
                            code_ranges.setdefault(code, "设定范围：" + value)

    return code_ranges


def extract_default_value(text):
    """提取出厂默认值。"""

    return extract_labeled_value(
        text,
        FIELD_PATTERNS["default_value"]
    )


def extract_unit(text):
    """提取参数单位。"""

    return extract_labeled_value(
        text,
        FIELD_PATTERNS["unit"]
    )


def extract_description(text, parameter_code):
    """提取参数名称或功能描述。"""

    lines = [
        clean_text(line)
        for line in text.splitlines()
        if clean_text(line)
    ]

    for index, line in enumerate(lines):

        if parameter_code.upper() not in line.upper():
            continue

        cleaned = re.sub(
            re.escape(parameter_code),
            "",
            line,
            flags=re.IGNORECASE
        ).strip(" :：|｜-—")

        if len(cleaned) >= 2:
            return cleaned[:200]

        if index + 1 < len(lines):

            next_line = lines[index + 1]

            if (
                len(next_line) >= 2
                and not find_parameter_codes(next_line)
            ):
                return next_line[:200]

    return None


# =============================================
# 7. 置信度计算
# =============================================

def calculate_confidence(
    parameter_code,
    description,
    parameter_range,
    default_value
):
    """计算提取完整度，不代表参数正确性。"""

    score = 0.50

    if parameter_code:
        score += 0.10

    if description:
        score += 0.20

    if parameter_range:
        score += 0.10

    if default_value:
        score += 0.10

    return round(
        min(score, 1.0),
        2
    )


# =============================================
# 8. 正文参数提取
# =============================================

def extract_parameter_candidates(
    text,
    page_number,
    document_hash,
    brand=None,
    series=None,
    model=None
):
    """从正文中提取参数候选记录。"""

    text = clean_text(text)

    matches = find_parameter_codes(text)

    results = []

    for match in matches:

        code = match["code"]

        start = max(
            0,
            match["start"] - 180
        )

        end = min(
            len(text),
            match["end"] + 500
        )

        context = text[start:end]

        description = extract_description(
            context,
            code
        )

        parameter_range = extract_range(
            context
        )

        default_value = extract_default_value(
            context
        )

        unit = extract_unit(context)

        confidence = calculate_confidence(
            code,
            description,
            parameter_range,
            default_value
        )

        parameter_id = generate_parameter_id(
            brand,
            series,
            model,
            code,
            document_hash
        )

        results.append({

            "parameter_id": parameter_id,

            "parameter_code": code,

            "parameter_name": description,

            "parameter_range": parameter_range,

            "default_value": default_value,

            "unit": unit,

            "description": description,

            "brand": brand,

            "series": series,

            "model": model,

            "source": {
                "document_sha256": document_hash,
                "page_number": page_number,
                "context": context
            },

            "extraction": {
                "method": "rule_based",
                "confidence": confidence,
                "needs_manual_review": True,
                "approved": False
            }

        })

    return results


# =============================================
# 9. 表格参数提取
# =============================================

def _detect_table_columns(rows):
    """根据表头语义识别列位置。"""
    aliases = {
        "code": ("功能码", "参数编号", "参数代码", "功能代码", "parameter code", "code"),
        "name": ("功能名称", "参数名称", "功能名", "名称", "parameter name", "name"),
        "range": ("设定范围", "参数范围", "取值范围", "setting range", "range"),
        "default": ("缺省值", "出厂值", "出厂设定", "默认值", "缺省值", "factory default", "default"),
        "unit": ("单位", "unit"),
        "description": ("功能说明", "参数说明", "参数详细说明", "详细说明", "说明", "description", "function")
    }
    for row_index, row in enumerate(rows[:6]):
        normalized = [clean_text(cell).casefold() for cell in row]
        mapping = {}
        for field, words in aliases.items():
            for index, cell in enumerate(normalized):
                if any(word.casefold() in cell for word in words):
                    mapping[field] = index
                    break
        if "code" in mapping and "name" in mapping:
            return row_index, mapping
    return None, {}


def extract_table_candidates(
    tables,
    document_hash,
    brand=None,
    series=None,
    model=None
):
    """只接受功能码列中的代码；合并相邻续行，避免把说明文字中的引用误提为参数。"""
    results = []
    code_specific_ranges = _collect_code_specific_ranges(tables)

    for page_item in tables:
        page_number = page_item.get("page_number")
        for table in page_item.get("tables", []):
            rows = table.get("rows", [])
            header_index, columns = _detect_table_columns(rows)
            code_col = columns.get("code", 0)
            name_col = columns.get("name", 1)
            detail_col = columns.get("description", 2)
            range_col = columns.get("range")
            default_col = columns.get("default", 3)
            unit_col = columns.get("unit")

            # 仅在功能码列/首列寻找代码，正文中提及的 Pxx.xx 不构成新记录。
            parameter_rows = []
            for row_index, row in enumerate(rows):
                if header_index is not None and row_index <= header_index:
                    continue
                cells = [clean_text(cell) for cell in row]
                if code_col >= len(cells):
                    continue
                codes = find_parameter_codes(cells[code_col])
                if not codes:
                    continue
                for match in codes:
                    parameter_rows.append((row_index, match["code"], cells))

            for position, (row_index, code, cells) in enumerate(parameter_rows):
                next_parameter_row = (
                    parameter_rows[position + 1][0]
                    if position + 1 < len(parameter_rows)
                    else len(rows)
                )

                def get_cell(row_values, column):
                    if column is None or column >= len(row_values):
                        return ""
                    return clean_text(row_values[column])

                # 名称可能被拆在代码行之前的相邻续行中。
                name_parts = []
                if name_col < len(cells):
                    own_name = get_cell(cells, name_col)
                    if own_name:
                        name_parts.append(own_name)
                if not name_parts:
                    # GD200A等手册会把名称拆成“代码前缀 + 代码行 + 代码后缀”。
                    # 只取代码行紧邻的上一行，不能跨过上一参数的名称尾片段向前回溯，
                    # 否则 P02.02 会错误拼入 P02.01 的“功率”等尾字。
                    prior_index = row_index - 1
                    if prior_index > (header_index if header_index is not None else -1):
                        prior = [clean_text(x) for x in rows[prior_index]]
                        prior_code = get_cell(prior, code_col)
                        fragment = get_cell(prior, name_col)
                        if not find_parameter_codes(prior_code) and fragment:
                            name_parts.append(fragment)
                # 部分手册会把名称最后一两个字放在代码行之后的续行。
                if name_parts:
                    for following_index in range(row_index + 1, min(next_parameter_row, row_index + 3)):
                        following = [clean_text(x) for x in rows[following_index]]
                        fragment = get_cell(following, name_col)
                        if fragment:
                            if len(fragment) <= 4:
                                name_parts.append(fragment)
                            break
                name = "".join(name_parts).strip() or None

                # 说明通常跨多行；保留合并上下文，并从中提取明确标注的范围。
                detail_parts = []
                for detail_index in range(row_index, min(next_parameter_row, row_index + 12)):
                    detail_row = [clean_text(x) for x in rows[detail_index]]
                    # A substantial name-cell fragment before the next code
                    # usually belongs to the next parameter, not this description.
                    # Short fragments (<=4 chars) can complete a split current name.
                    if detail_index > row_index:
                        continuation_code = get_cell(detail_row, code_col)
                        continuation_name = get_cell(detail_row, name_col)
                        if (
                            not continuation_code
                            and continuation_name
                            and len(continuation_name.strip()) > 4
                        ):
                            break
                    detail = get_cell(detail_row, detail_col)
                    if detail:
                        detail_parts.append(detail)
                detail_text = clean_text("\n".join(detail_parts)) or None

                explicit_range = None
                if range_col is not None:
                    explicit_range = get_cell(cells, range_col) or None
                parameter_range = explicit_range or code_specific_ranges.get(code)
                # 若说明区含其他参数代码，不能把其中任意范围误配给当前参数。
                if (
                    parameter_range is None
                    and detail_text
                    and not find_parameter_codes(detail_text)
                ):
                    parameter_range = extract_range(detail_text)

                default_value = get_cell(cells, default_col) or None
                unit = get_cell(cells, unit_col) or None
                description = detail_text or name

                confidence = calculate_confidence(
                    code, name, parameter_range, default_value
                )
                if header_index is None:
                    confidence = min(confidence, 0.65)

                parameter_id = generate_parameter_id(
                    brand, series, model, code, document_hash
                )
                context_rows = [
                    [clean_text(x) for x in rows[i]]
                    for i in range(row_index, min(next_parameter_row, row_index + 12))
                ]

                results.append({
                    "parameter_id": parameter_id,
                    "parameter_code": code,
                    "parameter_name": name,
                    "parameter_range": parameter_range,
                    "default_value": default_value,
                    "unit": unit,
                    "description": description,
                    "brand": brand,
                    "series": series,
                    "model": model,
                    "source": {
                        "document_sha256": document_hash,
                        "page_number": page_number,
                        "table_number": table.get("table_number"),
                        "row_number": row_index + 1,
                        "raw_row": cells,
                        "context_rows": context_rows,
                        "header_row_number": header_index + 1 if header_index is not None else None,
                        "column_mapping": columns
                    },
                    "extraction": {
                        "method": "table_header_mapped" if header_index is not None else "table_fallback_unmapped",
                        "confidence": confidence,
                        "needs_manual_review": True,
                        "approved": False
                    }
                })

    return results

# =============================================
# 10. 重复候选处理
# =============================================

def deduplicate_candidates(candidates):
    """仅对同品牌、同型号、同文档的重复候选去重。"""

    unique = {}

    for item in candidates:

        source = item.get(
            "source",
            {}
        )

        key = (
            item.get("brand"),
            item.get("series"),
            item.get("model"),
            item.get("parameter_code"),
            source.get("document_sha256"),
            source.get("page_number"),
            source.get("table_number")
        )

        if key not in unique:

            unique[key] = item

        else:

            old_score = unique[key].get(
                "extraction", {}
            ).get("confidence", 0)

            new_score = item.get(
                "extraction", {}
            ).get("confidence", 0)

            if new_score > old_score:
                unique[key] = item

    return list(unique.values())


# =============================================
# 11. JSON 文档读取与提取
# =============================================

def extract_from_parsed_document(
    input_path,
    output_path=None,
    brand=None,
    series=None,
    model=None
):
    """读取 document_parser 输出的 JSON 并提取参数。"""

    input_path = Path(input_path)

    if not input_path.exists():

        raise FileNotFoundError(
            f"解析文件不存在：{input_path}"
        )

    with open(
        input_path,
        "r",
        encoding="utf-8"
    ) as file:

        document = json.load(file)

    if not isinstance(document, dict):

        raise ValueError(
            "输入 JSON 顶层必须是对象"
        )

    file_info = document.get(
        "file",
        {}
    )

    document_hash = file_info.get(
        "file_sha256"
    )

    if not document_hash:

        raise ValueError(
            "缺少 file.file_sha256，"
            "请先使用 document_parser.py 解析 PDF"
        )

    pages = document.get("pages", [])
    tables = document.get("tables", [])

    if not isinstance(pages, list):
        raise ValueError("pages 必须是列表")

    if not isinstance(tables, list):
        raise ValueError("tables 必须是列表")

    # 正文中出现的参数代码仅作为“引用线索”，不能直接当作参数表记录。
    parameter_mentions = []

    for page in pages:
        page_number = page.get("page_number")
        page_text = page.get("text", "")
        if not isinstance(page_text, str):
            continue
        parameter_mentions.extend(
            extract_parameter_candidates(
                text=page_text,
                page_number=page_number,
                document_hash=document_hash,
                brand=brand,
                series=series,
                model=model
            )
        )

    table_candidates = extract_table_candidates(
        tables=tables,
        document_hash=document_hash,
        brand=brand,
        series=series,
        model=model
    )

    # 只有成功识别参数表表头及列映射的记录进入候选审核清单。
    # 无法识别表头的表格记录单独隔离，防止正文/错列内容混入。
    candidates = [
        item for item in table_candidates
        if item.get("extraction", {}).get("method") == "table_header_mapped"
    ]
    quarantined_table_candidates = [
        item for item in table_candidates
        if item.get("extraction", {}).get("method") != "table_header_mapped"
    ]

    candidates = deduplicate_candidates(candidates)
    quarantined_table_candidates = deduplicate_candidates(quarantined_table_candidates)
    parameter_mentions = deduplicate_candidates(parameter_mentions)

    result = {

        "extractor_version": VERSION,

        "document_id": document.get(
            "document_id"
        ),

        "source_document": {
            "file_name": file_info.get(
                "file_name"
            ),
            "file_sha256": document_hash
        },

        "device": {
            "brand": brand,
            "series": series,
            "model": model
        },

        "statistics": {
            "candidate_count": len(candidates),
            "parameter_mention_count": len(parameter_mentions),
            "quarantined_table_candidate_count": len(quarantined_table_candidates),
            "table_page_count": len(tables),
            "text_page_count": len(pages)
        },

        "parameters": candidates,
        "parameter_mentions": parameter_mentions,
        "quarantined_table_candidates": quarantined_table_candidates,

        "quality_control": {
            "automatic_approval": False,
            "manual_verification_required": True,
            "database_import_allowed": False,
            "candidate_source_policy": "table_header_mapped_only",
            "body_parameter_codes_are_references_only": True
        },

        "extracted_at": datetime.now(
            timezone.utc
        ).isoformat()

    }

    if output_path is None:

        DEFAULT_OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path = (
            DEFAULT_OUTPUT_DIR
            / (
                input_path.stem
                + "_parameters.json"
            )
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
        "参数提取完成：%s",
        output_path
    )

    logger.info(
        "参数候选数量：%s",
        len(candidates)
    )

    return result


# =============================================
# 12. 命令行入口
# =============================================

def main():

    parser = argparse.ArgumentParser(
        description="GLOBAL VFD Parameter Extractor"
    )

    parser.add_argument(
        "input",
        nargs="?",
        help="document_parser 生成的 JSON 文件"
    )

    parser.add_argument(
        "--output",
        help="指定输出 JSON 文件"
    )

    parser.add_argument(
        "--brand",
        help="品牌代码，例如 INVT、ABB"
    )

    parser.add_argument(
        "--series",
        help="变频器系列"
    )

    parser.add_argument(
        "--model",
        help="具体型号"
    )

    args = parser.parse_args()

    if not args.input:

        print("=" * 45)
        print("GLOBAL VFD KNOWLEDGE BASE")
        print("PARAMETER EXTRACTOR V1.3")
        print("=" * 45)
        print("参数提取器已准备就绪。")
        print("等待 document_parser 输出的 JSON 文件。")

        return

    result = extract_from_parsed_document(
        input_path=args.input,
        output_path=args.output,
        brand=args.brand,
        series=args.series,
        model=args.model
    )

    print(
        "参数候选数量：",
        result["statistics"]["candidate_count"]
    )


if __name__ == "__main__":

    main()
