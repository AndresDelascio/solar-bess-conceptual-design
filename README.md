# Conceptual Design: 20 MWac Solar + 10 MW / 40 MWh BESS, Southern Ontario

A concept-stage design package for a utility-scale solar farm with battery storage, done the way
a solar designer would: design basis, electrical calculations, site layout, an AutoCAD/Civil 3D
drawing sheet, electrical studies, an energy model cross-checked in PVsyst, a quantity takeoff and
automated QA/QC.

**Design software:** **AutoCAD** (single-line diagram sheet E-001), **Civil 3D** (site plan C-101, grading plan C-102 on lidar surfaces)
and **PVsyst** (energy model cross-check), with Python (pvlib, ezdxf) for the calculations.

![Sheet C-101 conceptual site plan](out/site_layout_sheet.png)

*Sheet C-101, A1 at 1:1500. The geometry, title block, legend and notes are drawn by
[`layout.py`](layout.py). The DXF was then opened in Civil 3D (trial), dimensioned, saved as
[`site_layout.dwg`](out/site_layout.dwg) and plotted to [`site_layout_sheet.pdf`](out/site_layout_sheet.pdf).*

> **Conceptual only.** Equipment values come from real manufacturer datasheets (see
> [Data sources](#data-sources)). The parcel is a concept site on real farmland near Cayuga, with the
> ground from NRCan lidar; it has no survey, title or setbacks. Every assumption lives in
> [`basis.py`](basis.py), and changing it recalculates everything.

## Synopsis

- **The plant:** 20.0 MWac / 26.10 MWdc of single-axis trackers (45,000 bifacial modules, 5 inverter
  blocks) plus a 10 MW / 40 MWh battery, connected at 115 kV. Fenced area 48.7 ha.
- **The design:** one Python run sizes the strings and plant, draws the layout, checks DC voltage
  drop, runs load flow and short-circuit hand calcs, models a typical year of energy, writes the
  takeoff and a concept schedule, and fails if any of 10 QA/QC checks fails.
- **The ground:** every tracker is checked against 1 m lidar terrain. The steepest is 3.5% along the
  tracker and 6.7% across rows; tracker grading is 1,109 m³ cut and 1,237 m³ fill.
- **The drawings:** three A1 sheets. C-101 site plan: the layout comes out as a DXF and is finished in
  Civil 3D (dimensions, DWG, PDF plot). C-102 grading plan: lidar surfaces and a TIN volume surface in
  Civil 3D, whose 816 m³ cut / 855 m³ fill matches the Python check. E-001 single-line diagram: drafted in AutoCAD with attributed
  blocks, load flow and fault current tags.
- **The check:** the same plant rebuilt in PVsyst gives 5.9% less energy (monofacial) and 1.3% less
  (bifacial). The gap is explained by the weather data, not the model.
- **The result:** 42,782 MWh/yr, 1,639 kWh/kWp, 24.4% capacity factor, worst-case DC voltage drop 2.28%.

## Solar designer tasks, and where each one is

| Task | What's here | File |
|---|---|---|
| Conceptual site layout (solar + BESS) | 5 blocks, 600 trackers, roads, fence, substation / BESS / laydown yard | [`layout.py`](layout.py), [`site_layout.dxf`](out/site_layout.dxf) |
| Drafting in AutoCAD / Civil 3D | A1 sheet C-101: title block, 1:1500 viewport, legend, notes, dimensions, plotted PDF | [`site_layout.dwg`](out/site_layout.dwg), [`site_layout_sheet.pdf`](out/site_layout_sheet.pdf) |
| Code and spec review | Datasheet values, ASHRAE design temperatures, 1,500 V system limit, 125% Isc design current, CSA C22.1 Section 64 noted for review | [`basis.py`](basis.py) |
| Terrain and grading check | Every tracker against NRCan 1 m lidar: N-S and E-W slope, cut and fill per tracker, slope map, Civil 3D surfaces (LandXML) | [`grading.py`](grading.py), [`grading_slope_map.png`](out/grading_slope_map.png) |
| Grading plan sheet | A1 sheet C-102 in Civil 3D: existing-ground contours, TIN volume surface (cut/fill), volume table checked against the Python numbers | [`C-102_grading.dwg`](out/C-102_grading.dwg), [`C-102_grading.pdf`](out/C-102_grading.pdf) |
| Calculations and electrical analysis | String sizing, plant sizing, DC voltage drop, BESS sizing | [`electrical.py`](electrical.py) |
| Preliminary electrical system modelling (the ETAP studies) | Single-line diagram with load flow and short circuit, as hand calcs | [`single_line_diagram.png`](out/single_line_diagram.png) |
| Single-line diagram sheet | A1 sheet E-001 in AutoCAD: every device a block with its ratings as attributes, discipline layers, load flow and fault tags, plotted PDF | [`E-001_single_line.dwg`](out/E-001_single_line.dwg), [`E-001_single_line.pdf`](out/E-001_single_line.pdf) |
| Preliminary production modelling | pvlib energy model, loss waterfall, tracker vs fixed, PVsyst cross-check | [`energy.py`](energy.py), [`pvsyst/`](pvsyst/) |
| Quantity takeoff | 16 line items, each traced to a calc or the layout | [`takeoff.csv`](out/takeoff.csv) |
| Schedules | Concept schedule from design to COD, with critical path; build durations from the takeoff | [`schedule.py`](schedule.py), [`schedule.png`](out/schedule.png) |
| Package QA/QC with checklists | 10 automated checks; the run fails if one fails | [`main.py`](main.py), [`summary.txt`](out/summary.txt) |
| One-page project summary | All results on one sheet | [`project_sheet.pdf`](out/project_sheet.pdf) |

## Software used

| Software | Licence | Used for |
|---|---|---|
| Python 3 with pvlib, ezdxf, matplotlib | Open source | All calculations, the energy model, the DXF drawing and every chart |
| AutoCAD 2027 | Trial | Sheet E-001 single-line diagram: device blocks with attributes, discipline layers, 1:1 viewport, A1 PDF plot |
| Civil 3D | Trial | Sheet C-101 site plan: opened the generated DXF, added dimensions, saved the DWG, set up the page and plotted the A1 PDF. Sheet C-102 grading plan: LandXML surfaces, TIN volume surface, cut/fill banding, volume table, A1 PDF |
| PVsyst 8.1.8 | Trial | Energy cross-check with Meteonorm 9.0 weather, monofacial and bifacial runs |
| PVGIS (EU JRC) | Free web service | Typical-year weather for the Python energy model |
| ETAP | **Not used** | Its two concept-stage studies (load flow, short circuit) are done by hand in [`electrical.py`](electrical.py); [what ETAP would add](#7-electrical-studies-the-etap-scope) is listed |
| Git and GitHub | Free | Version control |

How it was made: human-led engineering with AI-assisted implementation (Claude Code) and manual
verification. The QA/QC run and the PVsyst model are the two independent checks on the numbers.

## Results

| | |
|---|---|
| Plant | 20.0 MWac / 26.10 MWdc (DC/AC 1.30), 5 blocks × 4.0 MVA central inverters |
| Strings | 25 × 580 W modules, 1,800 strings, 45,000 modules |
| Racking | 600 single-axis trackers (1P, 75 modules), GCR 0.35, 6.51 m row pitch |
| Annual energy | 42,782 MWh, 1,639 kWh/kWp, 24.4% AC capacity factor (PVsyst: 40,248 to 42,223 MWh) |
| Tracker vs fixed 30° | +15.2% annual energy |
| DC voltage drop | 2.28% worst-case circuit (0.72% string + 1.56% feeder) |
| Load flow | 30.5 MVA export, main power transformer 93% loaded |
| Fault current | 10.2 kA at the 115 kV POI, 6.3 kA on the 34.5 kV bus (grid strength **assumed**) |
| Land | 48.7 ha (120 acres) fenced |
| Terrain | Ground 188.3 to 196.1 m (lidar). Steepest tracker 3.5% N-S, 6.7% E-W. Grading 1,109 m³ cut / 1,237 m³ fill, 72 of 600 trackers |
| BESS | 9 × 5 MWh containers, 4 × 2.5 MW PCS, 4 × 2.75 MVA transformers, AC-coupled at 34.5 kV |

![Project sheet](out/project_sheet.png)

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

![String window](out/string_window.png)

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
[`site_layout_sheet.pdf`](out/site_layout_sheet.pdf), shown at the top. Rerunning `main.py`
rewrites the DXF; the dimensions live only in the DWG.

### 5. Terrain check on real ground
[`grading.py`](grading.py) downloads the NRCan 1 m lidar terrain model (HRDEM, bare earth) for the
fence plus a 100 m buffer and checks every tracker against it. Inside the fence the ground runs
from 188.3 to 196.1 m.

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

![Ground slope with the trackers that need grading](out/grading_slope_map.png)

The run also writes `out/c102_surfaces.xml`, a LandXML file with two TIN surfaces for Civil 3D:
existing ground (EG) and the graded trackers (FG), which differ only in those 72 corridors.

Those surfaces are drawn as A1 sheet C-102 in Civil 3D, to the spec in
[`docs/C-102_grading_brief.md`](docs/C-102_grading_brief.md). The site layout is an XREF of C-101,
EG shows 0.25 m / 1.0 m contours, and a TIN volume surface between EG and FG shows cut in red and fill
in blue. Civil 3D computes the volumes on its own, from the triangles: **816 m³ cut and 855 m³ fill,
the same as `grading.py`** (816 / 855) for the 72 graded corridors.

![Sheet C-102 conceptual grading plan](out/C-102_grading.png)

*Sheet C-102, A1 at 1:1500. Saved as [`C-102_grading.dwg`](out/C-102_grading.dwg) and plotted to
[`C-102_grading.pdf`](out/C-102_grading.pdf).*

### 6. DC voltage drop
String and feeder lengths come from the layout, not a guess. The worst-case circuit drops 0.72%
over 71 m of 10 AWG Cu string wire and 1.56% over 187 m of 500 kcmil Al feeder: 2.28% total,
under the 3% limit.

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
- **Assumed inputs:** the utility fault level (2,000 MVA) and transformer impedances are typical
  values in `basis.GRID`, to be replaced by the utility's numbers and transformer test reports.
- **What ETAP would add:** X/R ratios and asymmetrical current, bus voltages and losses, MV cable
  impedance, protection coordination and arc flash (IEEE 1584).

![Single-line diagram](out/single_line_diagram.png)

The same diagram is drawn as A1 sheet E-001 in AutoCAD, to the spec in
[`docs/E-001_drafting_brief.md`](docs/E-001_drafting_brief.md). Each device is a block with its ratings
stored as attributes, on E- and G- discipline layers, with the C-101 title block.

![Sheet E-001 single-line diagram](out/E-001_single_line.png)

*Sheet E-001, A1, NTS. Drafted in AutoCAD and checked against the drafting brief. Saved as [`E-001_single_line.dwg`](out/E-001_single_line.dwg)
and plotted to [`E-001_single_line.pdf`](out/E-001_single_line.pdf).*

### 8. Energy model
pvlib on a PVGIS typical year, with backtracking trackers and PVWatts-style losses.

![Loss waterfall](out/loss_waterfall.png)

![Daily profiles](out/daily_profiles.png)

Trackers win in summer, but **fixed tilt wins on sunny winter days**. At noon in December a
tracker lies flat while a 30° fixed panel faces the low sun. DC/AC 1.30 clips about 1.3% of
energy in exchange for much more output in the morning and evening.

### 9. Energy cross-check in PVsyst
The same plant rebuilt in PVsyst 8.1.8 (trial licence) on Meteonorm 9.0 weather: same module,
inverter, 25 × 1,800 strings, tracker geometry (GCR 0.35, ±60°, backtracking) and losses. Full
reports: [`VC0_report.pdf`](pvsyst/VC0_report.pdf), [`VC1_report.pdf`](pvsyst/VC1_report.pdf).
Chart: [`pvsyst/compare.py`](pvsyst/compare.py).

| | MWh/yr | kWh/kWp | vs Python |
|---|---|---|---|
| Python (pvlib, PVGIS ERA5, monofacial) | 42,782 | 1,639 | |
| PVsyst VC0 (Meteonorm, monofacial, like-for-like) | 40,248 | 1,542 | −5.9% |
| PVsyst VC1 (Meteonorm, bifacial 80%) | 42,223 | 1,618 | −1.3% |

- **Why the monofacial runs differ.** Annual sunlight is almost the same (GHI 1,425 vs 1,409 kWh/m²,
  1.1% apart). The split is not: diffuse light is 36% of GHI in PVGIS and 45% in Meteonorm. More
  direct beam means more for a tracker to follow, so plane-of-array irradiance is 1,965 vs
  1,848 kWh/m² (+6.3%), about the whole gap. pvlib here uses the Hay-Davies sky model and PVsyst
  uses Perez; that difference was not separated out.
- **Bifacial gain.** The rear side adds 4.9% (VC1 vs VC0). This rests on PVsyst defaults, all
  **assumed**: ground albedo 0.20 all year, axis height 2.1 m, rear mismatch 10%, rear structure
  shading 5%. Snow cover in winter raises albedo, so the real gain is likely higher.
- **How inputs were mapped.** Module: PVsyst database file CS6W-580T, with STC values identical
  to the CS6W-580TB-AG datasheet; for VC1 a copy has the bifacial flag set at 0.80. Losses: soiling
  2% and snow 3% entered as 4.94% constant soiling, wiring 2% at STC, mismatch 1%, LID 1%, module
  quality (nameplate) 0.5%, unavailability 1%, free-mounted thermal model (Uc 29 W/m²K). PVsyst
  calculates tracker shading itself, so the flat 1% shading wasn't entered. It has no field for
  the 0.5% connections loss.

![PVsyst cross-check](out/pvsyst_crosscheck.png)

### 10. Quantity takeoff
[`takeoff.csv`](out/takeoff.csv) lists 16 items for estimating and procurement: 45,000 modules,
600 trackers, 6,000 piles (10 per tracker, **assumed**), 75 combiner boxes, 5 inverter skids,
139.3 km of string wire, 15.3 km of DC feeder, 3.4 circuit-km of 34.5 kV cable, the main power
transformer, 5.4 km of road, 2.8 km of fence, the BESS equipment and the tracker grading. Each line traces to a
calculation or the layout.

### 11. Concept schedule
[`schedule.py`](schedule.py) builds a critical-path schedule of 23 activities and 2 milestones from the start of concept
design to commercial operation (COD), written to [`schedule.csv`](out/schedule.csv). Build durations
come from the takeoff divided by crew rates (6,000 piles at 200 a day is 6 weeks). Every duration,
lead time and crew rate is **assumed** and sits in `basis.SCHEDULE`.

- **COD in week 130**, about 2.5 years. Notice to proceed is week 56, after permits and the
  interconnection agreement.
- **The main power transformer sets the date.** With an assumed 104-week lead time, ordered at
  30% design, it arrives in week 114. Site work is finished by week 77, so construction has 43
  weeks of float.
- **What a planner would do with that:** order the transformer even earlier, or start site work
  later to cut the time crews and equipment sit idle.

![Concept schedule](out/schedule.png)

### 12. QA/QC (automated; the run fails if any check fails)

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

## Trade study: DC/AC ratio

| DC/AC | MWh/yr | kWh/kWp | Clipping | Fenced ha |
|---|---|---|---|---|
| 1.10 | 36,787 | 1,658 | 0.1% | 41.8 |
| 1.20 | 39,909 | 1,653 | 0.4% | 45.6 |
| **1.30** | **42,782** | **1,639** | **1.3%** | **48.7** |
| 1.40 | 45,285 | 1,614 | 2.8% | 52.6 |
| 1.50 | 47,458 | 1,581 | 4.8% | 55.7 |

More DC adds energy but clips more of it and needs more land. 1.30 sits in the usual 1.20–1.40
range. The other scenarios are in the learning guide, [GUIDE.md](GUIDE.md).

## What I learned

- **Temperature sets string length.** Module voltage rises in the cold, so the coldest morning
  sets the maximum string length and the hottest afternoon sets the minimum. With these parts
  only one length works.
- **Overbuilding DC is a trade, not a mistake.** At DC/AC 1.30 the inverters clip 1.3% of the
  energy, but the plant makes much more in the mornings and evenings.
- **The weather file matters as much as the model.** Two weather sources with almost the same
  annual sunlight gave 5.9% different energy, because trackers depend on the direct/diffuse split.
- **A drawing is a deliverable, not a picture.** Layers, a title block, a scaled viewport,
  dimensions and a page setup are what make a layout something another person can plot and check.
- **At a solar plant the grid sets the fault current.** Inverters add only about 1.2× rated current.
  Hand calcs give the magnitudes; ETAP is needed for X/R, bus voltages and arc flash.
- **Usable is not nameplate.** 40 MWh usable at 90% needs 45 MWh of containers.
- **Long-lead equipment drives the schedule.** With a two-year transformer lead time, the build
  itself isn't the critical path. The transformer order is.
- **QA/QC works best when it can fail.** Writing the checks into the run means a bad change stops
  the package instead of slipping through.
- **Label what is assumed.** Every number here is either from a datasheet, calculated, or marked
  as assumed.

## Known limitations / next steps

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
  parcel. That is inside one PVGIS ERA5 cell (about 30 km), so the energy doesn't change.
- AC studies are hand calcs: magnitudes only (no X/R ratio, no MV cable impedance, no bus
  voltages), on an assumed grid fault level. Next: confirm the POI fault level with the utility,
  then run load flow, short circuit and arc flash (IEEE 1584) in ETAP. MV conductor ampacity
  isn't done.
- The schedule uses assumed durations and crew rates, with finish-to-start links only. Next: vendor
  lead-time quotes, the utility's interconnection timeline, and a resource-loaded schedule in P6
  or MS Project.
- Code reference to confirm against the current edition: CSA C22.1 (Canadian Electrical Code)
  Section 64, as adopted by the Ontario Electrical Safety Code.

## Data sources

| Input | Source |
|---|---|
| PV module | Canadian Solar CS6W-580TB-AG (TOPBiHiKu6), datasheet V2.1, Apr 2025 |
| Inverter | SMA Sunny Central SC 4000 UP-US, datasheet SCXXXXUP-US-DS-en-27 |
| Design temperatures | ASHRAE 2017 Fundamentals, Hamilton Intl (WMO 712630): 50-year low −30.6 °C, mean extreme low −21.7 °C. Both give 25 modules per string |
| Weather (energy model) | PVGIS typical meteorological year (ERA5) |
| Weather (PVsyst cross-check) | Meteonorm 9.0 synthetic hourly year, generated in PVsyst 8.1.8 |
| Terrain | Natural Resources Canada, CanElevation HRDEM mosaic, 1 m lidar DTM (CGVD2013 heights). Contains information licensed under the Open Government Licence – Canada |

## Run it (Windows)

1. Install Python 3.11 or newer, then open PowerShell in this folder.
2. Create a virtual environment and install the three packages:
   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
3. Run the whole package. It rewrites everything in `out/` and prints the QA/QC result:
   ```powershell
   .venv\Scripts\python main.py
   ```
4. Optional: redraw the PVsyst cross-check chart:
   ```powershell
   .venv\Scripts\python pvsyst\compare.py
   ```

The first run downloads typical-year weather from PVGIS and the lidar terrain from NRCan, and
caches them in `out/tmy.csv` and `out/dtm.tif`. To use your own parcel, change `SITE` in `basis.py`
and delete both files. `.venv\Scripts\python grading.py` runs the grading self-checks on synthetic
ground. Open `out/site_layout.dxf`
in AutoCAD or Civil 3D and click the **C-101 SITE PLAN** layout tab to see the sheet. Sheet E-001 is
**out/E-001_single_line.dwg** (layout tab **E-001 SINGLE-LINE**); it is drawn by hand, so `main.py` does not rewrite it. Sheet C-102 is **out/C-102_grading.dwg** (layout tab
**C-102 GRADING PLAN**), also drawn by hand from `out/c102_surfaces.xml`.
