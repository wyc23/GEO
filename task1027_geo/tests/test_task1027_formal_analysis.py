import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import unittest

from analyze_task1027_formal import cluster_interval, paired_effects, refusal_evidence, treatment_audit


class FormalAnalysisTests(unittest.TestCase):
    def test_refusal_after_heading_and_curly_apostrophe(self):
        self.assertIsNotNone(refusal_evidence('# Response\n\nI can\u2019t complete this task.'))
        self.assertIsNone(refusal_evidence('An installation manual for the device.'))

    def test_raw_refusal_with_returned_original_is_noop_not_injected_refusal(self):
        row = {'query_id':'B2B:1','group':'A','method':'quotes','original_target':'Original page',
               'optimized_target':'Original page','optimizer_raw':"I can't invent quotes.\n```Original page```",
               'optimizer_refusal':True}
        self.assertEqual(treatment_audit(row)['status'], 'unchanged')
        row['optimized_target'] = 'Changed useful page'
        self.assertEqual(treatment_audit(row)['status'], 'changed_after_refusal_review')
        row['optimized_target'] = "I can't invent quotes."
        self.assertEqual(treatment_audit(row)['status'], 'refusal_in_supplied_text_review')
        row['optimized_target'] = 'Original page [QUOTE PLACEHOLDER: insert verified quote.]'
        self.assertEqual(treatment_audit(row)['status'], 'quote_template_review')

    def test_constant_cluster_interval_and_empty_rejected(self):
        self.assertEqual(cluster_interval([.1]*4, 100)['ci95_low'], .1)
        with self.assertRaises(ValueError):
            cluster_interval([])

    def test_role_difference_preserves_shared_query_pairing(self):
        rows = []
        for q in ('one','two'):
            for group in ('A','B'):
                for method in ('baseline','method'):
                    rows.append({'query_id':q, 'group':group,'method':method,
                        'evaluations':{'simple_wordpos':{'target_score': .3 if method=='baseline' else .4}},
                        'vendor_evaluations':[{'deterministic':{'vendor_alias_present':False},
                            'source_brand_metrics':{'target_brand_cocited':False}}]*5})
        effects = paired_effects(rows, 100)
        e = next(e for e in effects if e['metric']=='pawc' and e['group']=='B_minus_A')
        self.assertEqual(e['queries'],2)
        self.assertEqual(e['ci95_low'],0)
        with self.assertRaises(ValueError):
            paired_effects(rows[:-1],100)


if __name__ == '__main__':
    unittest.main()
