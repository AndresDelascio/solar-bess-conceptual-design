"""Cross-check: Python model vs PVsyst 8.1.8 (trial, Meteonorm 9.0 weather), monthly AC energy and GHI.

Run from the repo root after main.py:  python pvsyst/compare.py  -> out/pvsyst_crosscheck.png
PVsyst numbers are read from the tables exported from PVsyst (VC0_monthly.tsv, VC1_monthly.tsv).
Its E_Grid column has no transformer or AC cable loss in these runs, so it compares with inverter output.
"""
import calendar
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so basis/electrical/energy import when run from anywhere
import electrical  # noqa: E402
import energy  # noqa: E402


def pvsyst_table(name):
    """PVsyst 'Balances and main results' export: rows Jan..Dec + Year. Energy in kWh, irradiation in kWh/m2."""
    t = pd.read_csv(Path(__file__).parent / name, sep="\t", skiprows=[0, 1, 3], index_col=0, encoding="utf-8-sig")
    return t.drop(index="Year")


def main():
    p = electrical.plant_sizing(electrical.string_sizing())
    wx = energy.weather(ROOT / "out" / "tmy.csv")
    local = lambda s: s.tz_convert(energy.LOCAL_TZ)  # noqa: E731, month boundaries in local standard time
    py_mwh = local(energy.ac_mw(energy.simulate(energy.tracker_mount(), p, wx)))
    py_mwh = py_mwh.groupby(py_mwh.index.month).sum().to_numpy()
    py_ghi = local(wx["ghi"].clip(lower=0))
    py_ghi = (py_ghi.groupby(py_ghi.index.month).sum() / 1000).to_numpy()  # kWh/m2

    vc0, vc1 = pvsyst_table("VC0_monthly.tsv"), pvsyst_table("VC1_monthly.tsv")
    df = pd.DataFrame({
        "Python, PVGIS ERA5 (monofacial)": py_mwh,
        "PVsyst VC0, Meteonorm (monofacial)": vc0["E_Grid"].to_numpy() / 1000,
        "PVsyst VC1, Meteonorm (bifacial 80%)": vc1["E_Grid"].to_numpy() / 1000,
    }, index=calendar.month_abbr[1:])
    ghi = pd.DataFrame({"PVGIS ERA5": py_ghi, "Meteonorm 9.0": vc0["GlobHor"].to_numpy()}, index=df.index)

    annual = df.sum()
    print("Annual AC energy at inverter terminals (MWh/yr), kWh/kWp, vs Python:")
    for k, v in annual.items():
        print(f"  {k:40s} {v:9,.0f}  {v / p['dc_kw'] * 1000:6,.0f}  {v / annual.iloc[0] - 1:+.1%}")
    print(f"Annual GHI (kWh/m2): PVGIS {ghi.iloc[:, 0].sum():,.0f}, Meteonorm {ghi.iloc[:, 1].sum():,.0f} "
          f"({ghi.iloc[:, 1].sum() / ghi.iloc[:, 0].sum() - 1:+.1%})")

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 7.5), height_ratios=[2, 1], sharex=True)
    df.plot.bar(ax=a1, rot=0, width=0.8, color=["#E8A33D", "#5B7DB1", "#43A047"])
    a1.set(ylabel="AC energy at inverter\nterminals (MWh)",
           title="Monthly AC energy (modelled): Python (pvlib) vs PVsyst 8.1.8 trial")
    a1.legend([f"{k}: {v:,.0f} MWh/yr" for k, v in annual.items()], fontsize=8.5)   # annual totals in the legend
    ghi.plot.bar(ax=a2, rot=0, width=0.7, color=["#E8A33D", "#5B7DB1"])
    a2.set(ylabel="GHI (kWh/m²)", title="Weather input: global horizontal irradiation by month")
    a2.legend(fontsize=8.5)
    for ax in (a1, a2):
        ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(ROOT / "out" / "pvsyst_crosscheck.png", dpi=150)


if __name__ == "__main__":
    main()
