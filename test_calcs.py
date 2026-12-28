"""Hand-calculation checks:  python -m unittest test_calcs -v

Each expected value is worked out here from the formula and the basis.py inputs (see
docs/calculations.md), then compared with the code and with the figure the README quotes.
If the code, the basis or the README drifts apart, one of these fails.
"""
import math
import runpy
import unittest
from pathlib import Path

import basis as b
import electrical
import energy
import layout
import schedule

ROOT = Path(__file__).parent


def amps(mva, kv):
    return mva * 1000 / (math.sqrt(3) * kv)   # 3-phase line current, A


class StringSizing(unittest.TestCase):
    def test_cold_voc_and_hot_vmp(self):
        m = b.MODULE
        voc_cold = 25 * m["voc"] * (1 + m["beta_voc"] * (b.T_MIN_C - 25))                           # V
        vmp_hot = 25 * m["vmp"] * (1 + (m["gamma_pmp"] - m["alpha_isc"]) * (b.T_CELL_MAX_C - 25))  # V
        self.assertEqual(round(voc_cold), 1486)   # README: 1,486 V at -30.6 C
        self.assertEqual(round(vmp_hot), 913)     # README: 913 V at 70 C
        s = electrical.string_sizing()
        self.assertEqual(s["n"], 25)
        self.assertAlmostEqual(s["voc_cold"], voc_cold, places=6)
        self.assertAlmostEqual(s["vmp_hot"], vmp_hot, places=6)
        self.assertGreater(26 * m["voc"] * (1 + m["beta_voc"] * (b.T_MIN_C - 25)), b.SYSTEM_VMAX)  # 26 is too long


class Bess(unittest.TestCase):
    def test_usable_vs_nameplate(self):
        containers = math.ceil(10 * 4 / 0.90 / 5.0)   # 40 MWh usable / 90% / 5 MWh per container
        self.assertEqual((containers, containers * 5.0), (9, 45.0))
        e = electrical.bess_sizing()
        self.assertEqual((e["containers"], e["nameplate_mwh"], e["pcs"]), (9, 45.0, 4))


class AcStudies(unittest.TestCase):
    def setUp(self):
        self.ac = electrical.ac_studies(electrical.bess_sizing())

    def test_load_flow(self):
        export = 5 * 4.0 + 4 * 2.5 / 0.95                      # MVA: PV blocks + BESS at 0.95 PF
        self.assertAlmostEqual(self.ac["export_mva"], export, places=9)
        self.assertEqual(f"{export:.1f}", "30.5")              # README: 30.5 MVA
        self.assertEqual(f"{export / 33:.0%}", "93%")          # README: MPT 93% loaded
        self.assertEqual(round(amps(export, 34.5)), 511)      # README: 511 A into the MPT
        self.assertEqual(round(amps(export, 115)), 153)       # README: 153 A at the POI
        self.assertEqual(round(amps(4.0, 34.5)), 67)          # README: 67 A per PV feeder
        self.assertEqual(round(amps(4 * 2.5 / 0.95, 34.5)), 176)   # README: 176 A on the BESS feeder

    def test_short_circuit_mva_method(self):
        export = 5 * 4.0 + 4 * 2.5 / 0.95
        ibr = 1.2 * export                                      # MVA, inverter fault contribution
        sc_poi = 2000 + ibr                                     # grid 2,000 MVA (assumed) + inverters
        sc_mv = 1 / (1 / 2000 + 1 / (33 / 0.08)) + ibr          # grid in series with the 33 MVA, 8% MPT
        sc_lv = 1 / (1 / (sc_mv - 1.2 * 4.0) + 1 / (4.0 / 0.06)) + 1.2 * 4.0   # through one 4 MVA, 6% GSU
        self.assertEqual(f"{amps(sc_poi, 115) / 1000:.1f}", "10.2")   # README: 10.2 kA at the POI
        self.assertEqual(f"{amps(sc_mv, 34.5) / 1000:.1f}", "6.3")    # README: 6.3 kA on the 34.5 kV bus
        self.assertEqual(round(amps(sc_lv, 0.6) / 1000), 59)         # README: 59 kA at the 0.6 kV bus
        self.assertAlmostEqual(self.ac["ka_poi"], amps(sc_poi, 115) / 1000, places=9)
        self.assertAlmostEqual(self.ac["ka_mv"], amps(sc_mv, 34.5) / 1000, places=9)
        self.assertAlmostEqual(self.ac["ka_lv"], amps(sc_lv, 0.6) / 1000, places=9)


