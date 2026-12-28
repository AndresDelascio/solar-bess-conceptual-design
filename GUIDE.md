# Learning Guide: Solar + BESS Conceptual Design

This guide teaches the whole project in 14 lessons. Each lesson has a short concept section,
where to look in the code, a chart to study, an exercise, and a check question with the
answer hidden. Do them in order. Plan about 1–2 hours each; lessons 5 and 10 take longer
because they use AutoCAD and PVsyst.

---

## Part 0: Install the tools

You need **Python 3.13** (3.12 or newer works) and **Git**. Then install the rest in this order:

| # | Tool | Cost | Get it from | Needed for |
|---|---|---|---|---|
| 1 | **VS Code** | Free | https://code.visualstudio.com/download | Reading and running the code |
| 2 | VS Code **Python** extension (by Microsoft) | Free | Inside VS Code: Extensions (Ctrl+Shift+X) → search "Python" | Running and debugging |
| 3 | **Google Earth Pro** (desktop) | Free | https://www.google.com/earth/about/versions/ | Picking and measuring a real parcel |
| 4 | **AutoCAD** 30-day trial | Free trial | https://www.autodesk.com/products/autocad/free-trial | Lesson 5 (layout) |
| 5 | **PVsyst** 30-day trial | Free trial | https://www.pvsyst.com (Download) | Lesson 10 (energy cross-check) |
| 6 | *Optional:* Civil 3D 30-day trial | Free trial | https://www.autodesk.com/products/civil-3d/free-trial | Lesson 14 (grading plan C-102) |
| 7 | *Optional:* DWG TrueView | Free | https://www.autodesk.com/products/dwg/viewers | Viewing the DXF after the AutoCAD trial ends |

> **Trial timing:** AutoCAD and PVsyst start a 30-day clock when you first launch them.
> Install them now, but don't open them until you reach Lessons 5 and 10.

### Set up the project (once)

1. Open VS Code → **File → Open Folder** → choose this project folder.
2. Open a terminal in VS Code (**Terminal → New Terminal**) and run each line:

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```
```powershell
.venv\Scripts\python main.py
```

3. VS Code may ask "Select interpreter". Pick the one that shows `.venv`.
4. Success: the terminal prints the summary and ends with 10 `[PASS]` lines, and `out/` fills with drawings.

**How the code is organized:** one file per topic, run in the order a designer works.

```
basis.py       every input (the only file you normally edit)
electrical.py  string sizing, plant sizing, voltage drop, BESS, AC studies, string chart, single-line diagram
layout.py      site layout -> DXF for AutoCAD (with the A1 sheet C-101) + PNG
energy.py      weather, pvlib simulation, energy charts
grading.py     lidar ground under the layout, tracker slope checks, cut/fill, LandXML for C-102
schedule.py    critical-path schedule, design to COD
main.py        runs everything, takeoff, QA/QC checks, summary sheet
trade_study.py DC/AC and GCR sweeps behind the trade-study tables
render.py      Blender renders R-01 to R-07 (render_blender.py runs inside Blender)
test_*.py      tests: headline numbers, QA checks and the hand calcs
out/           all results (regenerated each run)
```

---

## Lesson 1: The design basis

**Goal:** know what every input means and where it comes from.

**Concept.** Every design starts from a *design basis*: the site, the equipment datasheets,
and the assumptions everyone agrees on. If a number isn't in the design basis, it shouldn't
be in the design. Key module datasheet values, from the Canadian Solar CS6W-580TB-AG datasheet
(V2.1, Apr 2025):

| Symbol | Meaning | Our value |
|---|---|---|
| Pmax | Rated power at STC (1000 W/m², 25 °C cell) | 580 W |
| Voc | Open-circuit voltage: no current flowing (inverter off) | 52.2 V |
| Vmp / Imp | Voltage / current at the maximum power point (normal operation) | 43.1 V / 13.46 A |
| Isc | Short-circuit current | 13.93 A |
| β_Voc | How Voc changes with temperature | −0.25 %/°C |
| γ_Pmp | How power changes with temperature | −0.29 %/°C |

The inverter is an SMA Sunny Central SC 4000 UP-US (MPPT 880–1,325 V, 1,500 V max). The design
temperatures come from the ASHRAE 2017 climate table for Hamilton airport.

**In the code:** [basis.py](basis.py). Read it top to bottom; each block names its source.

**Exercise.** Download a different 580–600 W TOPCon datasheet (Jinko, Trina or LONGi), put its
values in `basis.py`, and run. Does the string length change? Which value moved it?

<details><summary>Check yourself: why is "STC" not what the module sees in the field?</summary>

STC is a lab condition: 1000 W/m² and a 25 °C cell. In the field the cell is usually much
hotter (often 50–70 °C in summer), so power and voltage are lower. That's why we correct for
temperature everywhere.
</details>

---

## Lesson 2: String sizing (the most important electrical calc)

**Goal:** choose how many modules go in series and prove it's safe.

**Concept.** Modules in a string add their voltages. Voltage *rises* in the cold, so the
coldest sunny morning sets the maximum string length. Voltage *falls* in the heat, so the hottest
afternoon sets the minimum length the inverter can still track.

```
Voc(T) = Voc × (1 + β_Voc × (T − 25))
       = 52.2 × (1 + (−0.0025) × (−30.6 − 25)) = 59.46 V per module at −30.6 °C

