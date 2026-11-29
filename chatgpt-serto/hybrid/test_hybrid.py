import unittest, tempfile
from pathlib import Path
import numpy as np, torch
from ctc import Model, beam, greedy, base, norm
from evidence import anchors,logscore
class Tests(unittest.TestCase):
    def test_ctc_repeat(self):
        z=torch.tensor([[-6.,0.],[0.,-6.],[-6.,0.]]).log_softmax(1)
        self.assertEqual(greedy(z,'ܐ'),'ܐܐ')
        self.assertEqual(beam(z.numpy(),'ܐ')[0]['text'],'ܐܐ')
        self.assertEqual(len(anchors(z.numpy(),'ܐܐ','ܐ',30)),2)
    def test_shapes(self):
        m=Model(30,22);z,b=m(torch.zeros(2,1,32,320));self.assertEqual(z.shape,(160,2,31));self.assertEqual(b.shape,(160,2,23))
    def test_normalization(self):
        self.assertEqual(base('ܤ ܐ̣܆'),'ܤ ܐ');self.assertEqual(norm('ܐ  ܒ'),'ܐ ܒ')
    def test_unknown(self):
        z=torch.zeros(3,2).log_softmax(1);self.assertIsNone(logscore(z,'ܒ','ܐ'));self.assertEqual(anchors(z.numpy(),'ܒ','ܐ',30),[])
if __name__=='__main__':unittest.main()
