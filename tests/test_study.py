"""Run with python -m unittest discover -s tests -v."""
import itertools
import unittest
import numpy as np
import pandas as pd
from src.experiment import (CAL_DRAWS, SHAPE, build_world, calibration, draw_schedule,
                            interval, materialize, per_pair, sign_p)

class DesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world=build_world(); cls.sched=draw_schedule(); cls.data=materialize(cls.world,cls.sched)
    def test_balanced_assignment_and_exposure_keys(self):
        d=self.data; self.assertEqual(len(d),np.prod(SHAPE))
        self.assertFalse(d.duplicated(["pair_id","shift","bin"]).any())
        h=d.groupby(["pair_id","shift"]).first()
        self.assertTrue((h.groupby("pair_id").treatment.sum()==1).all())
        self.assertTrue((h.xs(1,level="shift").previous_shift_treatment==0).all())
        np.testing.assert_array_equal(h.xs(1,level="shift").treatment,h.xs(2,level="shift").previous_shift_treatment)
    def test_washout_assumption(self):
        changed=0
        for (z,i,h,b),(_,out) in self.world.items():
            for arm in [0,1]:
                if b: self.assertEqual(out[arm,0],out[arm,1])
                else: changed+=out[arm,0]!=out[arm,1]
        self.assertGreater(changed,0)
    def test_count_conservation_and_preassignment_eligibility(self):
        d=self.data; self.assertTrue(((d.arrivals>=d.orders)&(d.orders>=d.late_orders)&(d.late_orders>=0)).all())
        flip=materialize(self.world,1-self.sched)
        np.testing.assert_array_equal(d.arrivals,flip.arrivals)
    def test_pair_contrast_and_sign(self):
        d=self.data; x=per_pair(d); i=3
        one=d[(d.pair_id==i)&(d.bin>=2)].groupby("treatment")[["orders","arrivals"]].sum()
        actual=100*(one.orders[1]/one.arrivals[1]-one.orders[0]/one.arrivals[0])
        self.assertAlmostEqual(actual,x[x.pair_id==i].delta_pp.iloc[0])
        flip=d.copy(); flip.treatment=1-flip.treatment
        np.testing.assert_allclose(per_pair(flip).delta_pp,-x.delta_pp)
    def test_pair_target_against_exhaustive_toy_randomization(self):
        # 3 pairs, 2 shifts, 2 potential rates; all eight AB/BA schedules.
        p=np.array([[[11,14],[12,15]],[[7,11],[12,12]],[[8,14],[10,11]]])
        estim=[]
        for a in itertools.product((0,1),repeat=3):
            estim.append(np.mean([p[i,0,1]-p[i,1,0] if t else p[i,1,1]-p[i,0,0] for i,t in enumerate(a)]))
        self.assertAlmostEqual(np.mean(estim),(p[:,:,1]-p[:,:,0]).mean())
    def test_randomization_test(self):
        # With four equal positive contrasts only ++++ or ---- are as extreme.
        self.assertAlmostEqual(sign_p([1,1,1,1],draws=15999),2/16,delta=.012)
        self.assertEqual(sign_p(np.zeros(10),draws=99),1)
    def test_calibration_and_interval(self):
        r=calibration(self.world); self.assertEqual(r[0]["rerandomizations"],CAL_DRAWS)
        self.assertAlmostEqual(r[0]["coverage"]+r[0]["rejection_at_zero"],1)
        self.assertTrue(.92<r[0]["coverage"]<.98)
        self.assertLess(abs(r[2]["mean_estimate_pp"]-r[2]["equal_shift_truth_pp"]),.05)
        self.assertIsNone(r[3]["coverage"])
        self.assertEqual(interval([1,1,1])["se"],0)
    def test_input_validation(self):
        with self.assertRaises(ValueError): per_pair(self.data,wash=45)

if __name__=="__main__":
    unittest.main()

