"""Run the whole conceptual design:  python main.py   -> everything lands in out/

Order mirrors how a designer works: size strings -> size plant -> lay it out -> check voltage
drop -> check it on real terrain -> model energy -> take off quantities -> schedule -> QA/QC ->
drawings and summary sheet.
"""
import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import basis as b
import electrical
import energy
import grading
import layout
import schedule

OUT = Path(__file__).parent / "out"


def main():
    OUT.mkdir(exist_ok=True)
    s = electrical.string_sizing()
    p = electrical.plant_sizing(s)
    bess = electrical.bess_sizing()
    lay = layout.build(s, p, bess)
    vd = electrical.voltage_drop(s, lay["string_worst_m"], lay["feeder_worst_m"])
    dcac = p["dc_kw"] / p["ac_kw"]
    ground = grading.ground(OUT / "dtm.tif", lay)            # NRCan 1 m lidar, downloaded on first run
    z_fence = grading.at(ground, *np.meshgrid(np.arange(0, lay["fence_w"]), np.arange(0, lay["fence_h"])))   # m, 1 m grid
    trk_grade = grading.trackers(lay, ground)
    grd = grading.summary(trk_grade)
    gr = b.GRADING
    c3d = grading.export_landxml(ground, lay, trk_grade, OUT / "c102_surfaces.xml")   # Civil 3D EG + FG (gitignored)

    wx = energy.weather(OUT / "tmy.csv")
    trk = energy.simulate(energy.tracker_mount(), p, wx)
    fix = energy.simulate(energy.fixed_mount(), p, wx)
    steps = energy.loss_steps(trk, p, wx)
    mwh = energy.ac_mw(trk).sum()
    spec_yield = mwh / p["dc_kw"] * 1000
    clip_pct = -dict(steps)["Inverter clipping"] / (mwh - dict(steps)["Inverter clipping"])
    tracker_gain = mwh / energy.ac_mw(fix).sum() - 1

    takeoff = pd.DataFrame([
        (f"PV modules, {b.MODULE['p_w']} W bifacial", p["modules"], "ea", f"{p['strings']} strings x {s['n']}"),
        ("Source circuits (strings)", p["strings"], "ea", f"{p['strings_per_block']} per block"),
        (f"Single-axis trackers, 1P, {b.TRACKER['strings']} strings", p["trackers"], "ea",
         f"{lay['tracker_len']:.1f} m long, {lay['pitch']:.2f} m pitch"),
        ("Tracker piles", p["trackers"] * b.TRACKER["piles"], "ea", f"{b.TRACKER['piles']} per tracker (assumed)"),
        ("DC combiner boxes", len(lay["rects"]["DC-COMBINERS"]), "ea", f"{b.STRINGS_PER_COMBINER} strings max"),
        (f"Inverter / MV skids, {b.INVERTER['p_ac_kw'] / 1000:.1f} MVA", b.INVERTER["blocks"], "ea", "1 per block"),
        (f"String wire, {b.STRING_WIRE['name']}", int(round(lay["string_cable_m"], -2)), "m", "from layout, + and -"),
        (f"DC feeders, {b.FEEDER_WIRE['name']}", int(round(lay["feeder_cable_m"], -1)), "m",
         f"from layout, + and -, {b.FEEDER_WIRE['per_pole']} per pole"),
        (f"MV collector cable, {b.MV_KV} kV", int(round(lay["mv_circuit_m"], -1)), "circuit-m", "radial, along roads"),
        ("Main power transformer", 1, "ea", f"{b.MV_KV}/{b.POI_KV} kV, {b.MPT_MVA} MVA"),
        (f"Access roads, {b.ROAD_W:.0f} m wide", int(round(lay["road_m"], -1)), "m", "ring + spine + block roads"),
        ("Tracker grading, cut / fill", f"{grd['cut_m3']:,.0f} / {grd['fill_m3']:,.0f}", "m3",
         f"all {len(trk_grade)} trackers ({grd['graded']} need > {gr['minor_m3']} m3), from lidar (grading.py)"),
        ("Perimeter fence", int(round(lay["fence_m"], -1)), "m", "from layout"),
        ("Fenced area", round(lay["area_ha"], 1), "ha", f"{lay['area_ha'] * 2.471:.0f} acres"),
        (f"BESS containers, {b.BESS['container_mwh']:.0f} MWh", bess["containers"], "ea",
         f"{bess['nameplate_mwh']:.0f} MWh nameplate"),
        (f"BESS power conversion (PCS), {b.BESS['pcs_mw']} MW", bess["pcs"], "ea", f"{b.BESS['mw']} MW total"),
    ], columns=["item", "qty", "unit", "basis"], dtype=object)
    takeoff.to_csv(OUT / "takeoff.csv", index=False)

    sch = schedule.cpm(schedule.activities(p, bess, lay))
    sch.drop(columns="preds").to_csv(OUT / "schedule.csv")

    vd_total = vd["string"] + vd["feeder"]
    # Kept apart from the 10 QA checks: conduit rating only, burial not checked. test_calcs.py fails if it drops below.
    fw, i_feeder, amp = b.FEEDER_WIRE, vd["feeder_design_amps"], vd["feeder_ampacity"]   # A
    feeder_name = f"{fw['per_pole']} x {fw['name']} per pole"
    ampacity = (f"{'OK' if i_feeder <= amp else 'TOO SMALL'}. Design current {i_feeder:.0f} A "
                f"{'<=' if i_feeder <= amp else '>'} {amp:.0f} A ({fw['per_pole']} x {fw['ampacity_a']} A, CEC Table 4 at 75 C "
                f"in raceway, x {fw['grouping']:.2f} grouping); buried-cable rating not checked")
    ac = electrical.ac_studies(bess)
    export_mva = ac["export_mva"]   # PV inverters at rated MVA + BESS at 0.95 PF
    checks = {
        f"Cold Voc string {s['voc_cold']:.0f} V <= {b.SYSTEM_VMAX} V system max": s["voc_cold"] <= b.SYSTEM_VMAX,
        f"Hot Vmp string {s['vmp_hot']:.0f} V >= MPPT min {b.INVERTER['mppt_min']} V":
            s["vmp_hot"] >= b.INVERTER["mppt_min"],
        f"Cold Vmp string {s['vmp_cold']:.0f} V <= MPPT max {b.INVERTER['mppt_max']} V":
            s["vmp_cold"] <= b.INVERTER["mppt_max"],
        f"DC/AC ratio {dcac:.2f} within 1.20-1.40": 1.20 <= dcac <= 1.40,
        f"Worst-case DC voltage drop {vd_total:.2f}% <= {b.VD_LIMIT_PCT}%": vd_total <= b.VD_LIMIT_PCT,
        f"Trackers drawn in layout ({len(lay['rects']['PV-TRACKERS'])}) = trackers sized ({p['trackers']})":
            len(lay["rects"]["PV-TRACKERS"]) == p["trackers"],
        f"MPT {b.MPT_MVA} MVA >= PV + BESS export {export_mva:.1f} MVA": b.MPT_MVA >= export_mva,
        f"{b.MV_KV} kV bus fault {ac['ka_mv']:.1f} kA <= {b.GRID['mv_breaker_ka']} kA breaker rating":
            ac["ka_mv"] <= b.GRID["mv_breaker_ka"],
        f"Tracker ground slope N-S max {grd['ns_max']:.1f}% <= {gr['ns_slope_max_pct']:g}%, "
        f"E-W max {grd['ew_max']:.1f}% <= {gr['ew_slope_max_pct']:g}% (lidar)":
            grd["over_ns"] == 0 and grd["over_ew"] == 0,
        f"Specific yield {spec_yield:.0f} kWh/kWp within 1100-1700 (S. Ontario sanity range)":
            1100 <= spec_yield <= 1700,
    }

    lines = [
        f"{p['ac_kw'] / 1000:.0f} MWac SOLAR + {b.BESS['mw']} MW / {bess['usable_mwh']} MWh BESS - CONCEPTUAL DESIGN",
        f"Site: {b.SITE['name']} ({b.SITE['lat']}, {b.SITE['lon']})   Prepared by {b.AUTHOR}",
        "",
        "PLANT",
        f"  {p['ac_kw'] / 1000:.1f} MWac / {p['dc_kw'] / 1000:.2f} MWdc, DC/AC {dcac:.2f}, "
        f"{b.INVERTER['blocks']} blocks x {b.INVERTER['p_ac_kw'] / 1000:.1f} MVA",
        "",
        "STRING SIZING",
        f"  {s['n']} modules/string (min {s['n_min']} for MPPT), {s['kw']:.2f} kWdc/string",
        f"  Voc {s['voc_cold']:.0f} V at {b.T_MIN_C:g} C | Vmp {s['vmp_hot']:.0f} V at {b.T_CELL_MAX_C:g} C "
        f"| Vmp {s['vmp_cold']:.0f} V at {b.T_MIN_C:g} C",
        "",
        "LAYOUT",
        f"  Fence {lay['fence_w']:.0f} x {lay['fence_h']:.0f} m = {lay['area_ha']:.1f} ha; "
        f"tracker {lay['tracker_len']:.1f} m long, row pitch {lay['pitch']:.2f} m (GCR {b.TRACKER['gcr']})",
        "",
        "TERRAIN AND GRADING (NRCan 1 m lidar DTM; tracker limits ASSUMED, see basis.GRADING)",
        f"  Fence SW corner at UTM 17N {ground['e0']} E, {ground['n0']} N; ground "
        f"{z_fence.min():.1f}-{z_fence.max():.1f} m inside the fence (CGVD2013)",
        f"  Tracker N-S slope max {grd['ns_max']:.1f}% (95th pct {grd['ns_p95']:.1f}%), "
        f"E-W max {grd['ew_max']:.1f}% (95th pct {grd['ew_p95']:.1f}%)",
        f"  Grading to +/-{gr['reveal_tol_m']} m pile reveal: cut {grd['cut_m3']:,.0f} m3, fill {grd['fill_m3']:,.0f} m3; "
        f"{grd['graded']} of {len(trk_grade)} trackers need > {gr['minor_m3']} m3",
        "  By block (cut / fill m3): " + ", ".join(f"{k}: {c:,.0f} / {f:,.0f}" for k, (c, f) in grd["blocks"].items()),
        f"  Civil 3D surfaces (out/c102_surfaces.xml): EG + FG over the {c3d['trackers']} graded trackers, "
        f"{c3d['points']:,} points; their cut / fill {c3d['cut_m3']:,.0f} / {c3d['fill_m3']:,.0f} m3, "
        f"TIN {c3d['tin_cut_m3']:,.0f} / {c3d['tin_fill_m3']:,.0f} m3 (the C-102 volume surface should match the TIN)",
        "  Roads, pads and drainage not graded here",
        "",
        "DC VOLTAGE DROP (worst-case circuit, STC operating point)",
        f"  String {vd['string']:.2f}% over {lay['string_worst_m']:.0f} m ({b.STRING_WIRE['name']})",
        f"  Feeder {vd['feeder']:.2f}% over {lay['feeder_worst_m']:.0f} m ({feeder_name}), "
        f"ampacity design current {vd['feeder_design_amps']:.0f} A (125% Isc)",
        f"  Total  {vd_total:.2f}%",
        f"  DC feeder ampacity: {ampacity}",
        "",
        "AC STUDIES (hand calcs; grid strength and transformer impedances ASSUMED, see basis.GRID)",
        f"  Load flow, full export: {ac['export_mva']:.1f} MVA, MPT loading {ac['mpt_loading']:.0%}, "
        f"{ac['i_mpt_mv']:.0f} A at {b.MV_KV} kV, {ac['i_mpt_hv']:.0f} A at {b.POI_KV} kV",
        f"  Per PV feeder {ac['i_block_mv']:.0f} A at {b.MV_KV} kV ({ac['i_block_lv']:,.0f} A at "
        f"{b.INVERTER['v_ac_kv']} kV); BESS feeder {ac['i_bess_mv']:.0f} A",
        f"  3-phase fault (MVA method): POI {ac['ka_poi']:.1f} kA | {b.MV_KV} kV bus {ac['ka_mv']:.1f} kA | "
        f"{b.INVERTER['v_ac_kv']} kV block bus {ac['ka_lv']:.0f} kA",
        "",
        "ENERGY (typical year, PVGIS TMY)",
        "  Note: this is the high end. PVGIS uses ERA5 reanalysis in North America, which reads high.",
        # PVsyst variant VC0, pvsyst/VC0_monthly.tsv
        "        PVsyst on Meteonorm weather gave 40,248 MWh for the base design, 5.9% under this model's 42,773. NSRDB not checked.",
        "        Year 1 output at the inverter terminals, before degradation and losses to the grid connection.",
        f"  Annual AC energy   {mwh:,.0f} MWh",
        f"  Specific yield     {spec_yield:,.0f} kWh/kWp",
        f"  Capacity factor    {mwh / (p['ac_kw'] / 1000 * 8760):.1%} (AC)",
        f"  Inverter clipping  ~{clip_pct:.1%} of potential AC energy",
        f"  Tracker vs fixed {b.FIXED_TILT} deg: {tracker_gain:+.1%} energy",
        "",
        "QUANTITY TAKEOFF (out/takeoff.csv)",
        takeoff.to_string(index=False),
        "",
        "SCHEDULE (out/schedule.csv; durations and crew rates ASSUMED, build durations from the takeoff)",
        f"  Notice to proceed week {sch.loc['Notice to proceed', 'start_wk']:.0f}, COD week {sch.finish_wk.max():.0f}",
        "  Critical path: " + " -> ".join(a for a in sch.index[sch.critical] if sch.loc[a, 'weeks']),
        "",
        "QA/QC CHECKS",
        *[f"  [{'PASS' if ok else 'FAIL'}] {name}" for name, ok in checks.items()],
    ]
    summary = "\n".join(lines)
    print(summary)
    (OUT / "summary.txt").write_text(summary + "\n", encoding="utf-8")

    plant = f"{p['ac_kw'] / 1000:.0f} MWac / {p['dc_kw'] / 1000:.1f} MWdc"
    electrical.plot_string_window(s, OUT / "string_window.png")
    electrical.plot_sld(s, p, bess, ac, OUT / "single_line_diagram.png")
    layout.plot(lay, OUT / "site_layout.png", f"Conceptual site layout, {plant}, {b.SITE['name']}")
    layout.to_dxf(lay, OUT / "site_layout.dxf", p, bess)
    grading.plot(ground, lay, trk_grade, OUT / "grading_slope_map.png")
    energy.plot_monthly(energy.ac_mw(trk), energy.ac_mw(fix), p, OUT / "monthly_energy.png")
    energy.plot_waterfall(steps, OUT / "loss_waterfall.png")
    energy.plot_daily(trk, fix, p, wx, OUT / "daily_profiles.png")
    schedule.plot(sch, OUT / "schedule.png")
    summary_sheet(s, p, bess, lay, mwh, spec_yield, vd_total, checks)

    assert all(checks.values()), "QA/QC check failed - see out/summary.txt"