Max modules = floor(1500 V / 59.46 V) = floor(25.2) = 25
```

−30.6 °C is the ASHRAE 50-year return minimum for Hamilton airport. The mean extreme annual
minimum (−21.7 °C, the usual NEC 690.7 basis) also gives 25 modules, so the choice doesn't change
the design; the 50-year value just adds margin.

Three checks have to pass:
1. Cold Voc × 25 = **1,486 V ≤ 1,500 V** (code and equipment limit; going over can damage equipment)
2. Hot Vmp × 25 = **913 V ≥ 880 V** (below this the inverter can't find the maximum power point)
3. Cold Vmp × 25 = **1,281 V ≤ 1,325 V** (top of the MPPT window)

**In the code:** `string_voltages()` and `string_sizing()` in [electrical.py](electrical.py).

**Look at:** [out/string_window.png](out/string_window.png). The dashed line shows why 26 modules fails.

**Exercise.** In `basis.py` set `T_MIN_C = -15`, run `main.py`, and read the string sizing section. The
longer strings make the site taller than the cached lidar: if the run stops and says so, delete `out/dtm.tif` and rerun.
Then set it back to −30.6.

<details><summary>Answer</summary>

The string grows to **26 modules** (1,725 strings instead of 1,800, so fewer combiners and less
cable). But if a real −30.6 °C morning happens, 26 × 59.46 V = **1,546 V**, which exceeds 1,500 V. That's why
the design low temperature must come from real climate data (ASHRAE extreme minimum), not a guess.
</details>

<details><summary>Check yourself: the minimum and maximum string length are both 25. Is that a problem?</summary>

It means there's no flexibility: the MPPT window is only one module wide. With a different
inverter (lower MPPT minimum) you'd have room to choose.
</details>

---

## Lesson 3: Plant sizing and the DC/AC ratio

**Goal:** understand why we put 26 MW of panels on 20 MW of inverters.

**Concept.** Panels rarely reach nameplate power (heat, sun angle, clouds). Adding extra DC (DC/AC > 1)
keeps the inverters busier all day. On the sunniest hours the inverter caps output at its AC rating.
This is **clipping**, and that energy is lost.

```
Target DC per block = 1.30 × 4,000 kW = 5,200 kW
Strings needed      = 5,200 / 14.5 kW = 358.6 → round up to whole trackers (3 strings each)
                    = 120 trackers = 360 strings = 5,220 kW → DC/AC = 1.305
