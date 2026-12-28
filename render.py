r"""Conceptual 3D renders of the plant (Blender, scripted), labelled with numbers from the same design run.

    .venv\Scripts\python render.py             # all views, final quality -> out/renders/*.jpg
    .venv\Scripts\python render.py --draft     # quarter size, few samples (for camera work)
    .venv\Scripts\python render.py R-03        # one view
    .venv\Scripts\python render.py --labels    # redo labels only, on the last raw renders

Geometry is layout.py's, set on the NRCan lidar ground with each tracker on its torque-tube line from
grading.py. Sun position and tracker angle come from pvlib with the energy model's own tracker mount.
Blender only draws (render_blender.py); every number on the images is computed here by the same
functions main.py calls. Run main.py once first (it downloads the lidar and weather files).
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pvlib
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw

import basis as b
import electrical
import energy
import grading
import layout

OUT = Path(__file__).parent / "out"
WORK = OUT / "render_work"          # scene file, terrain, texture, raw renders (gitignored)
FINAL = OUT / "renders"             # labelled JPEGs (committed)
BLENDER = Path(os.environ.get("BLENDER", r"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"))

# --- Render-only dimensions and looks. ASSUMED, visual only: the design never needed them ----------------
HUB_M = 2.0              # torque tube height above ground, m (1P tracker with snow clearance)
FENCE_H = 2.4            # chain-link fence height, m
SKID = dict(inv_h=2.6, xfmr_h=2.2)                 # inverter enclosure / MV transformer heights, m
BESS_H = dict(container=2.9, pcs=2.6)              # 20 ft container / PCS skid heights, m
COMBINER_H = 1.0
DIORAMA = dict(rows=3, modules=12)  # R-07 simplified diagram: tracker rows and modules per row shown (NOT the plant)
LINE_POLES_Y = (620, 685)  # 115 kV H-frames north of the fence, m (ILLUSTRATIVE, route not designed)
TERRAIN_STEP = 2         # lidar decimation for the render mesh, m (1 m grid = 0.8 M vertices, no visible gain)
TEX_RES = 0.5            # ground texture, m per pixel
WHEN = "2026-09-22 10:00"                          # equinox mid-morning, EST, for R-01, R-03, R-04
NOON = "2026-09-22 12:12"                          # equinox solar noon, EST, for the R-02 plan (trackers near flat)
SEQUENCE = ["2026-06-21 05:15", "2026-06-21 08:30", "2026-06-21 12:20", "2026-06-21 18:45"]  # R-05, EST
MATERIALS = dict(
    module=dict(rgb=(0.006, 0.012, 0.035), rough=0.3, spec=0.25),
    steel=dict(rgb=(0.55, 0.56, 0.58), rough=0.4, metal=0.9),
    white=dict(rgb=(0.85, 0.86, 0.86), rough=0.5),
    grey=dict(rgb=(0.35, 0.37, 0.39), rough=0.5),
    xfmr=dict(rgb=(0.42, 0.46, 0.44), rough=0.5),
    concrete=dict(rgb=(0.6, 0.6, 0.58), rough=0.9),
    fence=dict(rgb=(0.2, 0.2, 0.2), rough=0.7, alpha=0.35),
    field=dict(rgb=(0.30, 0.31, 0.12), rough=0.95),       # apron beyond the lidar tile, ~ field_out colour
)
COLOURS = dict(field_out=(150, 146, 96), field_in=(92, 128, 62), road=(176, 168, 150), pad=(150, 150, 146))
TAG = {"C": "computed", "M": "measured (lidar)", "I": "design input", "A": "assumed, render only"}


def design():
    """The same calls as main.py, in the same order, so the labels cannot drift from summary.txt."""
    s = electrical.string_sizing()
    p = electrical.plant_sizing(s)
    bess = electrical.bess_sizing()
    lay = layout.build(s, p, bess)
    g = grading.ground(OUT / "dtm.tif", lay)
    trk = grading.trackers(lay, g)
    grd = grading.summary(trk)
    wx = energy.weather(OUT / "tmy.csv")
    mwh = energy.ac_mw(energy.simulate(energy.tracker_mount(), p, wx)).sum()
    return dict(s=s, p=p, bess=bess, lay=lay, g=g, trk=trk, grd=grd, ac=electrical.ac_studies(bess), mwh=mwh,
                spec=mwh / p["dc_kw"] * 1000, cf=mwh / (p["ac_kw"] / 1000 * 8760))


def sun_tracker(when):
    """Sun elevation / azimuth and tracker roll at a local (EST) time, from the energy model's own mount."""
    t = pd.DatetimeIndex([when], tz=energy.LOCAL_TZ)
    sp = pvlib.solarposition.get_solarposition(t, b.SITE["lat"], b.SITE["lon"], b.SITE["alt"])
    o = energy.tracker_mount().get_orientation(sp["apparent_zenith"], sp["azimuth"])
    ideal = pvlib.tracking.singleaxis(sp["apparent_zenith"], sp["azimuth"], axis_azimuth=180,
                                      max_angle=b.TRACKER["max_angle"], backtrack=False)
    tilt, az = math.radians(o["surface_tilt"].iloc[0]), math.radians(o["surface_azimuth"].iloc[0])
    theta = float(o["tracker_theta"].iloc[0])
    return dict(el=float(sp["apparent_elevation"].iloc[0]), az=float(sp["azimuth"].iloc[0]), theta=theta,
                rot_y=math.degrees(math.atan2(math.sin(tilt) * math.sin(az), math.cos(tilt))),  # + = faces east
                backtracking=abs(theta - float(ideal["tracker_theta"].iloc[0])) > 0.5)


