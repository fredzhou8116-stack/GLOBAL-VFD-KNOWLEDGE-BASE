
# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# OFFICIAL SOURCES V1.2
# 全球变频器官方资料来源库
# =============================================

from datetime import datetime, timezone
from urllib.parse import urlparse


# =============================================
# 1. 项目基本信息
# =============================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.2"

LAST_UPDATED = datetime.now(
    timezone.utc
).strftime("%Y-%m-%dT%H:%M:%SZ")


# =============================================
# 2. 官方资料来源配置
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
# 3. 具体型号官方资料登记表
# =============================================

MODEL_SOURCES = {

    "INVT_GD200A": {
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
    }

}


# =============================================
# 4. 统一采集规则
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
# 5. 官方域名白名单
# =============================================

OFFICIAL_DOMAIN_ALLOWLIST = {

    "FUJI": [
        "fujielectric.com",
        "felib.fujielectric.co.jp"
    ]

}


# =============================================
# 6. URL辅助检查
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


# =============================================
# 7. 获取品牌资料来源
# =============================================

def get_brand_source(brand_code):

    if not isinstance(brand_code, str):
        return None

    brand_code = brand_code.upper().strip()

    return OFFICIAL_SOURCES.get(brand_code)


# =============================================
# 8. 获取全部品牌
# =============================================

def get_all_brands():

    return list(OFFICIAL_SOURCES.keys())


# =============================================
# 9. 获取资料入口
# =============================================

def get_download_url(brand_code):

    source = get_brand_source(brand_code)

    if not source:
        return None

    return source.get("download_url")


# =============================================
# 10. 获取具体型号资料来源
# =============================================

def get_model_source(brand_code, model_name):

    if not isinstance(brand_code, str):
        return None

    if not isinstance(model_name, str):
        return None

    brand_code = brand_code.upper().strip()
    model_name = model_name.upper().strip()

    for source in MODEL_SOURCES.values():

        if (
            source.get("brand_code") == brand_code
            and source.get("model_name", "").upper()
            == model_name
        ):

            return source.copy()

    return None


# =============================================
# 11. 获取全部型号资料登记
# =============================================

def get_all_model_sources():

    return {
        key: value.copy()
        for key, value in MODEL_SOURCES.items()
    }


# =============================================
# 12. 创建品牌资料采集任务
# =============================================

def create_collection_task(brand_code, model_name=None):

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
# 13. 创建具体型号采集任务
# =============================================

def create_model_collection_task(brand_code, model_name):

    base_task = create_collection_task(
        brand_code,
        model_name
    )

    if not base_task:
        return None

    model_source = get_model_source(
        brand_code,
        model_name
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
        "document_version": model_source.get("document_version"),
        "source_verification_status":
            model_source.get("source_verification_status"),
        "download_status": model_source.get("download_status"),
        "manual_verified":
            model_source.get("manual_verified", False),
        "approved": model_source.get("approved", False),
        "task_status": "pending_download"

    })

    return base_task


# =============================================
# 14. 检查品牌来源配置完整性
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

    return errors


# =============================================
# 15. 检查具体型号资料来源
# =============================================

def validate_model_sources():

    errors = []

    for source_id, source in MODEL_SOURCES.items():

        required_fields = [
            "brand_code",
            "series",
            "model_name",
            "document_title",
            "source_url",
            "document_type"
        ]

        for field in required_fields:

            if not source.get(field):

                errors.append(
                    f"{source_id}: 缺少字段 {field}"
                )

        brand = OFFICIAL_SOURCES.get(
            source.get("brand_code")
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
                source.get("brand_code"),
                []
            )
        ):

            errors.append(
                f"{source_id}: 资料来源不属于品牌官方网站域名"
            )

        if source.get("approved") is True:

            errors.append(
                f"{source_id}: 来源登记表不得直接批准参数入库"
            )

        if source.get("manual_verified") is not False:

            errors.append(
                f"{source_id}: 初始资料必须等待人工核验"
            )

    return errors


# =============================================
# 16. 综合来源检查
# =============================================

def validate_all_sources():

    errors = []

    errors.extend(
        validate_sources()
    )

    errors.extend(
        validate_model_sources()
    )

    return errors


# =============================================
# 17. 程序入口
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
            source["document_version"],
            "|",
            source["source_verification_status"]
        )

    errors = validate_all_sources()

    print("-" * 60)

    if errors:

        print("来源配置检查失败:")

        for error in errors:
            print("[ERROR]", error)

    else:

        print("来源配置检查通过")

    print("=" * 60)


