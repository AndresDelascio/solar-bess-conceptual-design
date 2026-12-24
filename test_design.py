"""Regression tests:  python -m unittest test_design -v

The energy test reads only the pinned weather file out/tmy.csv. The QA test runs main.py end to end in a
temporary folder, so the committed files in out/ stay as they are. It also needs the lidar tile out/dtm.tif
(gitignored; run main.py once to cache it, otherwise the test downloads its own copy from NRCan).
"""
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import basis as b
import electrical
import energy
import layout
import main

OUT = Path(__file__).parent / "out"


class Design(unittest.TestCase):
    def setUp(self):
        self.s = electrical.string_sizing()
        self.p = electrical.plant_sizing(self.s)

    def test_annual_energy_matches_headline(self):
        mwh = energy.ac_mw(energy.simulate(energy.tracker_mount(), self.p, energy.weather(OUT / "tmy.csv"))).sum()
        self.assertAlmostEqual(mwh, 42_773, delta=5)   # MWh/yr; README headline, rounded to the MWh

    def test_plant_structure(self):
        self.assertEqual((self.s["n"], self.p["strings"], self.p["trackers"]), (25, 1800, 600))
        self.assertLessEqual(self.s["voc_cold"], b.SYSTEM_VMAX)
        lay = layout.build(self.s, self.p, electrical.bess_sizing())
        self.assertEqual(len(lay["rects"]["PV-TRACKERS"]), self.p["trackers"])

    def test_all_qa_checks_pass(self):
        with tempfile.TemporaryDirectory() as d:
            for f in (OUT / "tmy.csv", OUT / "dtm.tif"):
                if f.exists():
                    shutil.copy(f, d)
            with mock.patch.object(main, "OUT", Path(d)):
                main.main()   # raises AssertionError if any QA/QC check fails
            lines = (Path(d) / "summary.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(sum("[PASS]" in line for line in lines), 10)
        self.assertFalse(any("[FAIL]" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
