
# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# TEST OFFICIAL SOURCES
# VERSION: V1.0
# =============================================

import unittest

from collectors import official_sources as sources


class TestOfficialSources(unittest.TestCase):

    # -----------------------------------------
    # 1. 品牌配置测试
    # -----------------------------------------

    def test_brand_count(self):

        self.assertEqual(
            len(sources.get_all_brands()),
            10
        )

    def test_required_brands_exist(self):

        expected = [
            "INVT",
            "DELTA",
            "ABB",
            "SIEMENS",
            "SCHNEIDER",
            "MITSUBISHI",
            "INOVANCE",
            "DANFOSS",
            "FUJI",
            "YASKAWA"
        ]

        for brand in expected:

            with self.subTest(brand=brand):

                self.assertIn(
                    brand,
                    sources.get_all_brands()
                )

    def test_brand_source_exists(self):

        for brand in sources.get_all_brands():

            with self.subTest(brand=brand):

                source = sources.get_brand_source(brand)

                self.assertIsInstance(source, dict)

                self.assertTrue(
                    source.get("brand_name")
                )

                self.assertTrue(
                    source.get("official_website")
                )

                self.assertTrue(
                    source.get("download_url")
                )

    def test_brand_code_case_insensitive(self):

        self.assertEqual(
            sources.get_brand_source("invt"),
            sources.get_brand_source("INVT")
        )

    def test_invalid_brand_returns_none(self):

        self.assertIsNone(
            sources.get_brand_source("UNKNOWN")
        )

    def test_invalid_brand_type_returns_none(self):

        self.assertIsNone(
            sources.get_brand_source(None)
        )

    # -----------------------------------------
    # 2. URL检查测试
    # -----------------------------------------

    def test_valid_http_url(self):

        self.assertTrue(
            sources.is_valid_http_url(
                "https://www.invt.com"
            )
        )

    def test_valid_http_url_without_www(self):

        self.assertTrue(
            sources.is_valid_http_url(
                "https://invt.com"
            )
        )

    def test_invalid_url(self):

        invalid_urls = [
            "",
            None,
            "not-a-url",
            "ftp://example.com/file.pdf",
            "https://",
            "javascript:alert(1)"
        ]

        for url in invalid_urls:

            with self.subTest(url=url):

                self.assertFalse(
                    sources.is_valid_http_url(url)
                )

    def test_official_domain_match(self):

        self.assertTrue(
            sources.is_official_domain(
                "https://www.invt.com/manual.pdf",
                "https://www.invt.com"
            )
        )

    def test_official_domain_subdomain_match(self):

        self.assertTrue(
            sources.is_official_domain(
                "https://support.invt.com/manual.pdf",
                "https://www.invt.com"
            )
        )

    def test_unofficial_domain_rejected(self):

        self.assertFalse(
            sources.is_official_domain(
                "https://invt.example.com/manual.pdf",
                "https://www.invt.com"
            )
        )

    def test_similar_domain_rejected(self):

        self.assertFalse(
            sources.is_official_domain(
                "https://fakeinvt.com/manual.pdf",
                "https://www.invt.com"
            )
        )

    # -----------------------------------------
    # 3. 品牌来源完整性测试
    # -----------------------------------------

    def test_brand_sources_validation(self):

        errors = sources.validate_sources()

        self.assertEqual(
            errors,
            [],
            msg=str(errors)
        )

    def test_all_sources_validation(self):

        errors = sources.validate_all_sources()

        self.assertEqual(
            errors,
            [],
            msg=str(errors)
        )

    def test_no_example_com_as_official_source(self):

        for brand, source in sources.OFFICIAL_SOURCES.items():

            urls = [
                source.get("official_website"),
                source.get("product_url"),
                source.get("download_url"),
                source.get("support_url")
            ]

            for url in urls:

                with self.subTest(brand=brand, url=url):

                    self.assertNotIn(
                        "example.com",
                        url.lower()
                    )

    # -----------------------------------------
    # 4. 型号资料登记测试
    # -----------------------------------------

    def test_gd200a_source_exists(self):

        model = sources.get_model_source(
            "INVT",
            "GD200A"
        )

        self.assertIsNotNone(model)

        self.assertEqual(
            model["brand_code"],
            "INVT"
        )

        self.assertEqual(
            model["series"],
            "GD200A"
        )

        self.assertEqual(
            model["model_name"],
            "GD200A"
        )

    def test_model_lookup_case_insensitive(self):

        model = sources.get_model_source(
            "invt",
            "gd200a"
        )

        self.assertIsNotNone(model)

    def test_unknown_model_returns_none(self):

        self.assertIsNone(
            sources.get_model_source(
                "INVT",
                "UNKNOWN_MODEL"
            )
        )

    def test_invalid_model_lookup_type(self):

        self.assertIsNone(
            sources.get_model_source(
                None,
                "GD200A"
            )
        )

        self.assertIsNone(
            sources.get_model_source(
                "INVT",
                None
            )
        )

    def test_all_model_sources_returns_copy(self):

        model_sources = sources.get_all_model_sources()

        self.assertIsInstance(
            model_sources,
            dict
        )

        self.assertIn(
            "INVT_GD200A",
            model_sources
        )

        model_sources.clear()

        self.assertIn(
            "INVT_GD200A",
            sources.MODEL_SOURCES
        )

    def test_model_source_validation(self):

        errors = sources.validate_model_sources()

        self.assertEqual(
            errors,
            [],
            msg=str(errors)
        )

    # -----------------------------------------
    # 5. 采集任务测试
    # -----------------------------------------

    def test_create_brand_collection_task(self):

        task = sources.create_collection_task(
            "INVT",
            "GD200A"
        )

        self.assertIsInstance(task, dict)

        self.assertEqual(
            task["brand_code"],
            "INVT"
        )

        self.assertEqual(
            task["model_name"],
            "GD200A"
        )

        self.assertEqual(
            task["task_status"],
            "pending"
        )

    def test_create_task_for_unknown_brand(self):

        self.assertIsNone(
            sources.create_collection_task(
                "UNKNOWN",
                "MODEL"
            )
        )

    def test_create_gd200a_model_task(self):

        task = sources.create_model_collection_task(
            "INVT",
            "GD200A"
        )

        self.assertIsInstance(task, dict)

        self.assertTrue(
            task["model_source_found"]
        )

        self.assertEqual(
            task["series"],
            "GD200A"
        )

        self.assertEqual(
            task["task_status"],
            "pending_download"
        )

    def test_create_unknown_model_task(self):

        task = sources.create_model_collection_task(
            "INVT",
            "UNKNOWN_MODEL"
        )

        self.assertIsInstance(task, dict)

        self.assertFalse(
            task["model_source_found"]
        )

        self.assertEqual(
            task["task_status"],
            "pending_source_discovery"
        )

    def test_create_unknown_brand_model_task(self):

        self.assertIsNone(
            sources.create_model_collection_task(
                "UNKNOWN",
                "MODEL"
            )
        )

    # -----------------------------------------
    # 6. 人工审核安全测试
    # -----------------------------------------

    def test_automatic_approval_disabled(self):

        self.assertFalse(
            sources.COLLECTION_RULES[
                "automatic_approval"
            ]
        )

    def test_automatic_publish_disabled(self):

        self.assertFalse(
            sources.COLLECTION_RULES[
                "automatic_publish"
            ]
        )

    def test_manual_review_required(self):

        self.assertTrue(
            sources.COLLECTION_RULES[
                "manual_review_required"
            ]
        )

    def test_unverified_source_import_disabled(self):

        self.assertFalse(
            sources.COLLECTION_RULES[
                "allow_unverified_source_import"
            ]
        )

    def test_gd200a_not_automatically_approved(self):

        model = sources.get_model_source(
            "INVT",
            "GD200A"
        )

        self.assertFalse(
            model["approved"]
        )

        self.assertFalse(
            model["manual_verified"]
        )

    def test_model_task_not_approved(self):

        task = sources.create_model_collection_task(
            "INVT",
            "GD200A"
        )

        self.assertFalse(
            task["approved"]
        )

        self.assertFalse(
            task["manual_verified"]
        )

    def test_all_brands_require_manual_verification(self):

        for brand, source in sources.OFFICIAL_SOURCES.items():

            with self.subTest(brand=brand):

                self.assertTrue(
                    source["requires_manual_verification"]
                )

    # -----------------------------------------
    # 7. 文档类型和采集规则测试
    # -----------------------------------------

    def test_document_types_not_empty(self):

        for brand, source in sources.OFFICIAL_SOURCES.items():

            with self.subTest(brand=brand):

                self.assertIsInstance(
                    source["document_types"],
                    list
                )

                self.assertGreater(
                    len(source["document_types"]),
                    0
                )

    def test_pdf_is_preferred(self):

        self.assertEqual(
            sources.COLLECTION_RULES[
                "preferred_file_type"
            ],
            ".pdf"
        )

    def test_official_source_only(self):

        self.assertTrue(
            sources.COLLECTION_RULES[
                "official_source_only"
            ]
        )

    def test_model_match_required(self):

        self.assertTrue(
            sources.COLLECTION_RULES[
                "require_model_match"
            ]
        )

    def test_sha256_required(self):

        self.assertTrue(
            sources.COLLECTION_RULES[
                "require_file_sha256"
            ]
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
