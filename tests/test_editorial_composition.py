"""Exercise deterministic draft selection with hypothetical assessments."""
from dataclasses import replace
from itertools import product
import unittest

from editorial_engine.assessment import (
    Alignment, Assessment, Confidence, Direction, Environment,
    Participation, Trend, Volatility,
)
from editorial_engine.composition import ReviewedFindings, compose


ASSESSMENT = Assessment(
    Direction.POSITIVE, Direction.POSITIVE, Trend.DETERIORATING,
    Participation.BROAD_WEAKNESS, Volatility.STRESSED, Alignment.ALIGNED,
    Environment.MODERATE_STRENGTH, Confidence.MODERATE, True, True, True,
)
EVIDENCE = frozenset({
    "trend_five_sessions", "participation_five_sessions", "volatility_five_sessions",
    "regional_five_sessions", "regional_timing_material",
})
RESOLVED = frozenset({
    "confirm_divergence", "explain_high_confidence_divergence",
    "document_limitations", "obtain_additional_internal_approval", "justify_breadth",
})
FINDINGS = ReviewedFindings(EVIDENCE, frozenset({"trend"}), resolved_requirements=RESOLVED)


def fits(_):
    return True


def ids(entries):
    return tuple(entry.id for entry in entries)


class CompositionTests(unittest.TestCase):
    def test_competing_combined_entries_keep_both_required_contrasts(self):
        result = compose(ASSESSMENT, FINDINGS, fits)
        self.assertEqual(ids(result.draft.slide), (
            "S01-MS01", "TD03-VE03-MS01", "MP-STP-03-MS01", "ME02-WM01", "DM-MP02",
        ))
        self.assertEqual(result.draft.slide, result.draft.caption)
        self.assertEqual(result, compose(ASSESSMENT, FINDINGS, fits))

    def test_missing_observation_window_and_review_resolution_block(self):
        review_pending = replace(FINDINGS, resolved_requirements=frozenset())
        self.assertEqual(compose(ASSESSMENT, review_pending, fits).blockers, ("confirm_divergence",))
        invalid = replace(ASSESSMENT, environment=Environment.BROAD_STRENGTH)
        self.assertEqual(compose(invalid, FINDINGS, fits).blockers, ("revise_assessment",))
        insufficient = replace(
            FINDINGS, evidence=(EVIDENCE - {"trend_five_sessions", "volatility_five_sessions"})
            | {"implied_volatility_relevant"},
        )
        self.assertEqual(compose(ASSESSMENT, insufficient, fits).blockers, (
            "missing_eligible_wording:stressed_volatility", "missing_eligible_wording:trend",
        ))

    def test_undersupported_realized_wording_is_ineligible(self):
        calm = replace(ASSESSMENT, volatility=Volatility.CALM, participation=Participation.BROAD_STRENGTH)
        options = replace(FINDINGS, optional_topics=frozenset({"volatility_explanation"}))
        self.assertNotIn("VE-P01-WM01", ids(compose(calm, options, fits).draft.slide))
        observed = replace(options, evidence=options.evidence | {"observed_volatility"})
        self.assertIn("VE-P01-WM01", ids(compose(calm, observed, fits).draft.slide))

    def test_low_confidence_requires_substantive_disclosure(self):
        low = replace(ASSESSMENT, confidence=Confidence.LOW)
        self.assertEqual(compose(low, FINDINGS, fits).blockers, ("missing_documented_material_uncertainty",))
        documented = replace(FINDINGS, material_topics=FINDINGS.material_topics | {"regional_timing_material"})
        draft = compose(low, documented, fits).draft
        self.assertIn("UL-WM06", ids(draft.slide))
        self.assertIn("UL-WM06", ids(draft.caption))

    def test_fit_tries_another_cover_and_removes_optional_text_before_shrinking(self):
        alternative = compose(ASSESSMENT, FINDINGS, lambda d: "TD03-VE03-MS01" not in ids(d.slide))
        self.assertEqual(alternative.draft.body_px, 36)
        self.assertIn("S01-TD03-MS01", ids(alternative.draft.slide))
        self.assertIn("VE-P03-MS01", ids(alternative.draft.slide))
        optional = replace(FINDINGS, optional_topics=frozenset({"direction_explanation"}))
        constrained = compose(ASSESSMENT, optional, lambda d: len(d.slide) <= 5 or d.body_px < 36)
        self.assertEqual(constrained.draft.body_px, 36)
        self.assertEqual(constrained.draft.slide, constrained.draft.caption)
        too_large = compose(ASSESSMENT, FINDINGS, lambda d: False)
        self.assertEqual(too_large.blockers, ("approved_wording_does_not_fit",))

    def test_all_raw_combinations(self):
        # Expected level-3 blocks independently grouped by headline.
        direction_blocks = {"ME01": {"BN", "NB", "BB"}, "ME05": {"PP", "NP", "PN"}}
        breadth_blocks = {"ME01": {"MP02", "MP03"}, "ME05": {"MP01", "MP02"}}
        direction_key = {"Positive": "P", "Neutral": "N", "Negative": "B"}
        count = 0
        for values in product(Direction, Direction, Trend, Participation, Volatility,
                              Alignment, Environment, Confidence):
            count += 1
            short, medium, _, breadth, vol, _, headline, confidence = values
            a = Assessment(*values, True, True, True)
            topics = {"trend"}
            if confidence == "EC01":
                topics.add("regional_timing_material")
            f = replace(FINDINGS, material_topics=frozenset(topics))
            result = compose(a, f, fits)
            horizon_pair = direction_key[short] + direction_key[medium]
            blocked = (horizon_pair in direction_blocks.get(headline, ())
                       or breadth in breadth_blocks.get(headline, ()))
            if blocked:
                self.assertEqual(result.blockers, ("revise_assessment",))
                continue
            self.assertEqual(result.blockers, ())
            entries = result.draft.slide
            self.assertIn("primary", entries[0].coverage)
            self.assertEqual(sum(e.section == "Developments to monitor" for e in entries), 1)
            self.assertTrue(any(e.section == "Why it matters" for e in entries))
            if vol == "VE03":
                self.assertTrue(any("stressed_volatility" in e.coverage for e in entries))
            if confidence == "EC01":
                self.assertIn("UL-WM06", ids(entries))
        self.assertEqual(count, 10_935)
