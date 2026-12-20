# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# VERSION: V1.0
# 全球变频器参数与技术资料库
# =============================================

PROJECT_NAME = "GLOBAL VFD KNOWLEDGE BASE"
VERSION = "V1.0"

# =============================================
# 1. 首批品牌
# =============================================

BRANDS = {
    "INVT": "英威腾",
    "DELTA": "台达",
    "ABB": "ABB",
    "SIEMENS": "西门子",
    "SCHNEIDER": "施耐德",
    "MITSUBISHI": "三菱",
    "INOVANCE": "汇川",
    "DANFOSS": "丹佛斯",
    "FUJI": "富士",
    "YASKAWA": "安川",
}

# =============================================
# 2. 资料分类
# =============================================

DATA_CATEGORIES = [
    "parameters",
    "fault_codes",
    "commissioning",
    "parameter_mapping",
]

# =============================================
# 3. 资料来源优先级
# =============================================

SOURCE_PRIORITY = [
    "official_manual",
    "official_technical_document",
    "official_faq",
    "authorized_document",
    "third_party_reference",
]

# =============================================
# 4. 自动采集设置
# =============================================

COLLECTION_SETTINGS = {
    "auto_update": True,
    "update_interval": "daily",
    "download_manuals": True,
    "parse_pdf": True,
    "extract_parameters": True,
    "extract_fault_codes": True,
    "extract_commissioning": True,
    "build_parameter_mapping": True,
}

# =============================================
# 5. 数据质量规则
# =============================================

DATA_QUALITY = {
    "require_brand": True,
    "require_model": True,
    "require_source": True,
    "require_manual_version": True,
    "require_page_number": True,
    "allow_unverified_values": False,
    "preserve_original_manual": True,
}

# =============================================
# 6. 数据库路径
# =============================================

DATABASE_DIR = "database"
MANUALS_DIR = "manuals"
REPORTS_DIR = "reports"

DATABASE_FILES = {
    "brands": "database/brands.json",
    "models": "database/models.json",
    "parameters": "database/parameters.json",
    "fault_codes": "database/fault_codes.json",
    "commissioning": "database/commissioning.json",
    "parameter_mapping": "database/parameter_mapping.json",
}

print("GLOBAL VFD KNOWLEDGE BASE")
print("VERSION:", VERSION)
print("BRANDS:", len(BRANDS))
print("CONFIG LOADED")
