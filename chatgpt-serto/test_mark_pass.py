import unittest
import numpy as np
from mark_pass import propose
from review_marks import apply
from mark_diagnostics import audit

class Tests(unittest.TestCase):
    def test_apply(self):
        rows=[dict(line=1,token=1,letter=2,codepoint='U+0323',placement='after',evidence=['M001']),dict(line=1,token=2,letter=1,codepoint='U+070F',placement='before',evidence=['M003']),dict(line=1,token=2,letter=4,codepoint='U+002E',placement='after',evidence=['M004'])]
        self.assertEqual(apply(['ܐܡܪ ܬܠܡܕ'],rows),['ܐܡ̣ܪ ܏ܬܠܡܕ.'])
    def test_blank(self):
        _,_,_,r=propose(np.full((100,300,3),255,dtype=np.uint8))
        self.assertEqual(r,[])
    def test_anchor(self):
        rgb=np.full((100,300,3),245,dtype=np.uint8)
        rgb[15:22,250:257]=[175,30,30]
        _,_,_,r=propose(rgb,[dict(token=1,letter=2,start=35,end=60)])
        self.assertTrue(any(x['color']=='red' and x['anchor_options']==[dict(token=1,letter=2)] and x['unicode'] is None for x in r))
    def test_audit(self):
        r=audit(['ܐܡ̣ܪ'],['ܐܡ̇ܪ'])
        self.assertEqual(r['matched_base_tokens'],1)
        self.assertEqual(r['exact_marks_and_punctuation_tokens'],0)
if __name__=='__main__': unittest.main()
