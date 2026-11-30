# E-001 Drafting Brief: Conceptual Single-Line Diagram

This brief is for drafting sheet E-001 by hand in AutoCAD. It turns the Python single-line diagram
([`out/single_line_diagram.png`](../out/single_line_diagram.png)) into a proper drawing: blocks with
attributes, discipline layers, and the same title block as sheet C-101.

All values below come from [`basis.py`](../basis.py) and [`out/summary.txt`](../out/summary.txt).
Values marked **ASSUMED** are typical figures that a utility study or vendor data would replace.

**Done when:**
1. `out/E-001_single_line.dwg` and `out/E-001_single_line.pdf` exist.
2. Every device in the schedule below is on the sheet as a block with its ratings stored as attributes.
3. Every number on the sheet matches this brief.
4. The sheet plots on A1 with the C-101 title block, and the text reads at that size.

## 1. Before you start
- Check that your AutoCAD or Civil 3D trial is still active.
- Open [`out/site_layout.dwg`](../out/site_layout.dwg) and look at the **C-101 SITE PLAN** layout tab. E-001 reuses that border and title block.
- Keep the Python SLD open beside you. E-001 should match it device for device, so the review is a one-to-one check.

## 2. Sheet setup
| Item | Value |
|---|---|
| Sheet | E-001, Rev A |
| Title | CONCEPTUAL SINGLE-LINE DIAGRAM |
| Paper | ISO A1 landscape, 841 x 594 mm, the same as C-101 |
| Scale | NTS. An SLD shows connections, not distances. |
| Drawing units | Millimetres. Draw in model space and show it through a 1:1 viewport on the layout tab. |
| Text heights on paper | 2.5 mm general, 1.8 mm cell labels, 3.5 mm notes heading, 5 mm sheet number (same as C-101) |
| Stamp | CONCEPTUAL - NOT FOR CONSTRUCTION |
| Revision row | A, date drawn, ISSUED FOR REVIEW (CONCEPT) |

To copy the title block from C-101: on the C-101 layout tab, select the border and title strip, `COPYCLIP`, then `PASTEORIG` on the E-001 layout tab. C-101 keeps it on layer `SHEET`, so move it to `G-TTLB`. Delete the C-101 legend, notes, north arrow and scale bar, then edit the sheet number, title, scale and date.

## 3. Layers
These use the usual `E-` (electrical) and `G-` (general) discipline prefixes.

| Layer | Colour | Contents |
|---|---|---|
| `E-EQPM` | 7 white | Equipment blocks: transformers, inverters, breakers, combiners, BESS, meter |
| `E-WIRE` | 7 white | Single-line connections |
| `E-BUS` | 7 white, 0.70 mm lineweight | 34.5 kV collector bus |
| `E-ANNO` | 7 white (prints black) | Device tags and ratings (block attributes) |
| `E-ANNO-FLOW` | 5 blue | Load-flow results (MVA, A) |
| `E-ANNO-FAULT` | 1 red | Short-circuit results (kA) |
| `G-ANNO` | 7 white | Notes, legend, the dashed "typical PV block" boundary |
| `G-TTLB` | 7 white | Border and title block (pasted from C-101) |
| `G-VPRT` | 8 grey, set to no plot | Viewport frame |

## 4. Blocks to make
Make each symbol once with `BLOCK`, adding its attributes with `ATTDEF` first. Then `INSERT` it and
type the values. Use `BATTMAN` to fix attribute order, and `ATTEDIT` to change a value later.

| Block name | Symbol | Attributes (tag: example value) |
|---|---|---|
| `PV-ARRAY` | Rectangle with the PV symbol | `STRINGS`: 360 per block, `MODULES`: 25 x 580 W |
| `DC-CMB` | Rectangle | `QTY`: 15 per block, `INPUTS`: 24 strings max |
| `INV` | Rectangle with DC to AC symbol | `TAG`: INV-1, `MVA`: 4.0, `VDC`: 1500 V, `VAC`: 0.6 kV |
| `XFMR-2W` | Two overlapping circles | `TAG`, `MVA`, `KV`: 0.6/34.5, `Z`: 6% |
| `CB-52` | Square (IEEE device 52, AC circuit breaker) | `TAG`: 52-F1, `KV`: 34.5, `KA`: 25 |
| `BESS` | Rectangle with the battery symbol | `QTY`: 9 x 5 MWh, `MWH`: 40 usable / 45 nameplate |
| `PCS` | Rectangle with DC to AC symbol | `QTY`: 4 x 2.5 MW |
| `METER` | Circle with "M" | `TAG`: REVENUE METER |
| `POI` | Arrow to the utility | `KV`: 115 kV |
| `FLOW-TAG` | Text only, on layer `E-ANNO-FLOW` | `MVA`, `AMPS` |
| `FAULT-TAG` | Boxed text, on layer `E-ANNO-FAULT` | `BUS`, `KA` |

## 5. Device schedule (what goes on the sheet)
Lay it out left to right as the power flows: PV, combiners, inverter, block transformer, feeder
breaker, collector bus, main breaker, MPT, HV breaker, meter, POI. The BESS feeds the same bus
from below.

