import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from geo_llm_service import ServiceClient
from task1027_prepare import canonical_id, normalized_url, make_manifest
from run_task1027_pilot import check_review


class TaskTests(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(canonical_id('geo_bench_like_b2b:88'), 'B2B:88')
        self.assertEqual(canonical_id('B2B:88'), 'B2B:88')

    def test_tracking_not_semantics(self):
        self.assertEqual(normalized_url('https://www.a.test/page/?srsltid=x&utm_source=y'), normalized_url('http://a.test/page'))
        self.assertNotEqual(normalized_url('https://a.test/?id=1'), normalized_url('https://a.test/?id=2'))

    def test_no_brand_no_target(self):
        r = {'query_id': 'B2B:1', 'sources': [
            {'category': 'official_product_page', 'brand_names': ['A']},
            {'category': 'forum_or_discussion', 'brand_names': ['B']}]}
        with self.assertRaises(ValueError):
            make_manifest(r)

    def test_review_quote_strict(self):
        target = {'category': 'official_product_page', 'brand_substantive': True,
                  'query_relevant': True, 'needs_human_review': False, 'reason': 'test', 'evidence_quotes': ['not present']}
        with self.assertRaises(ValueError):
            check_review({'recommendation_eligible': True, 'targets': {'A': target, 'B': target}},
                         {'A': {'text': 'Real evidence'}, 'B': {'text': 'Real evidence'}})

    def test_samples_are_independent_credentials_not_logged(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'service.md').write_text('base url: https://test.invalid/v1\nmodel name: test\napi key: PRIVATE-KEY-12345\n')
            client = ServiceClient(p / 'service.md', p / 'calls.jsonl')
            response = Mock(ok=True, status_code=200)
            response.json.return_value = {'choices': [{'finish_reason': 'stop', 'message': {'content': 'answer'}}]}
            with patch('geo_llm_service.requests.post', return_value=response) as request:
                client.chat([{'role': 'user', 'content': 'question'}], 'completion:0')
                client.chat([{'role': 'user', 'content': 'question'}], 'completion:0')
                client.chat([{'role': 'user', 'content': 'question'}], 'completion:1')
                self.assertEqual(request.call_count, 2)
            self.assertNotIn('PRIVATE-KEY-12345', (p / 'calls.jsonl').read_text())
            self.assertEqual(len([json.loads(x) for x in (p / 'calls.jsonl').read_text().split('\n') if x]), 2)

    def test_envelope_preserves_system_and_user(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'service.md').write_text('base url: https://test.invalid/v1\nmodel name: test\napi key: PRIVATE-KEY-12345\n')
            client = ServiceClient(p / 'service.md', p / 'calls.jsonl', message_mode='single-user-envelope-v1')
            response = Mock(ok=True, status_code=200)
            response.json.return_value = {'choices': [{'finish_reason': 'stop', 'message': {'content': 'done'}}]}
            with patch('geo_llm_service.requests.post', return_value=response) as request:
                client.chat([{'role': 'system', 'content': 'TASK RULE'}, {'role': 'user', 'content': 'DATA CONTENT'}], 'test')
                sent = request.call_args.kwargs['json']['messages']
                self.assertEqual(len(sent), 1)
                self.assertEqual(sent[0]['role'], 'user')
                self.assertIn('TASK RULE', sent[0]['content'])
                self.assertIn('DATA CONTENT', sent[0]['content'])


if __name__ == '__main__':
    unittest.main()
