# C-102 Drafting Brief: Conceptual Grading Plan

This brief is for drafting sheet C-102 in Civil 3D. It turns the lidar grading check in
[`grading.py`](../grading.py) into a drawing: existing-ground contours, a cut/fill map of the
graded tracker corridors, and a volume table that a reviewer can check against the Python numbers.

Ground comes from the NRCan HRDEM 1 m lidar DTM (CGVD2013 heights, Open Government Licence - Canada).
`main.py` writes both surfaces to `out/c102_surfaces.xml` (LandXML, gitignored because it is 12 MB).
Values marked **ASSUMED** are typical figures that the tracker vendor would replace.

**Done when:**
1. `out/C-102_grading.dwg` and `out/C-102_grading.pdf` exist.
2. The Civil 3D volume surface reads 816 m3 cut / 855 m3 fill, within 2% (section 6).
3. The sheet plots on A1 with the C-101 title block, and the text reads at that size.

## 1. Before you start
- Run `python main.py`. It writes `out/c102_surfaces.xml` and `out/site_layout.dxf`.
- Open `out/site_layout.dxf` in AutoCAD and `SAVEAS` `out/site_layout.dwg` if it is out of date. C-102 references it, so the array, fence and roads are never redrawn.
- Keep [`out/grading_slope_map.png`](../out/grading_slope_map.png) open beside you. The graded trackers on C-102 should be the same 72 that the map marks.

## 2. Sheet setup
| Item | Value |
|---|---|
| Sheet | C-102, Rev A |
| Title | CONCEPTUAL GRADING PLAN |
| Template | `_AutoCAD Civil 3D (Metric) NCS.dwt` |
| Coordinates | Metres from the SW fence corner, the same as C-101. Add 599,011 E / 4,762,551 N for UTM 17N (NAD83). |
| Paper | ISO A1 landscape, 841 x 594 mm |
| Scale | 1:1500, the same as C-101 |
| Stamp | CONCEPTUAL - NOT FOR CONSTRUCTION |

Steps:
1. `XATTACH` `out/site_layout.dwg`: Overlay, insertion 0,0,0, scale 1, rotation 0.
2. `LAYOUT` > Template > `out/site_layout.dwg` > `C-101 SITE PLAN`. Rename the new tab `C-102 GRADING PLAN`.
3. On that tab, edit the title block: sheet `C-102`, title `CONCEPTUAL GRADING PLAN`, date. Replace the C-101 general notes with the notes in section 7, and the legend with the surface legend from section 5.

## 3. Layers
| Layer | Colour | Contents |
|---|---|---|
| `C-TOPO-EG` | 8 grey | Existing-ground surface and its contours |
| `C-TOPO-FG` | 3 green | Finished-ground surface (hidden on the plot; it only feeds the volume surface) |
| `C-GRAD-VOL` | by style | Cut/fill volume surface, elevation banding |
| `C-ANNO-VOL` | 7 white | Surface legend table and volume table |
| `G-ANNO` | 7 white | Notes |
| `G-TTLB` | 7 white | Border and title block |
| `G-VPRT` | 8 grey, no plot | Viewport frame |
| `site_layout\|*` | as referenced | The XREF. Fade it to about 50% so the grading reads on top. |

## 4. Surfaces
1. `LANDXMLIN` `out/c102_surfaces.xml`. Import both surfaces, `EG` and `FG`. Accept the drawing units (metres) and no coordinate transform.
2. `EG` style: contours, 0.25 m minor / 1.0 m major. Label the major contours with `Contour - Major` labels every ~150 m along a few lines.
3. `FG`: set the style to `_No Display`. It only differs from `EG` inside the 72 graded corridors.
4. Create a TIN volume surface (Toolspace > Prospector > Surfaces > Create Surface > TIN volume surface): name `VOL EG-FG`, base `EG`, comparison `FG`, layer `C-GRAD-VOL`.
5. `VOL EG-FG` > Surface Properties > Analysis > Elevations: user-defined ranges, cut red, fill blue, and a neutral band of -0.05 to +0.05 m that does not display.