class LayoutAndSchedule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = electrical.string_sizing()
        cls.p = electrical.plant_sizing(cls.s)
        cls.bess = electrical.bess_sizing()
        cls.lay = layout.build(cls.s, cls.p, cls.bess)

    def test_dc_voltage_drop(self):
        v_stc = 25 * b.MODULE["vmp"]                            # V, string at STC
        i = b.MODULE["imp"]                                     # A, one string
        string = 2 * self.lay["string_worst_m"] / 1000 * 4.07 * i / v_stc * 100           # %, out and back
        feeder = 2 * self.lay["feeder_worst_m"] / 1000 * 0.139 / 2 * 24 * i / v_stc * 100     # %, 24 strings, 2 per pole
        self.assertEqual((round(self.lay["string_worst_m"]), round(self.lay["feeder_worst_m"])), (71, 187))
        self.assertEqual((f"{string:.2f}", f"{feeder:.2f}", f"{string + feeder:.2f}"), ("0.72", "0.78", "1.50"))
        vd = electrical.voltage_drop(self.s, self.lay["string_worst_m"], self.lay["feeder_worst_m"])
        self.assertAlmostEqual(vd["string"], string, places=9)
        self.assertAlmostEqual(vd["feeder"], feeder, places=9)
        self.assertAlmostEqual(vd["feeder_design_amps"], 1.25 * 13.93 * 24, places=9)     # A, 125% of Isc x 24 strings
        self.assertEqual(f"{vd['feeder_design_amps']:.1f}", "417.9")
        self.assertAlmostEqual(vd["feeder_ampacity"], 2 * 310 * 0.8)                      # A, 2 per pole, 4 in a raceway
        self.assertGreaterEqual(vd["feeder_ampacity"], vd["feeder_design_amps"])

    def test_layout_draws_every_tracker_when_odd(self):
        p = dict(self.p, trackers_per_block=111, trackers=555, strings_per_block=333)     # DC/AC 1.20
        lay = layout.build(self.s, p, self.bess)
        self.assertEqual(len(lay["rects"]["PV-TRACKERS"]), 555)
        # Same rows as 112 per block, less one tracker (3 strings) in the last row of each block. Wire counts + and -.
        even = layout.build(self.s, dict(p, trackers_per_block=112, trackers=560, strings_per_block=336), self.bess)
        x, _, w, _ = even["rects"]["PV-TRACKERS"][-1]
        cx = even["rects"]["DC-COMBINERS"][-1][0] + 1                                  # m, combiner is 2 m wide
        runs = [j * even["tracker_len"] / 3 + abs(x + w / 2 - cx) + b.ROAD_W / 2 for j in range(3)]     # m
        self.assertAlmostEqual(even["string_cable_m"] - lay["string_cable_m"], 5 * 2 * sum(runs), places=6)

    def test_layout_numbers(self):
        self.assertEqual(f"{self.lay['area_ha']:.1f}", "48.7")    # README: 48.7 ha fenced
        self.assertEqual(f"{self.lay['pitch']:.2f}", "6.51")      # README: 6.51 m row pitch

    def test_schedule_critical_path(self):
        sch = schedule.cpm(schedule.activities(self.p, self.bess, self.lay))
        self.assertEqual(sch.loc["Notice to proceed", "start_wk"], 56)   # README: NTP week 56
        self.assertEqual(sch.finish_wk.max(), 130)                       # README: COD week 130
        self.assertTrue(sch.loc["Main power transformer: order to delivery", "critical"])
        self.assertEqual(sch.loc["Main power transformer: order to delivery", "finish_wk"], 114)


class EnergyLosses(unittest.TestCase):
    def test_loss_steps(self):
        p = electrical.plant_sizing(electrical.string_sizing())
        wx = energy.weather(ROOT / "out" / "tmy.csv")
        r = energy.simulate(energy.tracker_mount(), p, wx)
        vals = [v for _, v in energy.loss_steps(r, p, wx)]                                # MWh/yr
        # GHI 1,424.9 kWh/m2 on 26,100 kWdc: kWh/m2 / (1 kW/m2 at STC) = hours at rated power
        self.assertAlmostEqual(wx["ghi"].sum() / 1000, 1424.9, delta=0.05)
        self.assertAlmostEqual(vals[0], 26_100 * 1424.9254 / 1000, delta=1)               # 37,191 MWh
        # The PVWatts loss factors multiply: 2, 1, 3, 1, 2, 0.5, 1, 0.5, 0 and 1 percent
        dc_loss = 0.98 * 0.99 * 0.97 * 0.99 * 0.98 * 0.995 * 0.99 * 0.995 * 1.00 * 0.99 - 1
        self.assertAlmostEqual(dc_loss, -0.11405, places=5)
        # DC power by hand: light on the cells x nameplate x temperature factor x losses
        dc = (r.effective_irradiance / 1000 * 26_100 * (1 + b.MODULE["gamma_pmp"] * (r.cell_temperature - 25))
              * (1 + dc_loss)).clip(lower=0)                                              # kW, hourly
        self.assertAlmostEqual(sum(vals[:5]), dc.sum() / 1000, delta=1)                   # MWh after DC losses


class SelfChecks(unittest.TestCase):
    def test_grading_self_checks(self):
        runpy.run_path(str(ROOT / "grading.py"), run_name="__main__")   # UTM, tracker grading, LandXML volumes

    def test_schedule_self_check(self):
        runpy.run_path(str(ROOT / "schedule.py"), run_name="__main__")  # 3-activity CPM networks


if __name__ == "__main__":
    unittest.main()
