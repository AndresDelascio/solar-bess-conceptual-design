"""Terrain and grading: real lidar ground under the layout, tracker slope checks, rough cut/fill.

Ground is the NRCan CanElevation 1 m DTM (bare-earth lidar, CGVD2013 heights), downloaded once for
the fence plus a buffer. Site coordinates (layout.py) sit on the UTM zone 17N grid (NAD83, EPSG:26917)
with the origin at the SW fence corner, so "north" on the drawings is grid north (~0.8 deg from true).

Grading model (concept level): each tracker's torque tube is a straight line fitted to the ground
along its axis, limited to the N-S slope the tracker allows. Piles absorb ground that stays within the
reveal tolerance of that line; anything beyond it is cut or filled over a corridor along the tracker.
"""
import http.client
import math
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle
from PIL import Image

import basis as b

WCS = ("https://datacube.services.geo.ca/wrapper/ogc/elevation-hrdem-mosaic?SERVICE=WCS&VERSION=1.1.1&REQUEST=GetCoverage"
       "&IDENTIFIER=dtm&FORMAT=image/geotiff&BOUNDINGBOX={},{},{},{},urn:ogc:def:crs:EPSG::26917"
       "&GRIDBASECRS=urn:ogc:def:crs:EPSG::26917&GRIDOFFSETS=1,-1")


def utm(lat, lon, zone=17):
    """Lat/lon (NAD83, GRS80 ellipsoid) -> UTM easting, northing in m. Krueger series, mm-level in the zone."""
    a, f, k0 = 6378137.0, 1 / 298.257222101, 0.9996
    n = f / (2 - f)
    A = a / (1 + n) * (1 + n**2 / 4 + n**4 / 64)
    al = (n / 2 - 2 * n**2 / 3 + 5 * n**3 / 16, 13 * n**2 / 48 - 3 * n**3 / 5, 61 * n**3 / 240)
    phi, lam = math.radians(lat), math.radians(lon - (zone * 6 - 183))
    e = 2 * math.sqrt(n) / (1 + n)
    t = math.sinh(math.atanh(math.sin(phi)) - e * math.atanh(e * math.sin(phi)))
    xi, eta = math.atan2(t, math.cos(lam)), math.atanh(math.sin(lam) / math.sqrt(1 + t * t))
    x = eta + sum(al[j] * math.cos(2 * (j + 1) * xi) * math.sinh(2 * (j + 1) * eta) for j in range(3))
    y = xi + sum(al[j] * math.sin(2 * (j + 1) * xi) * math.cosh(2 * (j + 1) * eta) for j in range(3))
    return 500000 + k0 * A * x, k0 * A * y


def origin(lay):
    """UTM of the SW fence corner: the fence is centred on basis.SITE, rounded to whole metres."""
    e, n = utm(b.SITE["lat"], b.SITE["lon"])
    return round(e - lay["fence_w"] / 2), round(n - lay["fence_h"] / 2)