```

**In the code:** `plant_sizing()` in [electrical.py](electrical.py).

**Look at:** [out/daily_profiles.png](out/daily_profiles.png). The red area is clipped energy on a sunny June day.

**Exercise.** Try `DC_AC_TARGET` = 1.1, 1.2, 1.4, 1.5. Record MWh, kWh/kWp and clipping each time.
At 1.4 and 1.5 the site gets wider than the cached lidar: if the run stops and says so, delete `out/dtm.tif` and rerun.
At 1.1, 1.4 and 1.5 the run also ends with "QA/QC check failed", because the design check allows 1.20 to 1.40
and whole trackers round 1.4 up to 1.403. That is expected: `out/summary.txt` is already written by then.

<details><summary>Answer</summary>

| DC/AC | MWh/yr | kWh/kWp | Clipping |
|---|---|---|---|
| 1.1 | 36,778 | 1,658 | 0.1% |
| 1.2 | 39,900 | 1,653 | 0.4% |
| 1.3 | 42,773 | 1,639 | 1.3% |
| 1.4 | 45,277 | 1,614 | 2.8% |
| 1.5 | 47,449 | 1,581 | 4.8% |

Total energy keeps rising, but each extra panel produces less (kWh/kWp falls). The best ratio
is an *economic* decision: the cost of extra panels vs the value of the extra MWh. 1.25–1.35 is typical.
`python trade_study.py` reruns this sweep and writes `out/dcac_sweep.csv`.
</details>

---

## Lesson 4: The energy model

**Goal:** go from weather data to MWh, and explain every loss.

**Concept.**
- **GHI** = sunlight on flat ground. **DNI** = direct beam from the sun. **DHI** = diffuse light from the sky.
- **POA** (plane of array) = sunlight on the tilted panel. Trackers rotate east to west to keep POA high.
- **TMY** (typical meteorological year) = 12 representative months stitched into one year, used for long-term averages.
- **Backtracking:** at low sun angles, trackers rotate *back* toward flat so rows don't shade each other.
- The model chain: weather → sun position → POA → reflection loss → cell temperature → DC power → system losses → inverter → AC at the inverter terminals.
- The weather file `out/tmy.csv` is committed, so every number in this guide reproduces offline. If you
  delete it, `energy.weather()` downloads the current PVGIS typical year, which covers a newer period and
  gave about 1.8% more energy on 2026-11-30 (43,537 MWh, computed).

**In the code:** [energy.py](energy.py). `simulate()` builds the pvlib model; `loss_steps()` builds the waterfall.

**Look at:**
- [out/loss_waterfall.png](out/loss_waterfall.png). Read it left to right like a PVsyst loss diagram.
- [out/daily_profiles.png](out/daily_profiles.png) (December). The tracker dips at noon because it lies flat while the sun is low in the south.

**Two things I caught while building it:**
1. PVGIS labels each hour of sunlight at its *start*. The model computed sun position at the
   wrong time until the data was shifted 30 minutes to the middle of each hour.
2. PVGIS uses **ERA5 reanalysis** weather in North America, which reads high compared with
   satellite data. Treat 1,639 kWh/kWp as the high end: PVsyst on Meteonorm weather
   gives 1,542 (−5.9%). NSRDB has not been checked.

**Exercise.** Set `FIXED_TILT = 40` and compare the fixed-tilt monthly bars with the 30° result.

<details><summary>Answer</summary>

Annual energy barely changes (37,133 → 37,256 MWh, +0.3%). The steeper panel gains in winter
(low sun) and loses in summer. Around 30–40° is close to optimal at 43° latitude.
</details>

<details><summary>Check yourself: why is "cell temperature" only −2.5% here?</summary>

Ontario is cool for most of the year, so cells run near or below 25 °C much of the time. In
Arizona the same loss would be closer to −6 to −8%.
</details>

---

## Lesson 5: Site layout and AutoCAD

**Goal:** turn sizing numbers into geometry, and work with it in AutoCAD.

**Concept.**
- **GCR** (ground coverage ratio) = panel width ÷ row spacing. Higher GCR uses less land but causes more shading/backtracking.
  `pitch = 2.278 m ÷ 0.35 = 6.51 m`
- Tracker length = 75 modules × (1.134 m + 0.02 m gap) + 1 m motor gap = **87.5 m**
- **Block** = one inverter's worth of trackers: 2 tiers × 60 rows, with the road and inverter skid in the middle (to keep DC cables short).

**In the code:** `build()` in [layout.py](layout.py) places everything and measures cable runs; `to_dxf()` writes the AutoCAD file.

**AutoCAD exercise (start your trial here):**
1. Open `out/site_layout.dxf`. Units are metres.
2. Type `LAYER`: you'll see FENCE, ROADS, PV-TRACKERS, DC-COMBINERS, INVERTER-SKIDS, SUBSTATION, BESS, YARD, TEXT.
3. Click one tracker, right-click → **Select Similar**, then open Properties (`Ctrl+1`). The
   dropdown at the top shows the count: **Polyline (600)**, matching the takeoff. Press `Esc` to clear.
4. Type `DIST` and click two neighbouring tracker centres → about **6.51 m** (the pitch).
5. Type `AREA`, choose Object, click the fence → about **487,000 m²** (48.7 ha).

**Real-parcel exercise (Google Earth Pro):**
1. Find farmland in southern Ontario (Haldimand, Norfolk or Chatham-Kent have existing solar farms).
2. Use the **Ruler → Polygon** tool to outline a parcel and read its perimeter and area.
3. In AutoCAD, draw that parcel outline on a new PARCEL layer, then MOVE/ROTATE the blocks to fit inside it.
4. Put the parcel's centre coordinates into `SITE` in `basis.py`, delete `out/tmy.csv` and `out/dtm.tif`, and rerun.

**Exercise.** Try `TRACKER["gcr"]` = 0.30 and 0.45. A wider layout (0.30) can reach past the cached
lidar: if the run stops and says so, delete `out/dtm.tif` and rerun.

<details><summary>Answer</summary>

| GCR | MWh/yr | Fenced ha |
|---|---|---|
| 0.30 | 43,372 (+1.4%) | 56.4 |
| 0.35 | 42,773 | 48.7 |
| 0.45 | 41,443 (−3.1%) | 38.4 |

Tighter rows lose energy to backtracking but save about 10 ha. Land cost and lease terms usually decide.
`python trade_study.py` reruns this sweep and writes `out/gcr_sweep.csv`.
</details>

**Challenge:** the yard takes a whole block cell (~7 ha) but the substation and BESS need well
under 1 ha. Change `layout.py` so the yard is smaller and the fence shrinks. A real designer would make this fix.

---

## Lesson 6: DC collection, voltage drop and the single-line diagram

**Goal:** size the cable path from module to grid.

**Concept.** Current flowing through a cable loses voltage (and energy) to resistance:

```
VD% = 2 × L × I × R ÷ V × 100      (×2 because current goes out and back)

