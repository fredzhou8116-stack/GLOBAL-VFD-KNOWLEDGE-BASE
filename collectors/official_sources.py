# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# OFFICIAL SOURCES V1.0
# 全球变频器官方资料来源库
# =============================================

from datetime import datetime, timezone


# =============================================
# 1. 项目基本信息
# =============================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.0"

LAST_UPDATED = datetime.now(
    timezone.utc
).strftime("%Y-%m-%dT%H:%M:%SZ")


# =============================================
# 2. 官方资料来源配置
# =============================================

OFFICIAL_SOURCES = {

    # -----------------------------------------
    # 英威腾 INVT
    # -----------------------------------------

    "INVT": {
        "brand_name": "英威腾",
        "english_name": "INVT",
        "country": "中国",

        "official_website": "https://www.invt.com",

        "product_url":
            "https://www.invt.com/variable-frequency-drive",

        "download_url":
            "https://www.invt.com/download",

        "support_url":
            "https://www.invt.com/support",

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


    # -----------------------------------------
    # 台达 DELTA
    # -----------------------------------------

    "DELTA": {
        "brand_name": "台达",
        "english_name": "Delta",
        "country": "中国台湾",

        "official_website": "https://www.deltaww.com",

        "product_url":
            "https://www.deltaww.com/ia_portal/en/service.htm",

        "download_url":
            "https://www.deltaww.com/IA/downloadcenter/Download_EN_Drive.html",

        "support_url":
            "https://www.deltaww.com/ia_portal/en/service.htm",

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


    # -----------------------------------------
    # ABB
    # -----------------------------------------

    "ABB": {
        "brand_name": "ABB",
        "english_name": "ABB",
        "country": "瑞士",

        "official_website": "https://www.abb.com",

        "product_url":
            "https://www.abb.com/global/en/areas/motion",

        "download_url":
            "https://library.abb.com/",

        "support_url":
            "https://www.abb.com/global/en/areas/motion/digital-tools/abb-access",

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


    # -----------------------------------------
    # 西门子 SIEMENS
    # -----------------------------------------

    "SIEMENS": {
        "brand_name": "西门子",
        "english_name": "Siemens",
        "country": "德国",

        "official_website": "https://www.siemens.com",

        "product_url":
            "https://www.siemens.com/en-us/products/drives/",

        "download_url":
            "https://support.industry.siemens.com/cs/ww/en/",

        "support_url":
            "https://www.siemens.com/en-us/support/documentation-downloads/",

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


    # -----------------------------------------
    # 施耐德 SCHNEIDER
    # -----------------------------------------

    "SCHNEIDER": {
        "brand_name": "施耐德",
        "english_name": "Schneider Electric",
        "country": "法国",

        "official_website": "https://www.se.com",

        "product_url":
            "https://www.se.com/ww/en/work/products/industrial-automation-control/",

        "download_url":
            "https://www.se.com/ww/en/download/",

        "support_url":
            "https://www.se.com/ww/en/work/support/",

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


    # -----------------------------------------
    # 三菱 MITSUBISHI
    # -----------------------------------------

    "MITSUBISHI": {
        "brand_name": "三菱",
        "english_name": "Mitsubishi Electric",
        "country": "日本",

        "official_website":
            "https://www.mitsubishielectric.com",

        "product_url":
            "https://www.mitsubishielectric.com/fa/",

        "download_url":
            "https://www.mitsubishielectric.com/fa/download/",

        "support_url":
            "https://fa-faq.mitsubishielectric.com/",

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


    # -----------------------------------------
    # 汇川 INOVANCE
    # -----------------------------------------

    "INOVANCE": {
        "brand_name": "汇川",
        "english_name": "Inovance",
        "country": "中国",

        "official_website":
            "https://www.inovance.com",

        "product_url":
            "https://www.inovance.com/global/",

        "download_url":
            "https://www.inovance.com/global/support/download-documentation.html",

        "support_url":
            "https://www.inovance.com/global/",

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


    # -----------------------------------------
    # 丹佛斯 DANFOSS
    # -----------------------------------------

    "DANFOSS": {
        "brand_name": "丹佛斯",
        "english_name": "Danfoss",
        "country": "丹麦",

        "official_website":
            "https://www.danfoss.com",

        "product_url":
            "https://www.danfoss.com/en/products/dds/",

        "download_url":
            "https://www.danfoss.com/en/about-danfoss/our-businesses/drives/drives-technical-documentation/",

        "support_url":
            "https://www.danfoss.com/en/service-and-support/",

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


    # -----------------------------------------
    # 富士 FUJI
    # -----------------------------------------

    "FUJI": {
        "brand_name": "富士",
        "english_name": "Fuji Electric",
        "country": "日本",

        "official_website":
            "https://www.fujielectric.com",

        "product_url":
            "https://www.fujielectric.com/products/other/drive.html",

        "download_url":
            "https://www.fujielectric.com/products/other/drive-download.html",

        "support_url":
            "https://felib.fujielectric.co.jp/en/",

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


    # -----------------------------------------
    # 安川 YASKAWA
    # -----------------------------------------

    "YASKAWA": {
        "brand_name": "安川",
        "english_name": "Yaskawa",
        "country": "日本",

        "official_website":
            "https://www.yaskawa.com",

        "product_url":
            "https://www.yaskawa.com/products/drives",

        "download_url":
            "https://www.yaskawa.com/products/drives/drive-manuals",

        "support_url":
            "https://www.yaskawa.com",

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
# 3. 统一采集规则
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

    "automatic_publish": False,

    "manual_review_required": True,

    "respect_website_terms": True,

    "respect_robots_txt": True,

    "respect_access_controls": True
}


# =============================================
# 4. 获取品牌资料来源
# =============================================

def get_brand_source(brand_code):

    brand_code = brand_code.upper().strip()

    return OFFICIAL_SOURCES.get(brand_code)


# =============================================
# 5. 获取全部品牌
# =============================================

def get_all_brands():

    return list(OFFICIAL_SOURCES.keys())


# =============================================
# 6. 获取资料入口
# =============================================

def get_download_url(brand_code):

    source = get_brand_source(brand_code)

    if not source:
        return None

    return source.get("download_url")


# =============================================
# 7. 生成资料采集任务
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
# 8. 检查来源配置完整性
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

        if source.get("automation_mode") not in [
            "discover_only",
            "manual",
            "authorized_api"
        ]:

            errors.append(
                f"{brand_code}: automation_mode 不合法"
            )

    return errors


# =============================================
# 9. 程序入口
# =============================================

if __name__ == "__main__":

    print("=" * 55)
    print("GLOBAL VFD KNOWLEDGE BASE")
    print("OFFICIAL SOURCES V1.0")
    print("=" * 55)

    print("品牌总数:", len(OFFICIAL_SOURCES))

    for brand_code, source in OFFICIAL_SOURCES.items():

        print(
            brand_code,
            "|",
            source["brand_name"],
            "|",
            source["download_url"]
        )

    errors = validate_sources()

    print("-" * 55)

    if errors:

        print("来源配置检查失败:")

        for error in errors:
            print("[ERROR]", error)

    else:

        print("来源配置检查通过")

    print("=" * 55)
