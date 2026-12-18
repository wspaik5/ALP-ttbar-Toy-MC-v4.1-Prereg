#!/usr/bin/env python3
"""v4.1 analytic expectations (no toy sample; written before any seed 450-649 is run).

Where in the VELO fiducial range (z = 10-180 mm) does the band-distance cap of variant L2 act?
The cap replaces min_d |z - Z_d| by min(min_d |z - Z_d|, 6.25 mm). Along the line of flight the
bands are the RF foil (centre 15.41 mm) and twelve modules at 25, 37.5, ..., 162.5 mm, so the cap
can act only where the nearest band centre is more than 6.25 mm away. The published reference
values (v4.0 seeds 250-299 and v4.0b configuration A1, seeds 350-399; both variant L0) are
summarised for the margins.
"""
import json, os, sys, csv
os.environ['V16_F'] = '0.25'
import numpy as np
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _DIR); sys.path.insert(0, os.path.join(_DIR, 'frozen'))
import velo_geom_v40 as G

Z = np.array([b[0] for b in G.VELO_BANDS])
zz = np.linspace(10.0, 180.0, 1_700_001)
dmin = np.abs(zz[:, None] - Z[None, :]).min(axis=1) if False else None
d = np.full_like(zz, np.inf)
for zc in Z:
    d = np.minimum(d, np.abs(zz - zc))
cap = 6.25
frac = float((d > cap).mean())
region = [float(zz[d > cap].min()), float(zz[d > cap].max())] if frac > 0 else None
out = dict(note='Analytic expectations for v4.1; no toy sample is generated.',
           band_centres_mm=Z.tolist(), d_cap_mm=cap,
           max_nearest_band_distance_mm=float(d.max()),
           fraction_of_fiducial_range_where_cap_acts=frac, region_where_cap_acts_mm=region)

# published reference values (variant L0), arm M and T
ref = {}
rows = [r for r in csv.DictReader(open(os.path.join(_DIR, 'v40_prereg_per_seed.csv'))) if r['geom'] == 'V']
rows += [r for r in csv.DictReader(open(os.path.join(_DIR, 'v40b_prereg_per_seed.csv'))) if r['config'] == 'A1']
for arm in ('M', 'T'):
    for x in (0, 25, 50, 100, 200, 400):
        rs = [r for r in rows if r['arm'] == arm and int(r['x']) == x]
        rul = np.array([float(r['ul_pos']) / float(r['ul_full']) for r in rs])
        r97 = np.array([float(r['ul2sho_0.970']) / float(r['ul_full']) for r in rs])
        r98 = np.array([float(r['ul2sho_0.980']) / float(r['ul_full']) for r in rs])
        ff = np.array([float(r['ffitho_0.970']) for r in rs])
        ref[f'{arm},x={x}'] = dict(n_seeds=len(rs), R_UL=float(rul.mean()), R_UL_sd=float(rul.std(ddof=1)),
                                   rho_ho_097=float(r97.mean()), rho_ho_097_sd=float(r97.std(ddof=1)),
                                   rho_ho_098=float(r98.mean()), ffit_ho_097=float(ff.mean()),
                                   ffit_ho_097_sd=float(ff.std(ddof=1)))
out['published_reference_L0'] = ref
with open(os.path.join(_DIR, 'analytic_expectations_v41.json'), 'w') as f:
    json.dump(out, f, indent=1)
print(f"cap acts on {frac*100:.2f}% of the fiducial range, region {region}; max nearest-band distance {d.max():.2f} mm")
for k, v in ref.items():
    print(k, {a: round(b, 4) for a, b in v.items()})
