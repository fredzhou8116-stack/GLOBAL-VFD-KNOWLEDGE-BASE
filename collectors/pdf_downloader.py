# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# PDF DOWNLOADER V1.0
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
    COLLECTION_RULES,
    create_collection_task,
    validate_sources
)


# =============================================
# 1. 项目路径与参数
# =============================================

ROOT_DIR = Path(__file__).resolve().parent.parent

MANUALS_DIR = ROOT_DIR / "manuals"
REPORTS_DIR = ROOT_DIR / "reports"

MANIFEST_FILE = MANUALS_DIR / "manifest.json"

USER_AGENT = (
    "GLOBAL-VFD-KNOWLEDGE-BASE/1.0 "
    "(public technical documentation collector)"
)

REQUEST_TIMEOUT = 30

MAX_FILE_SIZE = 100 * 1024 * 1024

REQUEST_INTERVAL = 2

MAX_RETRIES = 3

ALLOWED_EXTENSIONS = {".pdf"}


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
# 7. 读取下载清单
# =============================================

def load_manifest():

    if not MANIFEST_FILE.exists():

        return {
            "version": "V1.0",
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
            raise ValueError("Manifest 根节点必须是对象")

        if not isinstance(data.get("records"), list):
            raise ValueError("Manifest records 必须是数组")

        return data

    except Exception as e:

        raise RuntimeError(
            f"下载清单读取失败: {e}"
        )


# =============================================
# 8. 保存下载清单
# =============================================

def save_manifest(manifest):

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

    temp_file.replace(MANIFEST_FILE)


# =============================================
# 9. 检查 robots.txt
# =============================================

ROBOTS_CACHE = {}


def check_robots_permission(url):

    parsed = urllib.parse.urlparse(url)

    robots_url = (
        f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    )

    if robots_url not in ROBOTS_CACHE:

        parser = urllib.robotparser.RobotFileParser()

        parser.set_url(robots_url)

        try:

            response = SESSION.get(
                robots_url,
                timeout=REQUEST_TIMEOUT
            )

            if response.status_code in [401, 403]:

                return False

            if response.status_code == 404:

                parser.parse([])

            elif response.status_code == 200:

                parser.parse(
                    response.text.splitlines()
                )

            else:

                # 无法确认访问规则时，不自动采集
                return False

        except requests.RequestException:

            return False

        ROBOTS_CACHE[robots_url] = parser

    parser = ROBOTS_CACHE[robots_url]

    return parser.can_fetch(
        USER_AGENT,
        url
    )


# =============================================
# 10. 下载链接安全检查
# =============================================

def validate_download_url(url, page_url):

    parsed = urllib.parse.urlparse(url)

    page_parsed = urllib.parse.urlparse(page_url)

    if parsed.scheme != "https":
        return False

    if parsed.username or parsed.password:
        return False

    if not parsed.hostname:
        return False

    # 只允许与官方资料入口同一主机
    if parsed.hostname.lower() != page_parsed.hostname.lower():
        return False

    return True


# =============================================
# 11. 获取网页中的 PDF 链接
# =============================================

def discover_pdf_links(brand_code):

    source = OFFICIAL_SOURCES.get(
        brand_code.upper()
    )

    if not source:

        return []

    page_url = source["download_url"]

    print(
        f"\n检查官方资料入口: {brand_code}"
    )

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

        # 不允许重定向到其他主机
        original_host = urllib.parse.urlparse(
            page_url
        ).hostname

        final_host = urllib.parse.urlparse(
            final_url
        ).hostname

        if original_host.lower() != final_host.lower():

            print("[SKIP] 网页重定向到其他主机")

            return []

        soup = BeautifulSoup(
            response.text,
            "lxml"
        )

        links = []

        for tag in soup.find_all("a", href=True):

            href = urllib.parse.urljoin(
                final_url,
                tag["href"]
            )

            parsed = urllib.parse.urlparse(href)

            if not parsed.path.lower().endswith(".pdf"):
                continue

            if not validate_download_url(
                href,
                final_url
            ):
                continue

            links.append({
                "url": href,
                "title": tag.get_text(
                    " ",
                    strip=True
                )
            })

        # 去重
        unique = {}

        for item in links:

            unique[item["url"]] = item

        return list(unique.values())

    except requests.RequestException as e:

        print(
            f"[ERROR] 网页访问失败: {e}"
        )

        return []


# =============================================
# 12. PDF 文件格式检查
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
# 13. 获取文件版本信息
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
# 14. 检查重复文件
# =============================================

def is_duplicate(manifest, sha256):

    for record in manifest["records"]:

        if record.get("sha256") == sha256:

            return record

    return None


# =============================================
# 15. 下载单个 PDF
# =============================================

def download_pdf(
    brand_code,
    model_name,
    pdf_url,
    title,
    manifest
):

    brand_code = brand_code.upper()

    source = OFFICIAL_SOURCES.get(
        brand_code
    )

    if not source:

        return {
            "status": "failed",
            "reason": "未知品牌"
        }

    if not validate_download_url(
        pdf_url,
        source["download_url"]
    ):

        return {
            "status": "rejected",
            "reason": "下载链接不符合来源主机限制"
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

    parsed = urllib.parse.urlparse(pdf_url)

    filename = Path(
        urllib.parse.unquote(parsed.path)
    ).name

    if not filename.lower().endswith(".pdf"):

        return {
            "status": "rejected",
            "reason": "不是 PDF 文件"
        }

    filename = safe_filename(filename)

    temp_path = model_folder / (
        filename + ".part"
    )

    final_path = model_folder / filename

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

                final_host = urllib.parse.urlparse(
                    response.url
                ).hostname

                original_host = urllib.parse.urlparse(
                    pdf_url
                ).hostname

                if final_host.lower() != original_host.lower():

                    return {
                        "status": "rejected",
                        "reason": "下载请求发生跨主机重定向"
                    }

                content_type = response.headers.get(
                    "Content-Type",
                    ""
                ).lower()

                content_length = response.headers.get(
                    "Content-Length"
                )

                if content_length:

                    if int(content_length) > MAX_FILE_SIZE:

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
                        chunk_size=1024 * 64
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
                    "existing_file": duplicate.get("local_path")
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

                "filename": filename,

                "local_path": str(
                    final_path.relative_to(ROOT_DIR)
                ),

                "source_url": pdf_url,

                "sha256": sha256,

                "file_size": total_size,

                "file_version": extract_document_version(
                    filename
                ),

                "download_time": current_time(),

                "document_type": "unclassified",

                "verification_status": "pending",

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
# 16. 生成下载报告
# =============================================

def save_report(results):

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    report = {

        "project": PROJECT_NAME,

        "version": VERSION,

        "generated_at": current_time(),

        "total_tasks": len(results),

        "success": sum(
            1 for x in results
            if x["status"] == "success"
        ),

        "duplicate": sum(
            1 for x in results
            if x["status"] == "duplicate"
        ),

        "failed": sum(
            1 for x in results
            if x["status"] == "failed"
        ),

        "rejected": sum(
            1 for x in results
            if x["status"] == "rejected"
        ),

        "results": results
    }

    report_path = (
        REPORTS_DIR
        / "download_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=2
        )

    print(
        f"\n下载报告已生成: {report_path}"
    )


# =============================================
# 17. 执行品牌资料采集
# =============================================

def collect_brand(
    brand_code,
    model_name=None,
    max_files=20
):

    brand_code = brand_code.upper()

    task = create_collection_task(
        brand_code,
        model_name
    )

    if not task:

        print(
            f"[ERROR] 未配置品牌: {brand_code}"
        )

        return []

    if not model_name:

        print(
            "[INFO] 未指定型号，下载任务只进行资料发现"
        )

    links = discover_pdf_links(
        brand_code
    )

    results = []

    for item in links[:max_files]:

        result = download_pdf(
            brand_code=brand_code,
            model_name=model_name or "unclassified",
            pdf_url=item["url"],
            title=item["title"],
            manifest=load_manifest()
        )

        results.append({
            "brand_code": brand_code,
            "model_name": model_name,
            "url": item["url"],
            "status": result["status"],
            "reason": result.get("reason")
        })

        time.sleep(
            REQUEST_INTERVAL
        )

    return results


# =============================================
# 18. 主程序
# =============================================

def main():

    ensure_directories()

    print("=" * 60)

    print(
        "GLOBAL VFD KNOWLEDGE BASE"
    )

    print(
        "PDF DOWNLOADER V1.0"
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
        "本版本只允许公开、同主机、可直接访问的 PDF"
    )

    print(
        "需要型号核对的资料将保留人工审核状态"
    )

    print("=" * 60)

    # V1.0 默认只进行资料入口发现
    # 不会在没有明确型号时批量下载手册

    print(
        "运行方式：通过 collect_brand() 指定品牌和型号"
    )

    print(
        "PDF DOWNLOADER READY"
    )

    return 0


# =============================================
# 19. 程序入口
# =============================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )
