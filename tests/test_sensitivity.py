import unittest
from procurement.sensitivity import concentration_sensitivity
class SensitivityTests(unittest.TestCase):
    def test_complete(self):
        d=concentration_sensitivity("100","100",.5,.5)
        self.assertEqual(d["lower_infimum"],.5);self.assertEqual(d["upper_scenario"],.5)
    def test_half_allocated(self):
        d=concentration_sensitivity("200","100",.5,.5)
        self.assertAlmostEqual(d["lower_infimum"],.125);self.assertAlmostEqual(d["upper_scenario"],.625)
    def test_unallocated(self):
        d=concentration_sensitivity("100","0",None,None)
        self.assertEqual((d["lower_infimum"],d["upper_scenario"]),(0.,1.))
    def test_invalid(self):
        for args in [("0","0",None,None),("100","101",.5,.5),("100","50",.1,.9),("100","50",.8,.5),("100","50",float("nan"),.5)]:
            with self.assertRaises(ValueError):concentration_sensitivity(*args)