| # | Device | Rating | Source |
|---|---|---|---|
| 1 | PV strings (typical block, x5) | 25 x 580 W modules per string (Canadian Solar CS6W-580TB-AG). 360 strings per block, 1,800 total | basis.MODULE, summary |
| 2 | DC combiners | 24 strings max each. 15 per block, 75 total | basis, takeoff |
| 3 | DC wiring (note only) | 10 AWG Cu PV wire for strings, 500 kcmil Al for feeders | basis |
| 4 | Central inverter, x5 | SMA SC 4000 UP-US: 4.0 MVA at 35 C, 1500 V DC in, 0.6 kV AC out | basis.INVERTER |
| 5 | Block transformer, x5 | 0.6/34.5 kV, 4.0 MVA, Z 6% (**ASSUMED**) | basis.GRID |
| 6 | PV feeder breakers 52-F1 to 52-F5 | 34.5 kV, 25 kA interrupting (**ASSUMED**) | basis.GRID |
| 7 | BESS containers | 9 x 5 MWh = 45 MWh nameplate, 40 MWh usable (90%) | basis.BESS |
| 8 | PCS | 4 x 2.5 MW = 10 MW | basis.BESS |
| 9 | BESS transformers, x4 (one per PCS skid) | 0.6/34.5 kV, 2.75 MVA each (2.5 MW / 0.95 PF = 2.63 MVA, next standard size), Z 6% (**ASSUMED**) | basis.BESS |
| 10 | BESS feeder breaker 52-F6 | 34.5 kV, 25 kA (**ASSUMED**) | basis.GRID |
| 11 | 34.5 kV collector bus | Single bus | basis.MV_KV |
| 12 | MPT main breaker 52-M (34.5 kV side) | 34.5 kV, 25 kA (**ASSUMED**) | basis.GRID |
| 13 | Main power transformer (MPT) | 34.5/115 kV, 33 MVA, Z 8% (**ASSUMED**) | basis.MPT_MVA, GRID |
| 14 | HV breaker 52-H (115 kV side) | 115 kV | Python SLD |
| 15 | Revenue meter | M | Python SLD |
| 16 | Point of interconnection | 115 kV utility, grid 2,000 MVA (**ASSUMED**) | basis.POI_KV, GRID |

## 6. Study results to annotate
These come from the hand calcs in `electrical.py` (`ac_studies`), copied from `out/summary.txt`.
Put load flow in blue (`FLOW-TAG`) and fault current in red (`FAULT-TAG`).

| Location | Load flow (full export, 0.95 PF) | 3-phase fault |
|---|---|---|
| Each 0.6 kV inverter bus | 4.0 MVA, 3,849 A | 59 kA |
| Each PV feeder, 34.5 kV | 4.0 MVA, 67 A | |
| BESS feeder, 34.5 kV | 10.5 MVA, 176 A | |
| 34.5 kV collector bus | | 6.3 kA (breakers rated 25 kA) |
| MPT, 34.5 kV side | 30.5 MVA, 511 A, loading 93% | |
| MPT, 115 kV side | 153 A | |
| POI, 115 kV | | 10.2 kA |

## 7. Notes block (bottom left or in the title strip)
1. Conceptual single-line diagram, not for construction.
2. Load flow is at full export with every inverter at rated MVA and 0.95 power factor.
3. Fault currents are 3-phase MVA-method hand calcs. The grid fault level and transformer impedances are assumed typical values, to be replaced by the utility's data and transformer test reports.
4. Protection, grounding, auxiliary power, instrument transformers and MV cable impedance are not shown.
5. PV blocks 2 to 5 are identical to the typical block shown.

## 8. Optional: equipment schedule table
Run `DATAEXTRACTION` on the drawing, pick the block attributes, and insert the result as a table on
the sheet. The table updates from the blocks, which is the main reason to use attributes.

## 9. Self-check before review
- [ ] Every device in section 5 is on the sheet, and nothing is on it that isn't in section 5 (or it is marked "typical")
- [ ] Every rating is a block attribute, not loose text (`LIST` on a block shows its attributes)
- [ ] Every object is on the right layer. `LAYISO` on each layer is a quick way to check.
- [ ] Every number matches sections 5 and 6
- [ ] The plot to PDF (`PLOT`, printer `DWG To PDF.pc3`, A1, scale 1:1) reads cleanly at 100% zoom
- [ ] The viewport frame doesn't print

## 10. Open questions
- **Q1. BESS transformer (closed).** One 0.6/34.5 kV, 2.75 MVA transformer per PCS skid, now `BESS["xfmr_mva"]` in `basis.py`.
- **Q2. Disconnect switches (IEEE 89).** Real SLDs usually show disconnects on both sides of the HV breaker. Leave them off to match the Python SLD, or add them and mark them "typical".

## 11. What a reviewer may ask about this sheet
- **Fault current:** Why is the fault current at the 0.6 kV bus (59 kA) so much higher than on the 34.5 kV bus (6.3 kA)? The same fault MVA at a much lower voltage means much higher current.
- **Inverter contribution:** Why do the inverters add so little fault current? Inverter-based resources feed about 1.2x rated current, not the 5 to 10x a generator does.
- **MPT size:** Why is the MPT 33 MVA when the plant is 20 MWac? The export is PV (20 MVA) plus BESS (10.5 MVA) = 30.5 MVA, which leaves 7% margin.
- **Assumed inputs:** What would change once the utility's data arrives? The 2,000 MVA grid fault level, both transformer impedances, and therefore every kA on the sheet.
