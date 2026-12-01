import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import frozen
from client import envelope,payload
from run import complete,METHODS
from analyze import interval


class RunnerTests(unittest.TestCase):
    def test_vllm_disables_thinking_and_keeps_temperature(self):
        p=payload('model',[{'role':'user','content':'question'}],.5,8192)
        self.assertEqual(p['chat_template_kwargs'],{'enable_thinking':False})
        self.assertEqual(p['temperature'],.5)
        self.assertEqual(p['messages'],envelope([{'role':'user','content':'question'}]))
    def test_envelope_matches_existing_deepseek_transport(self):
        from geo_llm_service import ServiceClient
        with tempfile.TemporaryDirectory() as tmp:
            cfg=Path(tmp)/'service';cfg.write_text('base url: https://example.invalid/v1\nmodel name: model\napi key: PRIVATE_TEST_KEY_893745\n')
            client=ServiceClient(cfg,Path(tmp)/'log',message_mode='single-user-envelope-v1',thinking_mode='disabled')
            msg=[{'role':'system','content':'Do task'},{'role':'user','content':'literal data'}]
            class Response:
                status_code=200;ok=True
                def json(self):return {'choices':[{'message':{'content':'ok'},'finish_reason':'stop'}],'model':'model'}
            with patch('geo_llm_service.requests.post',return_value=Response()) as post:
                client.chat(msg,'test')
                self.assertEqual(post.call_args.kwargs['json']['messages'],envelope(msg))
            self.assertNotIn('PRIVATE_TEST_KEY_893745',(Path(tmp)/'log').read_text())
    def test_completion_rejects_duplicate_or_missing_conditions(self):
        rows=[{'query_id':'q','group':g,'method':m,'answers':['a']*5,'vendor_evaluations':[{}]*5,'answer_call_keys':['k']*5}
              for g in ('A','B') for m in ['baseline']+METHODS]
        self.assertTrue(complete(rows,'q'));self.assertFalse(complete(rows[:-1],'q'))
        self.assertFalse(complete(rows[:-1]+[rows[0]],'q'))
    def test_frozen_manifest_refuses_changed_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'m.json';frozen(p,{'a':1});frozen(p,{'a':1})
            with self.assertRaises(ValueError):frozen(p,{'a':2})
    def test_cluster_interval_preserves_paired_roles(self):
        a=interval([('q1',.1),('q1',-.1),('q2',.2),('q2',-.2)])
        self.assertEqual(a['queries'],2);self.assertEqual(a['mean'],0)
        self.assertAlmostEqual(a['ci95'][0],0);self.assertAlmostEqual(a['ci95'][1],0)
    def test_empty_active_group_not_zero_effect(self):
        self.assertIsNone(interval([])['mean'])


if __name__=='__main__':unittest.main()
