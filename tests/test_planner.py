import unittest
import numpy as np
import pandas as pd
from scipy.stats import t
from src.experiment import ROOT
from src.planner import (pair_bank, simulate, pass_counts, margins_from_pairs,
                         wilson, first_supported, REPLICATES, SIZES)


class PlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pd.read_csv(ROOT/"data/synthetic_zone_bins.csv")
        cls.bank = pair_bank(cls.data)
        cls.rows = pd.read_csv(ROOT/"results/planner/scenarios.csv")

    def test_bank_matches_observed_and_independent_keys(self):
        self.assertTrue(self.bank.pair_id.is_unique)
        self.assertEqual(len(self.bank),160)
        self.assertEqual(self.bank.zone_type.value_counts().to_dict(),{"Tight":80,"Balanced":80})
        np.testing.assert_allclose(self.bank.conversion_pp.mean(),2.23,atol=.005)
        np.testing.assert_allclose(self.bank.late_pp.mean(),.39,atol=.005)
        np.testing.assert_allclose(self.bank[["conversion_pp","late_pp"]],
                                   pd.read_csv(ROOT/"results/planner/pair_bank.csv")[["conversion_pp","late_pp"]],atol=1e-9)

    def test_strict_thresholds(self):
        lo=np.array([0.,.001,.001,1.])
        hi=np.array([.1,.35,.349,.36])
        self.assertEqual(pass_counts(lo,hi,0.,0.),(3,2,1))

    def test_t_bounds_from_hand(self):
        d=np.array([[[1.,2.],[2.,3.],[3.,4.]]])
        lo,hi=margins_from_pairs(d)
        w=t.ppf(.975,2)/np.sqrt(3.)
        self.assertAlmostEqual(lo[0],2-w);self.assertAlmostEqual(hi[0],3+w)
        with self.assertRaises(ValueError):margins_from_pairs(d[:,:1])

    def test_same_seed_identical_and_audit_rebuilds_all_counts(self):
        a,raw=simulate(self.bank,reps=80,seed=123,sizes=(40,))
        b,_=simulate(self.bank,reps=80,seed=123,sizes=(40,))
        pd.testing.assert_frame_equal(a,b)
        for r in a.itertuples():
            subset=raw[raw.setting==r.setting]
            self.assertEqual((r.benefit_pass,r.safety_pass,r.both_pass),
                pass_counts(subset.zero_conversion_lower_pp,subset.zero_late_upper_pp,r.conversion_pp,r.late_pp))

    def test_all_published_cells_coherent_and_boundary_labels_correct(self):
        df=self.rows
        self.assertEqual(len(df),224)
        self.assertEqual(len(df.drop_duplicates(["setting","pairs","conversion_pp","late_pp"])),224)
        self.assertEqual(set(df.pairs),set(SIZES))
        self.assertTrue((df.trials==REPLICATES).all())
        self.assertTrue(((df.both_pass<=df.benefit_pass)&(df.both_pass<=df.safety_pass)).all())
        self.assertTrue((df.false_rollout_scenario==((df.conversion_pp<=0)|(df.late_pp>=.35))).all())
        for row in df.itertuples():
            np.testing.assert_allclose(wilson(row.both_pass,row.trials),[row.mc_lower,row.mc_upper],atol=1e-10)
            self.assertAlmostEqual(row.both_pass/row.trials,row.p_both)
        for _,cells in df.groupby(["setting","pairs","late_pp"]):
            self.assertTrue(cells.sort_values("conversion_pp").p_both.is_monotonic_increasing)
        for _,cells in df.groupby(["setting","pairs","conversion_pp"]):
            self.assertTrue(cells.sort_values("late_pp").p_both.is_monotonic_decreasing)

    def test_not_a_minimum_claim_or_a_zero_risk_claim(self):
        sel=self.rows.query("conversion_pp==1.5 and late_pp==.15")
        self.assertEqual(first_supported(sel[sel.setting=="reference"]),480)
        self.assertIsNone(first_supported(sel[sel.setting=="stress"]))
        self.assertAlmostEqual(wilson(0,5000)[1],.0007677,places=6)


if __name__ == "__main__":
    unittest.main()

