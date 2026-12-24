"""Design basis: every input for the project lives here. Change a value, rerun main.py.

Conceptual level only. Module and inverter values come from the manufacturers' published
datasheets (sources below); the parcel is a concept site with lidar ground, not surveyed.
"""

# --- Site -------------------------------------------------------------------
# Parcel centre picked from NRCan lidar (flattest open farmland window near Cayuga) and air photos:
# cropland between two concession roads. Not a real optioned parcel: no survey, title or setbacks.
SITE = dict(name="Haldimand County, ON", lat=43.0118, lon=-79.78, alt=192)  # alt: lidar mean inside the fence, m
# Climate: ASHRAE 2017 Fundamentals, HAMILTON INTL (WMO 712630, ~25 km from site), 1999-2014.
#   Extreme annual min DB: mean -21.7 C, 50-year return -30.6 C. Extreme annual max DB: mean 32.9 C.
T_MIN_C = -30.6      # design low for max Voc: 50-year return min (conservative vs the -21.7 C mean)
T_CELL_MAX_C = 70.0  # hot cell for min Vmp: ~35 C ambient (above 32.9 C extreme mean) + 35 C rise

# --- PV module: Canadian Solar CS6W-580TB-AG (TOPBiHiKu6, bifacial TOPCon, 144 half-cells, 1500 V)
# Source: CSI Solar datasheet "PV Module Product Datasheet V2.1_EN", Apr 2025, STC values.
# Bifaciality 80% on the datasheet; this model is monofacial (rear-side gain not counted).
MODULE = dict(
    p_w=580, voc=52.2, vmp=43.1, isc=13.93, imp=13.46,
    beta_voc=-0.0025, gamma_pmp=-0.0029, alpha_isc=0.0005,  # temperature coefficients, per deg C
    length_m=2.278, width_m=1.134,
)

# --- Inverter: SMA Sunny Central SC 4000 UP-US (1500 V central, on an MV skid) ------
# Source: SMA datasheet SCXXXXUP-US-DS-en-27. 4000 kVA at 35 C (3600 kVA at 50 C), 600 V AC,
# CEC efficiency 98.5%. Standard operating range is -25 C to 60 C; the -37 C cold-climate option
# is needed here because the 50-year low is -30.6 C.
SYSTEM_VMAX = 1500   # V DC, max system voltage (module and inverter both rated 1500 V)
INVERTER = dict(p_ac_kw=4000, blocks=5, mppt_min=880, mppt_max=1325, eta=0.985, v_ac_kv=0.60)
DC_AC_TARGET = 1.30

# --- Racking: 1P single-axis tracker, north-south axis, backtracking ------------
# ALL ASSUMED typical 1P tracker values, not from a vendor datasheet; the tracker vendor confirms them.
TRACKER = dict(
    strings=3,           # strings per tracker (3 x 25 = 75 modules); assumed
    max_angle=60,        # rotation limit, +/- deg; assumed
    gcr=0.35,            # ground coverage ratio, module length / row pitch; design choice (trade_study.py)
    piles=10,            # per tracker; assumed until geotech and the vendor set it
    module_gap_m=0.02,   # between modules along the tube, m; assumed
    motor_gap_m=1.0,     # at the drive, m; assumed
)
FIXED_TILT = 30      # trade-study alternative (deg, south-facing); assumed

# --- Terrain and grading (grading.py). Limits ASSUMED until the tracker vendor confirms them ----
GRADING = dict(
    buffer_m=100,           # lidar clip around the fence, m
    ns_slope_max_pct=8.0,   # tracker axis (N-S) slope limit; vendors quote roughly 8-15%
    ew_slope_max_pct=10.0,  # cross slope between rows; steeper ground breaks backtracking
    reveal_tol_m=0.25,      # pile reveal adjustment that absorbs ground undulation, +/- m
    corridor_m=3.0,         # graded strip width along a tracker that needs it, m
    minor_m3=10,            # per tracker; less than this is absorbed by disking / site prep, m3
    points_m=5,             # grid spacing of the Civil 3D surfaces outside graded corridors, m
)

