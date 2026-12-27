# Worked calculations

The hand calculations behind the main electrical numbers, worked through with the inputs in
[`basis.py`](../basis.py). Each input is tagged **datasheet**, **ASHRAE**, **layout** (taken from
the generated layout), **design choice** or **assumed**. Every result is **computed**. Nothing here is measured.

[`test_calcs.py`](../test_calcs.py) repeats each calculation on its own and checks the code
and the README figures against it, so the three can't drift apart unnoticed.

## 1. String length (cold Voc, hot Vmp)

| Input | Value | Source |
|---|---|---|
| Module Voc, Vmp at STC | 52.2 V, 43.1 V | datasheet, Canadian Solar CS6W-580TB-AG |
| Voc temperature coefficient β | −0.25 %/°C | datasheet |
| Pmax and Isc coefficients γ, α | −0.29 %/°C, +0.05 %/°C | datasheet |
| Design low | −30.6 °C | ASHRAE 2017, Hamilton Intl, 50-year return low |
| Hot cell temperature | 70 °C | assumed (about 35 °C ambient + 35 °C rise) |
| System maximum | 1,500 V | datasheet (module and inverter) |
| Inverter MPPT window | 880 to 1,325 V | datasheet, SMA SC 4000 UP-US |

**Cold Voc** sets the maximum length:

    Voc_cold = n × Voc × (1 + β × (T_min − 25))
             = 25 × 52.2 × (1 − 0.0025 × (−30.6 − 25))
             = 25 × 52.2 × 1.139 = 1,486 V   ≤ 1,500 V
    26 modules: 26 × 59.46 = 1,546 V   > 1,500 V, too long

**Hot Vmp** sets the minimum length. The Vmp coefficient is approximated as γ − α = −0.34 %/°C:

    Vmp_hot = n × Vmp × (1 + (γ − α) × (T_cell − 25))
            = 25 × 43.1 × (1 − 0.0034 × 45)
            = 25 × 43.1 × 0.847 = 913 V   ≥ 880 V
    24 modules: 24 × 36.51 = 876 V   < 880 V, too short

So 25 modules is the only string length that fits this module and inverter.

## 2. DC voltage drop, worst-case circuit

| Input | Value | Source |
|---|---|---|
| String current Imp | 13.46 A | datasheet |
| String voltage at STC | 25 × 43.1 = 1,077.5 V | computed |
| String wire, 10 AWG Cu | 4.07 Ω/km at 75 °C | design choice; conductor table value |
| Feeder, 2 × 500 kcmil Al per pole | 0.139 Ω/km at 75 °C, each conductor | design choice; conductor table value |
| Strings per combiner | 24 | design choice |
| Longest string run, longest feeder | 71 m, 187 m | layout |

Out-and-back length, so the conductor length is 2 × L:

    ΔV% = 2 × L(km) × R(Ω/km) × I / V_stc × 100

    String:  2 × 0.0711 × 4.07 × 13.46        / 1,077.5 × 100 = 0.72%
    Feeder:  2 × 0.1872 × (0.139 / 2) × (24 × 13.46) / 1,077.5 × 100 = 0.78%
    Total:   1.50%   ≤ 3% limit

**Feeder ampacity.** Current sets the feeder size, not voltage drop. The design current is
125% × 24 strings × Isc = 1.25 × 24 × 13.93 A = 418 A. Two conductors per pole puts four in one raceway,
so each one is derated to 80%:

| Aluminum per pole | Table 4 at 75 °C | × grouping | Against 418 A |
|---|---|---|---|
| 1 × 500 kcmil (first design) | 310 A | 310 A (two conductors, no derating) | too small |
| 2 × 350 kcmil | 2 × 250 A | 400 A | too small |
| **2 × 500 kcmil (selected)** | 2 × 310 A | **496 A** | passes |

