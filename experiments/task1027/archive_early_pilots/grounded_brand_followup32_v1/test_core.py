import unittest
from collections import Counter
from core import candidates, validate_selection, move, control, treatments, units


class GroundedTests(unittest.TestCase):
    def setUp(self):
        self.text='Other introduction with enough words for context. Acme supports encrypted remote access for office networks. Other concluding information for the device users.'
        self.c=candidates(self.text,['Acme'],['Rival'])
    def select(self):
        return validate_selection({'selected_ids':[0],'reasons':[{'id':0,'reason':'remote access'}],'inactive_reason':''},self.c,self.text,['Acme'],['Rival'])
    def test_exact_span_and_offset(self):
        s=self.select()['spans'][0];self.assertEqual(self.text[s['start']:s['end']],s['text'])
        broken=[dict(self.c[0],start=0)]
        with self.assertRaises(ValueError):validate_selection({'selected_ids':[0],'reasons':[{'id':0,'reason':'x'}],'inactive_reason':''},broken,self.text,['Acme'],[])
    def test_scraped_sentence_without_space_keeps_exact_offsets(self):
        text='Rival costs $100.Acme supports remote access for offices.'
        cs=candidates(text,['Acme'],['Rival'])
        self.assertEqual(len(cs),1)
        self.assertEqual(cs[0]['text'],'Acme supports remote access for offices.')
        self.assertEqual(text[cs[0]['start']:cs[0]['end']],cs[0]['text'])
    def test_no_unknown_ids_or_fabrication(self):
        with self.assertRaises(ValueError):validate_selection({'selected_ids':[9],'reasons':[],'inactive_reason':''},self.c,self.text,['Acme'],[])
        with self.assertRaises(ValueError):move(self.text,[{'start':0,'end':4,'text':'Fake'}])
    def test_competitor_sentence_not_candidate(self):
        self.assertEqual(candidates('Acme and Rival both support this remote access feature.',['Acme'],['Rival']),[])
    def test_overlap_rejected(self):
        s=self.select()['spans'][0]
        with self.assertRaises(ValueError):move(self.text,[s,s])
    def test_first_occurrence_only(self):
        t='Acme supports remote office access safely. ';text=t+t
        with self.assertRaises(ValueError):move(text,[{'start':len(t),'end':2*len(t)-1,'text':t.strip()}])
    def test_movement_conserves_content_and_removes_original(self):
        s=self.select()['spans']; result=move(self.text,s)
        self.assertTrue(result.startswith(s[0]['text']));self.assertEqual(result.count(s[0]['text']),1)
        self.assertEqual(Counter(result.split()),Counter(self.text.split()))
    def test_header_is_only_extra_content(self):
        variants,ctl=treatments(self.text,'Does remote access work?',self.select())
        self.assertEqual(variants['query_header'],'Question context: Does remote access work?\n\n'+self.text)
        self.assertEqual(variants['baseline'],self.text)
        self.assertTrue(all(s['start']>=len(self.text)/2 for s in ctl['spans']))
    def test_inactive_not_filled_with_unrelated_evidence(self):
        sel=validate_selection({'selected_ids':[],'reasons':[],'inactive_reason':'irrelevant'},self.c,self.text,['Acme'],[])
        variants,ctl=treatments(self.text,'query',sel)
        self.assertEqual(variants['brand_evidence_movement'],variants['query_header'])
        self.assertFalse(ctl['active'])
    def test_control_never_reuses_core_spans(self):
        sel=self.select();c=control(self.text,sel['spans'])
        self.assertTrue(all(not(a['start']<b['end'] and a['end']>b['start']) for a in c['spans'] for b in sel['spans']))


if __name__=='__main__':unittest.main()
