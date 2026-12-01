"""Integration checks on every formal target, before any formal model answer."""
import json
import unittest
from collections import Counter
from core import ROOT,HERE,read,digest,treatments,validate_selection,alias_present,units
from task1027_prepare import canonical_id


class FrozenSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=read(HERE/'selection_reviewed/selected.jsonl')
        cls.records={canonical_id(r['query_id']):r for seg in ('b2b','b2c') for r in read(ROOT/'task1027'/f'geo_bench_like_{seg}.jsonl')}
    def test_exact_32_queries_and_original_targets(self):
        manifests={m['query_id']:m for m in read(ROOT/'experiments/task1027/followup32_v1/targets_frozen.jsonl')}
        self.assertEqual(len(self.rows),64)
        self.assertEqual({r['query_id'] for r in self.rows},set(manifests))
        self.assertEqual(len({(r['query_id'],r['group']) for r in self.rows}),64)
        for r in self.rows:self.assertEqual(r['target'],manifests[r['query_id']]['targets'][r['group']])
    def test_every_final_span_passes_same_deterministic_validator(self):
        for r in self.rows:
            s=r['selector']; text=self.records[r['query_id']]['sources'][r['target']['source_index']]['cleaned_text']
            value={'selected_ids':[x['id'] for x in s['spans']],'reasons':s['reasons'],'inactive_reason':s['inactive_reason']}
            validated=validate_selection(value,r['candidates'],text,r['vendor_target']['aliases'],r['other_brands'])
            self.assertEqual(validated['spans'],s['spans'])
    def test_every_treatment_reconstructs_and_conserves_original_content(self):
        for r in self.rows:
            text=self.records[r['query_id']]['sources'][r['target']['source_index']]['cleaned_text']
            self.assertEqual(digest(text),r['source_sha256'])
            variants,ctl=treatments(text,r['query'],r['selector'])
            self.assertEqual(variants,r['texts']);self.assertEqual(ctl,r['control'])
            self.assertEqual({k:digest(v) for k,v in variants.items()},r['treatment_sha256'])
            for brand in r['other_brands']:
                for span in units(text):
                    if alias_present(span['text'],[brand]):self.assertIn(span['text'],variants['brand_evidence_movement'])
    def test_development_query_disjointness_and_gate_hash(self):
        gate=json.loads((HERE/'development_gate.json').read_text()); dev=read(HERE/gate['dev_file'])
        self.assertFalse({r['query_id'] for r in dev}&{r['query_id'] for r in self.rows})
        self.assertEqual(digest((HERE/gate['dev_file']).read_bytes()),gate['dev_sha256'])
        self.assertEqual(digest((HERE/'core.py').read_bytes()),gate['core_sha256'])


if __name__=='__main__':unittest.main()
