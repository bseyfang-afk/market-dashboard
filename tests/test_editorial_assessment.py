"""Verify the approved rules with hypothetical inputs."""
import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path
import unittest

from editorial_engine.assessment import (
    Alignment, Assessment, Confidence, Direction, Environment,
    Participation, Trend, Volatility, review,
)


class EditorialAssessmentTests(unittest.TestCase):
    def test_exhaustive_assessments(self):
        # Independent transcription of the approved matrices, grouped by headline.
        direction_by_environment = {
            'ME01': '012123233',
            'ME02': '001012122',
            'ME03': '100000001',
            'ME04': '221210100',
            'ME05': '332321210',
        }
        participation_by_environment = {
            'ME01': '033', 'ME02': '002', 'ME03': '101',
            'ME04': '200', 'ME05': '330',
        }
        scenarios = dict(zip(
            ('PP', 'NP', 'BP', 'PN', 'NN', 'BN', 'PB', 'NB', 'BB'),
            range(1, 10),
        ))
        values = itertools.product(
            Direction, Direction, Trend, Participation, Volatility,
            Alignment, Environment, Confidence,
        )
        count = 0
        for short, medium, trend, breadth, volatility, alignment, headline, confidence in values:
            count += 1
            result = review(Assessment(
                short, medium, trend, breadth, volatility, alignment, headline,
                confidence, True, True, True,
            ))
            direction_key = {'Positive': 'P', 'Neutral': 'N', 'Negative': 'B'}
            scenario = scenarios[direction_key[short.value] + direction_key[medium.value]]
            direction_level = int(direction_by_environment[headline.value][scenario - 1])
            breadth_level = int(participation_by_environment[headline.value][int(breadth.value[-1]) - 1])
            contrast = (short.value, breadth.value) in {('Positive', 'MP03'), ('Negative', 'MP01')}
            levels = [direction_level, breadth_level] + ([2] if contrast else [])
            self.assertEqual(result.input_issues, ())
            self.assertEqual(result.scenario, f'S{scenario:02d}')
            self.assertEqual([reason.severity for reason in result.reasons], levels)
            self.assertEqual(result.severity, max(levels))
            self.assertEqual(result.requires_revision, 3 in levels)
            self.assertEqual('include_qualified_context' in result.requirements, 1 in levels)
            self.assertEqual('confirm_divergence' in result.requirements, 2 in levels)
            self.assertEqual(
                'explain_high_confidence_divergence' in result.requirements,
                2 in levels and confidence.value == 'EC03',
            )
            for requirement in (
                'disclose_material_uncertainty', 'document_limitations',
                'obtain_additional_internal_approval',
            ):
                self.assertEqual(requirement in result.requirements, confidence.value == 'EC01')
            self.assertEqual(
                'justify_breadth' in result.requirements,
                confidence.value == 'EC01' and headline.value in {'ME01', 'ME05'},
            )
        self.assertEqual(count, 10_935)

    def test_incomplete_research_and_invalid_input_block_categorical_review(self):
        result = review(Assessment(alignment='RA03', short_term='P'))
        self.assertIn('invalid_short_term', result.input_issues)
        self.assertIn('missing_medium_term', result.input_issues)
        self.assertIn('unconfirmed_us_research_adequate', result.input_issues)
        self.assertIn('unconfirmed_europe_research_adequate', result.input_issues)
        self.assertIn('unconfirmed_independent_judgment_confirmed', result.input_issues)
        self.assertIsNone(result.scenario)
        self.assertIsNone(result.severity)

    def test_approved_language_manifest(self):
        path = Path(__file__).resolve().parents[1] / 'editorial_engine' / 'language_v1.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        entries = manifest['entries']
        self.assertEqual(manifest['version'], '1.0')
        self.assertEqual(Counter(entry['module'] for entry in entries.values()),
                         {1: 18, 2: 30, 3: 33, 4: 30, 5: 9, 6: 5, 7: 8, 8: 11})
        baseline = '\n'.join(f"{key}\t{entries[key]['text']}" for key in sorted(entries))
        self.assertEqual(hashlib.sha256(baseline.encode()).hexdigest(), '63116eafc0975999a5e1ec61aa4cd91c1db49bb813139a31f7264a09fd5d7325')
