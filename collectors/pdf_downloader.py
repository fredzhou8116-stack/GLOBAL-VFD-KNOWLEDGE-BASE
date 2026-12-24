
# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# PDF DOWNLOADER V1.3
# 官方变频器 PDF 资料下载器
# =============================================

import hashlib
import json
import re
import time
import urllib.parse
import urllib.robotparser

from datetime import datetime, timezone
from pathlib import Path

import requests

from bs4 import BeautifulSoup

from collectors.official_sources import (
    OFFICIAL_SOURCES,
    MODEL_SOURCES,
    COLLECTION_RULES,
    OFFICIAL_DOMAIN_ALLOWLIST,
    create_collection_task,
    validate_sources,
    is_official_domain,
    is_valid_http_url
)


# V1.2 更新：
# 1. robots.txt 检查支持自定义 User-Agent，网络/响应异常时默认拒绝。
# 2. robots.txt 重定向必须保持原协议和主机，避免跨域跳转。
# 3. 文件名冲突时逐级使用短 SHA256、完整 SHA256 和序号，避免覆盖。
# 4. 保留原有官方域名、型号匹配、大小限制、SHA256 和人工审核机制。

# V1.3 更新：
# 1. 优先使用 MODEL_SOURCES 中登记的具体型号 PDF source_url。
# 2. 支持按 source_id、document_language、document_version 精确选择手册。
# 3. 未指定版本时，优先选择版本较新且中文优先的登记资料。
# 4. 已登记直链下载失败时不回退到其他未经指定的链接。
# 5. 下载清单记录 source_id、语言、登记版本和标题，仍必须人工核验。
# 6. 没有登记型号直链时，保留 V1.2 官方下载中心发现流程。


# =============================================
# 1. 项目路径与参数
# =============================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.3"

ROOT_DIR = Path(__file__).resolve().parent.parent

MANUALS_DIR = ROOT_DIR / "manuals"
REPORTS_DIR = ROOT_DIR / "reports"

MANIFEST_FILE = MANUALS_DIR / "manifest.json"

DOWNLOAD_REPORT_FILE = (
    REPORTS_DIR / "download_report.json"
)

USER_AGENT = (
    "GLOBAL-VFD-KNOWLEDGE-BASE/1.3 "
    "(public technical documentation collector)"
)

REQUEST_TIMEOUT = 30

MAX_FILE_SIZE = 100 * 1024 * 1024

REQUEST_INTERVAL = 2

MAX_RETRIES = 3

ALLOWED_EXTENSIONS = {".pdf"}

CHUNK_SIZE = 64 * 1024

MANIFEST_VERSION = "V1.3"


# =============================================
# 2. HTTP 请求会话
# =============================================

SESSION = requests.Session()

SESSION.headers.update({

    "User-Agent": USER_AGENT,

    "Accept": "text/html,application/pdf,*/*"

})


# =============================================
# 3. 时间工具
# =============================================

def current_time():

    return datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%dT%H:%M:%SZ")


# =============================================
# 4. 创建目录
# =============================================

def ensure_directories():

    MANUALS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


# =============================================
# 5. 文件名清理
# =============================================

def safe_filename(name):

    name = str(name).strip()

    name = re.sub(
        r'[\\/:*?"<>|]+',
        "_",
        name
    )

    name = re.sub(
        r"\s+",
        "_",
        name
    )

    name = name.strip("._ ")

    return name[:150] or "unknown"


# =============================================
# 6. SHA256 文件校验
# =============================================