## 5. Tables
- `ADDSURFACELEGENDTABLE` (Annotate > Add Tables > Surface Legend): Elevations, Dynamic, on `C-ANNO-VOL`. This is the cut/fill legend.
- Volume table: Analyze > Volumes Dashboard > add `VOL EG-FG`, read the numbers, and type them into a small table (`TABLE`) on `C-ANNO-VOL`. Columns: Surface, Cut (m3), Fill (m3), Net (m3).

## 6. Results to check
`main.py` computes these from the same lidar. The Civil 3D numbers come from a separate TIN calculation on surfaces that `grading.py` wrote, so they check the volume sums and the export, not the grading design.

| Item | grading.py | Civil 3D should read |
|---|---|---|
| Graded trackers (need > 10 m3 each) | 72 of 600 | 72 corridors in the cut/fill map |
| Cut, graded corridors | 816 m3 | 800 to 832 m3 |
| Fill, graded corridors | 855 m3 | 838 to 872 m3 |
| Cut / fill, all 600 trackers | 1,109 / 1,237 m3 | Not on C-102. The 528 minor trackers are absorbed by site prep. |
| Ground elevation inside the fence | 188.3 to 196.1 m | Contour range |
| Tracker slope, N-S / E-W max | 3.5% / 6.7% | Limits 8% / 10% (**ASSUMED**) |

If Civil 3D reads far off, check the import units first (feet vs metres gives volumes 10.8x off),
then that `FG` imported with all its faces.

## 7. Notes block
1. Existing ground: NRCan HRDEM 1 m lidar DTM, CGVD2013. Not a topographic survey.
2. Grading shown only where a tracker needs more than 10 m3 to keep piles within +/-0.25 m reveal of a straight tracker line. Smaller corrections are absorbed by disking and pile embedment.
3. Graded corridor 3 m wide along each tracker. Tracker N-S slope limit 8%, E-W 10% (**ASSUMED**, to confirm with the tracker vendor).
4. Volumes are bank volumes, with no swell or shrink factor.
5. Roads, equipment pads, the substation yard and drainage are not graded on this sheet.
6. Coordinates in metres from the SW fence corner. Add 599,011 E / 4,762,551 N for UTM 17N (NAD83).

## 8. Optional
- `VOL EG-FG` > Surface Properties > Statistics shows the same volumes as the dashboard. A screenshot of it next to `out/summary.txt` makes a good review attachment.
- A section view through the worst tracker (block 1) shows the cut and fill against the pile line.

## 9. Self-check before review
- [ ] The volume table matches section 6 within 2%
- [ ] The XREF is an overlay at 0,0, so the array lines up with the corridors
- [ ] Contours are 0.25 / 1.0 m and the major ones are labelled
- [ ] `FG` does not plot, and neither does the viewport frame
- [ ] Title block reads C-102, CONCEPTUAL GRADING PLAN, and the notes are the section 7 notes
- [ ] The PDF (`DWG To PDF.pc3`, A1, 1:1 on the layout) reads cleanly at 100% zoom

## 10. Open questions
- **Q1. Racking.** The design is 1P single-axis trackers, and this grading uses tracker limits. A fixed-tilt version would use a different E-W limit and row pitch, and needs its own layout first.
- **Q2. Vendor slope limits.** 8% N-S and 10% E-W are typical. The chosen tracker vendor's limits, and whether they allow terrain-following trackers, could remove most of the grading.

## 11. What a reviewer may ask about this sheet
- **Why so little grading?** The site is flat farmland (8 m of relief over 49 ha). Most trackers fit within the pile reveal tolerance, so only 72 of 600 need earthwork.
- **Why do cut and fill nearly balance?** Each corridor is graded to its own best-fit line, so cut on the high side feeds fill on the low side. Net import is about 40 m3.
- **What is missing?** Swell/shrink factors, roads, pads, drainage and a survey. Those come at 30% design.
- **Why trust the volumes?** Two separate volume calculations agree: `grading.py` sums the excess along each tracker, and Civil 3D computes the TIN volume between the two surfaces. The finished-grade surface itself comes from `grading.py`, so this does not check the grading design (best-fit line, reveal tolerance).
