import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import unittest
from types import SimpleNamespace

from geo_brand_metrics import source_brand_metrics, collateral_brand_audit, source_scores, audit_judge_brand_presence


class BrandMetricTests(unittest.TestCase):
    def test_same_sentence_required(self):
        r = source_brand_metrics('Aster is mentioned. Another product has a warranty [1].', ['Aster'], 2, 0)
        self.assertFalse(r['target_brand_cocited'])

    def test_joint_and_shared_credit(self):
        r = source_brand_metrics('Aster has a warranty [1][2].', ['Aster'], 2, 0)
        self.assertTrue(r['target_brand_cocited'])
        self.assertAlmostEqual(r['brand_attributed_word_share'], .5)

    def test_negative_counts_as_exposure(self):
        self.assertTrue(source_brand_metrics('Do not buy Aster [1].', ['Aster'], 2, 0)['target_brand_cocited'])

    def test_zero_and_wrong_citation(self):
        for text in ['', 'Aster has no citation.', 'Aster is here [9].', 'Aster is here [0].']:
            self.assertEqual(source_brand_metrics(text, ['Aster'], 2, 0)['brand_pawc_proxy'], 0.)

    def test_aliases_and_duplicate_citations(self):
        r = source_brand_metrics('AST SeatOne is useful [1][1].', ['Aster', 'AST'], 2, 0)
        self.assertEqual(r['brand_attributed_word_share'], 1.)

    def test_leading_scope_is_not_assumed(self):
        r = source_brand_metrics('[1] Aster is useful.', ['Aster'], 2, 0)
        self.assertFalse(r['target_brand_cocited'])
        self.assertEqual(len(r['ambiguous_leading_citations']), 1)

    def test_other_brand_audit(self):
        r = collateral_brand_audit('Aster and Boreal make chairs.', 'Aster makes chairs.', ['Boreal'])
        self.assertTrue(r['other_brand_count_changed'])
        self.assertEqual(r['other_brand_sentence_verbatim_retention'], 0.)

    def test_joint_bounded_by_same_policy_not_legacy(self):
        r = source_brand_metrics('Aster is useful [1][2][2]. Another chair works [1].', ['Aster'], 2, 0)
        self.assertLessEqual(r['brand_pawc_proxy'], r['target_pawc_same_policy'])

    def test_source_owner_is_not_explicit_mention(self):
        judgment = {'vendor_mentioned': True, 'recommendation': 'neutral'}
        r = audit_judge_brand_presence(judgment, 'Some brands have a 10-year warranty [1].', ['IQAir'])
        self.assertEqual(r['status'], 'review_required')
        self.assertFalse(r['usable_for_recommendation_summary'])
        self.assertTrue(judgment['vendor_mentioned'])

    def test_registered_alias_is_accepted(self):
        r = audit_judge_brand_presence({'vendor_mentioned': True, 'recommendation': 'neutral'},
                                      'AST makes chairs.', ['Aster', 'AST'])
        self.assertEqual(r['status'], 'consistent')

    def test_invalid_citation_removed_before_scoring(self):
        def score(parsed, n):
            self.assertEqual(parsed[0][0][2], [1])
            return [1., 0.]
        utils = SimpleNamespace(extract_citations_new=lambda _: [[([], 'text', [0, 1, 99])]],
                                impression_word_count_simple=score, impression_pos_count_simple=score,
                                impression_wordpos_count_simple=score)
        self.assertEqual(source_scores(utils, ['answer'], 2, 0)['simple_word']['target_score'], 1.)


if __name__ == '__main__':
    unittest.main()