def read_tif(path):
    """Float32 GeoTIFF as returned by the NRCan WCS (tiled, either byte order). PIL misreads big-endian
    floats, so the tiles are unpacked with numpy. Returns heights (m) and the UTM of pixel (0, 0)'s centre."""
    im = Image.open(path)
    t, (w, h) = im.tag_v2, im.size
    raw = path.read_bytes()
    order = ">" if raw[:2] == b"MM" else "<"
    tw, th = t[322], t[323]                                   # tile width / height
    nx = -(-w // tw)
    a = np.empty((-(-h // th) * th, nx * tw), "f4")
    for k, (o, n) in enumerate(zip(t[324], t[325])):          # tile offsets / byte counts
        r, c = divmod(k, nx)
        a[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = np.frombuffer(raw[o:o + n], order + "f4").reshape(th, tw)
    a = a[:h, :w].astype(float)
    a[a <= -1000] = np.nan                                    # nodata is -32767
    dx, dy = t[33550][:2]                                     # pixel size
    return a, t[33922][3] + dx / 2, t[33922][4] - dy / 2


def ground(cache, lay):
    """1 m bare-earth grid over fence + buffer, in site coordinates. Downloaded once, then cached."""
    e0, n0 = origin(lay)
    buf = b.GRADING["buffer_m"] + 1                           # +1 m: the service drops the last row / column
    if not cache.exists():
        box = (e0 - buf, n0 - buf, e0 + round(lay["fence_w"]) + buf, n0 + round(lay["fence_h"]) + buf)
        for attempt in range(3):                              # the NRCan service sometimes times out: try 3 times
            try:
                with urllib.request.urlopen(WCS.format(*box), timeout=120) as r:
                    tif = r.read()
                if tif[:2] not in (b"II", b"MM"):             # TIFF byte-order mark; an error page is never cached
                    raise OSError(f"NRCan did not return a GeoTIFF: {tif[:80]!r}")
                cache.write_bytes(tif)
                break
            except (OSError, http.client.HTTPException):      # URLError and TimeoutError are both OSError
                if attempt == 2:
                    raise
    z, e00, n00 = read_tif(cache)
    assert not np.isnan(z).any(), f"gaps in {cache.name}: delete it and rerun"
    assert np.ptp(z) > 1, f"{cache.name} looks flat: not lidar ground, delete it and rerun"
    return dict(z=z, x0=e00 - e0, y0=n00 - n0, e0=e0, n0=n0)   # x0, y0: site coords of pixel (0, 0)


def at(g, x, y):
    """Ground height (m) at site coordinates, nearest 1 m cell."""
    c = np.rint(np.asarray(x) - g["x0"]).astype(int)
    r = np.rint(g["y0"] - np.asarray(y)).astype(int)
    h, w = g["z"].shape
    assert np.all((r >= 0) & (r < h) & (c >= 0) & (c < w)), (
        "points outside the lidar tile (site or layout changed): delete out/dtm.tif and rerun")
    return g["z"][r, c]


def trackers(lay, g):
    """Per tracker: N-S and E-W ground slope, then cut and fill (m3) to bring the ground within the pile
    reveal tolerance of a straight torque tube held at or under the N-S slope limit."""
    gr, pitch = b.GRADING, lay["pitch"]
    out = []
    for x, y, w, h in lay["rects"]["PV-TRACKERS"]:
        xc = x + w / 2
        ys = np.arange(y + 0.5, y + h, 1.0)                   # 1 m stations along the axis
        z = at(g, np.full_like(ys, xc), ys)
        ns = np.polyfit(ys, z, 1)[0]                          # best-fit ground slope along the axis, m/m
        tube = np.clip(ns, -gr["ns_slope_max_pct"] / 100, gr["ns_slope_max_pct"] / 100)
        dev = z - (tube * ys + np.mean(z - tube * ys))        # ground above (+) / below (-) the tube line
        exc = dev - np.clip(dev, -gr["reveal_tol_m"], gr["reveal_tol_m"])   # beyond pile reveal: + cut, - fill, m
        ew = np.mean(at(g, np.full_like(ys, xc + pitch / 2), ys) - at(g, np.full_like(ys, xc - pitch / 2), ys)) / pitch
        col = int((x - b.SETBACK) // (lay["block_w"] + b.BLOCK_GAP))
        row = int((y - b.SETBACK) // (lay["block_h"] + b.BLOCK_GAP))
        out.append(dict(block=row * b.GRID_COLS + col + 1, ns_pct=100 * ns, ew_pct=100 * ew,
                        cut_m3=gr["corridor_m"] * exc.clip(0).sum(), fill_m3=gr["corridor_m"] * (-exc).clip(0).sum(),
                        xc=xc, ys=ys, exc=exc, tube=tube, tube_z0=np.mean(z - tube * ys)))  # tube line z = tube*y + tube_z0
    return out


def summary(trk):
    ns = np.abs([t["ns_pct"] for t in trk])
    ew = np.abs([t["ew_pct"] for t in trk])
    blocks = {}
    for t in trk:
        c, f = blocks.get(t["block"], (0, 0))
        blocks[t["block"]] = (c + t["cut_m3"], f + t["fill_m3"])
    graded = sum(t["cut_m3"] + t["fill_m3"] > b.GRADING["minor_m3"] for t in trk)
    return dict(ns_max=ns.max(), ns_p95=np.percentile(ns, 95), ew_max=ew.max(), ew_p95=np.percentile(ew, 95),
                over_ns=int((ns > b.GRADING["ns_slope_max_pct"]).sum()),
                over_ew=int((ew > b.GRADING["ew_slope_max_pct"]).sum()), graded=graded,
                cut_m3=sum(c for c, _ in blocks.values()), fill_m3=sum(f for _, f in blocks.values()),
                blocks=dict(sorted(blocks.items())))


def slope_pct(g, s=5):
    """Ground slope (%) over s x s m cells. At 1 m the map is all plough furrows and field ditches."""
    h, w = (np.array(g["z"].shape) // s) * s
    zz = g["z"][:h, :w].reshape(h // s, s, w // s, s).mean(axis=(1, 3))
    gy, gx = np.gradient(zz, s)
    return 100 * np.hypot(gx, gy)


def export_landxml(g, lay, trk, path):
    """EG and FG TIN surfaces for Civil 3D (LANDXMLIN), site coordinates, one shared triangulation: the
    points_m grid plus 1 m stations across the corridor of each tracker that needs grading. There FG = EG
    minus trackers()' cut (or plus its fill); the corridor edge points stay on EG, so the TIN carries
    exactly corridor_m of width. Returns the graded trackers' cut / fill by grading.py and by integrating
    the TIN (EG - FG per triangle): the Civil 3D EG-FG volume surface should match the TIN figures."""
    from scipy.spatial import Delaunay                       # already installed with pvlib
    s, buf, half = b.GRADING["points_m"], b.GRADING["buffer_m"], b.GRADING["corridor_m"] / 2
    X, Y = np.meshgrid(np.arange(-buf, lay["fence_w"] + buf + 1, s), np.arange(-buf, lay["fence_h"] + buf + 1, s))
    x, y = X.ravel().astype(float), Y.ravel().astype(float)
    keep = np.ones(x.size, bool)
    cx, cy, cd = [], [], []                                   # corridor points and their EG - FG, m
    graded = [t for t in trk if t["cut_m3"] + t["fill_m3"] > b.GRADING["minor_m3"]]
    for t in graded:
        ys = np.r_[t["ys"][0] - 1, t["ys"], t["ys"][-1] + 1]   # one EG station past each end
        e = np.r_[0, t["exc"], 0]
        for off, k in [(-half - 0.5, 0), (-half + 0.5, 1), (0, 1), (half - 0.5, 1), (half + 0.5, 0)]:
            cx.append(np.full_like(ys, t["xc"] + off)); cy.append(ys); cd.append(k * e)
        keep &= ~((abs(x - t["xc"]) < half + 1) & (y > ys[0] - 1) & (y < ys[-1] + 1))
    x, y = np.r_[x[keep], np.concatenate(cx)], np.r_[y[keep], np.concatenate(cy)]
    d = np.r_[np.zeros(keep.sum()), np.concatenate(cd)]
    eg = at(g, x, y)
    tri = Delaunay(np.c_[x, y]).simplices
    area = 0.5 * abs((x[tri[:, 1]] - x[tri[:, 0]]) * (y[tri[:, 2]] - y[tri[:, 0]])
                     - (x[tri[:, 2]] - x[tri[:, 0]]) * (y[tri[:, 1]] - y[tri[:, 0]]))
    v = area * d[tri].mean(axis=1)                            # m3 per triangle, + cut / - fill
    faces = [f"<F>{a + 1} {c + 1} {e + 1}</F>" for a, c, e in tri]

    def surf(name, desc, z):
        pts = [f'<P id="{i + 1}">{yy:.3f} {xx:.3f} {zz:.3f}</P>'      # LandXML order: N E Z
               for i, (xx, yy, zz) in enumerate(zip(x, y, z))]
        return [f'<Surface name="{name}" desc="{desc}"><Definition surfType="TIN">', "<Pnts>", *pts,
                "</Pnts>", "<Faces>", *faces, "</Faces>", "</Definition></Surface>"]

    path.write_text("\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<LandXML xmlns="http://www.landxml.org/schema/LandXML-1.2" version="1.2" date="2026-11-29" time="00:00:00">',
        '<Units><Metric linearUnit="meter" areaUnit="squareMeter" volumeUnit="cubicMeter" '
        'angularUnit="decimal degrees" directionUnit="decimal degrees"/></Units>',
        '<Application name="grading.py" manufacturer="solar-bess-conceptual-design"/>', "<Surfaces>",
        *surf("EG", "Existing ground, NRCan 1 m lidar DTM, CGVD2013", eg),
        *surf("FG", f"Tracker grading, {len(graded)} trackers, grading.py", eg - d),
        "</Surfaces>", "</LandXML>", ""]))
    return dict(trackers=len(graded), points=x.size, faces=len(tri),
                cut_m3=sum(t["cut_m3"] for t in graded), fill_m3=sum(t["fill_m3"] for t in graded),
                tin_cut_m3=v.clip(0).sum(), tin_fill_m3=(-v).clip(0).sum())


def plot(g, lay, trk, path):
    """Slope map with 1 m contours, the fence, and trackers coloured by whether they need grading."""
    h, w = g["z"].shape
    sl = slope_pct(g)
    ext = (g["x0"] - 0.5, g["x0"] - 0.5 + 5 * sl.shape[1], g["y0"] + 0.5 - 5 * sl.shape[0], g["y0"] + 0.5)
    fig, ax = plt.subplots(figsize=(14, 10.5))
    bands = [0, 2, 4, 6, 8, 10, 100]                          # % slope classes
    cmap = ListedColormap(["#E8F5E9", "#C5E1A5", "#FFF59D", "#FFCC80", "#EF9A9A", "#C62828"])
    im = ax.imshow(np.digitize(sl, bands[1:-1]), extent=ext, cmap=cmap, vmin=-0.5, vmax=5.5,
                   interpolation="nearest")
    xs = g["x0"] + np.arange(w)
    ys = g["y0"] - np.arange(h)
    cs = ax.contour(xs, ys, g["z"], levels=np.arange(np.floor(g["z"].min()), g["z"].max(), 1.0),
                    colors="#5D4037", linewidths=0.5)
    ax.clabel(cs, fmt="%.0f", fontsize=6)
    fw, fh = lay["fence_w"], lay["fence_h"]
    ax.add_patch(Rectangle((0, 0), fw, fh, fc="none", ec="black", lw=2))
    for (x, y, rw, rh), t in zip(lay["rects"]["PV-TRACKERS"], trk):
        graded = t["cut_m3"] + t["fill_m3"] > b.GRADING["minor_m3"]
        ax.add_patch(Rectangle((x, y), rw, rh, fc="#C62828" if graded else "#1F3B63", ec="none",
                               alpha=0.9 if graded else 0.45))
    cb = fig.colorbar(im, ax=ax, ticks=range(6), fraction=0.03, pad=0.01)
    cb.ax.set_yticklabels(["0-2%", "2-4%", "4-6%", "6-8%", "8-10%", ">10%"])
    cb.set_label("Ground slope")
    ax.set(xlim=ext[:2], ylim=ext[2:], aspect="equal",
           title=f"Existing ground slope (5 m cells), 1 m contours (CGVD2013) | red: trackers needing "
                 f"> {b.GRADING['minor_m3']:g} m3 of grading | {b.SITE['name']}")
    ax.set_xlabel("m east of SW fence corner (UTM 17N grid)")
    ax.set_ylabel("m north")
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)   # 128-colour palette: about 3x smaller PNG


if __name__ == "__main__":                                    # self-checks: python grading.py
    assert utm(0, -81) == (500000.0, 0.0)                     # zone 17 central meridian on the equator
    e, n = utm(43.6426, -79.3871)                             # CN Tower, published ~630084 E, 4833439 N
    assert abs(e - 630084) < 10 and abs(n - 4833439) < 10, (e, n)
    # One tracker on synthetic ground: a 5% N-S plane needs no grading; a 12% plane is held at the
    # 8% limit, so the ends of the 87.5 m tracker sit (12 - 8)% x 43.75 m = 1.75 m off the tube.
    lay = dict(pitch=6.5, block_w=200, block_h=200,
               rects={"PV-TRACKERS": [(50, 20, 2.3, 87.5)]})
    yy, xx = np.mgrid[150:-1:-1, 0:101].astype(float)          # 1 m grid, row 0 at y = 150
    for slope, graded in [(0.05, False), (0.12, True)]:
        t = trackers(lay, dict(z=100 + slope * yy, x0=0.0, y0=150.0))[0]
        assert abs(t["ns_pct"] - 100 * slope) < 1e-6 and abs(t["ew_pct"]) < 1e-9
        assert (t["cut_m3"] > 0 and t["fill_m3"] > 0) == graded, t
    # The LandXML TIN has to carry the same volumes as trackers() for Civil 3D to be a real cross-check.
    import tempfile
    from pathlib import Path
    lay.update(fence_w=100, fence_h=150)
    yy = np.mgrid[250:-101:-1, -100:201][0].astype(float)    # covers fence + 100 m buffer, row 0 at y = 250
    g = dict(z=100 + 0.12 * yy, x0=-100.0, y0=250.0)
    with tempfile.TemporaryDirectory() as d:
        v = export_landxml(g, lay, trackers(lay, g), Path(d) / "t.xml")
    assert (v["trackers"] == 1 and abs(v["tin_cut_m3"] / v["cut_m3"] - 1) < 0.01
            and abs(v["tin_fill_m3"] / v["fill_m3"] - 1) < 0.01), v
    print("utm + tracker grading + LandXML volume self-checks OK")