# --- Layout: each block = two tiers of trackers with an E-W road between them. Widths ASSUMED ----
ROAD_W = 6.0       # m, internal access road width
BLOCK_GAP = 10.0     # m, between blocks (road + clearance)
SETBACK = 15.0       # m, fence to nearest array (perimeter road inside)
GRID_COLS = 2        # blocks per row; the last grid cell is the substation / BESS / laydown yard

# --- DC collection ------------------------------------------------------------
STRINGS_PER_COMBINER = 24   # design choice, assumed until a combiner is selected
# Wire sizes are design choices. Resistances are typical conductor-table values, assumed (table not recorded).
STRING_WIRE = dict(name="10 AWG Cu PV wire", ohm_per_km=4.07)   # DC resistance at 75 C
FEEDER_WIRE = dict(
    name="500 kcmil Al",
    per_pole=2,              # conductors in parallel. SMA's data sheet allows up to 2 x 800 kcmil per pole at each DC input.
    ohm_per_km=0.139,        # DC resistance at 75 C
    # Canadian Electrical Code Part I, Table 4: 75 C, 3 conductors in raceway, 30 C ambient, before derating.
    # Read from the Prysmian NUAL RWU90 data sheet, SPEC 5600A. Update it when the wire size changes.
    ampacity_a=310,          # A, one conductor
    # Table 5C factor for 4 to 6 conductors in one raceway (2 per pole = 4), read from the Nexans Electrician's
    # Handbook, which reprints the 1998 Code. Check it against the current edition.
    grouping=0.80,
)
VD_LIMIT_PCT = 3.0   # max total DC voltage drop, worst-case circuit; assumed design limit

# --- Energy model losses (percent, PVWatts categories). ALL VALUES ASSUMED ----------
LOSSES = dict(soiling=2, shading=1, snow=3, mismatch=1, wiring=2, connections=0.5,
              lid=1, nameplate_rating=0.5, age=0, availability=1)

# --- AC side / grid (assumed until an interconnection study says otherwise) -------
MV_KV = 34.5         # collector system voltage
POI_KV = 115         # point of interconnection (transmission)
MPT_MVA = 33         # main power transformer (top rating); assumed, must cover PV + BESS export (QA check)
# BESS: ALL ASSUMED. Power, hours: sample developer spec. Usable fraction, container and PCS sizes: typical values.
BESS = dict(mw=10, hours=4, usable=0.90, container_mwh=5.0, pcs_mw=2.5,  # AC-coupled on the MV bus
            xfmr_mva=2.75)  # one 0.6/34.5 kV transformer per PCS skid: 2.5 MW / 0.95 PF = 2.63 MVA -> next standard size
# AC study inputs, ALL ASSUMED typical values. Replace with the utility's fault level at the POI
# and the transformer test reports once they exist.
GRID = dict(
    sc_mva=2000,         # utility 3-phase fault level at the 115 kV POI (typical range 1,000-5,000 MVA)
    pf=0.95,             # export power factor
    ibr_fault_pu=1.2,    # inverters feed ~1.2x rated current into a fault (not 5-10x like a generator)
    mpt_z_pct=8.0,       # main power transformer impedance, % on its MVA rating
    gsu_z_pct=6.0,       # 0.6/34.5 kV block transformer impedance, % on 4.0 MVA
    mv_breaker_ka=25,    # 34.5 kV switchgear interrupting rating
)

# --- Schedule (schedule.py), ALL ASSUMED typical values, to replace with vendor quotes,
# utility timelines and the EPC contractor's crew rates ----------------------------------
SCHEDULE = dict(
    weeks=dict(            # fixed durations, weeks
        concept=4, geotech=10, interconnection=52, permits=52,
        design_30=6, design_60=8, design_90=6, ifc=4,
        mpt_lead=104,      # HV power transformer, order to delivery (recent lead times are 1.5-3+ yr)
        inverter_lead=40, pv_lead=30, bess_lead=36,
        substation_civil=12, mpt_set=6, inverter_set=2, commissioning=10,
    ),
    per_day=dict(          # whole-site install rates per working day, drive build durations
        road_m=150, fence_m=250, piles=200, trackers=15, modules=1500,
        dc_cable_m=6000, mv_cable_m=120, bess_containers=1,
    ),
    days_per_week=5,
)

AUTHOR = "Andres Delascio"
