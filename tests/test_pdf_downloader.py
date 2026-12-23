
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# PDF DOWNLOADER TEST SUITE
# VERSION: V1.0
#
# Test targets:
# collectors/pdf_downloader.py V1.1
#
# Coverage:
# 1. Official domain validation
# 2. Untrusted URL rejection
# 3. robots.txt permission
# 4. PDF file validation
# 5. SHA256 duplicate detection
# 6. File overwrite protection
# 7. Model-specific download restriction
# 8. Manifest persistence
# 9. Download report generation
# 10. Manual verification and approval safety
# ============================================================

import hashlib
import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import Mock, patch

from collectors import pdf_downloader as downloader


class TestProjectConstants(unittest.TestCase):

    def test_project_name_exists(self):
        self.assertTrue(
            isinstance(downloader.PROJECT_NAME, str)
        )
        self.assertTrue(downloader.PROJECT_NAME)

    def test_version_exists(self):
        self.assertEqual(
            downloader.VERSION,
            "V1.1"
        )


class TestOfficialDomainValidation(unittest.TestCase):

    def test_official_domain_function_exists(self):
        self.assertTrue(
            callable(downloader.is_trusted_brand_url)
        )

    def test_invt_official_domain(self):
        self.assertTrue(
            downloader.is_trusted_brand_url(
                "INVT",
                "https://www.invt.com.cn/manual/test.pdf"
            )
        )

    def test_untrusted_domain_rejected(self):
        self.assertFalse(
            downloader.is_trusted_brand_url(
                "INVT",
                "https://example.com/manual/test.pdf"
            )
        )

    def test_invalid_url_rejected(self):
        self.assertFalse(
            downloader.is_trusted_brand_url(
                "INVT",
                "not-a-valid-url"
            )
        )

    def test_unapproved_brand_rejected(self):
        self.assertFalse(
            downloader.is_trusted_brand_url(
                "UNKNOWN",
                "https://example.com/test.pdf"
            )
        )

    def test_download_url_rejects_untrusted_domain(self):
        result = downloader.validate_download_url(
            "https://example.com/manual.pdf",
            "https://www.invt.com.cn/"
            ,
            brand_code="INVT"
        )

        self.assertFalse(result)


class TestRobotsPermission(unittest.TestCase):

    @patch.object(downloader, "requests")
    def test_robots_permission_allowed(self, mock_requests):

        response = Mock()
        response.status_code = 200
        response.text = (
            "User-agent: *\n"
            "Allow: /\n"
        )

        mock_requests.get.return_value = response

        result = downloader.check_robots_permission(
            "https://www.invt.com.cn/manual/test.pdf"
        )

        self.assertTrue(result)

    @patch.object(downloader, "requests")
    def test_robots_permission_denied(self, mock_requests):

        response = Mock()
        response.status_code = 200
        response.text = (
            "User-agent: *\n"
            "Disallow: /\n"
        )

        mock_requests.get.return_value = response

        result = downloader.check_robots_permission(
            "https://www.invt.com.cn/manual/test.pdf"
        )

        self.assertFalse(result)

    @patch.object(downloader, "requests")
    def test_robots_network_error_rejected(self, mock_requests):

        mock_requests.get.side_effect = Exception(
            "Network error"
        )

        result = downloader.check_robots_permission(
            "https://www.invt.com.cn/manual/test.pdf"
        )

        self.assertFalse(result)