def export(d):
    """Scene file for Blender: terrain grid, painted ground texture, trackers, equipment boxes, views."""
    lay, g = d["lay"], d["g"]
    WORK.mkdir(parents=True, exist_ok=True)
    zbase = math.floor(g["z"].min())
    z = (g["z"][::TERRAIN_STEP, ::TERRAIN_STEP] - zbase).astype(np.float32)
    np.save(WORK / "terrain.npy", z)
    ny, nx = g["z"].shape
    ext = (g["x0"], g["x0"] + nx - 1, g["y0"] - ny + 1, g["y0"])         # xmin, xmax, ymin, ymax, m
    paint_ground(lay, ext)

    def zg(x, y):
        return float(grading.at(g, x, y)) - zbase

    R = lay["rects"]
    boxes = dict(skid_inv=[], skid_xfmr=[], combiners=[], bess=[], pcs=[], sub_white=[], sub_grey=[], sub_steel=[],
                 sub_xfmr=[])
    for x, y, w, h in R["INVERTER-SKIDS"]:
        z0 = zg(x + w / 2, y + h / 2) + 0.2
        boxes["skid_inv"].append((x, y, z0, 3.6, h, SKID["inv_h"]))
        boxes["skid_xfmr"].append((x + 3.8, y + 0.2, z0, w - 3.8, h - 0.4, SKID["xfmr_h"]))
    for x, y, w, h in R["DC-COMBINERS"]:
        boxes["combiners"].append((x + 0.5, y + 0.4, zg(x + w / 2, y + h / 2), w - 1, h - 0.8, COMBINER_H))
    n_c = d["bess"]["containers"]
    for k, (x, y, w, h) in enumerate(R["BESS"]):
        name, ht = ("bess", BESS_H["container"]) if k < n_c else ("pcs", BESS_H["pcs"])
        boxes[name].append((x, y, zg(x + w / 2, y + h / 2) + 0.3, w, h, ht))
    sx, sy, sw, sh = R["SUBSTATION"][0]
    zs = zg(sx + sw / 2, sy + sh / 2) + 0.2
    # Substation massing, ILLUSTRATIVE (the layout only has the 60 x 45 m pad): MPT with radiators,
    # 115 kV dead-end structure and breakers, 34.5 kV switchgear and control building.
    boxes["sub_xfmr"] += [(sx + 26, sy + 18, zs, 7, 5, 4.5), (sx + 24.8, sy + 18.5, zs + 0.5, 1, 4, 3.2),
                          (sx + 33.2, sy + 18.5, zs + 0.5, 1, 4, 3.2), (sx + 27, sy + 19, zs + 4.5, 5, 0.8, 0.8)]
    boxes["sub_steel"] += [(sx + 23, sy + 38, zs, 0.6, 0.6, 14), (sx + 37, sy + 38, zs, 0.6, 0.6, 14),
                           (sx + 23, sy + 38, zs + 13, 14.6, 0.6, 0.6)]
    boxes["sub_steel"] += [(sx + 25 + 4 * k, sy + 30, zs, 1.2, 1.2, 3.5) for k in range(3)]
    boxes["sub_grey"].append((sx + 6, sy + 16, zs, 12, 4, 3.2))
    boxes["sub_white"].append((sx + 6, sy + 4, zs, 14, 7, 3.6))
    # 115 kV line leaving the dead-end north to the POI, ILLUSTRATIVE: two H-frame structures (route not designed)
    for yp in LINE_POLES_Y:
        zp = zg(sx + 30, yp)
        boxes["sub_steel"] += [(sx + 26, yp, zp, 0.6, 0.6, 16), (sx + 33.4, yp, zp, 0.6, 0.6, 16),
                               (sx + 25, yp, zp + 15, 10, 0.6, 0.6)]

    def ring(x, y, w, h, step=2.0):
        n = [int(math.ceil(v / step)) for v in (w, h, w, h)]
        pts = [(x + w * i / n[0], y) for i in range(n[0])] + [(x + w, y + h * i / n[1]) for i in range(n[1])] + \
              [(x + w - w * i / n[2], y + h) for i in range(n[2])] + [(x, y + h - h * i / n[3]) for i in range(n[3])]
        return [(px, py, zg(px, py)) for px, py in pts]

    trackers = []
    for t in d["trk"]:
        yc = float(t["ys"].mean())
        trackers.append((t["xc"], yc, float(t["tube"] * yc + t["tube_z0"]) - zbase, float(t["tube"])))
    m = b.MODULE
    scene = dict(
        terrain=dict(npy="terrain.npy", texture="ground.png", x0=g["x0"], y0=g["y0"], step=TERRAIN_STEP,
                     tex_extent=ext),
        module=dict(l=m["length_m"], w=m["width_m"], gap=b.TRACKER["module_gap_m"], motor_gap=b.TRACKER["motor_gap_m"],
                    per_tracker=b.TRACKER["strings"] * d["s"]["n"]),
        tracker_len=lay["tracker_len"], hub_m=HUB_M, piles=b.TRACKER["piles"], trackers=trackers,
        expect=dict(trackers=d["p"]["trackers"], modules=d["p"]["modules"]),
        boxes=boxes, box_material=dict(skid_inv="white", skid_xfmr="xfmr", combiners="grey", bess="white",
                                       pcs="grey", sub_white="white", sub_grey="grey", sub_steel="steel", sub_xfmr="xfmr"),
        fences=dict(fence=ring(0, 0, lay["fence_w"], lay["fence_h"]), sub_fence=ring(sx - 2, sy - 2, sw + 4, sh + 4)),
        fence_h=FENCE_H, materials=MATERIALS, sun_strength=3.0, sky_strength=0.2,
        views=[], zbase=zbase,
        apron_z=float(np.nanmin(z)) - 0.5)   # flat field past the lidar edge, below all terrain so it never shows through, m
    return scene