The inverter accepts up to two 800 kcmil cables per pole at each DC input
([SMA datasheet](https://files.sma.de/downloads/SCXXXXUP-US-DS-en-27.pdf)).

Where the ratings come from: the Canadian Electrical Code Part I itself was not read. Table 4 values
(30 °C ambient, three conductors in raceway) are from
[Prysmian's RWU90 data sheet](https://na.prysmian.com/sites/na.prysmian.com/files/media/documents/NUAL%20Brand%20RWU90%20High%20Speed%20%28HS%29%20-%20SPEC%205600A.pdf).
The 80% factor (Table 5C, 4 to 6 conductors) is from a
[Nexans handbook](https://members.rennlist.com/warren/elec-hbk.pdf) that reprints the 1998 Code.

Still to check: the current Code edition, the buried-cable tables and soil conditions, heating from other
feeders in the same trench, the combiner output fuse, and light on the back of the bifacial modules
(the 418 A uses front-side Isc only).

## 3. BESS sizing

| Input | Value | Source |
|---|---|---|
| Power, duration | 10 MW, 4 h | developer spec (itself assumed, see the [design review](design_review.md)) |
| Usable fraction | 90% | assumed |
| Container, PCS | 5.0 MWh, 2.5 MW | design choice |
| Power factor | 0.95 | assumed |

    Usable energy      10 MW × 4 h        = 40 MWh
    Nameplate needed   40 / 0.90          = 44.4 MWh
    Containers         ceil(44.4 / 5.0)   = 9   → 45 MWh nameplate
    PCS units          10 / 2.5           = 4
    PCS transformer    2.5 MW / 0.95      = 2.63 MVA → next standard size, 2.75 MVA
    Usable, as sized   45 × 0.90          = 40.5 MWh at the containers, year 1

Transformer, auxiliary and round-trip losses to the grid connection are not counted.

## 4. Load flow at full export

Three-phase line current: I = S × 1000 / (√3 × kV), with S in MVA and I in A.

| Branch | MVA | kV | Current |
|---|---|---|---|
| One PV block (inverter rating caps it) | 4.0 | 34.5 | 67 A |
| BESS feeder, 4 × 2.5 MW / 0.95 | 10.53 | 34.5 | 176 A |
| Main power transformer, LV side, 5 × 4.0 + 10.53 | 30.53 | 34.5 | 511 A |
| POI | 30.53 | 115 | 153 A |

Main power transformer loading: 30.53 / 33 MVA = 93%.

**Open: real power at 0.95 power factor.** The load flow holds the PV inverters at rated MVA, so they
give 20 MW only at unity power factor. Losses to the grid connection are not counted.

    PV at 0.95           20.0 MVA × 0.95       = 19.0 MW
    20 MW PV at 0.95     20 / 0.95             = 21.05 MVA → 1.05 MVA more than installed
    PV + BESS at 0.95    (20 + 10) / 0.95      = 31.58 MVA → 31.58 / 33 = 96% transformer loading

The utility sets the power factor ([RFI-02](design_review.md#3-stakeholder-rfi-register)).

## 5. Short circuit by the MVA method

Each element becomes a short-circuit MVA. Elements in series combine like resistors in
parallel, 1 / (1/A + 1/B); sources in parallel add.

| Input | Value | Source |
|---|---|---|
| Utility fault level at the POI | 2,000 MVA | **assumed** (typical 1,000 to 5,000 MVA) |
| Main power transformer | 33 MVA, 8% | **assumed** impedance |
| Block transformer | 4.0 MVA, 6% | **assumed** impedance |
| Inverter fault contribution | 1.2 × rated | **assumed** typical for inverters |

    Transformer MVA      MPT: 33 / 0.08 = 412.5 MVA       Block: 4.0 / 0.06 = 66.7 MVA
    Inverters, all       1.2 × 30.53 = 36.6 MVA            One block: 1.2 × 4.0 = 4.8 MVA

    POI (115 kV)     2,000 + 36.6                                  = 2,036.6 MVA → 10.2 kA
    MV bus (34.5 kV) 1 / (1/2,000 + 1/412.5) = 342.0;  + 36.6      =   378.6 MVA →  6.3 kA
    LV bus (0.6 kV)  1 / (1/(378.6 − 4.8) + 1/66.7) = 56.6;  + 4.8 =    61.4 MVA →   59 kA

At the LV bus, the block's own inverter is taken out of the upstream source and added back
on its own side of the transformer. The 6.3 kA MV result is under the 25 kA switchgear
rating (QA check 8).

These are magnitudes only: no X/R ratio, no asymmetrical current, no cable impedance. The
README lists what an ETAP study would add.
