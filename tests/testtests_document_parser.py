# =============================================
# GLOBAL VFD KNOWLEDGE BASE
# DOCUMENT PARSER TEST V1.0
# =============================================

import unittest

from collectors.document_parser import (
    clean_text,
    safe_filename,
    assess_document_quality
)


class TestDocumentParser(unittest.TestCase):

    def test_clean_text(self):

        text = "参数    说明\r\n\r\n\r\n运行频率"

        result = clean_text(text)

        self.assertEqual(
            result,
            "参数 说明\n\n运行频率"
        )

    def test_clean_empty_text(self):

        self.assertEqual(
            clean_text(""),
            ""
        )

    def test_safe_filename(self):

        result = safe_filename(
            "ABB/ACS580:说明书"
        )

        self.assertEqual(
            result,
            "ABB_ACS580_说明书"
        )

    def test_quality_with_normal_text(self):

        pages = [
            {
                "page_number": 1,
                "text": "变频器参数说明" * 10,
                "text_length": 70,
                "extraction_status": "text_extracted"
            },
            {
                "page_number": 2,
                "text": "故障代码说明" * 10,
                "text_length": 70,
                "extraction_status": "text_extracted"
            }
        ]

        result = assess_document_quality(
            pages
        )

        self.assertEqual(
            result["document_status"],
            "parsed"
        )

        self.assertFalse(
            result["needs_ocr"]
        )

    def test_quality_with_empty_pages(self):

        result = assess_document_quality([])

        self.assertEqual(
            result["document_status"],
            "parse_failed"
        )

        self.assertTrue(
            result["needs_manual_review"]
        )

    def test_quality_with_scanned_pdf(self):

        pages = [
            {
                "page_number": 1,
                "text": "",
                "text_length": 0,
                "extraction_status": "needs_manual_review"
            }
        ]

        result = assess_document_quality(
            pages
        )

        self.assertEqual(
            result["document_status"],
            "needs_ocr"
        )

        self.assertTrue(
            result["needs_ocr"]
        )


if __name__ == "__main__":

    unittest.main()