def diorama(d, scene):
    """R-07: one of each step in power-flow order on flat ground, spacing compressed, NOT to scale.
    Same Blender builder and materials as the site; only the geometry is a stand-in."""
    p, s, bess, ac = d["p"], d["s"], d["bess"], d["ac"]
    ext = (-80, 180, -140, 120)                                        # ground extent, m
    step = 2
    z = np.zeros((int((ext[3] - ext[2]) / step) + 1, int((ext[1] - ext[0]) / step) + 1), np.float32)
    np.save(WORK / "diorama.npy", z)
    tex = 0.25                                                         # m per texture pixel
    img = Image.new("RGB", (int((ext[1] - ext[0]) / tex), int((ext[3] - ext[2]) / tex)), COLOURS["field_in"])
    draw = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in ((23, -15, 35, -6), (34, -16, 72, 9)):     # gravel pads: skid, substation + BESS
        draw.rectangle([(x0 - ext[0]) / tex, (ext[3] - y1) / tex, (x1 - ext[0]) / tex, (ext[3] - y0) / tex], fill=COLOURS["pad"])
    img.save(WORK / "diorama_ground.png")

    m = b.MODULE
    t_len = DIORAMA["modules"] * (m["width_m"] + b.TRACKER["module_gap_m"]) + b.TRACKER["motor_gap_m"]
    rows_x = [6.5 * k for k in range(DIORAMA["rows"])]
    gx, py = 64.0, (-14.3, -8.0)                                       # dead-end x, phase-pair post y, m
    boxes = dict(combiners=[(18, -10.6, 0, 1.0, 0.6, COMBINER_H)],
                 skid_inv=[(26, -12, 0.2, 3.6, 3, SKID["inv_h"])], skid_xfmr=[(29.8, -11.8, 0.2, 2.2, 2.6, SKID["xfmr_h"])],
                 bess=[(38 + 7 * k, 3, 0.3, 6.1, 2.44, BESS_H["container"]) for k in range(3)],
                 pcs=[(45, -2, 0.3, 2.5, 2.4, BESS_H["pcs"])],
                 sub_grey=[(44, -13, 0.2, 6, 4, 3.2)],
                 sub_xfmr=[(55, -13, 0.2, 5, 4, 4.5), (54, -12.5, 0.5, 1, 3, 3.2), (60, -12.5, 0.5, 1, 3, 3.2)],
                 sub_steel=[(gx, y, 0, 0.6, 0.6, 14) for y in py] + [(gx, py[0], 13, 0.6, py[1] - py[0] + 0.6, 0.6)]
                           + [q for x in (76,) for q in [(x, py[0], 0, 0.6, 0.6, 16), (x, py[1], 0, 0.6, 0.6, 16),
                                                            (x, py[0] - 1, 15, 0.6, py[1] - py[0] + 2.6, 0.6)]])
    dscene = dict(scene, terrain=dict(npy="diorama.npy", texture="diorama_ground.png", x0=ext[0], y0=ext[3], step=step,
                                      tex_extent=ext),
                  module=dict(scene["module"], per_tracker=DIORAMA["modules"]), tracker_len=t_len, piles=4,
                  trackers=[(x, 0.0, 0.0, 0.0) for x in rows_x],
                  expect=dict(trackers=DIORAMA["rows"], modules=DIORAMA["rows"] * DIORAMA["modules"]),
                  boxes=boxes, fences={}, apron_z=-0.3, views=[])

    def q(x, y, z):
        return [x, y, z]
    ye, mv = -t_len / 2, -10.3                                         # row south ends, cable line, m
    paths = [([q(x, ye, 1.6), q(x, -9.6, 0.15)] + ([q(18.5, -9.6, 0.15)] if k == 0 else []), "#f28e2b", 4)
             for k, x in enumerate(rows_x)]
    paths += [([q(19, mv, 0.5), q(26, mv, 0.3)], "#f28e2b", 6),
              ([q(32, mv, 0.3), q(44, mv, 0.3)], "#2f7fd8", 6),
              ([q(45, 4.2, 1.5), q(46.2, 0.4, 1.3), q(47, -9, 0.3)], "#3aa35b", 6),
              ([q(50, mv, 1.5), q(55, mv, 2.5)], "#2f7fd8", 6),
              ([q(60, -11, 4.5), q(gx + 0.3, -11, 13.5)] + [q(76.3, -11, 15.5), q(88, -11, 15.8)],
               "#c0392b", 6)]
    st = sun_tracker(WHEN)
    v = dict(id="R-07", res=[2400, 1350], cam=dict(loc=[40, -70, 30], target=[40, -3, 2], lens=26), sun_el=st["el"],
             sun_az=st["az"], rot_y=st["rot_y"], samples=128, paths=paths, footer=DIORAMA_FOOTER,
             labels=[(q(rows_x[1], 0, 2.8), f"1  Panels make DC: {s['n']} in series = 1 string, up to {s['voc_cold']:.0f} V", "C", (-380, -380)),
                     (q(18.5, -10.3, 1), f"2  Combiner box joins {b.STRINGS_PER_COMBINER} strings into one DC cable", "I", (-560, 230)),
                     (q(28, -10.5, 2.6), f"3  Inverter skid: DC to AC, then up to {b.MV_KV:g} kV ({b.INVERTER['p_ac_kw']:g} kVA)", "I", (-560, 330)),
                     (q(38, mv, 0.3), f"4  Buried {b.MV_KV:g} kV cable, one per block ({b.INVERTER['blocks']} total, {ac['block_mva']:.0f} MVA each)", "C", (60, 280)),
                     (q(45, 4.2, 3), f"5  Batteries charge and discharge on the {b.MV_KV:g} kV bus ({b.BESS['mw']:g} MW / {bess['usable_mwh']:g} MWh)", "C", (-450, -300)),
                     (q(57.5, -11, 4.5), f"6  Main transformer: {b.MV_KV:g} kV up to {b.POI_KV:g} kV ({b.MPT_MVA:g} MVA)", "I", (40, 260)),
                     (q(76.3, -11, 15.5), f"7  {b.POI_KV:g} kV line to the utility grid (POI)", "I", (-700, -260))])
    v["anchors"] = [a for a, *_ in v["labels"]] + [pt for pts, *_ in paths for pt in pts]
    return dscene, [v]


