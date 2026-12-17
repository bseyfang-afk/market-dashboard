"""Verify caption attribution and exact-package identity without publishing."""
from dataclasses import replace
from datetime import date
from hashlib import sha256
import unittest

from editorial_engine.caption import (
    CHARTMILL_CREDIT, DISCLAIMER, CaptionContext, CaptionMode, CaptionOverflow,
    ReviewedSource, assemble_caption,
)
from editorial_engine.composition import compose
from editorial_engine.package_identity import package_fingerprint
from test_editorial_composition import ASSESSMENT, FINDINGS, fits


class CaptionTests(unittest.TestCase):
    def setUp(self):
        self.draft = compose(ASSESSMENT, FINDINGS, fits).draft
        self.hypothetical = CaptionContext(date(2026, 12, 17))
        self.chartmill = ReviewedSource("ChartMill", "unit-fixture-only", True)
        self.researched = replace(
            self.hypothetical, mode=CaptionMode.RESEARCHED_DRAFT, sources=(self.chartmill,),
        )

    def test_hypothetical_caption_keeps_exact_disclaimer_and_omits_chartmill(self):
        caption = assemble_caption(self.draft, self.hypothetical, 2000)
        self.assertIn("Hypothetical draft · Not for publication", caption)
        self.assertNotIn("chartmill", caption.casefold())
        self.assertTrue(caption.endswith("\n\n" + DISCLAIMER))
        self.assertEqual(sha256(DISCLAIMER.encode()).hexdigest(), "880a78ce0a25c7d5f3180b1469626cbbeb898a444524c6ad737777e4c302d2a5")

    def test_chartmill_credit_and_separate_disclosure_precede_disclaimer(self):
        context = replace(self.researched, reviewed_disclosures=("Reviewed conflict disclosure.",))
        caption = assemble_caption(self.draft, context, 2000)
        expected = (
            "Market research: ChartMill (chartmill.com)\n\n"
            "Analysis and editorial interpretation: Arctic.Signals"
        )
        self.assertEqual(CHARTMILL_CREDIT, expected)
        self.assertTrue(caption.endswith(expected + "\n\nReviewed conflict disclosure.\n\n" + DISCLAIMER))
        self.assertNotIn("unit-fixture-only", caption)

    def test_missing_or_inconsistent_provenance_blocks(self):
        for context in (
            replace(self.researched, sources=()),
            replace(self.researched, sources=(replace(self.chartmill, record_reference=" "),)),
            replace(self.researched, sources=(replace(self.chartmill, approved_manual_workflow=False),)),
            replace(self.hypothetical, sources=(self.chartmill,)),
        ):
            with self.subTest(context=context), self.assertRaises(ValueError):
                assemble_caption(self.draft, context, 2000)

    def test_other_reviewed_research_keeps_its_own_credit(self):
        source = ReviewedSource("Other", "internal-ref", public_credit="Market research: Reviewed source")
        context = replace(self.researched, sources=(source,))
        caption = assemble_caption(self.draft, context, 2000)
        self.assertIn(source.public_credit, caption)
        self.assertNotIn(CHARTMILL_CREDIT, caption)

    def test_caption_budget_includes_all_required_text(self):
        baseline = assemble_caption(self.draft, self.researched, 2000)
        self.assertEqual(assemble_caption(self.draft, self.researched, len(baseline)), baseline)
        with self.assertRaises(CaptionOverflow):
            assemble_caption(self.draft, self.researched, len(baseline) - 1)

        def caption_fits(draft):
            try:
                assemble_caption(draft, self.researched, 100)
            except CaptionOverflow:
                return False
            return True

        self.assertEqual(compose(ASSESSMENT, FINDINGS, caption_fits).blockers,
                         ("approved_wording_does_not_fit",))

    def test_prior_fingerprint_is_invalid_for_any_changed_package_file(self):
        context = replace(self.researched, mode=CaptionMode.PUBLICATION_CANDIDATE)
        caption = assemble_caption(self.draft, context, 2000)
        one, two = b"slide-one-fixture", b"slide-two-fixture"
        approved = package_fingerprint(one, two, caption)
        self.assertEqual(approved, package_fingerprint(one, two, caption))
        self.assertNotEqual(approved, package_fingerprint(two, one, caption))
        self.assertNotEqual(approved, package_fingerprint(one, two + b"x", caption))
        self.assertNotEqual(approved, package_fingerprint(one, two, caption.replace(CHARTMILL_CREDIT, "")))
        self.assertNotEqual(approved, package_fingerprint(one, two, caption.replace("𝐃𝐢𝐬𝐜𝐥𝐚𝐢𝐦𝐞𝐫", "Disclaimer")))
