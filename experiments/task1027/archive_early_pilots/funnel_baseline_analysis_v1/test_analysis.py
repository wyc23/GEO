import unittest
from analyze import estimate, natural_summary, funnel, association


class FunnelTests(unittest.TestCase):
    def test_absent_role_keeps_query_denominator_and_missing_rank(self):
        rows=[{'segment':'B2B','journey_stage':'Usage','product':'test','sources':[{'category':'forum_or_discussion','source_rank':3}]},
              {'segment':'B2B','journey_stage':'Usage','product':'test','sources':[]}]
        r=next(r for r in natural_summary(rows) if not r['stratum'] and r['role']=='forum_or_discussion')
        self.assertEqual(r['appearance_probability'],.5)
        self.assertEqual(r['first_rank_conditional_mean'],3)
        self.assertEqual(r['absent_queries'],1)

    def test_conditional_zero_denominator_is_missing(self):
        self.assertIsNone(estimate([0,0],['a','b'],[0,0],100)['estimate'])

    def test_bootstrap_repeats_query_not_rows(self):
        a=estimate([0,1],['a','b'],draws=100)
        b=estimate([0,0,1,1],['a','a','b','b'],draws=100)
        self.assertEqual(a['ci95'],b['ci95'])

    def test_non_nested_brand_does_not_enter_funnel(self):
        r=funnel([{'query_id':'a','cited':False,'pawc':0,'brand':True,'joint':False}])
        self.assertEqual(r['marginal_brand']['estimate'],1)
        self.assertIsNone(r['brand_given_citation_positive_pawc']['estimate'])
        self.assertEqual(r['nested_end_to_end']['estimate'],0)
    def test_same_answer_brand_is_not_identifiable_within_query(self):
        rows=[]
        for q in range(8):
            for role in range(2):
                rows.append({'query_id':str(q),'source_number':role+q,'log1p_words':q*role+.2,
                    'brand_frequency':q*q+role,'competitor_count':q%3+role,
                    'citation_rate':role*.4,'pawc':role*.1,'brand_rate':q/8,'joint_rate':role*.2})
        a=association(rows)
        self.assertTrue(all(abs(row[2])<1e-12 for row in a['coefficients_per_feature_sd']))
    def test_no_citation_does_not_become_zero_conditional_pawc(self):
        r=funnel([{'query_id':'q','cited':False,'pawc':0,'brand':False,'joint':False}])
        self.assertIsNone(r['conditional_pawc']['estimate'])


if __name__=='__main__': unittest.main()
