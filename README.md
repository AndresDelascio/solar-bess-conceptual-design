# Conceptual Design: 20 MWac Solar + 10 MW / 40 MWh BESS, Southern Ontario

A concept-stage design package for a greenfield, utility-scale solar plant with battery storage,
built in Python and exported to AutoCAD. One command runs string sizing, plant sizing, site
layout, DC voltage drop, a typical-year energy model, a quantity takeoff, automated QA/QC
checks, and every drawing below.

![Sheet C-101 conceptual site plan](out/site_layout_sheet.png)

*Sheet C-101, A1 at 1:1500. The geometry, title block, legend and notes come from `layout.py`. The
DXF was then opened in Civil 3D (trial), dimensioned, saved as [`site_layout.dwg`](out/site_layout.dwg)
and plotted to [`site_layout_sheet.pdf`](out/site_layout_sheet.pdf).*

> **Conceptual only.** Equipment values come from real manufacturer datasheets (see
> [Data sources](#data-sources)); the site is a placeholder parcel. Every assumption lives in
> [`basis.py`](basis.py), and changing it recalculates everything.

## What's in the package

| Deliverable | File | Design task it represents |
|---|---|---|
| Design basis | [`basis.py`](basis.py) | Codes, specs and assumptions in one place |
| String sizing + voltage window | [`electrical.py`](electrical.py), [`string_window.png`](out/string_window.png) | Electrical calculations |
| Site layout (AutoCAD DXF with a plottable A1 sheet C-101: title block, 1:1500 viewport, legend, notes) | [`layout.py`](layout.py), [`site_layout.dxf`](out/site_layout.dxf), [`site_layout_sheet.pdf`](out/site_layout_sheet.pdf) | Conceptual greenfield layout, drawing production |
| DC voltage drop from layout lengths | [`electrical.py`](electrical.py) | Electrical analysis |
| Single-line diagram with load flow + short circuit (hand calcs) | [`electrical.py`](electrical.py), [`single_line_diagram.png`](out/single_line_diagram.png) | Preliminary electrical system modelling (the ETAP-style studies) |
| Energy model, loss waterfall, tracker vs fixed | [`energy.py`](energy.py) | Preliminary production modelling |
| Energy cross-check in PVsyst (monofacial + bifacial) | [`pvsyst/`](pvsyst/), [`pvsyst_crosscheck.png`](out/pvsyst_crosscheck.png) | Production modelling in PVsyst |
| Quantity takeoff | [`takeoff.csv`](out/takeoff.csv) | Quantity takeoffs |
| BESS sizing | [`electrical.py`](electrical.py) | Battery Energy Storage Systems |
| Automated QA/QC checks | [`main.py`](main.py), [`summary.txt`](out/summary.txt) | Package QA/QC, quality checklists |

## Results

![Project sheet](out/project_sheet.png)

| | |
|---|---|
| Plant | 20.0 MWac / 26.10 MWdc (DC/AC 1.30), 5 blocks × 4.0 MVA central inverters |
| Strings | 25 × 580 W modules, 1,800 strings, 45,000 modules |
| Racking | 600 single-axis trackers (1P, 75 modules), GCR 0.35, 6.51 m row pitch |
| Annual energy | 42,780 MWh, 1,639 kWh/kWp, 24.4% AC capacity factor |
| Tracker vs fixed 30° | +15.2% annual energy |
| DC voltage drop | 2.28% worst-case circuit (0.72% string + 1.56% feeder) |
| Land | 48.7 ha (120 acres) fenced |
| BESS | 9 × 5 MWh containers, 4 × 2.5 MW PCS, AC-coupled at 34.5 kV |

### String sizing
The string has to stay below 1,500 V on the coldest morning and above the inverter's MPPT
minimum on the hottest afternoon. With this module and inverter, 25 modules is the only
length that fits.

![String window](out/string_window.png)

### Energy
![Loss waterfall](out/loss_waterfall.png)

![Daily profiles](out/daily_profiles.png)

Trackers win in summer, but **fixed tilt wins on sunny winter days**. At noon in December a
tracker lies flat while a 30° fixed panel faces the low sun. DC/AC 1.30 clips about 1.3% of
energy in exchange for much more output in the morning and evening.

### Single-line diagram with load flow and short circuit
The two studies ETAP is usually run for on a concept single-line diagram, done as hand calcs in
[`electrical.py`](electrical.py) (`ac_studies`). **Blue** is the load flow at full export: current on each
feeder and main power transformer loading (93%). **Red** is the 3-phase fault current at each bus by the
MVA method: 10.2 kA at the 115 kV POI, 6.3 kA on the 34.5 kV bus (checked against 25 kA switchgear), 59 kA at
each 0.6 kV inverter bus. Inverters feed only ~1.2× rated current into a fault, so the grid sets most of
it. The grid fault level and transformer impedances are **assumed** typical values in `basis.GRID`.

![Single-line diagram](out/single_line_diagram.png)

### Energy cross-check in PVsyst
The same plant rebuilt in PVsyst 8.1.8 (trial licence) on Meteonorm 9.0 weather: same module, inverter,
25 × 1,800 strings, tracker geometry (GCR 0.35, ±60°, backtracking) and losses. Full reports:
[`VC0_report.pdf`](pvsyst/VC0_report.pdf), [`VC1_report.pdf`](pvsyst/VC1_report.pdf).
Chart: [`pvsyst/compare.py`](pvsyst/compare.py).

| | MWh/yr | kWh/kWp | vs Python |
|---|---|---|---|
| Python (pvlib, PVGIS ERA5, monofacial) | 42,782 | 1,639 | |
| PVsyst VC0 (Meteonorm, monofacial, like-for-like) | 40,248 | 1,542 | −5.9% |
| PVsyst VC1 (Meteonorm, bifacial 80%) | 42,223 | 1,618 | −1.3% |

- **Why the monofacial runs differ.** Annual sunlight is almost the same (GHI 1,425 vs 1,409 kWh/m², 1.1%
  apart). The split is not: diffuse light is 36% of GHI in PVGIS and 45% in Meteonorm. More direct beam
  means more for a tracker to follow, so plane-of-array irradiance is 1,965 vs 1,848 kWh/m² (+6.3%), about
  the whole gap. pvlib here uses the Hay-Davies sky model and PVsyst uses Perez; that difference was not
  separated out.
- **Bifacial gain.** The rear side adds 4.9% (VC1 vs VC0). This rests on PVsyst defaults, all **assumed**:
  ground albedo 0.20 all year, axis height 2.1 m, rear mismatch 10%, rear structure shading 5%. Snow cover in
  winter raises albedo, so the real gain is likely higher.
- **How inputs were mapped.** Module: PVsyst database file CS6W-580T, with STC values identical to the
  CS6W-580TB-AG datasheet; for VC1 a copy has the bifacial flag set at 0.80. Losses: soiling 2% and snow 3%
  entered as 4.94% constant soiling, wiring 2% at STC, mismatch 1%, LID 1%, module quality (nameplate) 0.5%,
  unavailability 1%, free-mounted thermal model (Uc 29 W/m²K). PVsyst calculates tracker shading itself, so
  the flat 1% shading wasn't entered. It has no field for the 0.5% connections loss.

![PVsyst cross-check](out/pvsyst_crosscheck.png)

## Trade studies (answer key from the scenarios in [GUIDE.md](GUIDE.md))

| DC/AC | MWh/yr | kWh/kWp | Clipping | Fenced ha |
|---|---|---|---|---|
| 1.10 | 36,787 | 1,658 | 0.1% | 41.8 |
| 1.20 | 39,909 | 1,653 | 0.4% | 45.6 |
| **1.30** | **42,782** | **1,639** | **1.3%** | **48.7** |
| 1.40 | 45,285 | 1,614 | 2.8% | 52.6 |
| 1.50 | 47,458 | 1,581 | 4.8% | 55.7 |

## QA/QC (automated; the run fails if any check fails)

- [x] Cold Voc string ≤ 1,500 V system maximum
- [x] Hot Vmp string ≥ inverter MPPT minimum
- [x] Cold Vmp string ≤ inverter MPPT maximum
- [x] DC/AC ratio within 1.20–1.40
- [x] Worst-case DC voltage drop ≤ 3%
- [x] Trackers drawn in the layout = trackers sized
- [x] Main power transformer ≥ PV + BESS export
- [x] 34.5 kV bus fault current ≤ switchgear interrupting rating
- [x] Specific yield within a plausible range for southern Ontario

## Known limitations / next steps

- **Weather is optimistic for a tracker.** The PVGIS ERA5 year has less diffuse light than Meteonorm, and PVsyst on Meteonorm gives 5.9% less energy (see the cross-check). Treat 1,639 kWh/kWp as the high end. Next: a third weather source (NREL NSRDB).
- The module is bifacial (80% bifaciality), but the Python model is monofacial. PVsyst puts the rear-side gain at +4.9%, using assumed albedo and height. Snow loss is a flat 3%, not seasonal.
- The SMA inverter needs its −37 °C cold-climate option (standard range stops at −25 °C), and its 4,000 kVA rating at 35 °C is specified at ≤ 1,050 V DC; neither is modelled.
- Rectangular site with a generic yard. A real parcel needs setbacks, wetlands, drainage and topography (Civil 3D).
- AC studies are hand calcs: magnitudes only (no X/R ratio, no MV cable impedance, no bus voltages), on an assumed grid fault level. Next: confirm the POI fault level with the utility, then run load flow, short circuit and arc flash (IEEE 1584) in ETAP. MV conductor ampacity isn't done.
- Code reference to confirm against the current edition: CSA C22.1 (Canadian Electrical Code) Section 64, as adopted by the Ontario Electrical Safety Code.

## Data sources

| Input | Source |
|---|---|
| PV module | Canadian Solar CS6W-580TB-AG (TOPBiHiKu6), datasheet V2.1, Apr 2025 |
| Inverter | SMA Sunny Central SC 4000 UP-US, datasheet SCXXXXUP-US-DS-en-27 |
| Design temperatures | ASHRAE 2017 Fundamentals, Hamilton Intl (WMO 712630): 50-year low −30.6 °C, mean extreme low −21.7 °C. Both give 25 modules per string |
| Weather (energy model) | PVGIS typical meteorological year (ERA5) |
| Weather (PVsyst cross-check) | Meteonorm 9.0 synthetic hourly year, generated in PVsyst 8.1.8 |

## Run it

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
.venv\Scripts\python pvsyst\compare.py   # optional: redraws the PVsyst cross-check chart
```

The first run downloads typical-year weather from PVGIS and caches it in `out/tmy.csv`. To
use your own parcel, change `SITE` in `basis.py` and delete `out/tmy.csv`.