def summary_sheet(s, p, bess, lay, mwh, spec_yield, vd_total, checks):
    """One-page project sheet (PDF + PNG) to attach to an application or LinkedIn message."""
    fig = plt.figure(figsize=(11, 8.5))
    grid = fig.add_gridspec(2, 3, height_ratios=[1.75, 1], hspace=0.04, wspace=0.04,
                            left=0.02, right=0.98, top=0.88, bottom=0.04)
    for cell, name in [(grid[0, :2], "site_layout"), (grid[1, 0], "single_line_diagram"),
                       (grid[1, 1], "monthly_energy"), (grid[1, 2], "loss_waterfall")]:
        ax = fig.add_subplot(cell)
        ax.imshow(plt.imread(OUT / f"{name}.png"))
        ax.set_anchor("N")
        ax.axis("off")
    fig.suptitle(f"{p['ac_kw'] / 1000:.0f} MWac Solar + {b.BESS['mw']} MW / {bess['usable_mwh']} MWh BESS "
                 f"- Conceptual Design", fontsize=15, weight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.9, f"{b.SITE['name']}  |  {b.AUTHOR}  |  {datetime.date.fromisoformat(layout.SHEET['date']):%B %Y}  |  "
                          "Python, pvlib, AutoCAD, Civil 3D", fontsize=9, color="dimgray")
    facts = [
        ("DC / AC", f"{p['dc_kw'] / 1000:.1f} MWdc / {p['ac_kw'] / 1000:.0f} MWac ({p['dc_kw'] / p['ac_kw']:.2f})"),
        ("Modules", f"{p['modules']:,} x {b.MODULE['p_w']} W, {s['n']}/string"),
        ("Racking", f"{p['trackers']} single-axis trackers, GCR {b.TRACKER['gcr']}"),
        ("Inverters", f"{b.INVERTER['blocks']} x {b.INVERTER['p_ac_kw'] / 1000:.1f} MVA central skids"),
        ("Energy", f"{mwh:,.0f} MWh/yr ({spec_yield:,.0f} kWh/kWp)"),
        ("BESS", f"{bess['containers']} x {b.BESS['container_mwh']:.0f} MWh containers, {bess['pcs']} PCS"),
        ("Land", f"{lay['area_ha']:.1f} ha fenced ({lay['area_ha'] * 2.471:.0f} acres)"),
        ("DC voltage drop", f"{vd_total:.2f}% worst case"),
        ("QA/QC", f"{sum(checks.values())}/{len(checks)} automated checks pass"),
    ]
    ax = fig.add_subplot(grid[0, 2])
    ax.axis("off")
    for i, (k, v) in enumerate(facts):
        ax.text(0.04, 0.95 - i * 0.105, k, fontsize=9, color="dimgray", transform=ax.transAxes)
        ax.text(0.04, 0.95 - i * 0.105 - 0.045, v, fontsize=10, weight="bold", transform=ax.transAxes)
    fig.text(0.98, 0.01, "Conceptual only. Equipment: Canadian Solar CS6W-580TB-AG, SMA SC 4000 UP-US. ERA5 weather reads high. Not for construction.",
             fontsize=7, color="dimgray", ha="right")
    fig.savefig(OUT / "project_sheet.pdf", metadata={"CreationDate": None})   # no timestamp: same bytes each run
    fig.savefig(OUT / "project_sheet.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
