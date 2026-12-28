"""Concept schedule, design to COD: a small critical-path (CPM) network.

Fixed durations and install rates are ASSUMED (basis.SCHEDULE). Build durations are computed
from the takeoff quantities, so a bigger plant gets a longer build.
"""
import math

import matplotlib.pyplot as plt
import pandas as pd

import basis as b

PHASE_COLOURS = {"Development": "#8c6bb1", "Design": "#4c72b0", "Procurement": "#dd8452",
                 "Construction": "#55a868", "Commissioning": "#c44e52"}


def activities(p, bess, lay):
    """(name, phase, weeks, predecessors, lag_weeks, basis). Finish-to-start; a negative lag
    lets an activity start before its first predecessor finishes (crews follow each other across the site);
    every other predecessor, such as a delivery, must still be finished."""
    w, r = b.SCHEDULE["weeks"], b.SCHEDULE["per_day"]

    def build(qty, rate):   # quantity / crew rate -> whole working weeks
        return math.ceil(qty / rate / b.SCHEDULE["days_per_week"])

    def q(qty, rate, unit):
        return f"{qty:,.0f} {unit} at {rate:,}/day"

    dc_m = lay["string_cable_m"] + lay["feeder_cable_m"]
    civil = build(lay["road_m"], r["road_m"]) + build(lay["fence_m"], r["fence_m"])
    return [
        ("Concept design (this package)", "Design", w["concept"], [], 0, "assumed"),
        ("Geotech investigation, pile load tests", "Development", w["geotech"], ["Concept design (this package)"], 0, "assumed"),
        ("Interconnection studies and agreement", "Development", w["interconnection"], ["Concept design (this package)"], 0, "assumed"),
        ("Permits and environmental approvals", "Development", w["permits"], ["Concept design (this package)"], 0, "assumed"),
        ("30% design", "Design", w["design_30"], ["Concept design (this package)"], 0, "assumed"),
        ("60% design (pile design uses geotech)", "Design", w["design_60"], ["30% design", "Geotech investigation, pile load tests"], 0, "assumed"),
        ("90% design", "Design", w["design_90"], ["60% design (pile design uses geotech)"], 0, "assumed"),
        ("IFC drawings", "Design", w["ifc"], ["90% design"], 0, "assumed"),
        ("Main power transformer: order to delivery", "Procurement", w["mpt_lead"], ["30% design"], 0, "assumed lead time"),
        ("Inverter skids: order to delivery", "Procurement", w["inverter_lead"], ["60% design (pile design uses geotech)"], 0, "assumed lead time"),
        ("Modules and trackers: order to delivery", "Procurement", w["pv_lead"], ["60% design (pile design uses geotech)"], 0, "assumed lead time"),
        ("BESS: order to delivery", "Procurement", w["bess_lead"], ["60% design (pile design uses geotech)"], 0, "assumed lead time"),
        ("Notice to proceed", "Construction", 0, ["IFC drawings", "Permits and environmental approvals",
                                                  "Interconnection studies and agreement"], 0, "milestone"),
        ("Mobilize, roads, fence", "Construction", civil, ["Notice to proceed"], 0,
         f"{q(lay['road_m'], r['road_m'], 'm')} road + {q(lay['fence_m'], r['fence_m'], 'm')} fence"),
        ("Pile driving", "Construction", build(p["trackers"] * b.TRACKER["piles"], r["piles"]),
         ["Mobilize, roads, fence"], -civil // 2, q(p["trackers"] * b.TRACKER["piles"], r["piles"], "piles")),
        ("Tracker install", "Construction", build(p["trackers"], r["trackers"]),
         ["Pile driving", "Modules and trackers: order to delivery"], -3, q(p["trackers"], r["trackers"], "trackers")),
        ("Module install", "Construction", build(p["modules"], r["modules"]),
         ["Tracker install"], -4, q(p["modules"], r["modules"], "modules")),
        ("DC cabling and combiners", "Construction", build(dc_m, r["dc_cable_m"]),
         ["Module install"], -3, q(dc_m, r["dc_cable_m"], "m")),
        ("MV collector cable", "Construction", build(lay["mv_circuit_m"], r["mv_cable_m"]),
         ["Mobilize, roads, fence"], 0, q(lay["mv_circuit_m"], r["mv_cable_m"], "circuit-m")),
        ("Inverter skids set", "Construction", w["inverter_set"],
         ["Mobilize, roads, fence", "Inverter skids: order to delivery"], 0, "assumed"),
        ("BESS install", "Construction", build(bess["containers"], r["bess_containers"]),
         ["Mobilize, roads, fence", "BESS: order to delivery"], 0, q(bess["containers"], r["bess_containers"], "containers")),
        ("Substation civil and structures", "Construction", w["substation_civil"], ["Notice to proceed"], 0, "assumed"),
        ("Main power transformer set, dress, test", "Construction", w["mpt_set"],
         ["Substation civil and structures", "Main power transformer: order to delivery"], 0, "assumed"),
        ("Commissioning and energization", "Commissioning", w["commissioning"],
         ["DC cabling and combiners", "MV collector cable", "Inverter skids set", "BESS install",
          "Main power transformer set, dress, test"], 0, "assumed"),
        ("COD", "Commissioning", 0, ["Commissioning and energization"], 0, "milestone"),
    ]


def cpm(acts):
    """Forward and backward pass. Activities must be listed after their predecessors.
    Returns a table with early start/finish and total float (weeks); float 0 = critical path."""
    df = pd.DataFrame(acts, columns=["activity", "phase", "weeks", "preds", "lag", "basis"]).set_index("activity")

    def lag(row, x):   # weeks; an overlap (negative lag) is with the first predecessor only
        return row.lag if row.lag > 0 or x == row.preds[0] else 0

    es, ef = {}, {}
    for a, row in df.iterrows():
        es[a] = max([ef[x] + lag(row, x) for x in row.preds], default=0)
        ef[a] = es[a] + row.weeks
    end = max(ef.values())
    lf = {a: end for a in df.index}
    for a, row in df[::-1].iterrows():   # a predecessor must finish by its successors' late start minus lag
        for x in row.preds:
            lf[x] = min(lf[x], lf[a] - row.weeks - lag(row, x))
    df["start_wk"], df["finish_wk"] = pd.Series(es), pd.Series(ef)
    df["float_wk"] = pd.Series(lf) - df["finish_wk"]
    df["critical"] = df["float_wk"] == 0
    return df


def plot(df, path):
    fig, ax = plt.subplots(figsize=(11, 7.5))
    rows = df.iloc[::-1]
    for i, (a, r) in enumerate(rows.iterrows()):
        if r.weeks == 0:
            ax.plot(r.start_wk, i, marker="D", color="black", ms=8)
            ax.text(r.start_wk + 1.5, i, f"week {r.start_wk:.0f}", va="center", fontsize=8)
            continue
        ax.barh(i, r.weeks, left=r.start_wk, color=PHASE_COLOURS[r.phase], height=0.6,
                edgecolor="black" if r.critical else "none", linewidth=1.8)
    ax.set_yticks(range(len(rows)), [a + ("  *" if c else "") for a, c in zip(rows.index, rows.critical)], fontsize=8)
    ax.set_xlabel("Weeks from start of concept design")
    ax.grid(axis="x", alpha=0.3)
    ax.set_xlim(0, df.finish_wk.max() + 12)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in PHASE_COLOURS.values()]
    handles.append(plt.Rectangle((0, 0), 1, 1, fc="white", ec="black", lw=1.8))
    ax.legend(handles, [*PHASE_COLOURS, "Critical path (*)"], loc="upper right", fontsize=8)
    ax.set_title(f"Concept schedule: COD in week {df.finish_wk.max():.0f} "
                 f"(durations and crew rates ASSUMED, build durations from the takeoff)", fontsize=10)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":   # self-checks of the CPM pass on 3-activity networks
    t = cpm([("A", "Design", 2, [], 0, ""), ("B", "Design", 5, ["A"], 0, ""), ("C", "Design", 1, ["A"], -1, "")])
    assert list(t.finish_wk) == [2, 7, 2] and list(t.float_wk) == [0, 0, 5], t
    # C overlaps A by 1 week but still waits for all of D (a delivery): it starts in week 10, not week 9.
    t = cpm([("A", "Design", 2, [], 0, ""), ("D", "Design", 10, [], 0, ""), ("C", "Design", 1, ["A", "D"], -1, "")])
    assert t.loc["C", "start_wk"] == 10 and list(t.float_wk) == [9, 0, 0], t
    print("cpm self-check OK")
