
# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# OFFICIAL SOURCES V1.3
# 全球变频器官方资料来源库
#
# VERSION: V1.3
#
# Main upgrades:
# 1. Add INVT GD200A Chinese manual V3.0
# 2. Preserve English manual V2.9
# 3. Support official domain allowlist
# 4. Support language/version selection
# 5. Prefer newest version and Chinese language
# 6. Validate duplicate records and source security
# 7. Keep manual review and approval controls
# =============================================

from datetime import datetime, timezone
from urllib.parse import urlparse
import re


# =============================================
# 1. PROJECT INFORMATION
# =============================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"

VERSION = "V1.3"

LAST_UPDATED = datetime.now(
    timezone.utc
).strftime("%Y-%m-%dT%H:%M:%SZ")


# =============================================
# 2. OFFICIAL BRAND SOURCES
# =============================================

OFFICIAL_SOURCES = {

    "INVT": {
        "brand_name": "英威腾",
        "english_name": "INVT",
        "country": "中国",
        "official_website": "https://www.invt.com",
        "product_url": "https://www.invt.com/products/gd200a-series-vfd-21",
        "download_url": "https://www.invt.com/download",
        "support_url": "https://www.invt.com/support",
        "document_types": [
            "user_manual",
            "programming_manual",
            "parameter_manual",
            "fault_manual",
            "commissioning_manual",
            "technical_document",
            "faq"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "DELTA": {
        "brand_name": "台达",
        "english_name": "Delta",
        "country": "中国台湾",
        "official_website": "https://www.deltaww.com",
        "product_url": "https://www.deltaww.com/ia_portal/en/service.htm",
        "download_url": "https://www.deltaww.com/IA/downloadcenter/Download_EN_Drive.html",
        "support_url": "https://www.deltaww.com/ia_portal/en/service.htm",
        "document_types": [
            "user_manual",
            "programming_manual",
            "parameter_manual",
            "fault_manual",
            "commissioning_manual",
            "technical_document",
            "faq"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "ABB": {
        "brand_name": "ABB",
        "english_name": "ABB",
        "country": "瑞士",
        "official_website": "https://www.abb.com",
        "product_url": "https://www.abb.com/global/en/areas/motion",
        "download_url": "https://library.abb.com/",
        "support_url": "https://www.abb.com/global/en/areas/motion/digital-tools/abb-access",
        "document_types": [
            "hardware_manual",
            "firmware_manual",
            "user_manual",
            "programming_manual",
            "parameter_manual",
            "fault_manual",
            "commissioning_manual",
            "technical_document"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "SIEMENS": {
        "brand_name": "西门子",
        "english_name": "Siemens",
        "country": "德国",
        "official_website": "https://www.siemens.com",
        "product_url": "https://www.siemens.com/en-us/products/drives/",
        "download_url": "https://support.industry.siemens.com/cs/ww/en/",
        "support_url": "https://www.siemens.com/en-us/support/documentation-downloads/",
        "document_types": [
            "operating_instructions",
            "function_manual",
            "list_manual",
            "parameter_manual",
            "fault_manual",
            "commissioning_manual",
            "application_example",
            "technical_document"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "SCHNEIDER": {
        "brand_name": "施耐德",
        "english_name": "Schneider Electric",
        "country": "法国",
        "official_website": "https://www.se.com",
        "product_url": "https://www.se.com/ww/en/work/products/industrial-automation-control/",
        "download_url": "https://www.se.com/ww/en/download/",
        "support_url": "https://www.se.com/ww/en/work/support/",
        "document_types": [
            "user_manual",
            "installation_manual",
            "programming_manual",
            "parameter_manual",
            "fault_manual",
            "commissioning_manual",
            "technical_document",
            "faq"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "MITSUBISHI": {
        "brand_name": "三菱",
        "english_name": "Mitsubishi Electric",
        "country": "日本",
        "official_website": "https://www.mitsubishielectric.com",
        "product_url": "https://www.mitsubishielectric.com/fa/",
        "download_url": "https://www.mitsubishielectric.com/fa/download/",
        "support_url": "https://fa-faq.mitsubishielectric.com/",
        "document_types": [
            "instruction_manual",
            "parameter_manual",
            "technical_manual",
            "fault_manual",
            "commissioning_manual",
            "technical_bulletin",
            "faq"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "INOVANCE": {
        "brand_name": "汇川",
        "english_name": "Inovance",
        "country": "中国",
        "official_website": "https://www.inovance.com",
        "product_url": "https://www.inovance.com/global/",
        "download_url": "https://www.inovance.com/global/support/download-documentation.html",
        "support_url": "https://www.inovance.com/global/",
        "document_types": [
            "user_manual",
            "comprehensive_manual",
            "quick_start_manual",
            "parameter_manual",
            "fault_manual",
            "commissioning_manual",
            "technical_document"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "DANFOSS": {
        "brand_name": "丹佛斯",
        "english_name": "Danfoss",
        "country": "丹麦",
        "official_website": "https://www.danfoss.com",
        "product_url": "https://www.danfoss.com/en/products/dds/",
        "download_url": "https://www.danfoss.com/en/about-danfoss/our-businesses/drives/drives-technical-documentation/",
        "support_url": "https://www.danfoss.com/en/service-and-support/",
        "document_types": [
            "operating_guide",
            "programming_guide",
            "application_guide",
            "parameter_manual",
            "service_guide",
            "fault_manual",
            "commissioning_manual",
            "technical_document"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "FUJI": {
        "brand_name": "富士",
        "english_name": "Fuji Electric",
        "country": "日本",
        "official_website": "https://www.fujielectric.com",
        "product_url": "https://www.fujielectric.com/products/other/drive.html",
        "download_url": "https://www.fujielectric.com/products/other/drive-download.html",
        "support_url": "https://felib.fujielectric.co.jp/en/",
        "document_types": [
            "instruction_manual",
            "user_manual",
            "function_manual",
            "parameter_manual",
            "fault_manual",
            "commissioning_manual",
            "technical_document"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    },

    "YASKAWA": {
        "brand_name": "安川",
        "english_name": "Yaskawa",
        "country": "日本",
        "official_website": "https://www.yaskawa.com",
        "product_url": "https://www.yaskawa.com/products/drives",
        "download_url": "https://www.yaskawa.com/products/drives/drive-manuals",
        "support_url": "https://www.yaskawa.com",
        "document_types": [
            "technical_manual",
            "installation_manual",
            "programming_manual",
            "parameter_manual",
            "fault_manual",
            "commissioning_manual",
            "quick_start_manual"
        ],
        "collection_strategy": "portal_search",
        "automation_mode": "discover_only",
        "requires_model_keyword": True,
        "requires_manual_verification": True
    }

}


# =============================================
# 3. MODEL OFFICIAL DOCUMENT SOURCES
# =============================================

MODEL_SOURCES = {

    # -----------------------------------------
    # INVT GD200A English Manual V2.9
    # -----------------------------------------

    "INVT_GD200A_EN_V2_9": {

        "brand_code": "INVT",
        "brand_name": "英威腾",

        "series": "GD200A",
        "model_name": "GD200A",

        "model_keywords": [
            "GD200A",
            "GD200A Series",
            "Goodrive200A"
        ],

        "document_type": "user_manual",

        "document_title": "GD200A Series VFD Manual",

        "source_url": "https://www.invt.com/uploads/file1/20260415/GD200A-Manual_EN_V2.9.pdf",

        "product_url": "https://www.invt.com/products/gd200a-series-vfd-21",

        "download_center_url": "https://www.invt.com/download",

        "document_language": "English",

        "document_version": "V2.9",

        "version_verification_status": "pending_cover_verification",

        "source_verification_status": "official_url_found",

        "download_status": "pending",

        "file_sha256": None,

        "page_count": None,

        "manual_verified": False,

        "approved": False,

        "requires_manual_verification": True
    },


    # -----------------------------------------
    # INVT GD200A Chinese Manual V3.0
    # -----------------------------------------

    "INVT_GD200A_CN_V3_0": {

        "brand_code": "INVT",
        "brand_name": "英威腾",

        "series": "GD200A",
        "model_name": "GD200A",

        "model_keywords": [
            "GD200A",
            "GD200A系列",
            "通用型变频器",
            "GD200A V3.0"
        ],

        "document_type": "user_manual",

        "document_title": "GD200A系列通用型变频器产品说明书",

        "source_url": "https://files.invt.com.cn/upload/download/2026-07/GD200A%E7%B3%BB%E5%88%97%E9%80%9A%E7%94%A8%E5%9E%8B%E5%8F%98%E9%A2%91%E5%99%A8%E4%BA%A7%E5%93%81%E8%AF%B4%E6%98%8E%E4%B9%A6_V3.0.pdf",

        "product_url": "https://www.invt.com.cn/product-detail-1013-27.html",

        "download_center_url": "https://www.invt.com.cn/",

        "document_language": "Chinese",

        "document_version": "V3.0",

        "version_verification_status": "pending_cover_verification",

        "source_verification_status": "official_url_provided_pending_download_verification",

        "download_status": "pending",

        "file_sha256": None,

        "page_count": None,

        "manual_verified": False,

        "approved": False,

        "requires_manual_verification": True
    }

}


# =============================================
# 4. COLLECTION RULES
# =============================================

COLLECTION_RULES = {

    "allowed_file_types": [
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx"
    ],

    "preferred_file_type": ".pdf",

    "official_source_only": True,

    "preserve_original_document": True,

    "check_document_version": True,

    "check_document_language": True,

    "require_model_match": True,

    "require_source_url": True,

    "require_page_number": True,

    "require_file_sha256": True,

    "automatic_publish": False,

    "automatic_approval": False,

    "manual_review_required": True,

    "respect_website_terms": True,

    "respect_robots_txt": True,

    "respect_access_controls": True,

    "allow_unverified_source_import": False

}


# =============================================
# 5. OFFICIAL DOMAIN ALLOWLIST
# =============================================

OFFICIAL_DOMAIN_ALLOWLIST = {

    "FUJI": [
        "fujielectric.com",
        "felib.fujielectric.co.jp"
    ],

    "INVT": [
        "invt.com.cn"
    ]

}


# =============================================
# 6. URL AND DOMAIN HELPERS
# =============================================

def is_valid_http_url(url):

    if not isinstance(url, str):
        return False

    try:

        parsed = urlparse(url.strip())

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.netloc)
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )

    except Exception:

        return False


def normalize_domain(domain):

    if not isinstance(domain, str):
        return ""

    domain = domain.lower().strip().rstrip(".")

    if domain.startswith("www."):
        domain = domain[4:]

    return domain


def is_official_domain(
    url,
    official_website,
    allowed_domains=None
):

    if not is_valid_http_url(url):
        return False

    if not is_valid_http_url(official_website):
        return False

    url_domain = normalize_domain(
        urlparse(url).hostname
    )

    official_domain = normalize_domain(
        urlparse(official_website).hostname
    )

    if not url_domain or not official_domain:
        return False

    trusted_domains = [official_domain]

    if isinstance(allowed_domains, (list, tuple, set)):

        for domain in allowed_domains:

            if not isinstance(domain, str):
                continue

            normalized = normalize_domain(domain)

            if normalized and normalized not in trusted_domains:
                trusted_domains.append(normalized)

    for trusted_domain in trusted_domains:

        if (
            url_domain == trusted_domain
            or url_domain.endswith("." + trusted_domain)
        ):
            return True

    return False


def is_brand_official_url(brand_code, url):

    if not isinstance(brand_code, str):
        return False

    brand_code = brand_code.upper().strip()

    brand = OFFICIAL_SOURCES.get(brand_code)

    if not brand:
        return False

    return is_official_domain(
        url,
        brand.get("official_website"),
        OFFICIAL_DOMAIN_ALLOWLIST.get(
            brand_code,
            []
        )
    )


# =============================================
# 7. VERSION HELPERS
# =============================================

def parse_version(version):

    if not isinstance(version, str):
        return ()

    version = version.strip().upper()

    match = re.search(
        r"V?\s*(\d+(?:\.\d+)*)",
        version
    )

    if not match:
        return ()

    try:

        return tuple(
            int(part)
            for part in match.group(1).split(".")
        )

    except (TypeError, ValueError):

        return ()


def get_document_version_key(source):

    version = parse_version(
        source.get("document_version", "")
    )

    language = str(
        source.get("document_language", "")
    ).strip().lower()

    chinese_languages = {
        "chinese",
        "中文",
        "简体中文",
        "simplified chinese"
    }

    is_chinese = language in chinese_languages

    return (
        version,
        int(is_chinese)
    )


def get_model_sources(
    brand_code,
    model_name,
    document_language=None
):

    if not isinstance(brand_code, str):
        return []

    if not isinstance(model_name, str):
        return []

    brand_code = brand_code.upper().strip()

    model_name = model_name.upper().strip()

    results = []

    for source in MODEL_SOURCES.values():

        if source.get("brand_code", "").upper() != brand_code:
            continue

        if source.get("model_name", "").upper() != model_name:
            continue

        if document_language:

            if str(
                source.get("document_language", "")
            ).lower() != str(document_language).lower():

                continue

        results.append(source.copy())

    results.sort(
        key=get_document_version_key,
        reverse=True
    )

    return results


# =============================================
# 8. GET BRAND SOURCE
# =============================================

def get_brand_source(brand_code):

    if not isinstance(brand_code, str):
        return None

    brand_code = brand_code.upper().strip()

    return OFFICIAL_SOURCES.get(brand_code)


# =============================================
# 9. GET ALL BRANDS
# =============================================

def get_all_brands():

    return list(OFFICIAL_SOURCES.keys())


# =============================================
# 10. GET BRAND DOWNLOAD URL
# =============================================

def get_download_url(brand_code):

    source = get_brand_source(brand_code)

    if not source:
        return None

    return source.get("download_url")


# =============================================
# 11. GET MODEL SOURCE
# =============================================

def get_model_source(
    brand_code,
    model_name,
    document_language=None,
    document_version=None
):

    candidates = get_model_sources(
        brand_code,
        model_name,
        document_language=document_language
    )

    if document_version:

        candidates = [
            source
            for source in candidates
            if str(
                source.get("document_version", "")
            ).upper() == str(document_version).upper()
        ]

    if not candidates:
        return None

    return candidates[0].copy()


# =============================================
# 12. GET ALL MODEL SOURCES
# =============================================

def get_all_model_sources():

    return {
        key: value.copy()
        for key, value in MODEL_SOURCES.items()
    }


# =============================================
# 13. CREATE BRAND COLLECTION TASK
# =============================================

def create_collection_task(
    brand_code,
    model_name=None
):

    source = get_brand_source(brand_code)

    if not source:
        return None

    return {

        "brand_code": brand_code.upper(),

        "brand_name": source["brand_name"],

        "model_name": model_name,

        "download_url": source["download_url"],

        "document_types": source["document_types"],

        "collection_strategy": source["collection_strategy"],

        "automation_mode": source["automation_mode"],

        "requires_manual_verification":
            source["requires_manual_verification"],

        "task_status": "pending"

    }


# =============================================
# 14. CREATE MODEL COLLECTION TASK
# =============================================

def create_model_collection_task(
    brand_code,
    model_name,
    document_language=None,
    document_version=None
):

    base_task = create_collection_task(
        brand_code,
        model_name
    )

    if not base_task:
        return None

    model_source = get_model_source(
        brand_code,
        model_name,
        document_language=document_language,
        document_version=document_version
    )

    if not model_source:

        base_task["model_source_found"] = False

        base_task["task_status"] = "pending_source_discovery"

        base_task["manual_verified"] = False

        return base_task

    base_task.update({

        "model_source_found": True,

        "series": model_source.get("series"),

        "document_title": model_source.get("document_title"),

        "source_url": model_source.get("source_url"),

        "document_language": model_source.get("document_language"),

        "document_version": model_source.get("document_version"),

        "source_verification_status":
            model_source.get("source_verification_status"),

        "download_status": model_source.get("download_status"),

        "manual_verified":
            model_source.get("manual_verified", False),

        "approved": model_source.get("approved", False),

        "requires_manual_verification":
            model_source.get("requires_manual_verification", True),

        "task_status": "pending_download"

    })

    return base_task


# =============================================
# 15. VALIDATE BRAND SOURCES
# =============================================

def validate_sources():

    errors = []

    required_fields = [

        "brand_name",
        "english_name",
        "official_website",
        "download_url",
        "document_types",
        "collection_strategy",
        "automation_mode"

    ]

    for brand_code, source in OFFICIAL_SOURCES.items():

        if not isinstance(source, dict):

            errors.append(
                f"{brand_code}: 品牌配置必须是字典"
            )

            continue

        for field in required_fields:

            if field not in source or not source[field]:

                errors.append(
                    f"{brand_code}: 缺少字段 {field}"
                )

        official_website = source.get(
            "official_website"
        )

        if not is_valid_http_url(official_website):

            errors.append(
                f"{brand_code}: Invalid official URL"
            )

        for field in [
            "product_url",
            "download_url",
            "support_url"
        ]:

            url = source.get(field)

            if not is_valid_http_url(url):

                errors.append(
                    f"{brand_code}: Invalid URL field {field}"
                )

            elif not is_official_domain(
                url,
                official_website,
                OFFICIAL_DOMAIN_ALLOWLIST.get(
                    brand_code,
                    []
                )
            ):

                errors.append(
                    f"{brand_code}: URL domain is not under official website: {field}"
                )

        if source.get("automation_mode") not in [
            "discover_only",
            "manual",
            "authorized_api"
        ]:

            errors.append(
                f"{brand_code}: automation_mode 不合法"
            )

        if source.get("requires_manual_verification") is not True:

            errors.append(
                f"{brand_code}: 必须启用人工核验"
            )

        if not isinstance(source.get("document_types"), list):

            errors.append(
                f"{brand_code}: document_types 必须是列表"
            )

    return errors


# =============================================
# 16. VALIDATE MODEL SOURCES
# =============================================

def validate_model_sources():

    errors = []

    seen_ids = set()

    seen_documents = set()

    required_fields = [

        "brand_code",
        "series",
        "model_name",
        "document_title",
        "source_url",
        "document_type"

    ]

    for source_id, source in MODEL_SOURCES.items():

        if not isinstance(source, dict):

            errors.append(
                f"{source_id}: 型号资料配置必须是字典"
            )

            continue

        if source_id in seen_ids:

            errors.append(
                f"{source_id}: 资料ID重复"
            )

        seen_ids.add(source_id)

        for field in required_fields:

            if not source.get(field):

                errors.append(
                    f"{source_id}: 缺少字段 {field}"
                )

        brand_code = source.get("brand_code")

        brand = OFFICIAL_SOURCES.get(
            brand_code
        )

        if not brand:

            errors.append(
                f"{source_id}: 未登记的品牌代码"
            )

            continue

        source_url = source.get("source_url")

        if not is_valid_http_url(source_url):

            errors.append(
                f"{source_id}: 官方资料URL无效"
            )

        elif not is_official_domain(
            source_url,
            brand.get("official_website"),
            OFFICIAL_DOMAIN_ALLOWLIST.get(
                brand_code,
                []
            )
        ):

            errors.append(
                f"{source_id}: 资料来源不属于品牌官方网站域名"
            )

        document_key = (
            brand_code,
            str(source.get("series", "")).upper(),
            str(source.get("model_name", "")).upper(),
            str(source.get("document_language", "")).lower(),
            str(source.get("document_version", "")).upper(),
            str(source_url).lower()
        )

        if document_key in seen_documents:

            errors.append(
                f"{source_id}: 存在重复资料登记"
            )

        seen_documents.add(document_key)

        version = source.get("document_version")

        if version and not parse_version(version):

            errors.append(
                f"{source_id}: 手册版本号格式无法识别"
            )

        keywords = source.get("model_keywords")

        if not isinstance(keywords, list) or not keywords:

            errors.append(
                f"{source_id}: model_keywords 必须是非空列表"
            )

        if source.get("approved") is True:

            errors.append(
                f"{source_id}: 来源登记表不得直接批准参数入库"
            )

        if source.get("manual_verified") is not False:

            errors.append(
                f"{source_id}: 初始资料必须等待人工核验"
            )

        if source.get("requires_manual_verification") is not True:

            errors.append(
                f"{source_id}: 必须启用人工核验"
            )

        if source.get("download_status") not in [
            "pending",
            "downloaded",
            "failed",
            "rejected"
        ]:

            errors.append(
                f"{source_id}: download_status 不合法"
            )

        if source.get("file_sha256") is not None:

            sha256 = source.get("file_sha256")

            if (
                not isinstance(sha256, str)
                or re.fullmatch(r"[a-fA-F0-9]{64}", sha256) is None
            ):

                errors.append(
                    f"{source_id}: file_sha256 格式不正确"
                )

    return errors


# =============================================
# 17. VALIDATE SECURITY RULES
# =============================================

def validate_collection_rules():

    errors = []

    mandatory_false = [
        "automatic_publish",
        "automatic_approval"
    ]

    mandatory_true = [
        "official_source_only",
        "preserve_original_document",
        "require_model_match",
        "require_source_url",
        "require_file_sha256",
        "manual_review_required",
        "respect_website_terms",
        "respect_robots_txt",
        "respect_access_controls"
    ]

    for field in mandatory_false:

        if COLLECTION_RULES.get(field) is not False:

            errors.append(
                f"安全规则错误: {field} 必须为 False"
            )

    for field in mandatory_true:

        if COLLECTION_RULES.get(field) is not True:

            errors.append(
                f"安全规则错误: {field} 必须为 True"
            )

    if COLLECTION_RULES.get(
        "allow_unverified_source_import"
    ) is not False:

        errors.append(
            "安全规则错误: 不允许导入未经核验的来源"
        )

    return errors


# =============================================
# 18. VALIDATE ALL SOURCES
# =============================================

def validate_all_sources():

    errors = []

    errors.extend(
        validate_sources()
    )

    errors.extend(
        validate_model_sources()
    )

    errors.extend(
        validate_collection_rules()
    )

    return errors


# =============================================
# 19. SOURCE STATISTICS
# =============================================

def get_source_statistics():

    statistics = {

        "project_name": PROJECT_NAME,

        "version": VERSION,

        "brand_count": len(OFFICIAL_SOURCES),

        "model_source_count": len(MODEL_SOURCES),

        "language_count": len(
            set(
                source.get("document_language")
                for source in MODEL_SOURCES.values()
                if source.get("document_language")
            )
        ),

        "pending_download_count": 0,

        "downloaded_count": 0,

        "manual_verified_count": 0,

        "approved_count": 0,

        "automatic_approval": False,

        "automatic_publish": False

    }

    for source in MODEL_SOURCES.values():

        status = source.get("download_status")

        if status == "pending":

            statistics["pending_download_count"] += 1

        elif status == "downloaded":

            statistics["downloaded_count"] += 1

        if source.get("manual_verified") is True:

            statistics["manual_verified_count"] += 1

        if source.get("approved") is True:

            statistics["approved_count"] += 1

    return statistics


# =============================================
# 20. PROGRAM ENTRY
# =============================================

if __name__ == "__main__":

    print("=" * 60)

    print(PROJECT_NAME)

    print("OFFICIAL SOURCES", VERSION)

    print("=" * 60)

    print("品牌总数:", len(OFFICIAL_SOURCES))

    print("型号资料登记数:", len(MODEL_SOURCES))

    print("-" * 60)

    for brand_code, source in OFFICIAL_SOURCES.items():

        print(
            brand_code,
            "|",
            source["brand_name"],
            "|",
            source["download_url"]
        )

    print("-" * 60)

    print("具体型号资料:")

    for source_id, source in MODEL_SOURCES.items():

        print(
            source_id,
            "|",
            source["document_title"],
            "|",
            source.get("document_language"),
            "|",
            source.get("document_version"),
            "|",
            source["download_status"]
        )

    print("-" * 60)

    print("来源统计:")

    for key, value in get_source_statistics().items():

        print(key, ":", value)

    print("-" * 60)

    print("默认 GD200A 资料选择:")

    selected = get_model_source(
        "INVT",
        "GD200A"
    )

    if selected:

        print(
            selected.get("document_title"),
            "|",
            selected.get("document_language"),
            "|",
            selected.get("document_version")
        )

    else:

        print("未找到 GD200A 资料")

    print("-" * 60)

    errors = validate_all_sources()

    if errors:

        print("来源配置检查失败:")

        for error in errors:

            print("[ERROR]", error)

    else:

        print("来源配置检查通过")

    print("=" * 60)


