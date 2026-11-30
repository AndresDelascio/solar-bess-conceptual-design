"""Trade studies behind the README and GUIDE tables: DC/AC ratio and ground coverage ratio (GCR).

Run after main.py:  python trade_study.py  -> out/dcac_sweep.csv, out/gcr_sweep.csv
Each row reruns the same sizing, layout and pvlib energy model as main.py with one basis value changed.
"""
from pathlib import Path

import pandas as pd

import basis as b
import electrical
import energy
import layout

OUT = Path(__file__).parent / "out"


def case(wx):
    """Energy, specific yield, clipping and fenced area for the current basis values."""
    s = electrical.string_sizing()
    p = electrical.plant_sizing(s)
    lay = layout.build(s, p, electrical.bess_sizing())
    trk = energy.simulate(energy.tracker_mount(), p, wx)
    mwh = energy.ac_mw(trk).sum()
    clip = -dict(energy.loss_steps(trk, p, wx))["Inverter clipping"]
    return dict(dc_ac=round(p["dc_kw"] / p["ac_kw"], 3), mwh_yr=round(mwh), kwh_kwp=round(mwh / p["dc_kw"] * 1000),
                clipping_pct=round(100 * clip / (mwh + clip), 1), fenced_ha=round(lay["area_ha"], 1))


def main():
    wx = energy.weather(OUT / "tmy.csv")
    base_dcac, base_gcr = b.DC_AC_TARGET, b.TRACKER["gcr"]
    rows = []
    for target in (1.10, 1.20, 1.30, 1.40, 1.50):
        b.DC_AC_TARGET = target
        rows.append(dict(target=target, **case(wx)))
    b.DC_AC_TARGET = base_dcac
    dcac = pd.DataFrame(rows)
    dcac.to_csv(OUT / "dcac_sweep.csv", index=False)

    rows = []
    for gcr in (0.30, 0.35, 0.45):
        b.TRACKER["gcr"] = gcr
        rows.append(dict(gcr=gcr, **case(wx)))
    b.TRACKER["gcr"] = base_gcr
    gcr = pd.DataFrame(rows)
    gcr.to_csv(OUT / "gcr_sweep.csv", index=False)
    print(dcac.to_string(index=False), gcr.to_string(index=False), sep="\n\n")


if __name__ == "__main__":
    main()
