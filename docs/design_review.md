# Design Review: Spec Compliance, Package QA and RFIs

The review a concept package goes through before it is issued to the project team. Four parts:

1. **Developer spec compliance matrix.** Each requirement, the design value, and whether it complies.
2. **Package QA checklist.** The manual checks a reviewer runs on top of the 10 automated ones in `main.py`.
3. **Stakeholder RFI register.** The questions that need an answer from someone outside the design team
   before 30% design, with the assumption used until then.
4. **Codes and standards to confirm.** What each would govern. None has been checked clause by clause.

There is no real developer behind this project, so the requirements in part 1 are a **sample spec,
assumed**, written to be typical of a utility-scale solar + BESS RFP in Ontario. The design values
are calculated by `main.py` (see [`out/summary.txt`](../out/summary.txt)) or read from the drawings.

## 1. Developer spec compliance matrix

Status: **C** complies, **X** exception (needs a decision or a change), **O** open (needs input).

| # | Requirement (sample spec, assumed) | Design value | Source | Status |
|---|---|---|---|---|
| 1 | Bifacial monocrystalline modules, ≥ 570 W, Tier 1 manufacturer | Canadian Solar CS6W-580TB-AG, 580 W, TOPCon bifacial | `basis.MODULE` | C |
| 2 | String Voc ≤ 1,500 V at the 50-year record low | 1,486 V at −30.6 °C (ASHRAE, Hamilton) | QA check 1 | C |
| 3 | Inverters rated for the site's design low temperature | Standard range stops at −25 °C; design low is −30.6 °C | `basis.py` inverter note | **X** Order the −37 °C cold-climate option |
| 4 | DC/AC ratio 1.20–1.40 | 1.30, clipping 1.3% of energy | QA check 4, trade study | C |
| 5 | Worst-case DC voltage drop ≤ 3% at STC | 1.50% (0.72% string + 0.78% feeder) | QA check 5 | C |
| 6 | Single-axis trackers with backtracking, ±60° | 1P trackers, ±60°, backtracking, GCR 0.35 | `basis.TRACKER` | C |
| 7 | Tracker ground slope within vendor limits (N-S ≤ 8%, E-W ≤ 10%, limits assumed) | 3.5% N-S, 6.7% E-W from 1 m lidar | QA check 9, C-102 | C |
| 8 | Array ≥ 15 m inside the fence; internal roads ≥ 6 m wide | 15 m setback, 6 m roads | C-101, `basis.py` | C |
| 9 | 34.5 kV collection, 115 kV point of interconnection | 34.5 kV radial feeders, 34.5/115 kV 33 MVA MPT | E-001 | C |
| 10 | Main power transformer not overloaded at full PV + BESS export | 30.5 MVA on 33 MVA, 93% loaded | QA check 7 | C |
| 11 | MV switchgear interrupting rating above the calculated fault level | 6.3 kA vs 25 kA rating (grid level assumed) | QA check 8 | C |
| 12 | BESS 10 MW / 40 MWh **usable at the POI**, AC-coupled | 40.5 MWh usable at the containers (9 × 5 MWh at 90%); transformer, auxiliary and round-trip losses to the POI not counted | `basis.BESS` | **X** Add containers or confirm where 40 MWh is measured (RFI-04) |
| 13 | Energy estimate from an industry-standard tool, with P50 | PVsyst cross-check done; P50/P90 exceedance not done | PVsyst reports | O |

**Result:** 10 comply, 2 exceptions, 1 open. Neither exception changes the layout. Exception 3 is a
line on the inverter purchase order. Exception 12 may add one 5 MWh container, which fits in the yard.

## 2. Package QA checklist

The automated checks in `main.py` catch calculation errors. These catch the rest: a drawing that
disagrees with the takeoff, a missing title block field, an assumption no one labelled.
Status is for this package as issued.

