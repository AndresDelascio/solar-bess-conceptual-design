# Conceptual Design: 20 MWac Solar + 10 MW / 40 MWh BESS, Southern Ontario

[![R-01 aerial render: 600 trackers in five blocks on the lidar ground, with the BESS yard and POI substation labelled](out/renders/R-01.jpg)](out/renders/R-01.jpg)

*R-01, rendered in Blender from the design data, not a photograph. Tags on the labels: [C] computed, [M] measured (lidar), [I] design input, [A] assumed for the render only.*

A personal concept study (desk study) by Andres Delascio, Mechanical Engineering Graduate: a
greenfield, utility-scale solar farm with battery storage near Cayuga, Ontario. It holds three
drawing sheets, electrical studies, an energy model checked in PVsyst, a quantity takeoff, a
schedule, a design review and [seven rendered views](#13-rendered-views). The tools are Python,
AutoCAD, Civil 3D, PVsyst and Blender ([what each one produced](#software-and-what-each-one-produced)).
The ground is real 1 m lidar, but the parcel is not surveyed, the grid and schedule inputs are assumed, and nobody
else has reviewed the design ([Limits](#limits)).

Modelled year 1 energy at the inverters is **40.2 to 42.8 GWh** (1,542 to 1,639 kWh/kWp): PVsyst on Meteonorm
weather at the low end, pvlib on PVGIS weather at the high end. `python main.py` rebuilds every
Python output and fails if any of the 10 QA checks fails ([Run it](#run-it-windows)).

**Project video (88 s walkthrough, with sound).** Music: "Inspired" by Kevin MacLeod (incompetech.com), CC BY 4.0.

https://github.com/user-attachments/assets/11f93515-313e-47a8-8675-6b8ddf02a7ad

The project is also in [this LinkedIn post](https://www.linkedin.com/feed/update/urn:li:activity:7539020595267612674/).

![Power path from panel to grid in seven steps on the R-07 render: strings of 25 modules, inverter skids, 34.5 kV collection, the battery on the same bus, the 33 MVA main transformer and the 115 kV line](docs/media/power-path.gif)

*How the power gets out, panel to grid (from the project video, on render R-07; simplified, not to
scale). The last caption is the string-length limit: 25 modules reach 1,486 V on the coldest
morning, 26 would reach 1,546 V, over the 1,500 V limit ([worked calc](docs/calculations.md#1-string-length-cold-voc-hot-vmp)).*

## Results

| | | Basis |
|---|---|---|
| Plant | 20.0 MWac / 26.10 MWdc (DC/AC 1.30), 5 blocks × 4.0 MVA central inverters. 20 MWac is at unity power factor; at the assumed 0.95 it is [19.0 MW](#known-limitations--next-steps) | computed |
| Strings | 25 × 580 W bifacial modules, 1,800 strings, 45,000 modules | computed from datasheets |
| Racking | 600 single-axis trackers (one module in portrait, 1P; 75 modules each), ground coverage ratio (GCR) 0.35, 6.51 m row pitch | computed |
| Battery storage (BESS) | 10 MW / 40.5 MWh usable at the containers in year 1 (9 × 5 MWh at 90%). Transformer, auxiliary and round-trip losses to the grid connection are not counted. 4 × 2.5 MW power conversion systems (PCS, the battery inverters), 4 × 2.75 MVA transformers, AC-coupled at 34.5 kV | computed; 90% usable is assumed |
| Grid | 115 kV point of interconnection (POI) | assumed |
| Annual energy | 42,773 MWh in year 1 at the inverter AC terminals, 1,639 kWh/kWp, 24.4% AC capacity factor. PVsyst gives 40,248 MWh like for like (monofacial) and 42,223 MWh bifacial. [Losses after the inverters](#known-limitations--next-steps), degradation and P90 are not included | modelled, high side |
| Tracker vs fixed 30° | +15.2% annual energy | modelled |
| DC voltage drop | 1.50% worst-case circuit (0.72% string + 0.78% feeder) | computed |
| Load flow | 30.5 MVA export, main power transformer 93% loaded | computed |
| Fault current | 10.2 kA at the 115 kV POI, 6.3 kA on the 34.5 kV bus | computed on an assumed 2,000 MVA grid |
| Land | 48.7 ha (120 acres) fenced | computed from the layout |
| Terrain | Ground 189.6 to 196.1 m inside the fence. Steepest tracker 3.5% N-S, 6.7% E-W | measured lidar, computed slopes |
| Grading | 1,109 m³ cut / 1,237 m³ fill over all 600 trackers; 72 need more than 10 m³ each (816 / 855 m³ of it) | computed on lidar |
| Schedule | Notice to proceed week 56, commercial operation (COD) week 130; the main power transformer is the critical path | assumed durations |
| Checks | 10 automated QA/QC checks pass on every run | computed |

The electrical numbers are worked by hand in [docs/calculations.md](docs/calculations.md), and
[`test_calcs.py`](test_calcs.py) repeats each one and checks the code against it.

![Project sheet: site layout of five tracker blocks with the substation and BESS yard, key figures, single-line diagram, monthly energy and a loss waterfall](out/project_sheet.png)

*The same results on one page: the project sheet written by `main.py` ([PDF](out/project_sheet.pdf)). Energy figures on it are modelled, not measured.*

The [project report](docs/Solar_BESS_Project_Report.pdf) (PDF, 49 pages, 10 MB) walks through the whole
design: site, grading, layout, electrical, storage, energy, schedule, checks and open questions.

## Limits

> **Conceptual only, not for construction.** Equipment values come from real datasheets; the parcel
> has no survey, title or setbacks. **The site is cropland, and its land-use designation has not been
> checked.** Rules for Ontario's LT2 power procurement prohibit new ground-mounted solar in
> designated Prime Agricultural Areas, so the site may not qualify. The grid fault level, transformer impedances, schedule durations
> and tracker slope limits are **assumed**. The energy model's weather year is optimistic for a
> tracker (PVsyst on other weather gives 5.9% less), and the AC studies are hand calcs, not ETAP.
> Every input is in [`basis.py`](basis.py), and every assumed value is marked **assumed**. Full list: [Known limitations](#known-limitations--next-steps).

## Run it (Windows)

1. Install Git and Python 3.12 or newer (the pinned numpy needs it; CI runs 3.13).
2. Open PowerShell and get the repository:
   ```powershell
   git clone https://github.com/AndresDelascio/solar-bess-conceptual-design.git
   cd solar-bess-conceptual-design
   ```
3. Create a virtual environment and install the packages:
   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
4. Run the whole package. It rewrites everything in `out/` and prints the QA/QC result:
   ```powershell
   .venv\Scripts\python main.py
   ```
5. Optional: redraw the PVsyst cross-check chart:
   ```powershell
   .venv\Scripts\python pvsyst\compare.py
   ```
6. Optional: rerun the DC/AC and GCR trade studies:
   ```powershell
   .venv\Scripts\python trade_study.py
   ```
7. Optional: run the tests (annual energy vs the 42,773 MWh headline, plant counts, all 10 QA
   checks, and the hand calcs in [docs/calculations.md](docs/calculations.md)). GitHub Actions runs
   `main.py` and these tests on every push, and fails if the committed text outputs are out of date
   ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):
   ```powershell
   .venv\Scripts\python -m unittest discover -v
   ```
8. Optional: re-render the seven views (needs Blender 5.3; set the `BLENDER` environment variable if it is not at the default install path;
   about 5 minutes on an RTX 2070, `--draft` for a quick half-size pass):
   ```powershell
   .venv\Scripts\python render.py
   ```

The weather file `out/tmy.csv` is committed, so the energy numbers reproduce offline. It is the
PVGIS typical year (ERA5) I downloaded when I built the model. PVGIS has since moved to a newer
period (2005 to 2023): a fresh download on 2026-11-30 gave about 43,537 MWh and 1,668 kWh/kWp,
1.8% more (computed). About half of that is the newer period and half is the parcel point (see
[Known limitations](#known-limitations--next-steps)). The headline stays on the pinned file.

**Network access.** Only the first run needs the internet: it downloads the lidar terrain from
NRCan and caches it in `out/dtm.tif` (about 4 MB, gitignored; the copy that reproduces the committed
outputs has SHA-256 `82a38ee0ba1eec3063400c46b748b688064e842be5d887fbc7031acfe780e222`). After
that everything runs offline. To use your own parcel, change `SITE` in `basis.py` and delete
`out/tmy.csv` and `out/dtm.tif`; both are then downloaded again. A wider layout, such as a lower GCR,
can also reach past the cached lidar: the run then stops with a message to delete `out/dtm.tif`.
`.venv\Scripts\python grading.py` runs the grading self-checks on synthetic ground.

**Drawings.** Open `out/site_layout.dxf` in AutoCAD or Civil 3D and click the **C-101 SITE PLAN**
layout tab to see the sheet. Sheet E-001 is **out/E-001_single_line.dwg** (layout tab
**E-001 SINGLE-LINE**); it is made in AutoCAD, not written by `main.py`. Sheet C-102 is
**out/C-102_grading.dwg** (layout tab **C-102 GRADING PLAN**), made in Civil 3D from
`out/c102_surfaces.xml`, a LandXML file that `main.py` writes (about 12 MB, so gitignored).

## Software and what each one produced

Click any sheet for the full-resolution image; the PDF links open a zoomable A1 plot.

| Software | What I did in it | Output |
|---|---|---|
| **AutoCAD 2027** | Drafted the single-line diagram: every device a block with its ratings as attributes, E- and G- discipline layers, title block, A1 plot | [<img src="out/E-001_single_line.png" width="300" alt="Sheet E-001 single-line diagram, drafted in AutoCAD">](out/E-001_single_line.png)<br>**E-001** single-line · [PDF](out/E-001_single_line.pdf) · [DWG](out/E-001_single_line.dwg) |
| **Civil 3D 2027** | C-101: opened the generated layout, dimensioned and plotted it. C-102: built existing and graded TIN surfaces from lidar, a volume surface, cut/fill bands and a volume table | [<img src="out/site_layout_sheet.png" width="300" alt="Sheet C-101 site plan, plotted from Civil 3D">](out/site_layout_sheet.png)<br>**C-101** site plan · [PDF](out/site_layout_sheet.pdf) · [DWG](out/site_layout.dwg)<br>[<img src="out/C-102_grading.png" width="300" alt="Sheet C-102 grading plan with cut and fill, drafted in Civil 3D">](out/C-102_grading.png)<br>**C-102** grading plan · [PDF](out/C-102_grading.pdf) · [DWG](out/C-102_grading.dwg) |
| **PVsyst 8.1** | Rebuilt the plant (same module, inverter, strings, trackers, losses) on Meteonorm weather, monofacial and bifacial runs, to check the energy estimate | [<img src="out/pvsyst_crosscheck.png" width="300" alt="Monthly energy, Python vs PVsyst">](out/pvsyst_crosscheck.png)<br>Reports: [VC0](pvsyst/VC0_report.pdf) · [VC1](pvsyst/VC1_report.pdf) · [comparison](#9-energy-cross-check-in-pvsyst) |
| **Blender 5.3** | Scripted scene from the design data: lidar terrain, 600 trackers rotated to the computed sun angle, equipment massing; seven rendered views with numbers from the same run | [<img src="out/renders/R-02.jpg" width="300" alt="Rendered plan of the plant, Blender">](out/renders/R-02.jpg)<br>**R-01 to R-07** · [rendered views](#13-rendered-views) |
| **Python** (pvlib, ezdxf) | String and plant sizing, layout DXF, energy model, load flow and short circuit, lidar grading, takeoff, schedule and 10 QA checks: one command rebuilds it all | [<img src="out/project_sheet.png" width="300" alt="One-page project sheet generated by main.py">](out/project_sheet.png)<br>[Project sheet](out/project_sheet.pdf) · [takeoff](out/takeoff.csv) · [schedule](out/schedule.png) |

ETAP was not used: its two concept studies are hand calcs here, with
[what ETAP would add](#7-electrical-studies-the-etap-scope). The takeoff and schedule CSVs open in Excel.

### How the tools connect, and how each handoff is checked

```mermaid
flowchart LR
  B["basis.py<br>datasheets + assumptions"] --> PY["Python<br>sizing, layout, energy,<br>AC studies, grading"]
  D["NRCan 1 m lidar"] --> PY
  PY -- "DXF" --> C1["Civil 3D<br>C-101 site plan"]
  PY -- "LandXML" --> C2["Civil 3D<br>C-102 grading plan"]
  PY -- "ratings" --> A["AutoCAD<br>E-001 single-line"]
  PY -- "same plant" --> PV["PVsyst<br>energy check"]
  PY -- "design data" --> BL["Blender<br>R-01 to R-07"]
  C2 -- "816 / 855 m³" --> Q["QA: 10 checks,<br>design review"]
  PV -- "5.9% lower,<br>like for like" --> Q
  PY --> Q
```

| Handoff | Check |
|---|---|
| Python → Civil 3D, C-101 | 600 trackers drawn = 600 sized (QA check 6) |
| Python → Civil 3D, C-102 | Civil 3D's TIN volumes (816 m³ cut / 855 m³ fill) equal `grading.py`'s; the [brief](docs/C-102_grading_brief.md) allowed 2% |
| Python → AutoCAD, E-001 | Every rating on the sheet matches the [drafting brief](docs/E-001_drafting_brief.md), which takes them from `basis.py` |
| Python ↔ PVsyst | Like for like (both monofacial), PVsyst is 5.9% lower; that gap is traced to the weather file's diffuse share. The bifacial PVsyst run is 1.3% lower, but the Python model is monofacial, so that pair is not like for like |
| Python → Blender | The render stops unless it holds 600 trackers and 45,000 modules, and every panel faces the sun |

The first three are consistency checks: they show each tool received the same numbers, not that
the numbers are right. The PVsyst rebuild, on other software and other weather, is the only
independent check of a result.

## How the design was built, step by step

### 1. Design basis
Every input sits in [`basis.py`](basis.py) with its source: module and inverter datasheets, ASHRAE
design temperatures for Hamilton, losses, layout rules and grid assumptions. Values that are
**assumed** (grid fault level, transformer impedances, pile count) are marked as assumed.

### 2. String sizing
The string has to stay below 1,500 V on the coldest morning and above the inverter's MPPT
minimum on the hottest afternoon. At −30.6 °C (ASHRAE 50-year low) 25 modules reach 1,486 V; at a
70 °C cell temperature they still give 913 V, above the 880 V minimum. With this module and
inverter, 25 is the only length that fits.

![String voltage against cell temperature for 25 and 26 modules, with the 1,500 V limit and the inverter window](out/string_window.png)

*String voltage against cell temperature, computed from datasheet values: 25 modules stay inside the limits, 26 pass 1,500 V in the cold.*

### 3. Plant sizing and BESS
1,800 strings give 26.10 MWdc on 20 MWac of inverters (DC/AC 1.30). The battery needs 40 MWh
usable; at 90% usable that's 44.4 MWh nameplate, so 9 × 5 MWh containers (45 MWh) and 4 × 2.5 MW
PCS, AC-coupled on the 34.5 kV bus.

### 4. Site layout and the AutoCAD / Civil 3D sheet
[`layout.py`](layout.py) places 600 trackers in 5 blocks with a 15 m setback, 6 m roads and a yard
for the substation, BESS and O&M laydown, then writes an AutoCAD DXF on named layers. The DXF
also carries a paper-space A1 sheet: title block, revision block, 1:1500 viewport, legend, general
notes, north arrow and scale bar.

In Civil 3D (trial) the DXF was opened on that layout, dimensioned on the DIMENSIONS layer (fence
821 × 593.3 m, row pitch 6.5 m, setback 15 m), saved as [`site_layout.dwg`](out/site_layout.dwg),
and plotted with a saved page setup (DWG to PDF, ISO A1, 1:1) to
[`site_layout_sheet.pdf`](out/site_layout_sheet.pdf). Rerunning `main.py`
rewrites the DXF; the dimensions live only in the DWG.

![Sheet C-101 conceptual site plan](out/site_layout_sheet.png)

*Sheet C-101, A1 at 1:1500. [Full-resolution PNG](out/site_layout_sheet.png) · [Zoomable PDF](out/site_layout_sheet.pdf) · [DWG](out/site_layout.dwg).
Close-up of the southwest corner: 15 m setback and 6.5 m row pitch dimensions.*

![C-101 close-up](out/C-101_detail.png)

### 5. Terrain check on real ground
[`grading.py`](grading.py) downloads the NRCan 1 m lidar terrain model (HRDEM, bare earth) for the
fence plus a 100 m buffer and checks every tracker against it. Inside the fence the ground runs
from 189.6 to 196.1 m.

For each tracker it fits a straight line to the ground along the tracker, because the torque tube
can't bend, and holds that line to the 8% north-south limit. Ground within ±0.25 m of the line is
taken up by pile reveal; anything beyond that is cut or fill over a 3 m strip. East-west slope is
measured between neighbouring rows.

- **Slope:** the steepest tracker is 3.5% north-south (95% are under 2.1%) and 6.7% east-west
  (95% under 2.8%), inside the assumed 8% and 10% limits.
- **Earthwork:** 1,109 m³ cut and 1,237 m³ fill. 72 of the 600 trackers need more than 10 m³ each,
  all on swales and knolls (red on the map). The rest is normal site preparation.
- The slope limits and the ±0.25 m reveal are **assumed** until a tracker vendor confirms them
  (`basis.GRADING`). Roads, pads and drainage are not graded here.

![Ground slope map from lidar, with the 72 trackers that need more than 10 m³ of grading in red](out/grading_slope_map.png)

*Ground heights are measured (NRCan 1 m lidar); slopes and grading are computed by `grading.py`.*

The run also writes `out/c102_surfaces.xml`, a LandXML file with two TIN surfaces for Civil 3D:
existing ground (EG) and the graded trackers (FG), which differ only in those 72 corridors.

Those surfaces are drawn as A1 sheet C-102 in Civil 3D, to the spec in
[`docs/C-102_grading_brief.md`](docs/C-102_grading_brief.md). The site layout is an XREF of C-101,
EG shows 0.25 m / 1.0 m contours, and a TIN volume surface between EG and FG shows cut in red and fill
in blue. Civil 3D computes the volumes from the triangles: **816 m³ cut and 855 m³ fill, the same
as `grading.py`** (816 / 855) for the 72 graded corridors. Both surfaces come from `grading.py`, so
this checks the volume sums and the LandXML export, not the grading design itself.

![C-102 in Civil 3D, then the cut and fill corridors with the volumes: Civil 3D TIN 816 / 855 m³, grading.py 816 / 855 m³](docs/media/civil3d-volumes.gif)

*From the project video: the C-102 drawing open in Civil 3D (trial), then a zoom on the cut (red)
and fill (blue) corridors. The number cards were drawn for the video from the figures in this
section; they are not a Civil 3D screenshot.*

| Earthwork | Cut (m³) | Fill (m³) | Computed by |
|---|---|---|---|
| All 600 trackers | 1,109 | 1,237 | `grading.py` on lidar |
| The 72 trackers over 10 m³ each | 816 | 855 | `grading.py` |
| Same 72 corridors, TIN volume surface | 816 | 855 | Civil 3D, from the LandXML surfaces |

![Sheet C-102 conceptual grading plan](out/C-102_grading.png)

*Sheet C-102, A1 at 1:1500. [Full-resolution PNG](out/C-102_grading.png) · [Zoomable PDF](out/C-102_grading.pdf) · [DWG](out/C-102_grading.dwg).
Close-up: cut (red) and fill (blue) along graded trackers, and the volume table.*

![C-102 close-up](out/C-102_detail.png)

### 6. DC voltage drop
String and feeder lengths come from the layout, not a guess. The worst-case circuit drops 0.72%
over 71 m of 10 AWG Cu string wire and 0.78% over 187 m of feeder: 1.50% total, under the 3% limit.
Current sets the feeder size: one 500 kcmil aluminum cable per pole passed on voltage drop but was too
small for the 418 A design current. Two per pole carry 496 A in raceway after derating
([worked calc](docs/calculations.md#2-dc-voltage-drop-worst-case-circuit)).

### 7. Electrical studies (the ETAP scope)
A concept single-line diagram is usually run through two studies in ETAP: load flow and short
circuit. Both are done here as hand calcs in [`electrical.py`](electrical.py) (`ac_studies`),
and ETAP was not used.

- **Load flow (blue):** at full export the plant sends 30.5 MVA. That's 67 A on each PV feeder and
  176 A on the BESS feeder at 34.5 kV, 511 A into the main power transformer (93% of its 33 MVA
  rating) and 153 A at the 115 kV POI.
- **Short circuit (red):** 3-phase fault current by the MVA method: 10.2 kA at the 115 kV POI,
  6.3 kA on the 34.5 kV bus (checked against 25 kA switchgear) and 59 kA at each 0.6 kV inverter bus.
  Inverters feed only about 1.2× rated current into a fault, so the grid sets most of it.
- **Worked by hand:** [docs/calculations.md](docs/calculations.md#4-load-flow-at-full-export) shows every step.
- **Assumed inputs:** the utility fault level (2,000 MVA) and transformer impedances are typical
  values in `basis.GRID`, to be replaced by the utility's numbers and transformer test reports.
- **What ETAP would add:** X/R ratios and asymmetrical current, bus voltages and losses, MV cable
  impedance, protection coordination and arc flash (IEEE 1584).

![Single-line diagram from PV strings and BESS to the 115 kV POI](out/single_line_diagram.png)

*Single-line diagram written by `main.py`: load flow in blue and fault current in red, both computed on the assumed grid level and transformer impedances.*

The same diagram is drawn as A1 sheet E-001 in AutoCAD, to the spec in
[`docs/E-001_drafting_brief.md`](docs/E-001_drafting_brief.md). Each device is a block with its ratings
stored as attributes, on E- and G- discipline layers, with the C-101 title block.

![Sheet E-001 single-line diagram](out/E-001_single_line.png)

*Sheet E-001, A1, NTS. Drafted in AutoCAD and checked against the drafting brief.
[Full-resolution PNG](out/E-001_single_line.png) · [Zoomable PDF](out/E-001_single_line.pdf) · [DWG](out/E-001_single_line.dwg).
Close-up: collector bus, main power transformer and POI with load flow (blue) and fault current (red).
It is a crop: the label of breaker 52-F5 and the BESS feeder are cut off at the bottom, so use the
[full sheet](out/E-001_single_line.png) for those.*

![E-001 close-up](out/E-001_detail.png)

### 8. Energy model
pvlib on a PVGIS typical year, with backtracking trackers and PVWatts-style losses.

![Loss waterfall from sunlight on the modules to AC at the inverter terminals](out/loss_waterfall.png)

*Modelled year, from sunlight to AC at the inverter terminals. Clipping reads 1.2% here because it is a
share of the DC energy entering that step; the 1.3% below is a share of potential AC energy.*

![Power over the day for the tracker and a fixed 30° array, on a sunny June day and a sunny December day](out/daily_profiles.png)

*Modelled AC power on the sunniest June and December days of the weather file: tracker against fixed 30°, with clipped energy in red.*

Trackers win in summer, but **fixed tilt wins on sunny winter days**. At noon in December a
tracker lies flat while a 30° fixed panel faces the low sun. DC/AC 1.30 clips about 1.3% of
potential AC energy in exchange for much more output in the morning and evening.

### 9. Energy cross-check in PVsyst
The same plant rebuilt in PVsyst 8.1.8 (trial licence) on Meteonorm 9.0 weather: same module,
inverter, 25 × 1,800 strings, tracker geometry (GCR 0.35, ±60°, backtracking) and losses. Full
reports: [`VC0_report.pdf`](pvsyst/VC0_report.pdf), [`VC1_report.pdf`](pvsyst/VC1_report.pdf).
Chart: [`pvsyst/compare.py`](pvsyst/compare.py).

| | MWh/yr | kWh/kWp | vs Python |
|---|---|---|---|
| Python (pvlib, PVGIS ERA5, monofacial) | 42,773 | 1,639 | |
| PVsyst VC0 (Meteonorm, monofacial, like-for-like) | 40,248 | 1,542 | −5.9% |
| PVsyst VC1 (Meteonorm, bifacial 80%, not like-for-like) | 42,223 | 1,618 | −1.3% |

Both weather files are for the first placeholder point, about 9 km southwest of the parcel
([Known limitations](#known-limitations--next-steps)).

- **Why the monofacial runs differ.** Annual sunlight is almost the same (GHI 1,425 vs 1,409 kWh/m²,
  1.1% apart). The split is not: diffuse light is 36% of GHI in PVGIS and 45% in Meteonorm. More
  direct beam means more for a tracker to follow, so plane-of-array irradiance is 1,965 vs
  1,848 kWh/m² (+6.3%), about the whole gap. pvlib here (the PVWatts model chain) and PVsyst
  both use the Perez sky model, so the gap is not a choice of transposition model.
- **Bifacial gain.** The rear side adds 4.9% (VC1 vs VC0). This rests on PVsyst defaults, all
  **assumed**: ground albedo 0.20 all year, axis height 2.1 m, rear mismatch 10%, rear structure
  shading 5%. Snow cover in winter raises albedo, so the real gain is likely higher.
- **How inputs were mapped.** Module: PVsyst database file CS6W-580T, with STC values identical
  to the CS6W-580TB-AG datasheet; for VC1 a copy has the bifacial flag set at 0.80. Losses: soiling
  2% and snow 3% entered as 4.94% constant soiling, wiring 2% at STC, mismatch 1%, LID 1%, module
  quality (nameplate) 0.5%, unavailability 0.8% of the time (PVsyst counts it as a 0.6% energy loss;
  the Python model uses a flat 1%), free-mounted thermal model (Uc 29 W/m²K). PVsyst
  calculates tracker shading itself, so the flat 1% shading wasn't entered. It has no field for
  the 0.5% connections loss.

![Monthly energy from the Python model and both PVsyst runs, with monthly sunlight from both weather files](out/pvsyst_crosscheck.png)

*Modelled monthly energy from the Python model and the two PVsyst runs, with the monthly sunlight (GHI) in each weather file.*

### 10. Quantity takeoff
[`takeoff.csv`](out/takeoff.csv) lists 16 items for estimating and procurement: 45,000 modules,
600 trackers, 6,000 piles (10 per tracker, **assumed**), 75 combiner boxes, 5 inverter skids,
139.3 km of string wire, 30.7 km of DC feeder, 3.4 circuit-km of 34.5 kV cable, the main power
transformer, 5.4 km of road, 2.8 km of fence, the BESS equipment and the tracker grading. Each line traces to a
calculation or the layout.

### 11. Concept schedule
[`schedule.py`](schedule.py) builds a critical-path schedule of 23 activities and 2 milestones from the start of concept
design to commercial operation (COD), written to [`schedule.csv`](out/schedule.csv). Build durations
come from the takeoff divided by crew rates (6,000 piles at 200 a day is 6 weeks). Every duration,
lead time and crew rate is **assumed** and sits in `basis.SCHEDULE`. The 52 weeks for permits also
assume the land can be permitted for solar, which has not been checked.

- **COD in week 130**, about 2.5 years. Notice to proceed is week 56, after permits and the
  interconnection agreement.
- **The main power transformer sets the date.** With an assumed 104-week lead time, ordered at
  30% design, it arrives in week 114. Site work is finished by week 77, so construction has 43
  weeks of float.
- **What a planner would do with that:** order the transformer even earlier, or start site work
  later to cut the time crews and equipment sit idle.

![Concept schedule as a bar chart by phase, with the critical path outlined](out/schedule.png)

*Computed from assumed durations and crew rates: bars by phase, critical path outlined in black.*

### 12. QA/QC (automated; the run fails if any check fails)

![main.py output in the terminal: the summary, then ten PASS lines for the QA/QC checks](docs/media/qa-checks.gif)

*From the project video: the end of a `python main.py` run, with the ten checks below passing.*

- [x] Cold Voc string ≤ 1,500 V system maximum
- [x] Hot Vmp string ≥ inverter MPPT minimum
- [x] Cold Vmp string ≤ inverter MPPT maximum
- [x] DC/AC ratio within 1.20–1.40
- [x] Worst-case DC voltage drop ≤ 3%
- [x] Trackers drawn in the layout = trackers sized
- [x] Main power transformer ≥ PV + BESS export
- [x] 34.5 kV bus fault current ≤ switchgear interrupting rating
- [x] Tracker ground slope within the north-south and east-west limits (lidar)
- [x] Specific yield within a plausible range for southern Ontario

### 13. Rendered views

`render.py` writes the design into a scene file and runs Blender headless (`render_blender.py`).
Each tracker is rotated to the angle pvlib computes for the stated time, with backtracking. Labels
are drawn after the render from points Blender projects into each image, so a label stays on its
equipment. Tags: **[C]** computed by this repo, **[M]** measured (lidar), **[I]** design input,
**[A]** assumed for the render only. Equipment shapes are illustrative massing, not vendor models.

**R-01 Aerial view from the southwest:** the whole plant with its fence, block, BESS and substation labels. It is the image at the top of this page.

**R-02 Rendered plan:** per-block tracker count, MWdc and earthwork on 1 m lidar contours.

[![R-02 rendered plan](out/renders/R-02.jpg)](out/renders/R-02.jpg)

**R-03 Block road:** 1P tracker rows, row pitch and the inverter skid at eye level.

[![R-03 block road](out/renders/R-03.jpg)](out/renders/R-03.jpg)

**R-04 BESS yard and POI substation:** container count, PCS, MPT loading and POI fault level.

[![R-04 BESS and substation](out/renders/R-04.jpg)](out/renders/R-04.jpg)

**R-05 Tracking on 21 June:** the same rows at four times, with backtracking flagged at low sun.

[![R-05 tracking sequence](out/renders/R-05.jpg)](out/renders/R-05.jpg)

**R-06 Power path:** one string to the grid in seven steps: string, combiner, inverter skid, 34.5 kV collection,
BESS feeder, MPT and the 115 kV line. Cable routes follow the roads; the line route past the fence is illustrative.

[![R-06 power path](out/renders/R-06.jpg)](out/renders/R-06.jpg)

**R-07 Simplified power path:** the same seven steps as a small diagram: one of each piece of equipment in a row, not to scale, with the plant's own numbers. For readers new to solar.

[![R-07 simplified power path](out/renders/R-07.jpg)](out/renders/R-07.jpg)

## Trade study: DC/AC ratio

| DC/AC | MWh/yr | kWh/kWp | Clipping | Fenced ha |
|---|---|---|---|---|
| 1.10 | 36,778 | 1,658 | 0.1% | 41.8 |
| 1.20 | 39,900 | 1,653 | 0.4% | 45.6 |
| **1.30** | **42,773** | **1,639** | **1.3%** | **48.7** |
| 1.40 | 45,277 | 1,614 | 2.8% | 52.6 |
| 1.50 | 47,449 | 1,581 | 4.8% | 55.7 |

![DC/AC trade study: annual energy rises and specific yield falls as DC/AC grows, with clipping from 0.1% to 4.8%](out/dcac_tradeoff.png)

Modelled by [`trade_study.py`](trade_study.py) on the pinned weather file
([`out/dcac_sweep.csv`](out/dcac_sweep.csv)). More DC adds energy but clips more of it and needs
more land. 1.30 sits in the usual 1.20–1.40 range.

### Ground coverage ratio (GCR)

| GCR | MWh/yr | kWh/kWp | Fenced ha |
|---|---|---|---|
| 0.30 | 43,372 | 1,662 | 56.4 |
| **0.35** | **42,773** | **1,639** | **48.7** |
| 0.45 | 41,443 | 1,588 | 38.4 |

Same model, DC/AC held at 1.30 ([`out/gcr_sweep.csv`](out/gcr_sweep.csv)). Tighter rows lose energy to
backtracking but save land. The other scenarios are in the learning guide, [GUIDE.md](GUIDE.md).

## What I learned

- **Temperature sets string length.** Module voltage rises in the cold, so the coldest morning
  sets the maximum string length and the hottest afternoon sets the minimum. With these parts
  only one length works.
- **The weather file matters as much as the model.** Two weather sources with almost the same
  annual sunlight gave 5.9% different energy, because trackers depend on the direct/diffuse split.
- **At a solar plant the grid sets the fault current.** Inverters add only about 1.2× rated current.
  Hand calcs give the magnitudes; ETAP is needed for X/R, bus voltages and arc flash.
- **Long-lead equipment drives the schedule.** With a two-year transformer lead time, the build
  itself isn't the critical path. The transformer order is.
- **Label what is assumed.** Every number here is either from a datasheet, calculated, or marked
  as assumed.

## Known limitations / next steps

- **The land may not qualify for solar.** The site is cropland. Under the Long-Term 2 (LT2) rules of
  Ontario's Independent Electricity System Operator (IESO), new ground-mounted solar projects are
  prohibited in Prime Agricultural Areas as designated in the municipality's Official Plan
  ([IESO presentation, June 2025](https://www.ieso.ca/-/media/Files/IESO/Document-Library/engage/long-term-rfp/lt2-rfp-20250625-presentation.pdf)).
  This parcel's designation has not been checked. Next: ask the county
  ([RFI-13](docs/design_review.md#3-stakeholder-rfi-register)).
- **20 MWac is at unity power factor.** The five 4.0 MVA inverters total 20 MVA, so at the assumed 0.95
  power factor they deliver 19.0 MW. Holding 20 MW of solar plus 10 MW of storage at 0.95 would take
  31.6 MVA, against 30.5 MVA in the load flow. The 33 MVA main transformer would still cover it, at 96%.
  Next: get the required power factor from the utility
  ([RFI-02](docs/design_review.md#3-stakeholder-rfi-register)), then add inverter capacity or reactive
  equipment if it is needed ([calculation](docs/calculations.md#4-load-flow-at-full-export)).
- **The DC feeder rating is for cable in raceway.** Two 500 kcmil aluminum conductors per pole carry
  496 A after derating, against a 418 A design current. The values come from manufacturer documents, not
  the Canadian Electrical Code itself, and the derating factor is from its 1998 edition. Buried-cable
  tables, shared trenches and the combiner fuse have not been checked
  ([basis](docs/calculations.md#2-dc-voltage-drop-worst-case-circuit)).
- **Energy stops at the inverters.** The 42,773 MWh is year 1 output at the inverter AC terminals. It
  leaves out losses in the block transformers, 34.5 kV cable and main transformer, station service,
  night losses and yearly degradation. There is no P90 estimate.
- **BESS energy is counted at the containers.** 40.5 MWh is usable there in year 1. Transformer,
  auxiliary and round-trip losses would leave less at the grid connection (RFI-04).
- **Weather is optimistic for a tracker.** The PVGIS ERA5 year has less diffuse light than
  Meteonorm, and PVsyst on Meteonorm gives 5.9% less energy. Treat 1,639 kWh/kWp as the high end.
  Next: a third weather source (NREL NSRDB).
- The module is bifacial (80% bifaciality), but the Python model is monofacial. PVsyst puts the
  rear-side gain at +4.9%, using assumed albedo and height. Snow loss is a flat 3%, not seasonal.
- The SMA inverter needs its −37 °C cold-climate option (standard range stops at −25 °C), and
  its 4,000 kVA rating at 35 °C is specified at ≤ 1,050 V DC; neither is modelled.
- Rectangular site with a generic yard. A real parcel needs setbacks, wetlands and drainage
  design. Grading covers the trackers only, with assumed vendor slope limits.
- The weather file and PVsyst runs are for the first placeholder point, about 9 km southwest of the
  parcel. PVGIS picks different typical months at the two points: fresh downloads on 2026-11-30
  gave 43,160 MWh there and 43,537 MWh at the parcel, 0.9% apart (computed).
- AC studies are hand calcs: magnitudes only (no X/R ratio, no MV cable impedance, no bus
  voltages), on an assumed grid fault level. Next: confirm the POI fault level with the utility,
  then run load flow, short circuit and arc flash (IEEE 1584) in ETAP. MV conductor ampacity
  isn't done.
- Not designed: site grounding, station service, the main transformer's winding connection and the
  34.5 kV neutral grounding.
- The schedule uses assumed durations and crew rates, with finish-to-start links only. Next: vendor
  lead-time quotes, the utility's interconnection timeline, and a resource-loaded schedule in P6
  or MS Project.
- Code reference to confirm against the current edition: CSA C22.1 (Canadian Electrical Code)
  Section 64, as adopted by the Ontario Electrical Safety Code. The [codes list](docs/design_review.md#4-codes-and-standards-to-confirm)
  names the others; none has been checked clause by clause.

## What this covers (a solar designer's tasks)

| Responsibility | Where it is shown |
|---|---|
| Create conceptual greenfield solar and BESS facilities | Site plan [C-101](out/site_layout_sheet.pdf), layout code [`layout.py`](layout.py), sizing in [`electrical.py`](electrical.py) |
| Review codes, regulations and developer specifications | [Developer spec compliance matrix](docs/design_review.md#1-developer-spec-compliance-matrix): 13 requirements (10 comply, 2 exceptions, 1 open) |
| Complete calculations and electrical analysis | String sizing at −30.6 °C / 70 °C, DC voltage drop, BESS sizing in [`electrical.py`](electrical.py) |
| Prepare quantity takeoffs | [`takeoff.csv`](out/takeoff.csv): 16 items, each traced to a calculation or the layout |
| Package QA/QC and quality checklists | 10 automated checks in [`main.py`](main.py) plus a [manual package checklist](docs/design_review.md#2-package-qa-checklist) |
| Preliminary electrical system modelling | Load flow and short circuit on the [single-line diagram](out/single_line_diagram.png), drafted as sheet [E-001](out/E-001_single_line.pdf) |
| Preliminary production modelling | pvlib model in [`energy.py`](energy.py), rebuilt in [PVsyst](pvsyst/) as an independent check |
| Design and analytical support to the project team | DC/AC [trade study](#trade-study-dcac-ratio), tracker vs fixed tilt, [one-page project sheet](out/project_sheet.pdf) |
| Create and maintain schedules | Critical-path [schedule](out/schedule.png) rebuilt from the takeoff on every run; monthly [energy baseline](out/monthly_energy.png) for later comparison with metered output |
| Stakeholder coordination | [RFI register](docs/design_review.md#3-stakeholder-rfi-register): 14 questions drafted for the county, developer, utility, vendors, geotech and civil subtrade |

## Data sources

| Input | Source |
|---|---|
| PV module | Canadian Solar CS6W-580TB-AG (TOPBiHiKu6), datasheet V2.1, Apr 2025 |
| Inverter | SMA Sunny Central SC 4000 UP-US, datasheet SCXXXXUP-US-DS-en-27 |
| Design temperatures | ASHRAE 2017 Fundamentals, Hamilton Intl (WMO 712630): 50-year low −30.6 °C, mean extreme low −21.7 °C. Both give 25 modules per string |
| Weather (energy model) | PVGIS typical meteorological year (ERA5), pinned in [`out/tmy.csv`](out/tmy.csv) |
| Weather (PVsyst cross-check) | Meteonorm 9.0 synthetic hourly year, generated in PVsyst 8.1.8 |
| Terrain | Natural Resources Canada, CanElevation HRDEM mosaic, 1 m lidar DTM (CGVD2013 heights). Contains information licensed under the Open Government Licence – Canada |

## Repository layout

| Path | What it holds |
|---|---|
| [`basis.py`](basis.py) | Every design input, with its source or an **assumed** tag |
| [`main.py`](main.py) | Runs the whole package and the 10 QA checks, writes `out/` |
| [`electrical.py`](electrical.py), [`energy.py`](energy.py), [`layout.py`](layout.py), [`grading.py`](grading.py), [`schedule.py`](schedule.py) | Sizing and AC studies, pvlib energy model, layout and DXF, lidar grading, critical-path schedule |
| [`trade_study.py`](trade_study.py) | DC/AC and GCR sweeps |
| [`render.py`](render.py), [`render_blender.py`](render_blender.py) | Rendered views: `render.py` writes the scene and adds the labels, `render_blender.py` runs inside Blender |
| [`test_design.py`](test_design.py), [`test_calcs.py`](test_calcs.py) | Tests: headline numbers, QA checks, and the hand calcs |
| [`out/`](out/) | Generated outputs (CSV, PNG, PDF, DXF) plus the DWG sheets, saved from AutoCAD and Civil 3D |
| [`pvsyst/`](pvsyst/) | PVsyst reports, monthly exports and the comparison script |
| [`docs/`](docs/) | [Project report](docs/Solar_BESS_Project_Report.pdf), [worked calcs](docs/calculations.md), [design review](docs/design_review.md), drafting briefs for [E-001](docs/E-001_drafting_brief.md) and [C-102](docs/C-102_grading_brief.md) |
| [`GUIDE.md`](GUIDE.md) | Learning guide: the same design taught step by step |
| [`docs/media/`](docs/media/) | Short silent loops cut from the 88 s project video, used on this page |
