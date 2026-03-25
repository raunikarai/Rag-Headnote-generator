import unittest

from generation.post_processor import apply_neutral_tone, normalize_outcome
from generation.scr_formatter import format_scr_style_headnote
from processing.citation_verifier import verify_citations
from processing.section_tagger import tag_section


class Phase2Tests(unittest.TestCase):
    def test_citation_verification_report(self):
        text = (
            "Section 420 of Indian Penal Code was considered. "
            "In ABC vs XYZ, the court discussed jurisdiction."
        )
        report = verify_citations(text)
        self.assertGreaterEqual(report["summary"]["total_citations"], 2)
        self.assertIn("verification_coverage_percent", report["summary"])

    def test_neutral_tone_and_outcome_normalization(self):
        toned = apply_neutral_tone("The claim is clearly baseless and frivolous.")
        self.assertNotIn("clearly", toned.lower())
        self.assertNotIn("frivolous", toned.lower())
        self.assertEqual(normalize_outcome("petition is dismissed"), "Dismissed")

    def test_scr_formatter(self):
        structured = {
            "bench_composition": "Justice A",
            "issues_for_determination": "Whether appeal is maintainable",
            "material_facts": "Facts are briefly stated",
            "statutory_provisions_and_principles": ["Section 5 of Limitation Act"],
            "findings_and_ratio_decidendi": "Delay not explained",
            "cited_authorities_and_precedents": ["ABC vs XYZ"],
            "outcome": "Dismissed",
        }
        citation_report = {"summary": {"verification_coverage_percent": 90.0}}
        formatted = format_scr_style_headnote(structured, citation_report, {})
        self.assertIn("Bench Composition", formatted)
        self.assertIn("Citation Verification Coverage", formatted)

    def test_section_tagger_keyword_path(self):
        self.assertEqual(tag_section("The issue for determination is limitation."), "Issues")
        self.assertEqual(tag_section("The appeal stands dismissed accordingly."), "Held")
        self.assertEqual(tag_section("Brief facts are as follows."), "Facts")


if __name__ == "__main__":
    unittest.main()