def paint_ground(lay, ext):
    """Top-down colour map draped on the terrain: field outside, mown grass inside, roads, yard and pads."""
    xmin, xmax, ymin, ymax = ext
    w, h = int((xmax - xmin) / TEX_RES), int((ymax - ymin) / TEX_RES)
    rng = np.random.default_rng(1)
    coarse = Image.fromarray(rng.normal(128, 40, (h // 40 + 2, w // 40 + 2)).clip(0, 255).astype(np.uint8))
    noise = (np.asarray(coarse.resize((w, h), Image.BICUBIC), float) - 128) / 8 + rng.normal(0, 3, (h, w))  # 20 m patches + speckle
    furrows = 6 * np.sin(np.arange(w) * TEX_RES * 2 * np.pi / 0.76)[None, :]           # N-S crop rows, 0.76 m
    base = np.array(COLOURS["field_out"], float)[None, None, :] + (noise + furrows)[..., None]
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)

    def rect(x, y, rw, rh, colour):
        dr.rectangle([(x - xmin) / TEX_RES, (ymax - y - rh) / TEX_RES, (x + rw - xmin) / TEX_RES,
                      (ymax - y) / TEX_RES], fill=colour)

    R = lay["rects"]
    rect(*R["FENCE"][0], COLOURS["field_in"])
    for r in R["ROADS"]:
        rect(*r, COLOURS["road"])
    sx, sy, sw, sh = R["SUBSTATION"][0]
    rect(sx - 2, sy - 2, sw + 4, sh + 4, COLOURS["pad"])
    bx = [r[0] for r in R["BESS"]], [r[1] for r in R["BESS"]]
    rect(min(bx[0]) - 4, min(bx[1]) - 4, max(bx[0]) - min(bx[0]) + 14, max(bx[1]) - min(bx[1]) + 10, COLOURS["pad"])
    for x, y, rw, rh in R["INVERTER-SKIDS"]:
        rect(x - 1, y - 1, rw + 2, rh + 2, COLOURS["pad"])
    grass = np.asarray(img).astype(float)
    inside = np.all(np.abs(grass - COLOURS["field_in"]) < 1, axis=2)                 # add texture to the grass too
    grass[inside] += (noise[inside] * 0.8)[:, None]
    Image.fromarray(grass.clip(0, 255).astype(np.uint8)).save(WORK / "ground.png")


def views(d, scene):
    """Cameras, sun and label anchors for each image. Anchors are 3D points; Blender returns their pixels."""
    lay, g, p, s, bess, ac, grd = d["lay"], d["g"], d["p"], d["s"], d["bess"], d["ac"], d["grd"]
    zb = scene["zbase"]

    def zg(x, y):
        return float(grading.at(g, x, y)) - zb

    R = lay["rects"]
    fw, fh = lay["fence_w"], lay["fence_h"]
    sx, sy, sw, sh = R["SUBSTATION"][0]
    bx = np.array(R["BESS"][:bess["containers"]])
    bess_c = (bx[:, 0].mean() + 3, bx[:, 1].mean() + 1.2)
    skid = R["INVERTER-SKIDS"][0]
    skid_c = (skid[0] + skid[2] / 2, skid[1] + skid[3] / 2)
    road_y = skid_c[1]
    blk_kw = p["trackers_per_block"] * b.TRACKER["strings"] * s["kw"]
    now = sun_tracker(WHEN)
    base = dict(sun_el=now["el"], sun_az=now["az"], rot_y=now["rot_y"], samples=128)

    def pt(x, y, dz=0.0):
        return [x, y, zg(x, y) + dz]

    out = []
    # R-01: aerial oblique from the SW
    out.append(dict(base, id="R-01", res=[2400, 1350], cam=dict(loc=[-260, -430, 330], target=[430, 330, 0], lens=35),
                    labels=[(pt(sx + sw / 2, sy + sh / 2, 8), f"POI substation {b.POI_KV:g}/{b.MV_KV:g} kV, MPT {b.MPT_MVA:g} MVA", "I", (-40, -140)),
                            (pt(*bess_c, 3), f"BESS {b.BESS['mw']:g} MW / {bess['usable_mwh']:g} MWh, {bess['containers']} containers", "C", (-420, -90)),
                            (pt(*skid_c, 3), f"Block 1: {p['trackers_per_block']} trackers, {blk_kw / 1000:.2f} MWdc", "C", (-380, -120)),
                            (pt(fw, 0, 2), f"Fence {fw:.0f} x {fh:.0f} m = {lay['area_ha']:.1f} ha", "C", (-330, 90))]))
    # R-02: orthographic plan (labels drawn in site coordinates, not anchors)
    noon = sun_tracker(NOON)
    out.append(dict(base, sun_el=noon["el"], sun_az=noon["az"], rot_y=noon["rot_y"], id="R-02", res=[2400, 1800], cam=dict(loc=[fw / 2, fh / 2, 1500], target=[fw / 2, fh / 2, 0],
                                                                ortho=900), labels=[]))
    # R-03: along the block 1 road, row ends and the inverter skid
    c3 = pt(skid_c[0] - 75, road_y, 3.2)
    out.append(dict(base, id="R-03", res=[2400, 1350], cam=dict(loc=c3, target=pt(skid_c[0] + 15, road_y + 1, 1.2), lens=26),
                    labels=[(pt(*skid_c, 2.8), f"Inverter skid {b.INVERTER['p_ac_kw']:g} kVA, {b.INVERTER['v_ac_kv'] * 1000:g} V / {b.MV_KV:g} kV", "I", (-80, -260)),
                            (pt(skid_c[0] - 30 + lay["pitch"] / 2, road_y + 4, 2.3), f"1P tracker {lay['tracker_len']:.1f} m, {b.TRACKER['strings']} x {s['n']} modules", "C", (-700, -330)),
                            (pt(skid_c[0] - 30 - lay["pitch"] / 2, road_y - 5, 2.3), f"Pitch {lay['pitch']:.2f} m (GCR {b.TRACKER['gcr']:g})", "C", (-650, 140)),
                            (pt(skid_c[0] - 30 + lay["pitch"] / 2, road_y + 3.5, 0), f"Tube height {HUB_M:g} m", "A", (-520, 260))]))
    # R-04: BESS yard and substation from the SW
    tgt = [(bess_c[0] + sx + sw / 2) / 2, (bess_c[1] + sy + sh / 2) / 2]
    out.append(dict(base, id="R-04", res=[2400, 1350], cam=dict(loc=pt(tgt[0] - 70, tgt[1] - 120, 45), target=pt(tgt[0], tgt[1] + 5, 0), lens=30),
                    labels=[(pt(*bess_c, 3), f"{bess['containers']} x {b.BESS['container_mwh']:g} MWh containers = {bess['nameplate_mwh']:g} MWh nameplate", "C", (-560, -220)),
                            (pt(bx[0, 0] + 3, bx[:, 1].min() - 8 + 1.25, 2.6), f"{bess['pcs']} x {b.BESS['pcs_mw']:g} MW PCS", "C", (-420, 160)),
                            (pt(sx + 29.5, sy + 20.5, 4.5), f"MPT {b.MPT_MVA:g} MVA, {ac['mpt_loading']:.0%} at full export", "C", (80, -260)),
                            (pt(sx + 30, sy + 38, 14), f"POI {b.POI_KV:g} kV, fault {ac['ka_poi']:.1f} kA", "C", (-380, -170))]))
    # R-05: one block through 21 June, four sun positions
    c5, t5 = pt(skid_c[0] + 40, 8, 6), pt(skid_c[0] - 40, 60, 1)
    for k, when in enumerate(SEQUENCE):
        st = sun_tracker(when)
        out.append(dict(id=f"R-05_{'abcd'[k]}", res=[1200, 675], cam=dict(loc=c5, target=t5, lens=28), sun_el=st["el"],
                        sun_az=st["az"], rot_y=st["rot_y"], samples=128, labels=[], when=when, st=st))
    # R-06: power path, one string to the POI, over block 4 and the yard
    sk4 = R["INVERTER-SKIDS"][3]
    road4 = sk4[1] + sk4[3] / 2                                        # block 4 road centreline, m
    cb = min(R["DC-COMBINERS"], key=lambda r: abs(r[0] - (sk4[0] - 50)) + abs(r[1] - sk4[1]))
    tr = min((t for t in R["PV-TRACKERS"] if t[1] > road4), key=lambda t: abs(t[0] - cb[0]) + t[1])
    tx, ty0, ty1 = tr[0] + tr[2] / 2, tr[1], tr[1] + tr[3]
    sg = (sx + 12, sy + 18)                                            # 34.5 kV switchgear
    pcs = np.array(R["BESS"][bess["containers"]:])
    gx = sx + 30                                                       # dead-end / line centreline, m
    rx = lay["fence_w"] - b.SETBACK / 2                                # east ring road centreline, m
    paths = [([pt(tx, ty1, 2.3), pt(tx, ty0, 2.3), pt(cb[0] + 1, cb[1] + 0.6, 1)], "#f28e2b", 4),
             ([pt(cb[0] + 1, road4, 0.3), pt(sk4[0], road4, 0.3)], "#f28e2b", 6),
             ([pt(sk4[0] + 6, road4, 0.3), pt(rx, road4, 0.3), pt(rx, sg[1], 0.3), pt(*sg, 0.3)], "#2f7fd8", 6),
             ([pt(*bess_c, 1.5), pt(bess_c[0], pcs[0, 1] + 1.2, 1.3), pt(pcs[:, 0].max() + 6, pcs[0, 1] + 1.2, 0.3),
               pt(*sg, 0.3)], "#3aa35b", 6),
             ([pt(*sg, 0.3), pt(sx + 29.5, sy + 20.5, 4.5)], "#2f7fd8", 6),
             ([pt(sx + 29.5, sy + 20.5, 4.5), pt(gx, sy + 38, 13.5)] + [pt(gx, yp, 15.3) for yp in LINE_POLES_Y]
              + [[gx, 760, zg(gx, min(760, g["y0"])) + 16]], "#c0392b", 6)]   # ground past the lidar tile = tile edge
    vd = electrical.voltage_drop(s, lay["string_worst_m"], lay["feeder_worst_m"])
    n_cb = math.ceil(p["strings_per_block"] / b.STRINGS_PER_COMBINER)
    out.append(dict(base, id="R-06", res=[2400, 1350], cam=dict(loc=pt(560, 40, 230), target=pt(690, 430, 0), lens=30),
                    paths=paths,
                    labels=[(pt(tx, (ty0 + ty1) / 2, 2.3), f"1  String: {s['n']} x {b.MODULE['p_w']} W, cold Voc {s['voc_cold']:.0f} V < {b.SYSTEM_VMAX} V", "C", (-600, -300)),
                            (pt(cb[0] + 1, cb[1], 1), f"2  Combiner: {b.STRINGS_PER_COMBINER} strings, {n_cb} per block; DC drop {vd['string'] + vd['feeder']:.1f}% worst case", "C", (-640, -180)),
                            (pt(sk4[0] + 3, road4, 2.8), f"3  Inverter skid {b.INVERTER['p_ac_kw']:g} kVA, {b.INVERTER['v_ac_kv'] * 1000:g} V / {b.MV_KV:g} kV", "I", (80, -170)),
                            (pt(rx, 420, 0.3), f"4  {b.MV_KV:g} kV collection: {b.INVERTER['blocks']} feeders x {ac['block_mva']:.1f} MVA, {ac['i_block_mv']:.0f} A", "C", (60, 120)),
                            (pt(*bess_c, 3), f"5  BESS: {bess['containers']} x {b.BESS['container_mwh']:g} MWh + {bess['pcs']} x {b.BESS['pcs_mw']:g} MW PCS, {ac['bess_mva']:.1f} MVA, {ac['i_bess_mv']:.0f} A", "C", (-900, -60)),
                            (pt(sx + 29.5, sy + 20.5, 4.5), f"6  MPT {b.MPT_MVA:g} MVA {b.MV_KV:g}/{b.POI_KV:g} kV, {ac['mpt_loading']:.0%} at full export", "C", (60, 150)),
                            (pt(gx, LINE_POLES_Y[1], 15.3), f"7  {b.POI_KV:g} kV line to POI, {ac['i_mpt_hv']:.0f} A, fault {ac['ka_poi']:.1f} kA (route illustrative)", "C", (60, -120))]))
    for v in out:
        v["anchors"] = [a for a, *_ in v["labels"]] + [q for pts, *_ in v.get("paths", []) for q in pts]
    return out


FOOTER = ("Conceptual render (Blender), not a photograph. Geometry: layout.py. Terrain: NRCan 1 m lidar, true scale. "
          "Equipment massing illustrative.")
DIORAMA_FOOTER = "Simplified diagram, NOT to scale: one of each step. Numbers are the plant's own."
LEGEND = "  ".join(f"[{k}] {v}" for k, v in TAG.items())


def panel(ax, lines, xy=(0.012, 0.975), size=11):
    ax.text(*xy, "\n".join(lines), transform=ax.transAxes, va="top", ha="left", fontsize=size, family="DejaVu Sans",
            color="#111", bbox=dict(boxstyle="round,pad=0.5", fc="white", ec="#888", alpha=0.88), zorder=5)


def figure(w, h):
    fig = plt.figure(figsize=(w / 100, h / 100), dpi=100)
    return fig, fig.add_axes([0, 0, 1, 1])


def save(fig, name, footer=FOOTER):
    fig.text(0.5, 0.006, footer + "   " + LEGEND, ha="center", va="bottom", fontsize=9, color="white",
             bbox=dict(fc="black", ec="none", alpha=0.6, pad=3))
    FINAL.mkdir(parents=True, exist_ok=True)
    fig.savefig(FINAL / f"{name}.jpg", dpi=100, pil_kwargs=dict(quality=88))
    plt.close(fig)
    print("saved", FINAL / f"{name}.jpg")


def annotate(d, vs):
    lay, p, s, bess, grd, ac = d["lay"], d["p"], d["s"], d["bess"], d["grd"], d["ac"]
    head = [f"{p['dc_kw'] / 1000:.2f} MWdc / {p['ac_kw'] / 1000:.0f} MWac PV + {b.BESS['mw']:g} MW / {bess['usable_mwh']:g} MWh BESS  [C]",
            f"{p['trackers']} trackers, {p['modules']:,} modules ({b.MODULE['p_w']} W)  [C]",
            f"Year 1: {d['mwh']:,.0f} MWh, {d['spec']:,.0f} kWh/kWp, CF {d['cf']:.1%}  [C]",
            f"{b.SITE['name']}, {b.SITE['lat']:.3f} N {-b.SITE['lon']:.3f} W  [I]"]
    for v in vs:
        vid = v["id"]
        if vid.startswith("R-05"):
            continue
        img = plt.imread(WORK / "raw" / f"{vid}.png")
        w, h = v["res"]
        fig, ax = figure(w, h)
        if vid == "R-02":
            plan(ax, img, d, v)
        else:
            ax.imshow(img)
            px = json.loads((WORK / "raw" / f"{vid}.json").read_text())["anchors"]
            k = len(v["labels"])
            for pts, col, lw in v.get("paths", []):                   # power path, drawn under the labels
                uv = np.array(px[k:k + len(pts)])[:, :2]
                k += len(pts)
                ax.plot(uv[:, 0], uv[:, 1], color="white", lw=lw * w / 2400 + 3, solid_capstyle="round", zorder=2)
                ax.plot(uv[:, 0], uv[:, 1], color=col, lw=lw * w / 2400, solid_capstyle="round", zorder=3)
                j = int(np.argmax(np.hypot(*np.diff(uv, axis=0).T)))      # flow arrow mid-way along the longest segment
                a0, a1 = uv[j] + 0.45 * (uv[j + 1] - uv[j]), uv[j] + 0.55 * (uv[j + 1] - uv[j])
                ax.annotate("", a1, a0, arrowprops=dict(arrowstyle="-|>", color=col, lw=0, mutation_scale=34 * w / 2400),
                            zorder=4)
            if v.get("paths"):
                ax.legend([Line2D([], [], color=c, lw=5) for c in ("#f28e2b", "#2f7fd8", "#3aa35b", "#c0392b")],
                          [f"DC {b.SYSTEM_VMAX} V: strings, combiner, DC feeder", f"{b.MV_KV:g} kV AC collection and bus",
                           f"BESS feeder ({b.MV_KV:g} kV, AC-coupled)", f"{b.POI_KV:g} kV to the grid"],
                          loc="lower right", bbox_to_anchor=(0.995, 0.03), fontsize=12 * w / 2400 + 2, framealpha=0.9)
            for (u, vv, depth), (_, text, tag, (dx, dy)) in zip(px, v["labels"]):
                if depth <= 0 or not (0 <= u <= w and 0 <= vv <= h):
                    print(f"WARN {vid}: label '{text}' anchor off-frame at ({u:.0f}, {vv:.0f})")
                    continue
                f = w / 2400
                ax.annotate(f"{text}  [{tag}]", (u, vv), (u + dx * f, vv + dy * f), fontsize=12 * f + 2, color="#111",
                            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#555", alpha=0.9),
                            arrowprops=dict(arrowstyle="-", color="white", lw=1.6))
            ax.set_xlim(0, w)
            ax.set_ylim(h, 0)
            panel(ax, [dict(R01="R-01 Aerial view from the south-west", R03="R-03 Block 1 road: tracker row ends and inverter skid",
                            R04="R-04 BESS yard and POI substation", R06="R-06 Power path: modules to the grid",
                            R07="R-07 How the power gets to the grid (simplified, not to scale)")[vid.replace("-", "")]] + ([""] + head if vid == "R-01" else [])
                  + ([] if vid == "R-07" else [f"Sun {WHEN} EST: elevation {v['sun_el']:.0f} deg, trackers at {v['rot_y']:+.0f} deg  [C]"]))
        ax.axis("off")
        save(fig, vid, v.get("footer", FOOTER))
    seq = [v for v in vs if v["id"].startswith("R-05")]
    if seq and all((WORK / "raw" / f"{v['id']}.png").exists() for v in seq):
        fig = plt.figure(figsize=(24, 13.5), dpi=100)
        for k, v in enumerate(seq):
            ax = fig.add_axes([(k % 2) / 2, 0.5 - (k // 2) / 2, 0.5, 0.5])
            ax.imshow(plt.imread(WORK / "raw" / f"{v['id']}.png"))
            ax.axis("off")
            st = v["st"]
            panel(ax, [f"21 June {v['when'][-5:]} EST", f"Sun elevation {st['el']:.0f} deg, azimuth {st['az']:.0f} deg  [C]",
                       f"Tracker {st['rot_y']:+.0f} deg ({'east' if st['rot_y'] > 0 else 'west'})"
                       + (", backtracking" if st["backtracking"] else "") + "  [C]"], size=13)
        fig.text(0.5, 0.5, "R-05 Single-axis tracking through 21 June (pvlib, the energy model's own tracker mount)",
                 ha="center", va="center", fontsize=15, color="#111",
                 bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#888", alpha=0.92))
        save(fig, "R-05")


def plan(ax, img, d, v):
    """R-02: top-down render in site coordinates with lidar contours, block numbers, scale bar and north arrow."""
    lay, g, p, s, trk = d["lay"], d["g"], d["p"], d["s"], d["trk"]
    cx, cy = v["cam"]["loc"][:2]
    half_w = v["cam"]["ortho"] / 2
    half_h = half_w * v["res"][1] / v["res"][0]
    ax.imshow(img, extent=(cx - half_w, cx + half_w, cy - half_h, cy + half_h))
    ny, nx = g["z"].shape
    X = g["x0"] + np.arange(nx)
    Y = g["y0"] - np.arange(ny)
    lv = np.arange(np.floor(g["z"].min()), np.ceil(g["z"].max()) + 1, 1.0)
    cs = ax.contour(X, Y, g["z"], lv, colors="#5a3e1b", linewidths=0.6, alpha=0.55)
    ax.clabel(cs, lv[::2], fmt="%.0f m", fontsize=8)
    blk_kw = p["trackers_per_block"] * b.TRACKER["strings"] * s["kw"]
    for x, y, text, _ in lay["texts"]:
        if text.startswith("BLOCK"):
            n = int(text.split()[1])
            cut = sum(t["cut_m3"] for t in trk if t["block"] == n)
            fill = sum(t["fill_m3"] for t in trk if t["block"] == n)
            ax.text(x, y, f"BLOCK {n}\n{p['trackers_per_block']} trackers, {blk_kw / 1000:.2f} MWdc [C]\n"
                          f"cut {cut:,.0f} / fill {fill:,.0f} m3 [C]", ha="center", va="center", fontsize=11,
                    bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#555", alpha=0.88))
    sx, sy, sw, sh = lay["rects"]["SUBSTATION"][0]
    ax.text(sx + sw / 2, sy - 6, "SUBSTATION", ha="center", va="top", fontsize=10, bbox=dict(fc="white", alpha=0.85, ec="none"))
    x0, y0 = cx - half_w + 30, cy - half_h + 40
    for k in range(4):
        ax.add_patch(Rectangle((x0 + 50 * k, y0), 50, 6, fc="black" if k % 2 == 0 else "white", ec="black"))
    ax.text(x0, y0 + 10, "0", ha="center", fontsize=10)
    ax.text(x0 + 200, y0 + 10, "200 m", ha="center", fontsize=10)
    nx0, ny0 = cx + half_w - 40, cy + half_h - 90
    ax.annotate("", (nx0, ny0 + 50), (nx0, ny0), arrowprops=dict(arrowstyle="-|>", lw=2, color="black"))
    ax.text(nx0, ny0 + 55, "N (grid)", ha="center", fontsize=11, weight="bold")
    ax.set_xlim(cx - half_w, cx + half_w)
    ax.set_ylim(cy - half_h, cy + half_h)
    panel(ax, ["R-02 Rendered plan on NRCan 1 m lidar, 1 m contours [M]",
               f"Fence {lay['fence_w']:.0f} x {lay['fence_h']:.0f} m, {lay['area_ha']:.1f} ha  [C]",
               f"{p['trackers']} trackers in {b.INVERTER['blocks']} blocks, pitch {lay['pitch']:.2f} m  [C]",
               f"Grading: cut {d['grd']['cut_m3']:,.0f} / fill {d['grd']['fill_m3']:,.0f} m3  [C]"])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    draft = "--draft" in sys.argv
    d = design()
    scene = export(d)
    dscene, dvs = diorama(d, scene)
    vs = views(d, scene) + dvs
    if "--labels" not in sys.argv:
        run = [v for v in vs if not args or v["id"].split("_")[0] in args]
        for v in run:
            if draft:
                v["res"] = [r // 2 for r in v["res"]]
                v["samples"] = 16
        for sc, name in ((scene, "scene.json"), (dscene, "diorama.json")):   # the plant, then the R-07 diagram
            sc["views"] = [{k: v[k] for k in ("id", "res", "cam", "sun_el", "sun_az", "rot_y", "samples", "anchors")}
                           for v in run if (v in dvs) == (sc is dscene)]
            if not sc["views"]:
                continue
            (WORK / name).write_text(json.dumps(sc))
            r = subprocess.run([str(BLENDER), "-b", "--factory-startup", "-P", str(Path(__file__).with_name("render_blender.py")),
                                "--", str(WORK / name)], capture_output=True, text=True)
            for line in r.stdout.splitlines():
                if line.startswith(("CHECK", "RENDERED", "DEVICE")) or "Error" in line or "assert" in line.lower():
                    print(line)
            if r.returncode:
                print(r.stdout[-3000:], r.stderr[-3000:])
                sys.exit("Blender failed")
        vs = run
    else:
        vs = [v for v in vs if not args or v["id"].split("_")[0] in args]
        for v in vs:
            meta = WORK / "raw" / f"{v['id']}.json"
            if meta.exists():
                v["res"] = json.loads(meta.read_text())["res"]
    annotate(d, vs)


if __name__ == "__main__":
    main()