def calculate_sha256(file_path):

    digest = hashlib.sha256()

    with open(file_path, "rb") as f:

        for chunk in iter(
            lambda: f.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest()


# =============================================
# 7. URL 域名检查
# =============================================

def get_trusted_domains(brand_code):

    brand_code = str(
        brand_code
    ).upper().strip()

    source = OFFICIAL_SOURCES.get(
        brand_code
    )

    if not source:
        return []

    official_website = source.get(
        "official_website"
    )

    if not is_valid_http_url(official_website):
        return []

    parsed = urllib.parse.urlparse(
        official_website
    )

    domains = []

    if parsed.hostname:

        domains.append(
            parsed.hostname.lower()
        )

    for domain in OFFICIAL_DOMAIN_ALLOWLIST.get(
        brand_code,
        []
    ):

        if isinstance(domain, str):

            domain = domain.lower().strip()

            if domain and domain not in domains:
                domains.append(domain)

    return domains


def is_trusted_brand_url(url, brand_code):

    source = OFFICIAL_SOURCES.get(
        str(brand_code).upper().strip()
    )

    if not source:
        return False

    return is_official_domain(
        url,
        source.get("official_website"),
        OFFICIAL_DOMAIN_ALLOWLIST.get(
            str(brand_code).upper().strip(),
            []
        )
    )


# =============================================
# 8. 读取下载清单
# =============================================

def load_manifest():

    if not MANIFEST_FILE.exists():

        return {

            "version": MANIFEST_VERSION,

            "last_updated": None,

            "total": 0,

            "records": []

        }

    try:

        with open(
            MANIFEST_FILE,
            "r",
            encoding="utf-8"
        ) as f:

            data = json.load(f)

        if not isinstance(data, dict):

            raise ValueError(
                "Manifest 根节点必须是对象"
            )

        if not isinstance(
            data.get("records"),
            list
        ):

            raise ValueError(
                "Manifest records 必须是数组"
            )

        for record in data["records"]:

            if not isinstance(record, dict):

                raise ValueError(
                    "Manifest 中的记录必须是对象"
                )

        data.setdefault(
            "version",
            "V1.0"
        )

        data.setdefault(
            "last_updated",
            None
        )

        data["total"] = len(
            data["records"]
        )

        return data

    except Exception as e:

        raise RuntimeError(
            f"下载清单读取失败: {e}"
        )


# =============================================
# 9. 保存下载清单
# =============================================

def save_manifest(manifest):

    if not isinstance(manifest, dict):

        raise ValueError(
            "Manifest 必须是字典"
        )

    if not isinstance(
        manifest.get("records"),
        list
    ):

        raise ValueError(
            "Manifest records 必须是数组"
        )

    manifest["version"] = MANIFEST_VERSION

    manifest["last_updated"] = current_time()

    manifest["total"] = len(
        manifest["records"]
    )

    MANIFEST_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_file = MANIFEST_FILE.with_suffix(
        ".tmp"
    )

    with open(
        temp_file,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            manifest,
            f,
            ensure_ascii=False,
            indent=2
        )

    temp_file.replace(
        MANIFEST_FILE
    )


# =============================================
# 10. 检查 robots.txt
# =============================================

ROBOTS_CACHE = {}


def check_robots_permission(url, user_agent=USER_AGENT):
    """检查 robots.txt 是否允许访问；无法确认权限时默认拒绝。"""

    if not is_valid_http_url(url):
        return False

    if not isinstance(user_agent, str) or not user_agent.strip():
        return False

    parsed = urllib.parse.urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    if robots_url not in ROBOTS_CACHE:
        parser = urllib.robotparser.RobotFileParser()
        parser.set_url(robots_url)

        try:
            response = SESSION.get(
                robots_url,
                timeout=REQUEST_TIMEOUT,
                allow_redirects=True
            )

            final_url = getattr(response, "url", robots_url)
            final_parsed = urllib.parse.urlparse(final_url)
            final_host = final_parsed.hostname
            original_host = parsed.hostname

            # robots.txt 不允许通过跨域重定向绕过来源域名限制。
            if (
                not final_host
                or not original_host
                or final_host.lower() != original_host.lower()
                or final_parsed.scheme != parsed.scheme
            ):
                return False

            if response.status_code in (401, 403):
                return False
            elif response.status_code == 404:
                # 服务器明确返回不存在，按无 robots 规则处理。
                parser.parse([])
            elif response.status_code == 200:
                parser.parse(response.text.splitlines())
            else:
                # 无法确认访问规则时，不自动采集。
                return False

        except requests.RequestException:
            return False
        except (AttributeError, TypeError, ValueError):
            return False

        ROBOTS_CACHE[robots_url] = parser

    parser = ROBOTS_CACHE[robots_url]
    return parser.can_fetch(user_agent, url)


# =============================================
# 11. 下载链接安全检查
# =============================================

def validate_download_url(
    url,
    page_url,
    brand_code=None
):

    if not is_valid_http_url(url):
        return False

    if not is_valid_http_url(page_url):
        return False

    parsed = urllib.parse.urlparse(url)

    page_parsed = urllib.parse.urlparse(
        page_url
    )

    if parsed.scheme != "https":
        return False

    if page_parsed.scheme != "https":
        return False

    if parsed.username or parsed.password:
        return False

    if page_parsed.username or page_parsed.password:
        return False

    if not parsed.hostname or not page_parsed.hostname:
        return False

    try:

        if parsed.port not in (None, 443):
            return False

        if page_parsed.port not in (None, 443):
            return False

    except ValueError:

        return False

    # 未指定品牌时，继续采用原来的同主机限制
    if brand_code is None:

        return (
            parsed.hostname.lower()
            == page_parsed.hostname.lower()
        )

    # 指定品牌时，必须同时属于该品牌的官方域名范围
    if not is_trusted_brand_url(
        page_url,
        brand_code
    ):

        return False

    if not is_trusted_brand_url(
        url,
        brand_code
    ):

        return False

    return True


# =============================================
# 12. 获取网页中的 PDF 链接
# =============================================

def discover_pdf_links(brand_code):

    brand_code = str(
        brand_code
    ).upper().strip()

    source = OFFICIAL_SOURCES.get(
        brand_code
    )

    if not source:
        return []

    page_url = source.get(
        "download_url"
    )

    print(
        f"\n检查官方资料入口: {brand_code}"
    )

    if not is_trusted_brand_url(
        page_url,
        brand_code
    ):

        print(
            "[SKIP] 资料入口不属于登记的官方域名"
        )

        return []

    if not check_robots_permission(page_url):

        print(
            "[SKIP] 无法确认 robots.txt 允许访问"
        )

        return []

    try:

        response = SESSION.get(
            page_url,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True
        )

        response.raise_for_status()

        final_url = response.url

        if not is_trusted_brand_url(
            final_url,
            brand_code
        ):

            print(
                "[SKIP] 网页重定向到非登记官方域名"
            )

            return []

        soup = BeautifulSoup(
            response.text,
            "lxml"
        )

        links = []

        for tag in soup.find_all(
            "a",
            href=True
        ):

            href = urllib.parse.urljoin(
                final_url,
                tag["href"]
            )

            parsed = urllib.parse.urlparse(
                href
            )

            if not parsed.path.lower().endswith(".pdf"):
                continue

            if not validate_download_url(
                href,
                final_url,
                brand_code
            ):

                continue

            links.append({

                "url": href,

                "title": tag.get_text(
                    " ",
                    strip=True
                )

            })

        unique = {}

        for item in links:

            unique[item["url"]] = item

        return list(
            unique.values()
        )

    except requests.RequestException as e:

        print(
            f"[ERROR] 网页访问失败: {e}"
        )

        return []

    except Exception as e:

        print(
            f"[ERROR] PDF链接解析失败: {e}"
        )

        return []


# =============================================
# 13. PDF 文件格式检查
# =============================================

def is_valid_pdf(file_path):

    try:

        with open(
            file_path,
            "rb"
        ) as f:

            header = f.read(1024)

        return b"%PDF-" in header

    except Exception:

        return False


# =============================================
# 14. 获取文件版本信息
# =============================================

def extract_document_version(filename):

    patterns = [

        r"V\d+(?:\.\d+)+",

        r"Rev\.?\s*[A-Z0-9]+",

        r"Version[_\s-]*[A-Z0-9.]+",

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            filename,
            re.IGNORECASE
        )

        if match:

            return match.group(0)

    return "unknown"


# =============================================
# 15. 检查重复文件
# =============================================

def is_duplicate(manifest, sha256):

    if not isinstance(manifest, dict):
        return None

    records = manifest.get(
        "records",
        []
    )

    if not isinstance(records, list):
        return None

    for record in records:

        if not isinstance(record, dict):
            continue

        if record.get("sha256") == sha256:

            return record

    return None


# =============================================
# 16. 获取型号匹配关键词
# =============================================

def get_model_keywords(
    brand_code,
    model_name
):

    if not model_name:
        return []

    brand_code = str(
        brand_code
    ).upper().strip()

    model_name = str(
        model_name
    ).strip()

    keywords = []

    for source in MODEL_SOURCES.values():

        if (
            source.get("brand_code") == brand_code
            and source.get("model_name", "").lower()
            == model_name.lower()
        ):

            keywords.extend(
                source.get(
                    "model_keywords",
                    []
                )
            )

    if not keywords:
        keywords.append(model_name)

    result = []

    for keyword in keywords:

        if not isinstance(keyword, str):
            continue

        keyword = keyword.strip()

        if keyword and keyword.lower() not in [
            x.lower() for x in result
        ]:

            result.append(keyword)

    return result


# =============================================
# 17. 检查 PDF 是否匹配具体型号
# =============================================

def matches_model(
    item,
    brand_code,
    model_name
):

    if not model_name:
        return False

    if not isinstance(item, dict):
        return False

    keywords = get_model_keywords(
        brand_code,
        model_name
    )

    if not keywords:
        return False

    text = " ".join([

        str(item.get("title", "")),

        str(item.get("url", ""))

    ]).lower()

    return any(
        keyword.lower() in text
        for keyword in keywords
    )




# =============================================
# 17A. 获取登记的具体型号资料
# =============================================

def get_registered_model_sources(
    brand_code,
    model_name,
    document_language=None,
    document_version=None,
    source_id=None
):
    """从 MODEL_SOURCES 读取指定品牌/型号的登记资料。"""

    brand_code = str(brand_code or "").upper().strip()
    model_name = str(model_name or "").strip()

    if not brand_code or not model_name:
        return []

    matches = []

    for key, item in MODEL_SOURCES.items():
        if not isinstance(item, dict):
            continue

        if str(item.get("brand_code", "")).upper().strip() != brand_code:
            continue

        if str(item.get("model_name", "")).strip().lower() != model_name.lower():
            continue

        if source_id and str(key) != str(source_id):
            continue

        if document_language:
            if str(item.get("document_language", "")).strip().lower() != str(document_language).strip().lower():
                continue

        if document_version:
            if str(item.get("document_version", "")).strip().upper() != str(document_version).strip().upper():
                continue

        matches.append((key, item))

    def version_key(pair):
        key, item = pair
        version = str(item.get("document_version", ""))
        numbers = re.findall(r"\d+", version)
        version_tuple = tuple(int(x) for x in numbers) if numbers else ()
        language = str(item.get("document_language", "")).strip().lower()
        is_chinese = language in {
            "chinese", "中文", "简体中文", "simplified chinese"
        }
        return (version_tuple, int(is_chinese), str(key))

    matches.sort(key=version_key, reverse=True)
    return matches


def build_registered_filename(model_source):
    """根据登记标题、语言和版本生成清晰且安全的 PDF 文件名。"""

    title = str(
        model_source.get("document_title")
        or model_source.get("model_name")
        or "manual"
    ).strip()

    version = str(model_source.get("document_version") or "").strip()
    language = str(model_source.get("document_language") or "").strip()

    parts = [title]
    if version:
        parts.append(version)
    if language:
        parts.append(language)

    return safe_filename("_".join(parts)) + ".pdf"


def validate_registered_model_source(
    brand_code,
    model_name,
    source_id,
    model_source
):
    """校验型号登记项，不把登记状态误当成已核验/已批准。"""

    if not isinstance(model_source, dict):
        return False, "型号来源记录格式错误"

    if str(model_source.get("brand_code", "")).upper().strip() != str(brand_code).upper().strip():
        return False, "型号来源品牌代码不匹配"

    if str(model_source.get("model_name", "")).strip().lower() != str(model_name).strip().lower():
        return False, "型号来源型号不匹配"

    source_url = model_source.get("source_url")
    if not is_valid_http_url(source_url):
        return False, "型号来源 source_url 无效"

    if not str(source_url).lower().startswith("https://"):
        return False, "型号来源必须使用 HTTPS"

    if not urllib.parse.urlparse(source_url).path.lower().endswith(".pdf"):
        return False, "登记的 source_url 不是 PDF 直链"

    if not is_trusted_brand_url(source_url, brand_code):
        return False, "型号 source_url 不属于品牌官方域名白名单"

    if model_source.get("requires_manual_verification", True) is not True:
        return False, "型号资料必须启用人工核验"

    return True, None


# =============================================
# 18. 下载文件名冲突处理
# =============================================

def get_safe_final_path(
    model_folder,
    filename,
    sha256
):
    """生成不覆盖已有文件的目标路径。

    优先使用原文件名；内容冲突时依次使用 SHA256 短/完整摘要，
    若仍冲突则追加序号。相同内容始终返回已有文件路径。
    """

    model_folder = Path(model_folder)
    filename = safe_filename(filename)
    sha256 = str(sha256).lower().strip()

    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise ValueError("sha256 必须是 64 位十六进制字符串")

    original_path = model_folder / filename

    if not original_path.exists():
        return original_path

    if calculate_sha256(original_path) == sha256:
        return original_path

    path = Path(filename)
    candidates = [
        model_folder / f"{path.stem}_{sha256[:8]}{path.suffix}",
        model_folder / f"{path.stem}_{sha256}{path.suffix}",
    ]

    for candidate in candidates:
        if not candidate.exists():
            return candidate
        if calculate_sha256(candidate) == sha256:
            return candidate

    sequence = 2
    while True:
        candidate = model_folder / (
            f"{path.stem}_{sha256}_{sequence}{path.suffix}"
        )
        if not candidate.exists():
            return candidate
        if calculate_sha256(candidate) == sha256:
            return candidate
        sequence += 1


# =============================================
# 19. 下载单个 PDF
# =============================================

def download_pdf(
    brand_code,
    model_name,
    pdf_url,
    title,
    manifest,
    model_source=None,
    filename_hint=None,
    source_page_url=None
):

    brand_code = str(
        brand_code
    ).upper().strip()

    source = OFFICIAL_SOURCES.get(
        brand_code
    )

    if not source:

        return {

            "status": "failed",

            "reason": "未知品牌"

        }

    if not isinstance(manifest, dict):

        return {

            "status": "failed",

            "reason": "下载清单格式错误"

        }

    if not isinstance(
        manifest.get("records"),
        list
    ):

        return {

            "status": "failed",

            "reason": "下载清单 records 格式错误"

        }

    if not model_name or str(model_name).lower() == "unclassified":

        if source.get("requires_model_keyword", True):

            return {

                "status": "rejected",

                "reason": "该品牌要求指定具体型号后才能下载"

            }

    # 登记来源必须使用同一官方域名体系下的来源页面进行校验。
    # 例如 INVT 中文手册来自 files.invt.com.cn，不能错误地拿
    # 旧下载中心 www.invt.com 作 page_url，否则会被 allowlist 拒绝。
    validation_page_url = (
        source_page_url
        or (model_source or {}).get("download_center_url")
        or source["download_url"]
    )

    if not validate_download_url(
        pdf_url,
        validation_page_url,
        brand_code
    ):

        return {

            "status": "rejected",

            "reason": "下载链接不属于该品牌登记的官方域名"

        }

    if not check_robots_permission(pdf_url):

        return {

            "status": "rejected",

            "reason": "robots.txt 不允许或无法确认访问权限"

        }

    model_folder = (

        MANUALS_DIR

        / brand_code

        / safe_filename(model_name or "unclassified")

    )

    model_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    parsed = urllib.parse.urlparse(
        pdf_url
    )

    filename = (
        str(filename_hint).strip()
        if filename_hint
        else Path(urllib.parse.unquote(parsed.path)).name
    )

    if not filename.lower().endswith(".pdf"):

        return {

            "status": "rejected",

            "reason": "不是 PDF 文件"

        }

    filename = safe_filename(filename)

    temp_path = model_folder / (
        filename + ".part"
    )

    for attempt in range(
        1,
        MAX_RETRIES + 1
    ):

        try:

            print(
                f"[DOWNLOAD] {brand_code} "
                f"{model_name} {filename}"
            )

            with SESSION.get(
                pdf_url,
                stream=True,
                timeout=REQUEST_TIMEOUT,
                allow_redirects=True
            ) as response:

                response.raise_for_status()

                final_url = response.url

                if not validate_download_url(
                    final_url,
                    validation_page_url,
                    brand_code
                ):

                    return {

                        "status": "rejected",

                        "reason": "下载请求重定向到未登记的域名"

                    }

                if not check_robots_permission(
                    final_url
                ):

                    return {

                        "status": "rejected",

                        "reason": "重定向后的资料地址未通过 robots.txt 检查"

                    }

                content_type = response.headers.get(
                    "Content-Type",
                    ""
                ).lower()

                content_length = response.headers.get(
                    "Content-Length"
                )

                expected_size = None

                if content_length:

                    try:

                        expected_size = int(
                            content_length
                        )

                    except (TypeError, ValueError):

                        raise ValueError(
                            "Content-Length 格式无效"
                        )

                    if expected_size < 0:

                        raise ValueError(
                            "Content-Length 不能为负数"
                        )

                    if expected_size > MAX_FILE_SIZE:

                        return {

                            "status": "rejected",

                            "reason": "文件超过大小限制"

                        }

                total_size = 0

                with open(
                    temp_path,
                    "wb"
                ) as f:

                    for chunk in response.iter_content(
                        chunk_size=CHUNK_SIZE
                    ):

                        if not chunk:
                            continue

                        total_size += len(chunk)

                        if total_size > MAX_FILE_SIZE:

                            raise ValueError(
                                "下载文件超过大小限制"
                            )

                        f.write(chunk)

            if total_size == 0:

                raise ValueError(
                    "下载文件为空"
                )

            if (
                expected_size is not None
                and total_size != expected_size
            ):

                raise ValueError(
                    "下载文件大小与服务器声明不一致"
                )

            if not is_valid_pdf(temp_path):

                raise ValueError(
                    f"不是有效 PDF 文件，Content-Type={content_type}"
                )

            sha256 = calculate_sha256(
                temp_path
            )

            duplicate = is_duplicate(
                manifest,
                sha256
            )

            if duplicate:

                temp_path.unlink(
                    missing_ok=True
                )

                return {

                    "status": "duplicate",

                    "sha256": sha256,

                    "existing_file": duplicate.get(
                        "local_path"
                    )

                }

            final_path = get_safe_final_path(
                model_folder,
                filename,
                sha256
            )

            if final_path.exists():

                temp_path.unlink(
                    missing_ok=True
                )

                return {

                    "status": "duplicate",

                    "sha256": sha256,

                    "existing_file": str(
                        final_path.relative_to(ROOT_DIR)
                    )

                }

            temp_path.replace(
                final_path
            )

            record = {

                "document_id": sha256[:16],

                "brand_code": brand_code,

                "brand_name": source["brand_name"],

                "model_name": model_name,

                "document_title": title,

                "source_id": (
                    model_source.get("source_id")
                    if isinstance(model_source, dict)
                    else None
                ),

                "document_language": (
                    model_source.get("document_language")
                    if isinstance(model_source, dict)
                    else None
                ),

                "registered_document_version": (
                    model_source.get("document_version")
                    if isinstance(model_source, dict)
                    else None
                ),

                "source_verification_status": (
                    model_source.get("source_verification_status")
                    if isinstance(model_source, dict)
                    else "portal_discovery"
                ),

                "filename": final_path.name,

                "local_path": str(
                    final_path.relative_to(ROOT_DIR)
                ),

                "source_url": pdf_url,

                "final_url": final_url,

                "sha256": sha256,

                "file_size": total_size,

                "content_type": content_type,

                "file_version": extract_document_version(
                    final_path.name
                ),

                "download_time": current_time(),

                "document_type": "unclassified",

                "verification_status": "pending",

                "manual_verified": False,

                "approved": False,

                "requires_manual_verification": True,

                "source_type": "official_portal"

            }

            manifest["records"].append(
                record
            )

            save_manifest(
                manifest
            )

            return {

                "status": "success",

                "record": record

            }

        except Exception as e:

            temp_path.unlink(
                missing_ok=True
            )

            print(
                f"[RETRY {attempt}] {e}"
            )

            if attempt < MAX_RETRIES:

                time.sleep(
                    REQUEST_INTERVAL * attempt
                )

    return {

        "status": "failed",

        "reason": "超过最大重试次数"

    }


# =============================================
# 20. 生成下载报告
# =============================================

def save_report(results):

    ensure_directories()

    if not isinstance(results, list):

        raise ValueError(
            "下载报告结果必须是列表"
        )

    normalized_results = []

    for item in results:

        if isinstance(item, dict):

            normalized_results.append(
                item
            )

        else:

            normalized_results.append({

                "status": "failed",

                "reason": "无效的下载结果记录"

            })

    report = {

        "project": PROJECT_NAME,

        "version": VERSION,

        "generated_at": current_time(),

        "total_tasks": len(
            normalized_results
        ),

        "success": sum(
            1 for x in normalized_results
            if x.get("status") == "success"
        ),

        "duplicate": sum(
            1 for x in normalized_results
            if x.get("status") == "duplicate"
        ),

        "failed": sum(
            1 for x in normalized_results
            if x.get("status") == "failed"
        ),

        "rejected": sum(
            1 for x in normalized_results
            if x.get("status") == "rejected"
        ),

        "skipped": sum(
            1 for x in normalized_results
            if x.get("status", "").startswith("skipped")
        ),

        "results": normalized_results,

        "safety": {

            "automatic_approval": False,

            "automatic_publish": False,

            "manual_review_required": True

        }

    }

    temp_path = DOWNLOAD_REPORT_FILE.with_suffix(
        ".tmp"
    )

    with open(
        temp_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=2
        )

    temp_path.replace(
        DOWNLOAD_REPORT_FILE
    )

    print(
        f"\n下载报告已生成: {DOWNLOAD_REPORT_FILE}"
    )

    return report


# =============================================
# 21. 执行品牌资料采集
# =============================================

def collect_brand(
    brand_code,
    model_name=None,
    max_files=20,
    document_language=None,
    document_version=None,
    source_id=None
):
    """采集指定品牌/型号资料。

    有 MODEL_SOURCES 登记项时，优先且仅使用登记的 source_url；
    不会在直链失败后静默改用其他网页链接。
    没有登记项时，才沿用官方资料入口发现流程。
    """

    brand_code = str(brand_code).upper().strip()

    task = create_collection_task(
        brand_code,
        model_name
    )

    if not task:
        print(f"[ERROR] 未配置品牌: {brand_code}")
        return []

    if (
        not isinstance(max_files, int)
        or isinstance(max_files, bool)
        or max_files <= 0
    ):
        print("[ERROR] max_files 必须是正整数")
        return []

    if not model_name:
        links = discover_pdf_links(brand_code)
        print("[INFO] 未指定型号，只进行资料发现，不下载文件")
        return [
            {
                "brand_code": brand_code,
                "model_name": None,
                "url": item.get("url"),
                "status": "skipped_model_required",
                "reason": "必须指定具体型号并匹配关键词"
            }
            for item in links[:max_files]
        ]

    registered = get_registered_model_sources(
        brand_code=brand_code,
        model_name=model_name,
        document_language=document_language,
        document_version=document_version,
        source_id=source_id
    )

    if registered:
        # 默认只处理排序后的第一条，避免一次调用意外下载多个语言/版本。
        selected_id, selected_source = registered[0]
        valid, reason = validate_registered_model_source(
            brand_code,
            model_name,
            selected_id,
            selected_source
        )

        if not valid:
            return [{
                "brand_code": brand_code,
                "model_name": model_name,
                "source_id": selected_id,
                "status": "rejected",
                "reason": reason
            }]

        pdf_url = selected_source["source_url"]

        # 明确检查 robots.txt；下载函数还会在请求和最终重定向后复核。
        if not check_robots_permission(pdf_url):
            return [{
                "brand_code": brand_code,
                "model_name": model_name,
                "source_id": selected_id,
                "url": pdf_url,
                "status": "rejected",
                "reason": "登记的 source_url 未通过 robots.txt 检查"
            }]

        manifest = load_manifest()
        source_metadata = dict(selected_source)
        source_metadata["source_id"] = selected_id

        result = download_pdf(
            brand_code=brand_code,
            model_name=model_name,
            pdf_url=pdf_url,
            title=selected_source.get("document_title") or selected_id,
            manifest=manifest,
            model_source=source_metadata,
            filename_hint=build_registered_filename(selected_source),
            source_page_url=selected_source.get("download_center_url")
        )

        return [{
            "brand_code": brand_code,
            "model_name": model_name,
            "source_id": selected_id,
            "document_language": selected_source.get("document_language"),
            "document_version": selected_source.get("document_version"),
            "url": pdf_url,
            "status": result.get("status", "failed"),
            "reason": result.get("reason"),
            "sha256": result.get("sha256"),
            "record": result.get("record")
        }]

    # 没有已登记直链时，才保留原有下载中心发现方式。
    links = discover_pdf_links(brand_code)
    matched_links = [
        item for item in links
        if matches_model(item, brand_code, model_name)
    ]

    if not matched_links:
        print(f"[INFO] 未发现匹配型号 {model_name} 的 PDF")
        return [{
            "brand_code": brand_code,
            "model_name": model_name,
            "status": "skipped_model_mismatch",
            "reason": "没有登记的型号直链，也没有找到匹配具体型号关键词的 PDF"
        }]

    results = []

    for item in matched_links[:max_files]:
        manifest = load_manifest()
        result = download_pdf(
            brand_code=brand_code,
            model_name=model_name,
            pdf_url=item["url"],
            title=item["title"],
            manifest=manifest
        )

        results.append({
            "brand_code": brand_code,
            "model_name": model_name,
            "url": item["url"],
            "status": result["status"],
            "reason": result.get("reason"),
            "sha256": result.get("sha256"),
            "record": result.get("record")
        })

        time.sleep(REQUEST_INTERVAL)

    return results


# =============================================
# 22. 主程序
# =============================================

def main():

    ensure_directories()

    print("=" * 60)

    print(
        PROJECT_NAME
    )

    print(
        "PDF DOWNLOADER",
        VERSION
    )

    print("=" * 60)

    errors = validate_sources()

    if errors:

        for error in errors:

            print(
                "[CONFIG ERROR]",
                error
            )

        return 1

    print(
        "官方来源配置检查通过"
    )

    print(
        "首批品牌:",
        len(OFFICIAL_SOURCES)
    )

    print(
        "PDF 最大文件大小:",
        MAX_FILE_SIZE // (1024 * 1024),
        "MB"
    )

    print(
        "最大重试次数:",
        MAX_RETRIES
    )

    print(
        "下载清单:",
        MANIFEST_FILE
    )

    print(
        "下载报告:",
        DOWNLOAD_REPORT_FILE
    )

    print("-" * 60)

    print(
        "安全规则："
    )

    print(
        "1. 仅允许登记的官方域名"
    )

    print(
        "2. 必须通过 robots.txt 检查"
    )

    print(
        "3. 优先使用 MODEL_SOURCES 登记的型号 PDF 直链"
    )

    print(
        "4. 型号直链必须通过官方域名白名单与 robots.txt 检查"
    )

    print(
        "5. 保留原始 PDF 文件"
    )

    print(
        "6. 使用 SHA256 检查重复文件"
    )

    print(
        "7. 不覆盖已有资料"
    )

    print(
        "8. 下载资料必须人工核验"
    )

    print(
        "9. 不自动批准参数入库"
    )

    print("-" * 60)

    print(
        "运行方式：通过 collect_brand() 指定品牌和型号"
    )

    print(
        "PDF DOWNLOADER READY"
    )

    print("=" * 60)

    return 0


# =============================================
# 23. 程序入口
# =============================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )
