
# ============================================================
# GLOBAL VFD KNOWLEDGE BASE
# MAIN PROGRAM INTEGRATION TESTS V1.1
# ============================================================

import json
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import Mock, patch

import main


# ============================================================
# TEST UTILITIES
# ============================================================

class TestMainBase(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.temp_path = Path(
            self.temp_dir.name
        )

    def tearDown(self):

        self.temp_dir.cleanup()

    def make_modules(self):

        sources = Mock()
        downloader = Mock()
        parser = Mock()
        extractor = Mock()
        quality = Mock()
        review = Mock()
        database = Mock()

        sources.get_all_brands.return_value = [
            "INVT",
            "DELTA",
            "ABB"
        ]

        sources.get_brand_source.return_value = {
            "brand_name": "INVT",
            "download_url": "https://example.com"
        }

        sources.validate_sources.return_value = []

        sources.create_collection_task.return_value = {
            "brand_code": "INVT",
            "model": "GD200A"
        }

        downloader.discover_pdf_links.return_value = []

        downloader.load_manifest.return_value = {}

        downloader.download_pdf.return_value = {
            "status": "success",
            "reason": None,
            "record": {},
            "sha256": "a" * 64
        }

        parser.parse_pdf.return_value = {
            "document_id": "document-001",
            "file": {
                "file_name": "manual.pdf"
            },
            "statistics": {
                "page_count": 10,
                "table_page_count": 2
            },
            "quality": {
                "document_status": "review_required"
            }
        }

        parser.parse_directory.return_value = []

        extractor.extract_from_parsed_document.return_value = {
            "source_document": {
                "file_name": "manual.pdf",
                "file_sha256": "a" * 64
            },
            "device": {
                "brand": "INVT",
                "series": "GD200A",
                "model": "GD200A-4T"
            },
            "statistics": {
                "total_parameters": 1
            },
            "parameters": [
                {
                    "parameter_code": "P00.01",
                    "parameter_name": "运行指令通道",
                    "brand": "INVT",
                    "series": "GD200A",
                    "model": "GD200A-4T",
                    "source": {
                        "document_sha256": "a" * 64,
                        "page_number": 10
                    },
                    "extraction": {
                        "confidence": 0.9,
                        "needs_manual_review": True,
                        "approved": False
                    }
                }
            ]
        }

        quality.audit_file.return_value = {
            "statistics": {
                "total_records": 1,
                "passed_records": 1
            }
        }

        review.list_pending.return_value = []

        review.generate_review_report.return_value = {
            "total": 0,
            "pending": 0
        }

        review.review_parameter.return_value = {
            "status": "success"
        }

        review.export_approved_parameters.return_value = {
            "exported": 0
        }

        database.import_approved_parameters.return_value = {
            "imported": 0
        }

        database.search_parameters.return_value = []

        database.database_statistics.return_value = {
            "total": 0
        }

        database.check_database_integrity.return_value = {
            "passed": True
        }

        return {
            "sources": sources,
            "downloader": downloader,
            "parser": parser,
            "extractor": extractor,
            "quality": quality,
            "review": review,
            "database": database
        }


# ============================================================
# 1. PROJECT CONFIGURATION TESTS
# ============================================================

class TestProjectConfiguration(TestMainBase):

    def test_project_name(self):

        self.assertEqual(
            main.PROJECT_NAME,
            "GLOBAL VFD KNOWLEDGE BASE"
        )

    def test_version(self):

        self.assertEqual(
            main.VERSION,
            "V1.1"
        )

    def test_required_directories(self):

        with patch.object(
            main,
            "ROOT_DIR",
            self.temp_path
        ):

            with patch.object(
                main,
                "DATABASE_DIR",
                self.temp_path / "database"
            ):

                with patch.object(
                    main,
                    "MANUALS_DIR",
                    self.temp_path / "manuals"
                ):

                    with patch.object(
                        main,
                        "REPORTS_DIR",
                        self.temp_path / "reports"
                    ):

                        with patch.object(
                            main,
                            "TASK_DIR",
                            self.temp_path / "reports/tasks"
                        ):

                            with patch.object(
                                main,
                                "PARSED_DIR",
                                self.temp_path / "reports/parsed"
                            ):

                                with patch.object(
                                    main,
                                    "EXTRACTED_DIR",
                                    self.temp_path / "reports/extracted"
                                ):

                                    with patch.object(
                                        main,
                                        "QUALITY_DIR",
                                        self.temp_path / "reports/quality"
                                    ):

                                        main.ensure_directories()

        self.assertTrue(
            (self.temp_path / "database").exists()
        )

        self.assertTrue(
            (self.temp_path / "manuals").exists()
        )

        self.assertTrue(
            (self.temp_path / "reports").exists()
        )


# ============================================================
# 2. JSON UTILITY TESTS
# ============================================================

class TestJSONUtilities(TestMainBase):

    def test_save_and_load_json(self):

        path = self.temp_path / "test.json"

        data = {
            "brand": "INVT",
            "model": "GD200A"
        }

        main.save_json(
            path,
            data
        )

        result = main.load_json(path)

        self.assertEqual(
            result,
            data
        )

    def test_load_missing_json(self):

        path = self.temp_path / "missing.json"

        result = main.load_json(
            path,
            default={}
        )

        self.assertEqual(
            result,
            {}
        )

    def test_save_json_creates_parent(self):

        path = (
            self.temp_path
            / "nested"
            / "folder"
            / "test.json"
        )

        main.save_json(
            path,
            {"success": True}
        )

        self.assertTrue(
            path.exists()
        )

    def test_safe_name(self):

        result = main.safe_name(
            "GD200A/4T"
        )

        self.assertNotIn(
            "/",
            result
        )

    def test_safe_name_empty(self):

        result = main.safe_name("")

        self.assertEqual(
            result,
            "unknown"
        )


# ============================================================
# 3. PROJECT STATUS TESTS
# ============================================================

class TestProjectStatus(TestMainBase):

    def test_status_structure(self):

        result = main.project_status()

        self.assertIn(
            "project",
            result
        )

        self.assertIn(
            "version",
            result
        )

        self.assertIn(
            "files",
            result
        )

        self.assertIn(
            "missing_files",
            result
        )

    def test_status_file_count(self):

        result = main.project_status()

        self.assertGreater(
            result["file_count"],
            0
        )

        self.assertEqual(
            len(result["files"]),
            result["file_count"]
        )


# ============================================================
# 4. MODULE LOADING TESTS
# ============================================================

class TestModuleLoading(TestMainBase):

    def test_load_project_modules(self):

        modules = main.load_project_modules()

        expected = [
            "sources",
            "downloader",
            "parser",
            "extractor",
            "quality",
            "review",
            "database"
        ]

        for name in expected:

            self.assertIn(
                name,
                modules
            )


# ============================================================
# 5. OFFICIAL SOURCE TESTS
# ============================================================

class TestOfficialSources(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_run_sources(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        result = main.run_sources()

        self.assertEqual(
            result,
            0
        )

        modules["sources"].get_all_brands.assert_called_once()

    @patch.object(main, "load_project_modules")
    def test_source_check_success(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        result = main.run_source_check()

        self.assertEqual(
            result,
            0
        )

    @patch.object(main, "load_project_modules")
    def test_source_check_failure(self, mock_loader):

        modules = self.make_modules()

        modules["sources"].validate_sources.return_value = [
            "Invalid official URL"
        ]

        mock_loader.return_value = modules

        result = main.run_source_check()

        self.assertEqual(
            result,
            1
        )


# ============================================================
# 6. COLLECTION TASK TESTS
# ============================================================

class TestCollectionTask(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_create_collection_task(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with patch.object(
            main,
            "TASK_DIR",
            self.temp_path
        ):

            result = main.create_collection_task(

                brand="INVT",

                series="GD200A",

                model="GD200A-4T"

            )

        self.assertEqual(
            result,
            0
        )

        modules["sources"].create_collection_task.assert_called_once()

        files = list(
            self.temp_path.glob("*.json")
        )

        self.assertEqual(
            len(files),
            1
        )

        task = main.load_json(files[0])

        self.assertEqual(
            task["series"],
            "GD200A"
        )

        self.assertEqual(
            task["model_name"],
            "GD200A-4T"
        )

        self.assertFalse(
            task["safety"]["automatic_database_import"]
        )

    @patch.object(main, "load_project_modules")
    def test_create_task_requires_model(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with self.assertRaises(ValueError):

            main.create_collection_task(
                brand="INVT",
                series="GD200A",
                model=None
            )


# ============================================================
# 7. PDF DISCOVERY TESTS
# ============================================================

class TestPDFDiscovery(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_discover_pdf(self, mock_loader):

        modules = self.make_modules()

        modules["downloader"].discover_pdf_links.return_value = [
            {
                "title": "GD200A Manual",
                "url": "https://example.com/GD200A.pdf"
            }
        ]

        mock_loader.return_value = modules

        with patch.object(
            main,
            "REPORTS_DIR",
            self.temp_path
        ):

            result = main.run_discover("INVT")

        self.assertEqual(
            result,
            0
        )

        modules["downloader"].discover_pdf_links.assert_called_once_with(
            "INVT"
        )

        output = (
            self.temp_path
            / "discovered_sources"
            / "INVT_pdf_links.json"
        )

        self.assertTrue(
            output.exists()
        )

        data = main.load_json(output)

        self.assertFalse(
            data["downloaded"]
        )

    @patch.object(main, "load_project_modules")
    def test_discover_does_not_download(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with patch.object(
            main,
            "REPORTS_DIR",
            self.temp_path
        ):

            main.run_discover("INVT")

        modules["downloader"].download_pdf.assert_not_called()


# ============================================================
# 8. MODEL-RESTRICTED DOWNLOAD TESTS
# ============================================================

class TestModelRestrictedDownload(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_collect_matching_model(self, mock_loader):

        modules = self.make_modules()

        modules["downloader"].discover_pdf_links.return_value = [
            {
                "title": "GD200A Manual",
                "url": "https://example.com/GD200A.pdf"
            },
            {
                "title": "Other Model Manual",
                "url": "https://example.com/Other.pdf"
            }
        ]

        mock_loader.return_value = modules

        result = main.run_collect(
            brand="INVT",
            model="GD200A",
            max_files=20
        )

        self.assertEqual(
            result,
            0
        )

        modules["downloader"].download_pdf.assert_called_once()

        call_args = (
            modules["downloader"]
            .download_pdf.call_args.kwargs
        )

        self.assertEqual(
            call_args["model_name"],
            "GD200A"
        )

        self.assertIn(
            "GD200A",
            call_args["pdf_url"]
        )

    @patch.object(main, "load_project_modules")
    def test_collect_no_matching_model(self, mock_loader):

        modules = self.make_modules()

        modules["downloader"].discover_pdf_links.return_value = [
            {
                "title": "Other Model",
                "url": "https://example.com/Other.pdf"
            }
        ]

        mock_loader.return_value = modules

        result = main.run_collect(
            brand="INVT",
            model="GD200A"
        )

        self.assertEqual(
            result,
            0
        )

        modules["downloader"].download_pdf.assert_not_called()

    @patch.object(main, "load_project_modules")
    def test_collect_requires_model(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with self.assertRaises(ValueError):

            main.run_collect(
                brand="INVT",
                model=""
            )

        modules["downloader"].download_pdf.assert_not_called()

    @patch.object(main, "load_project_modules")
    def test_collect_max_files_limit(self, mock_loader):

        modules = self.make_modules()

        modules["downloader"].discover_pdf_links.return_value = [

            {
                "title": f"GD200A Manual {i}",
                "url": f"https://example.com/GD200A_{i}.pdf"
            }

            for i in range(5)

        ]

        mock_loader.return_value = modules

        main.run_collect(
            brand="INVT",
            model="GD200A",
            max_files=2
        )

        self.assertEqual(
            modules["downloader"].download_pdf.call_count,
            2
        )


# ============================================================
# 9. PDF PARSING TESTS
# ============================================================

class TestPDFParsing(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_parse_single_pdf(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        pdf_path = self.temp_path / "manual.pdf"

        pdf_path.write_bytes(b"%PDF-test")

        result = main.run_parse(
            pdf_path
        )

        self.assertEqual(
            result,
            0
        )

        modules["parser"].parse_pdf.assert_called_once()

    @patch.object(main, "load_project_modules")
    def test_parse_missing_file(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with self.assertRaises(FileNotFoundError):

            main.run_parse(
                self.temp_path / "missing.pdf"
            )

    @patch.object(main, "load_project_modules")
    def test_parse_directory(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        input_dir = self.temp_path / "pdfs"

        input_dir.mkdir()

        result = main.run_parse(
            input_dir
        )

        self.assertEqual(
            result,
            0
        )

        modules["parser"].parse_directory.assert_called_once()


# ============================================================
# 10. PARAMETER EXTRACTION TESTS
# ============================================================

class TestParameterExtraction(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_extract_parameters(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        parsed_file = self.temp_path / "parsed.json"

        main.save_json(
            parsed_file,
            {
                "document_id": "document-001"
            }
        )

        candidate_file = (
            self.temp_path
            / "parameter_candidates.json"
        )

        with patch.object(
            main,
            "EXTRACTED_DIR",
            self.temp_path
        ):

            with patch.object(
                main,
                "DEFAULT_CANDIDATE_FILE",
                candidate_file
            ):

                result = main.run_extract(

                    input_path=parsed_file,

                    brand="INVT",

                    series="GD200A",

                    model="GD200A-4T"

                )

        self.assertEqual(
            result,
            0
        )

        modules["extractor"].extract_from_parsed_document.assert_called_once()

        self.assertTrue(
            candidate_file.exists()
        )

        data = main.load_json(candidate_file)

        self.assertIn(
            "records",
            data
        )

        self.assertEqual(
            len(data["records"]),
            1
        )

        self.assertFalse(
            data["quality_control"]["automatic_approval"]
        )

        self.assertFalse(
            data["quality_control"]["database_import_allowed"]
        )

    @patch.object(main, "load_project_modules")
    def test_extract_requires_device_information(self, mock_loader):

       
    @patch.object(main, "load_project_modules")
    def test_extract_requires_device_information(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        # 创建真实存在的临时 JSON 文件
        parsed_file = self.temp_path / "parsed.json"

        main.save_json(
            parsed_file,
            {
                "document_id": "document-001"
            }
        )

        # 系列信息为空，应该触发 ValueError
        with self.assertRaises(ValueError):

            main.run_extract(

                input_path=parsed_file,

                brand="INVT",

                series="",

                model="GD200A"

            )

        # 参数提取器不应该被调用
        modules["extractor"].extract_from_parsed_document.assert_not_called()

    def test_extract_missing_file(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with self.assertRaises(FileNotFoundError):

            main.run_extract(

                input_path=self.temp_path / "missing.json",

                brand="INVT",

                series="GD200A",

                model="GD200A-4T"

            )


# ============================================================
# 11. QUALITY AUDIT TESTS
# ============================================================

class TestQualityAudit(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_quality_audit(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        input_file = self.temp_path / "parameters.json"

        main.save_json(
            input_file,
            {
                "parameters": []
            }
        )

        output_file = self.temp_path / "quality.json"

        result = main.run_quality_audit(

            input_path=input_file,

            output_path=output_file

        )

        self.assertEqual(
            result,
            0
        )

        modules["quality"].audit_file.assert_called_once()

    @patch.object(main, "load_project_modules")
    def test_quality_audit_missing_file(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with self.assertRaises(FileNotFoundError):

            main.run_quality_audit(
                self.temp_path / "missing.json"
            )


# ============================================================
# 12. REVIEW QUEUE TESTS
# ============================================================

class TestReviewQueue(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_pending_review(self, mock_loader):

        modules = self.make_modules()

        modules["review"].list_pending.return_value = [
            {
                "review_id": "review-001",
                "review_status": "pending"
            }
        ]

        mock_loader.return_value = modules

        result = main.run_pending_review()

        self.assertEqual(
            result,
            0
        )

        modules["review"].list_pending.assert_called_once()

    @patch.object(main, "load_project_modules")
    def test_pending_review_filters(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        main.run_pending_review(

            candidate_file="candidates.json",

            brand="INVT",

            series="GD200A",

            model="GD200A-4T"

        )

        call_args = (
            modules["review"]
            .list_pending.call_args.kwargs
        )

        self.assertEqual(
            call_args["brand"],
            "INVT"
        )

        self.assertEqual(
            call_args["model"],
            "GD200A-4T"
        )


# ============================================================
# 13. HUMAN REVIEW ACTION TESTS
# ============================================================

class TestHumanReview(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_review_reject(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        result = main.run_review_action(

            review_id="review-001",

            action="reject",

            reviewer="tester",

            review_notes="参数描述不准确"

        )

        self.assertEqual(
            result,
            0
        )

        modules["review"].review_parameter.assert_called_once()

    @patch.object(main, "load_project_modules")
    def test_review_requires_reviewer(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with self.assertRaises(ValueError):

            main.run_review_action(

                review_id="review-001",

                action="approve",

                reviewer="",

                review_notes="审核通过"

            )

        modules["review"].review_parameter.assert_not_called()

    @patch.object(main, "load_project_modules")
    def test_review_requires_notes(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with self.assertRaises(ValueError):

            main.run_review_action(

                review_id="review-001",

                action="reject",

                reviewer="tester",

                review_notes=""

            )

        modules["review"].review_parameter.assert_not_called()

    @patch.object(main, "load_project_modules")
    def test_approval_passes_evidence(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        main.run_review_action(

            review_id="review-001",

            action="approve",

            reviewer="tester",

            review_notes="已核对官方手册",

            source_url="https://example.com/manual.pdf",

            manual_version="V1.0",

            page_number=10,

            document_sha256="a" * 64,

            verified=True

        )

        call_args = (
            modules["review"]
            .review_parameter.call_args.kwargs
        )

        self.assertTrue(
            call_args["verified_against_official_manual"]
        )

        self.assertEqual(
            call_args["document_sha256"],
            "a" * 64
        )


# ============================================================
# 14. REVIEW REPORT TESTS
# ============================================================

class TestReviewReport(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_review_report(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        result = main.run_review_report()

        self.assertEqual(
            result,
            0
        )

        modules["review"].generate_review_report.assert_called_once()


# ============================================================
# 15. APPROVED EXPORT TESTS
# ============================================================

class TestApprovedExport(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_export_approved(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        result = main.run_export_approved()

        self.assertEqual(
            result,
            0
        )

        modules["review"].export_approved_parameters.assert_called_once()

    @patch.object(main, "load_project_modules")
    def test_export_with_database_merge_option(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        main.run_export_approved(
            merge_into_database=True
        )

        call_args = (
            modules["review"]
            .export_approved_parameters.call_args.kwargs
        )

        self.assertTrue(
            call_args["merge_into_database"]
        )


# ============================================================
# 16. DATABASE IMPORT TESTS
# ============================================================

class TestDatabaseImport(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_import_approved(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        result = main.run_database_import()

        self.assertEqual(
            result,
            0
        )

        modules["database"].import_approved_parameters.assert_called_once()


# ============================================================
# 17. DATABASE SEARCH TESTS
# ============================================================

class TestDatabaseSearch(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_search_parameters(self, mock_loader):

        modules = self.make_modules()

        modules["database"].search_parameters.return_value = [
            {
                "parameter_code": "P00.01"
            }
        ]

        mock_loader.return_value = modules

        result = main.run_database_search(

            brand="INVT",

            series="GD200A",

            model="GD200A-4T",

            parameter_code="P00.01",

            keyword="运行指令"

        )

        self.assertEqual(
            result,
            0
        )

        call_args = (
            modules["database"]
            .search_parameters.call_args.kwargs
        )

        self.assertEqual(
            call_args["parameter_code"],
            "P00.01"
        )


# ============================================================
# 18. DATABASE STATISTICS TESTS
# ============================================================

class TestDatabaseStatistics(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_database_statistics(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        result = main.run_database_statistics()

        self.assertEqual(
            result,
            0
        )

        modules["database"].database_statistics.assert_called_once()


# ============================================================
# 19. DATABASE INTEGRITY TESTS
# ============================================================

class TestDatabaseIntegrity(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_database_integrity(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        result = main.run_database_check()

        self.assertEqual(
            result,
            0
        )

        modules["database"].check_database_integrity.assert_called_once()


# ============================================================
# 20. FULL PIPELINE TESTS
# ============================================================

class TestFullPipeline(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_pipeline_success(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        pdf_path = self.temp_path / "manual.pdf"

        pdf_path.write_bytes(
            b"%PDF-test"
        )

        parsed_dir = self.temp_path / "parsed"

        extracted_dir = self.temp_path / "extracted"

        quality_dir = self.temp_path / "quality"

        candidate_file = self.temp_path / "candidates.json"

        with patch.object(
            main,
            "PARSED_DIR",
            parsed_dir
        ):

            with patch.object(
                main,
                "EXTRACTED_DIR",
                extracted_dir
            ):

                with patch.object(
                    main,
                    "QUALITY_DIR",
                    quality_dir
                ):

                    with patch.object(
                        main,
                        "DEFAULT_CANDIDATE_FILE",
                        candidate_file
                    ):

                        result = main.run_pipeline(

                            pdf_path=pdf_path,

                            brand="INVT",

                            series="GD200A",

                            model="GD200A-4T"

                        )

        self.assertEqual(
            result,
            0
        )

        modules["parser"].parse_pdf.assert_called_once()

        modules["extractor"].extract_from_parsed_document.assert_called_once()

        modules["quality"].audit_file.assert_called_once()

        modules["review"].list_pending.assert_called_once()

        self.assertTrue(
            candidate_file.exists()
        )

        data = main.load_json(candidate_file)

        self.assertEqual(
            len(data["records"]),
            1
        )

        self.assertFalse(
            data["quality_control"]["automatic_approval"]
        )

        self.assertFalse(
            data["quality_control"]["database_import_allowed"]
        )

        # Pipeline 不得自动执行数据库导入
        modules["database"].import_approved_parameters.assert_not_called()

    @patch.object(main, "load_project_modules")
    def test_pipeline_requires_pdf(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with self.assertRaises(FileNotFoundError):

            main.run_pipeline(

                pdf_path=self.temp_path / "missing.pdf",

                brand="INVT",

                series="GD200A",

                model="GD200A-4T"

            )

    @patch.object(main, "load_project_modules")
    def test_pipeline_rejects_non_pdf(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        file_path = self.temp_path / "manual.txt"

        file_path.write_text(
            "test",
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):

            main.run_pipeline(

                pdf_path=file_path,

                brand="INVT",

                series="GD200A",

                model="GD200A-4T"

            )

    @patch.object(main, "load_project_modules")
    def test_pipeline_requires_model_information(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        pdf_path = self.temp_path / "manual.pdf"

        pdf_path.write_bytes(
            b"%PDF-test"
        )

        with self.assertRaises(ValueError):

            main.run_pipeline(

                pdf_path=pdf_path,

                brand="INVT",

                series="GD200A",

                model=""

            )

        modules["parser"].parse_pdf.assert_not_called()


# ============================================================
# 21. LEGACY WORKFLOW TESTS
# ============================================================

class TestLegacyWorkflow(TestMainBase):

    @patch.object(main, "load_project_modules")
    def test_workflow_without_candidate_file(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        with patch.object(
            main,
            "DEFAULT_CANDIDATE_FILE",
            self.temp_path / "missing.json"
        ):

            result = main.run_workflow()

        self.assertEqual(
            result,
            0
        )

        modules["review"].generate_review_report.assert_called_once()

    @patch.object(main, "load_project_modules")
    def test_workflow_with_candidate_file(self, mock_loader):

        modules = self.make_modules()

        mock_loader.return_value = modules

        candidate_file = self.temp_path / "candidates.json"

        main.save_json(
            candidate_file,
            {
                "records": []
            }
        )

        with patch.object(
            main,
            "DEFAULT_CANDIDATE_FILE",
            candidate_file
        ):

            result = main.run_workflow()

        self.assertEqual(
            result,
            0
        )

        modules["quality"].audit_file.assert_called_once()

        modules["review"].list_pending.assert_called_once()


# ============================================================
# 22. COMMAND LINE PARSER TESTS
# ============================================================

class TestCommandLineParser(TestMainBase):

    def test_status_command(self):

        args = main.build_parser().parse_args([
            "status"
        ])

        self.assertEqual(
            args.command,
            "status"
        )

    def test_sources_command(self):

        args = main.build_parser().parse_args([
            "sources"
        ])

        self.assertEqual(
            args.command,
            "sources"
        )

    def test_collect_command(self):

        args = main.build_parser().parse_args([
            "collect",
            "--brand",
            "INVT",
            "--model",
            "GD200A"
        ])

        self.assertEqual(
            args.command,
            "collect"
        )

        self.assertEqual(
            args.model,
            "GD200A"
        )

    def test_pipeline_command(self):

        args = main.build_parser().parse_args([
            "pipeline",
            "manual.pdf",
            "--brand",
            "INVT",
            "--series",
            "GD200A",
            "--model",
            "GD200A-4T"
        ])

        self.assertEqual(
            args.command,
            "pipeline"
        )

        self.assertEqual(
            args.model,
            "GD200A-4T"
        )

    def test_review_command(self):

        args = main.build_parser().parse_args([
            "review",
            "--id",
            "review-001",
            "--action",
            "reject",
            "--reviewer",
            "tester",
            "--notes",
            "测试"
        ])

        self.assertEqual(
            args.command,
            "review"
        )

        self.assertEqual(
            args.action,
            "reject"
        )

    def test_import_approved_command(self):

        args = main.build_parser().parse_args([
            "import-approved"
        ])

        self.assertEqual(
            args.command,
            "import-approved"
        )

    def test_missing_required_model_argument(self):

        with self.assertRaises(SystemExit):

            main.build_parser().parse_args([
                "collect",
                "--brand",
                "INVT"
            ])


# ============================================================
# 23. MAIN ENTRY TESTS
# ============================================================

class TestMainEntry(TestMainBase):

    @patch.object(main, "project_status")
    @patch.object(main, "ensure_directories")
    def test_main_status(
        self,
        mock_directories,
        mock_status
    ):

        mock_status.return_value = {
            "version": "V1.1"
        }

        with patch.object(
            sys,
            "argv",
            ["main.py", "status"]
        ):

            result = main.main()

        self.assertEqual(
            result,
            0
        )

        mock_directories.assert_called_once()

        mock_status.assert_called_once()

    @patch.object(main, "ensure_directories")
    def test_main_without_command(
        self,
        mock_directories
    ):

        with patch.object(
            sys,
            "argv",
            ["main.py"]
        ):

            result = main.main()

        self.assertEqual(
            result,
            0
        )


# ============================================================
# 24. TEST RUNNER
# ============================================================

if __name__ == "__main__":

    unittest.main(verbosity=2)