**Calculations**
- [x] Every input comes from a datasheet, a cited standard, or is labelled **assumed** (`basis.py`)
- [x] String length checked at both temperature extremes, not only STC (QA checks 1–3)
- [x] Voltage drop uses lengths measured from the layout, not a guess
- [x] Fault and load flow results list their assumed inputs (grid fault level, transformer impedance)
- [ ] Hand check of one result per calculation by a second person (no second reviewer on this project)
- [x] DC feeder sized for current: 2 × 500 kcmil Al per pole carries 496 A in raceway after derating, against a 418 A design current ([calculation](calculations.md#2-dc-voltage-drop-worst-case-circuit))
- [ ] DC feeder rating as installed: buried-cable tables, shared trenches, the combiner output fuse and the current Code edition have not been checked
- [ ] 20 MWac at the required power factor: the inverters reach 20 MW only at unity, and 19.0 MW at the assumed 0.95 (RFI-02)

**Drawings (C-101, C-102, E-001)**
- [x] Title block complete: project, sheet number, title, scale, revision, date, drawn by
- [x] Same title block layout on all three sheets
- [x] Scale bar and north arrow on plan sheets; E-001 marked NTS
- [x] Every object on a named layer: C-101 by object type (no model objects on layer 0), C-102 and E-001 by discipline prefix (C-, E-, G-)
- [x] Plots to A1 PDF with text readable at full size
- [x] "Conceptual, not for construction" note on every sheet

**Cross-references**
- [x] Tracker count is 600 on C-101, in the takeoff and in the sizing calc (QA check 6)
- [x] Graded trackers are the same 72 on the slope map, in the takeoff and on C-102
- [x] C-102 volume surface (816 / 855 m³) matches the Python TIN check within 2%
- [x] Equipment ratings on E-001 match its drafting brief, which takes them from `basis.py`
- [x] Schedule build durations come from takeoff quantities, so the two cannot drift apart

**Before issue**
- [x] Known limitations listed in the README
- [x] Every open question logged as an RFI below
- [ ] Code references confirmed against the current CSA C22.1 / Ontario Electrical Safety Code edition

## 3. Stakeholder RFI register

Each RFI names who answers it, what in the design depends on it, and the assumption the package
uses until the answer comes back. "Needed by" ties it to the [schedule](../out/schedule.png).

| RFI | To | Question | Design impact | Assumed until answered | Needed by |
|---|---|---|---|---|---|
| 01 | Utility | What is the 3-phase fault level and X/R ratio at the 115 kV POI? | Fault current, switchgear rating, MPT impedance | 2,000 MVA | 30% design |
| 02 | Utility | What power factor and voltage range must the plant hold at the POI? | MPT size, inverter reactive capability. At 0.95 PF the five inverters deliver 19.0 MW, not 20 MW; full output would take 31.6 MVA with storage, against 30.5 MVA in the load flow | 0.95 PF at full export | 30% design |
| 03 | Developer | Survey, title, setbacks, wetlands and drainage constraints for the parcel? | Fence line, array area, road layout | Rectangle, 48.7 ha, 15 m setback | 30% design |
| 04 | Developer | Is 40 MWh usable at the POI or at the battery terminals, at year 1 or end of life? Augmentation plan? | Container count, yard size | 90% usable at the containers, year 1 | 30% design |
| 05 | Developer | Which weather source should the P50 energy use? | Energy estimate: ERA5 and Meteonorm differ by 5.9% | PVGIS ERA5, flagged optimistic | 30% design |
| 06 | Tracker vendor | Slope limits along and across the tracker, and piles per tracker? | Grading volumes, pile count, takeoff | 8% N-S, 10% E-W, 10 piles | 30% design |
| 07 | Tracker vendor | Snow and wind stow strategy for southern Ontario? | Snow loss, tracker row spacing | 3% flat snow loss | 60% design |
| 08 | BESS supplier | Container footprint, spacing for fire code (NFPA 855), auxiliary load, PCS transformer rating? | Yard layout, BESS energy at POI | 2.75 MVA per 2.5 MW PCS | 30% design |
| 09 | Inverter vendor | Lead time and price of the −37 °C cold-climate option; derate above 1,050 V DC? | Inverter spec, schedule | 40-week lead time, no derate modelled | Inverter order |
| 10 | MPT supplier | Lead time for a 33 MVA 34.5/115 kV transformer? | Critical path to COD | 104 weeks | 30% design |
| 11 | Geotech | Pile embedment, frost depth, refusal risk and soil corrosivity? | Pile type and length, piling rate | 10-week investigation, 200 piles/day | 30% design |
| 12 | Civil subtrade | Road build-up, cut/fill unit rates and haul distances? | Civil cost, grading plan | 1,109 m³ cut / 1,237 m³ fill, tracker corridors only | 60% design |
| 13 | Haldimand County | Is the parcel in a Prime Agricultural Area under the county's Official Plan, and can ground-mounted solar be permitted there? The [IESO's LT2 rules](https://www.ieso.ca/-/media/Files/IESO/Document-Library/engage/long-term-rfp/lt2-rfp-20250625-presentation.pdf) prohibit new ground-mounted solar in those areas | Whether the site can be used at all; permits duration | Land can be permitted, in 52 weeks (designation not checked) | Before permits start (week 4) |
| 14 | Utility | What winding connection and grounding does the main transformer need at 115 kV, and how should the 34.5 kV neutral be grounded? | Main transformer spec, ground-fault protection, site grounding | None, not designed | 30% design |

All 14 are open. For most of them the assumed value lives in [`basis.py`](../basis.py), so the answer is a
one-line change followed by a rerun of `main.py`. RFI-13 could rule the site out, and RFI-14 adds design work.

## 4. Codes and standards to confirm

None of these has been checked clause by clause, and the edition in force is still to be confirmed for each.

| Code or standard | What it would govern here | Status |
|---|---|---|
| Ontario Electrical Safety Code / CSA C22.1, Section 64 | PV and battery wiring, conductor sizes, disconnects and grounding | To confirm |
| NFPA 855 | Battery container spacing and fire protection (RFI-08) | To confirm |
| UL 9540 and UL 9540A | Battery system safety listing, and the thermal runaway fire test behind the spacing | To confirm |
| IEEE 2800 | How the PV and battery inverters must perform on a transmission grid: reactive power, ride-through | To confirm |
| IESO connection assessment | Effect of the plant on the 115 kV grid, and the conditions to connect | To confirm |
