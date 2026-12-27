import unittest
from processors.parameter_candidate_auditor import audit_candidates

GOOD = {
    "parameter_code": "P00.01",
    "parameter_name": "运行指令通道",
    "parameter_range": "0～2",
    "default_value": "0",
    "description": "选择运行指令来源",
    "brand": "INVT",
    "series": "GD200A",
    "model": "GD200A",
    "source": {
        "document_sha256": "a" * 64,
        "page_number": 48,
        "context": "P00.01 运行指令通道"
    },
    "extraction": {
        "method": "rule_based",
        "confidence": 0.9,
        "needs_manual_review": True,
        "approved": False
    }
}


class ParameterCandidateAuditorTests(unittest.TestCase):
    def test_valid_candidate_passes_without_database_approval(self):
        report = audit_candidates({"parameters": [GOOD]}, "INVT", "GD200A", "GD200A", 48, 98)
        self.assertEqual(report["statistics"]["error_count"], 0)
        self.assertFalse(report["quality_control"]["approved_for_database"])
        self.assertFalse(report["quality_control"]["database_write"])

    def test_missing_provenance_is_an_error(self):
        bad = dict(GOOD)
        bad["source"] = {"page_number": 48}
        report = audit_candidates([bad])
        codes = {item["code"] for item in report["issues"]}
        self.assertIn("invalid_document_hash", codes)

    def test_approved_candidate_is_rejected_by_guard(self):
        bad = dict(GOOD)
        bad["extraction"] = dict(GOOD["extraction"], approved=True)
        report = audit_candidates([bad])
        self.assertIn("approval_guard", {item["code"] for item in report["issues"]})

    def test_wrong_model_is_an_error(self):
        report = audit_candidates([GOOD], "INVT", "GD200A", "GD200A-PLUS")
        self.assertIn("model_mismatch", {item["code"] for item in report["issues"]})


if __name__ == "__main__":
    unittest.main()