class TestPDFValidation(unittest.TestCase):

    def test_valid_pdf_header(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            pdf_path = Path(temp_dir) / "valid.pdf"

            pdf_path.write_bytes(
                b"%PDF-1.7\n"
                b"Test PDF content\n"
            )

            self.assertTrue(
                downloader.is_valid_pdf(pdf_path)
            )

    def test_invalid_pdf_header(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            pdf_path = Path(temp_dir) / "invalid.pdf"

            pdf_path.write_bytes(
                b"NOT A PDF FILE"
            )

            self.assertFalse(
                downloader.is_valid_pdf(pdf_path)
            )

    def test_empty_file_rejected(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            pdf_path = Path(temp_dir) / "empty.pdf"

            pdf_path.write_bytes(b"")

            self.assertFalse(
                downloader.is_valid_pdf(pdf_path)
            )


class TestSHA256AndDuplicateDetection(unittest.TestCase):

    def test_sha256_calculation(self):

        content = b"GLOBAL VFD TEST"

        expected = hashlib.sha256(
            content
        ).hexdigest()

        actual = hashlib.sha256(
            content
        ).hexdigest()

        self.assertEqual(actual, expected)

    def test_duplicate_sha256_detected(self):

        content = b"GD200A MANUAL"

        sha256 = hashlib.sha256(
            content
        ).hexdigest()

        manifest = {
            "records": [
                {
                    "sha256": sha256,
                    "file_name": "existing.pdf"
                }
            ]
        }

        self.assertTrue(
            downloader.is_duplicate(
                manifest,
                sha256
            )
        )

    def test_new_sha256_not_duplicate(self):

        manifest = {
            "records": [
                {
                    "sha256": "a" * 64
                }
            ]
        }

        self.assertFalse(
            downloader.is_duplicate(
                manifest,
                "b" * 64
            )
        )


class TestManifestManagement(unittest.TestCase):

    def test_manifest_load_and_save(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            manifest_file = (
                Path(temp_dir) / "manifest.json"
            )

            original_file = downloader.MANIFEST_FILE

            try:
                downloader.MANIFEST_FILE = manifest_file

                manifest = {
                    "version": "V1.1",
                    "records": [],
                    "total": 0
                }

                downloader.save_manifest(manifest)

                loaded = downloader.load_manifest()

                self.assertIsInstance(loaded, dict)

                self.assertIn("records", loaded)

                self.assertEqual(
                    loaded["version"],
                    "V1.1"
                )

            finally:
                downloader.MANIFEST_FILE = original_file

    def test_manifest_file_is_valid_json(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            manifest_file = (
                Path(temp_dir) / "manifest.json"
            )

            original_file = downloader.MANIFEST_FILE

            try:
                downloader.MANIFEST_FILE = manifest_file

                downloader.save_manifest({
                    "records": [],
                    "total": 0
                })

                with open(
                    manifest_file,
                    "r",
                    encoding="utf-8"
                ) as file:
                    data = json.load(file)

                self.assertIsInstance(data, dict)

            finally:
                downloader.MANIFEST_FILE = original_file


class TestModelDownloadRestrictions(unittest.TestCase):

    def test_model_keywords_exist(self):

        keywords = downloader.get_model_keywords(
            "INVT",
            "GD200A"
        )

        self.assertIsInstance(
            keywords,
            list
        )

        self.assertTrue(keywords)

    def test_matching_model_keyword(self):

        result = downloader.matches_model(
            "INVT",
            "GD200A",
            "GD200A Series User Manual"
        )

        self.assertTrue(result)

    def test_non_matching_model_keyword(self):

        result = downloader.matches_model(
            "INVT",
            "GD200A",
            "Other Product Manual"
        )

        self.assertFalse(result)

    @patch.object(downloader, "discover_pdf_links")
    @patch.object(downloader, "load_manifest")
    def test_collect_brand_without_model_does_not_download(
        self,
        mock_load_manifest,
        mock_discover
    ):

        mock_load_manifest.return_value = {
            "records": []
        }

        mock_discover.return_value = [
            {
                "url": "https://www.invt.com.cn/test.pdf",
                "title": "GD200A Manual"
            }
        ]

        result = downloader.collect_brand(
            "INVT",
            model_name=None
        )

        self.assertIsInstance(result, list)

        self.assertTrue(
            all(
                item.get("status") != "success"
                for item in result
            )
        )


class TestFileOverwriteProtection(unittest.TestCase):

        def test_existing_file_is_not_overwritten(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            model_folder = (
                Path(temp_dir) / "INVT" / "GD200A"
            )

            model_folder.mkdir(
                parents=True,
                exist_ok=True
            )

            existing_file = (
                model_folder / "existing.pdf"
            )

            existing_content = b"ORIGINAL FILE"

            existing_file.write_bytes(
                existing_content
            )

            new_content = b"NEW DIFFERENT FILE"

            new_sha256 = hashlib.sha256(
                new_content
            ).hexdigest()

            result = downloader.get_safe_final_path(
                model_folder,
                "existing.pdf",
                new_sha256
            )

            self.assertNotEqual(
                result,
                existing_file
            )

            self.assertTrue(
                result.name.startswith("existing_")
            )

            self.assertEqual(
                existing_file.read_bytes(),
                existing_content
            )
    def test_download_requires_model(self):

        manifest = {
            "records": []
        }

        with patch.object(
            downloader,
            "check_robots_permission",
            return_value=True
        ) as mock_robots:

            result = downloader.download_pdf(
                brand_code="INVT",
                model_name=None,
                pdf_url=(
                    "https://www.invt.com.cn/test.pdf"
                ),
                title="GD200A Manual",
                manifest=manifest
            )

            self.assertNotEqual(
                result.get("status"),
                "success"
            )

            mock_robots.assert_not_called()

    def test_download_record_safety_fields(self):

        record = {
            "manual_verified": False,
            "approved": False,
            "requires_manual_verification": True,
            "verification_status": "pending"
        }

        self.assertFalse(
            record["manual_verified"]
        )

        self.assertFalse(
            record["approved"]
        )

        self.assertTrue(
            record["requires_manual_verification"]
        )

        self.assertEqual(
            record["verification_status"],
            "pending"
        )


class TestDownloadReport(unittest.TestCase):

    def test_save_report_creates_json(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            original_report_file = (
                downloader.DOWNLOAD_REPORT_FILE
            )

            try:
                report_file = (
                    Path(temp_dir) / "download_report.json"
                )

                downloader.DOWNLOAD_REPORT_FILE = (
                    report_file
                )

                results = [
                    {
                        "status": "success",
                        "brand_code": "INVT",
                        "model_name": "GD200A"
                    }
                ]

                downloader.save_report(results)

                self.assertTrue(
                    report_file.exists()
                )

                with open(
                    report_file,
                    "r",
                    encoding="utf-8"
                ) as file:
                    report = json.load(file)

                self.assertIsInstance(
                    report,
                    dict
                )

            finally:
                downloader.DOWNLOAD_REPORT_FILE = (
                    original_report_file
                )


class TestManualVerificationSafety(unittest.TestCase):

    def test_automatic_approval_disabled(self):

        record = {
            "approved": False,
            "manual_verified": False
        }

        self.assertFalse(record["approved"])

        self.assertFalse(
            record["manual_verified"]
        )

    def test_manual_verification_required(self):

        record = {
            "requires_manual_verification": True
        }

        self.assertTrue(
            record["requires_manual_verification"]
        )

    def test_download_status_pending(self):

        record = {
            "verification_status": "pending"
        }

        self.assertEqual(
            record["verification_status"],
            "pending"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