Feeder:  2 × 0.187 km × 323.0 A × (0.139 ÷ 2) Ω/km ÷ 1,078 V = 0.78%
String:  2 × 0.071 km ×  13.46 A × 4.07 Ω/km ÷ 1,078 V = 0.72%
Total worst case = 1.50%  (limit 3%)
```

Lengths come from the layout (worst-case run), not guesses. The feeder carries 24 strings, so
it needs a much bigger conductor than the string wire: two 500 kcmil cables in parallel per pole, which
halves the resistance.

The **single-line diagram** shows the power path: strings → combiners → inverter (DC to AC, 0.6 kV) →
skid transformer (to 34.5 kV) → collector bus → main power transformer (to 115 kV) → revenue meter →
point of interconnection. Voltage is stepped up because the same power at higher voltage means
lower current, so less cable loss.

**In the code:** `voltage_drop()` and `plot_sld()` in [electrical.py](electrical.py).

**Look at:** [out/single_line_diagram.png](out/single_line_diagram.png).

**Exercise.** In `FEEDER_WIRE`, change three values: `name="350 kcmil Al"`, `ohm_per_km=0.1985` and
`ampacity_a=250`. Run `main.py` and read the voltage drop section.

<details><summary>Answer</summary>

Total voltage drop becomes **1.84%**, well inside the 3% limit, so the QA check still passes. The
ampacity line does not: two 350 kcmil cables carry 2 × 250 A × 0.80 = 400 A, below the 418 A design
current, and the run prints `TOO SMALL`. A cable has to pass both checks. Voltage drop depends on
length; current rating does not. Here the runs are short, so current sets the size
([calculations](docs/calculations.md#2-dc-voltage-drop-worst-case-circuit)).
</details>

<details><summary>Check yourself: where does ETAP fit in?</summary>

ETAP takes the single-line diagram and runs AC studies: load flow, short circuit, protection
coordination and arc flash. This project does the first two by hand instead (Lesson 11).
</details>

---

## Lesson 7: Quantity takeoff

**Goal:** know where every quantity comes from.

**Concept.** The takeoff is the bill of quantities that estimators price and procurement buys
from. Every line must trace back to a calc or a drawing.

| Item | Comes from |
|---|---|
| Modules, strings, trackers | `plant_sizing()` |
| Piles | trackers × 10 (assumed; geotech sets the real number) |
| Combiners, cable lengths, roads, fence | measured from the layout |
| BESS containers, PCS | `bess_sizing()` |

**Look at:** [out/takeoff.csv](out/takeoff.csv) (opens in Excel).

**Exercise.** In Excel, add a unit-cost column using public numbers (search for NREL's annual
"Solar Photovoltaic System and Energy Storage Cost Benchmarks") and total the cost. Label it as a rough estimate.

---

## Lesson 8: Battery storage (BESS)

**Goal:** tell MW from MWh, and size a battery from both.

**Concept.**
- **MW** = how fast the battery charges or discharges (power). **MWh** = how much it holds (energy).
- 10 MW × 4 h = **40 MWh usable**. Not all nameplate energy is usable (depth-of-discharge limits,
  auxiliary loads, degradation reserve), so we assume 90% usable: 40 ÷ 0.9 = 44.4 MWh → **9 containers × 5 MWh**.
- The **PCS** (power conversion system) is the battery's inverter: 10 MW ÷ 2.5 MW = 4 units.
- **AC-coupled** (ours) = the battery has its own inverters and connects on the AC bus. **DC-coupled**
  = it shares the solar inverters and can store energy that would otherwise be clipped.
- Why add storage in Ontario: solar peaks at midday, but demand peaks in the evening. Storage shifts that energy to when it's worth more.

**In the code:** `bess_sizing()` in [electrical.py](electrical.py).

**Exercise.** Set `BESS["hours"] = 2`.

<details><summary>Answer</summary>

20 MWh usable → 20 ÷ 0.9 ÷ 5 = 4.4 → **5 containers**. The PCS count stays at 4, because power didn't change.
</details>

---

## Lesson 9: QA/QC

**Goal:** check your own work before anyone else does.

**Automated (in `main.py`)**: 10 checks, and the run fails loudly if any fail. Note the
*cross-check* type: the tracker count in the drawing must equal the tracker count in the calc.
Two independent paths agreeing is strong evidence both are right.

**Manual checklist (things code can't check):**
- [ ] Datasheet values match the exact revision of the datasheet you cite
- [ ] Design temperatures come from a named source (ASHRAE, Environment Canada)
- [ ] Code references are the current edition (CSA C22.1 Section 64)
- [ ] Drawing counts in AutoCAD match the takeoff
- [ ] Units consistent (m vs ft, kW vs MW, AC vs DC)
- [ ] Setbacks from roads, property lines, wetlands, watercourses (municipal and conservation authority rules)
- [ ] Assumptions labelled as assumptions on every deliverable

**Exercise.** Add one more cross-check to `main.py`: the combiner boxes drawn in the layout
(`len(lay["rects"]["DC-COMBINERS"])`) must equal the strings divided by 24, rounded up.
(Hint: `import math` at the top, then copy the format of the tracker-count check.) Both should be 75.

---

## Lesson 10: PVsyst cross-check (start your trial here)

**Goal:** reproduce the system in the industry-standard tool and explain the difference.

Menu names vary slightly by PVsyst version, so follow them in spirit:

1. **Project design → Grid-connected** → new project. Set the site by coordinates (43.0118, −79.78), the `SITE` point in `basis.py`.
   (My PVsyst runs used the first placeholder point, 42.95, −79.85, about 9 km away.)
   Use PVsyst's built-in Meteonorm weather (a different source from our ERA5, which is the point).
2. **Project settings:** set the lower design temperature for the absolute voltage limit to −30.6 °C, to match `T_MIN_C`.
3. **Orientation:** tracking, horizontal axis, north-south, with backtracking. Pitch 6.51 m, collector width 2.28 m, rotation limits ±60°.
4. **System:** pick a ~580 W TOPCon module from the database (or enter ours), and a ~4 MW central inverter.
   25 modules in series, 1,800 strings, 5 inverters. PVsyst will warn you if string voltages break limits. Compare with Lesson 2.
5. **Detailed losses:** soiling 2%, availability 1%; match the others in `LOSSES` as closely as PVsyst allows.
6. **Simulate** and open the report. Compare specific yield and the loss diagram with [out/loss_waterfall.png](out/loss_waterfall.png).
7. Compare with my result in the README: PVsyst VC0 (Meteonorm, monofacial) 1,542 kWh/kWp vs pvlib (ERA5) 1,639 kWh/kWp (−5.9%), mainly from the direct/diffuse split.

Expect PVsyst to come out lower. Explaining *why* is worth more than matching exactly.

---

## Lesson 11: Load flow and short circuit (the ETAP studies, by hand)

**Goal:** explain the blue and red numbers on the single-line diagram.

**Concept: load flow.** Load flow means how much current each branch carries at full export. Three-phase current is
`I = S ÷ (√3 × V)`, where S is apparent power in MVA and V is line voltage in kV. The answer is in kA.

```
Each PV block:  4.0 MVA (the inverter rating caps it, whatever the DC side makes)
BESS:           4 PCS × 2.5 MW ÷ 0.95 PF = 10.5 MVA
Export:         5 × 4.0 + 10.5 = 30.5 MVA  → MPT loading 30.5 ÷ 33 = 93%

