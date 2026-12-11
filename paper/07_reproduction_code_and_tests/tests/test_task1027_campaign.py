import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from run_task1027_campaign import review_passes, complete_query, worker_command, atomic_json, public_service_settings, candidate_pool


class CampaignTests(unittest.TestCase):
    def test_exclusion_happens_before_screening(self):
        targets = [{'query_id':q, 'segment':'B2B', 'journey_stage':'Usage'} for q in ('B2B:1','B2B:2')]
        self.assertEqual([m['query_id'] for m in candidate_pool(targets,'B2B','Usage',{'B2B:1'})], ['B2B:2'])
        self.assertEqual(candidate_pool(targets,'B2C','Usage',set()), [])

    def test_review_does_not_release_uncertainty(self):
        def target(category, flag=False):
            return {'category': category, 'brand_substantive': True, 'query_relevant': True, 'needs_human_review': flag}
        r = {'status': 'ok', 'review': {'targets': {'A': target('official_product_page'), 'B': target('forum_or_discussion')}}}
        self.assertTrue(review_passes(r))
        r['review']['targets']['B']['needs_human_review'] = True
        self.assertFalse(review_passes(r))
        r['review']['targets']['B'] = target('merchant_listing')
        self.assertFalse(review_passes(r))

    def test_completeness_requires_every_method_role_and_sample(self):
        m = {'query_id':'B2B:1', 'targets':{'A':{'source_index':0}, 'B':{'source_index':1}}}
        rows = [{'query_id':'B2B:1', 'group':g, 'method':method, 'target':m['targets'][g],
                 'answers':['x']*5, 'vendor_evaluations':[{}]*5, 'answer_call_keys':['k']*5}
                for g in ('A', 'B') for method in ('baseline', 'simple_language_mine')]
        self.assertTrue(complete_query(rows, m, ['simple_language_mine'], 5))
        self.assertFalse(complete_query(rows[:-1], m, ['simple_language_mine'], 5))
        rows[0]['answers'] = ['x']*4
        self.assertFalse(complete_query(rows, m, ['simple_language_mine'], 5))

    def test_worker_targets_new_service_runner_not_old_qwen(self):
        command = worker_command(Path('/tmp/batch'), {'query_id':'B2B:1'},
                                 SimpleNamespace(methods=['simple_language_mine'], completions=5))
        self.assertIn('vendor-v1.3', command)
        self.assertIn('--approvals', command)
        self.assertNotIn('qwen', ' '.join(command).lower())

    def test_public_settings_never_include_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'service.md'
            p.write_text('base url: https://example.test/v1\nmodel name: test-model\napi key: PRIVATE-SECRET\n')
            settings = public_service_settings(p)
            self.assertEqual(settings, {'endpoint':'https://example.test/v1', 'model':'test-model'})
            atomic_json(Path(tmp)/'state.json', settings)
            self.assertNotIn('PRIVATE-SECRET', (Path(tmp)/'state.json').read_text())


if __name__ == '__main__':
    unittest.main()