PV feeder at 34.5 kV:  4.0 ÷ (1.732 × 34.5) =    67 A
Same block at 0.6 kV:  4.0 ÷ (1.732 × 0.6)  = 3,849 A   (why we step up the voltage)
Into the MPT, 34.5 kV: 30.5 ÷ (1.732 × 34.5) =  511 A
At the 115 kV POI:     30.5 ÷ (1.732 × 115)  =  153 A
```

**Concept: short circuit, MVA method.** Each element becomes a short-circuit MVA, rating ÷ impedance
in per-unit. Elements in series combine like resistors in parallel. Sources feeding the same bus add.

```
Grid at POI (ASSUMED):        2,000 MVA
MPT:                          33 ÷ 0.08 = 412.5 MVA
Inverters (1.2 × rated):      1.2 × 30.5 = 36.6 MVA

POI bus:      2,000 + 36.6                            = 2,037 MVA → 10.2 kA at 115 kV
34.5 kV bus:  1 ÷ (1/2,000 + 1/412.5) = 342, + 36.6   =   379 MVA →  6.3 kA (breakers 25 kA)
0.6 kV bus:   block transformer 4.0 ÷ 0.06 = 66.7 MVA
              upstream 379 − 4.8 (this block's own inverter is on the LV side, so take it out)
              1 ÷ (1/374 + 1/66.7) = 56.6, + 4.8 own   =  61.4 MVA → 59 kA at 0.6 kV
```

Notice that the transformer impedance does most of the work. It chokes 2,000 MVA of grid down to about 340 MVA.

**In the code:** `ac_studies()` and `plot_sld()` in [electrical.py](electrical.py). The inputs are `basis.GRID`, and every one of them is assumed.

**Look at:** [out/single_line_diagram.png](out/single_line_diagram.png). Blue is load flow, red is fault current.

**Exercise 1.** Set `GRID["sc_mva"] = 5000` (a much stronger grid) and run.

<details><summary>Answer</summary>

POI fault rises from 10.2 to **25.3 kA**, but the 34.5 kV bus only goes from 6.3 to **7.0 kA** and the
0.6 kV bus barely moves (59.9 kA). The MPT impedance limits what reaches the plant. The 115 kV
breakers are the utility's concern; the plant's 25 kA MV switchgear is still fine.
</details>

**Exercise 2.** Set `BESS["mw"] = 15` and run.

<details><summary>Answer</summary>

Export becomes 20 + 6 × 2.5 ÷ 0.95 = 35.8 MVA, which loads the 33 MVA MPT to **108.5%**. The QA check
"MPT ≥ PV + BESS export" **fails** and the run stops. Fixes: a bigger MPT (e.g. 40 MVA), or a plant
controller that caps total export at the interconnection limit.
</details>

<details><summary>Check yourself: why do inverters add only 1.2× rated current to a fault?</summary>

A generator's spinning magnetic field pushes 5–10× rated current into a fault. An inverter is power
electronics, and its controls limit current to protect its own switches, to about 1.1–1.2×. So at a solar
plant **the grid sets the fault current**, and a weak grid can make faults hard to detect.
</details>

---

## Lesson 12: The drawing sheet C-101 (AutoCAD / Civil 3D)

**Goal:** know how a plotted construction-style sheet is built, and say it the way a drafter would.

**Concept.**
- **Model space** is the site at 1:1, in metres. Every tracker, road and fence is drawn at true size on a named layer.
- **Paper space** is the sheet: ISO A1, 841 × 594 mm. A **viewport** is a window cut into the
  sheet that shows model space at a set scale.
- **Scale 1:1500** means 1 mm on paper = 1.5 m on site. The 821 m fence is 547 mm on paper. The viewport is
  631 × 574 mm (the sheet minus border and the 180 mm title strip), so the site fits.
- The **title strip** holds the sheet number, revision, scale, date, the revision block, general notes, the legend, a north
  arrow and a scale bar. The legend swatches are drawn on each layer, so they plot in that layer's colour.
- **Layers** carry colour and plot settings. The VIEWPORT layer is set to *no plot*, so the frame shows
  on screen but not on paper. The DIMENSIONS layer is created empty because the dimensions
  are added in Civil 3D.
- **The workflow:** Python writes the DXF. Civil 3D opens it and adds dimensions (fence 821 × 593.3 m,
  row pitch 6.5 m, setback 15 m). It saves the DWG and plots to PDF with a saved page setup (DWG to PDF, A1, 1:1).
  Rerunning `main.py` overwrites the DXF, but the dimensions live only in the DWG.

**In the code:** `SHEET`, `to_dxf()` and `_sheet()` in [layout.py](layout.py).

**Look at:** [out/site_layout_sheet.pdf](out/site_layout_sheet.pdf). Open [out/site_layout.dwg](out/site_layout.dwg)
in Civil 3D and click the **C-101 SITE PLAN** tab.

**Exercise.** Say the site grew to 1,200 m east-west. Does it still fit at 1:1500? If not, what standard scale?

<details><summary>Answer</summary>

1,200 m ÷ 1.5 = 800 mm, wider than the 631 mm viewport, so no. You need at least 1,200 ÷ 0.631 =
1:1,902, so go to the next standard scale, **1:2000** (600 mm). Change `SHEET["scale"]` and the viewport,
scale bar and title block all update.
</details>

<details><summary>Check yourself: why draw in model space at 1:1 instead of drawing at sheet size?</summary>

So every measurement taken off the drawing is real (a 6 m road measures 6 m), and the same model can
go on several sheets at different scales: an overall plan at 1:1500 and a detail at 1:200.
</details>

---

## Lesson 13: The concept schedule (critical path)

**Goal:** explain what sets the COD date and what a planner would do about it.

**Concept.**
- **The network.** Each activity has a duration and predecessors. Finish-to-start means it starts when they finish.
  A **negative lag** lets work overlap, as when piling starts once half the roads are in.
- **Forward pass:** early start = the latest predecessor finish + lag. Early finish = early start + duration.
- **Backward pass:** from the end date, work back to each activity's latest allowed finish.
- **Total float** = late finish − early finish. **Float 0 = critical path.** A one-week delay there moves COD one week.
- **Build durations come from the takeoff:** 6,000 piles ÷ 200 a day ÷ 5 days = **6 weeks**. A bigger
  plant automatically gets a longer build.

**The result:** COD in **week 130** (about 2.5 years).

| | Weeks | Float |
|---|---|---|
| Concept → 30% design | 0 → 10 | 0 |
| **MPT order to delivery** (assumed 104-week lead) | 10 → 114 | 0 |
| MPT set, dress, test → commissioning → COD | 114 → 130 | 0 |
| Permits, interconnection → notice to proceed | 4 → 56 | 43 |
| Site build (roads → piles → trackers → modules → DC cable) | 56 → 77 | 43 |

Construction is done in week 77 and has 43 weeks of float before commissioning starts in week 120. Also note that 60% design starts
in week 14, not 10, because pile design waits for the geotech results.

**In the code:** `activities()` (the network), `cpm()` (forward and backward pass) and `plot()` in
[schedule.py](schedule.py). `python schedule.py` runs a 3-activity self-check of the CPM math. Inputs
are in `basis.SCHEDULE`, and all of them are assumed.

**Look at:** [out/schedule.png](out/schedule.png) (critical bars outlined in black) and [out/schedule.csv](out/schedule.csv).

**Exercise.** Set `SCHEDULE["weeks"]["mpt_lead"] = 52` and run. What is the new COD and critical path?
Then work out, without running, the lead time at which the transformer stops being critical.

<details><summary>Answer</summary>

COD moves to **week 87**, and the critical path flips to concept → interconnection agreement → permits →
notice to proceed → roads → piles → trackers → modules → DC cabling → commissioning.

The crossover: commissioning starts at the later of the site build finishing (week 77) and the MPT being
set (10 + lead + 6). They tie at **lead = 61 weeks**. Any longer and the transformer drives COD.
</details>

<details><summary>Check yourself: why order the transformer at 30% design, not at IFC?</summary>

Its lead time is longer than everything else, and its specification (MVA, voltages, impedance) is fixed at
30%. Waiting for IFC would add 22 weeks to COD. The risk is that a late change, such as a bigger BESS
(Lesson 11, Exercise 2), changes the rating after the order is placed.
</details>

---

## Lesson 14: The grading plan C-102 (Civil 3D surfaces and volumes)

**Goal:** read a cut/fill sheet, and explain how its volumes are checked.

**Concept.**
- A **surface** is a TIN: ground points joined into triangles. **EG** (existing ground) comes from the
  NRCan 1 m lidar. **FG** (finished ground) is EG with the 72 graded tracker corridors cut down or filled up
  to each tracker's straight line.
- A **TIN volume surface** is FG minus EG at every point. Below zero is **cut** (red) and above zero is
  **fill** (blue). A band of ±0.05 m is hidden so that small differences don't show up as noise.
- Its volume is the space between the two surfaces, worked out from the triangles. `grading.py` instead adds up
  the excess along each tracker. Same ground, two separate calculations, and they agree:
  **816 m³ cut and 855 m³ fill** in both. FG comes from `grading.py`, so this checks the volume sums
  and the export to Civil 3D, not the grading design itself.
- **Bank volume** is soil as it lies in the ground. Dug soil swells (roughly 10-30%), and fill compacts. Those
  factors are not applied at concept stage (note 4 on the sheet).
- The site layout is an **XREF** (external reference) of the C-101 drawing. If C-101 changes, C-102 picks the
  change up, and nothing is drawn twice.

**In the code:** `export_landxml()` in [grading.py](grading.py) writes the two surfaces to
`out/c102_surfaces.xml`. The sheet itself was drawn in Civil 3D to [docs/C-102_grading_brief.md](docs/C-102_grading_brief.md).

**Look at:** [out/C-102_grading.pdf](out/C-102_grading.pdf). Open [out/C-102_grading.dwg](out/C-102_grading.dwg)
in Civil 3D, click the **C-102 GRADING PLAN** tab, then Prospector > Surfaces > VOL EG-FG > Properties > Statistics.

**Exercise.** Cut and fill are within 5% of each other. Why? And if the earthworks contractor applies a 20% swell
to the cut and a 10% shrink to the fill, is the site still close to balanced?

<details><summary>Answer</summary>

Each corridor is graded to its own best-fit line, and a least-squares line has roughly as much ground above it as below,
so cut on the high side feeds fill on the low side.

Hauled cut: 816 × 1.20 = 979 m³ loose. Fill needed: 855 / 0.90 = 950 m³ of loose soil to end up with 855 m³
compacted. So about 29 m³ is spare. It still balances, and nothing has to be imported.
</details>

<details><summary>Check yourself: why show only the 72 graded corridors and not all 600 trackers?</summary>

The other 528 trackers each need less than 10 m³ to fix, and pile embedment and disking take that up. Drawing
them would cover the sheet with grading that no one would build. The threshold is `GRADING["minor_m3"]` in
[basis.py](basis.py).
</details>
