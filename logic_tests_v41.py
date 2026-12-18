#!/usr/bin/env python3
"""v4.1 logic tests: fit-term variants, worker state, G0/G1/G2 checks, predictions and verdict.
No registered seed (500-699) is used."""
import os, sys, copy
import numpy as np
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _DIR)
import run_v41_prereg as R
from run_v41_prereg import FV, G, endcap_sim, ek

N = [0, 0]


def check(name, cond):
    N[0 if cond else 1] += 1
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


def synthetic(n=4000, seed=3):
    rng = np.random.default_rng(seed)
    p = 3 + rng.exponential(60, (n, 2))
    phi = rng.uniform(0, 2 * np.pi, (n, 2))
    e1 = np.stack([np.cos(phi[:, 0]), np.sin(phi[:, 0]), 3.6 * np.ones(n)], 1) * p[:, :1]
    e2 = np.stack([np.cos(phi[:, 1]), np.sin(phi[:, 1]), 3.6 * np.ones(n)], 1) * p[:, 1:]
    return dict(e1=e1, e2=e2, z=rng.uniform(5, 185, n), sz=rng.uniform(0.2, 3.0, n))


def t_part(s):
    es = endcap_sim
    rng_T = np.random.default_rng(31)
    e1, e2 = s['e1'], s['e2']
    dphi = np.arctan2(e1[:, 1], e1[:, 0]) - np.arctan2(e2[:, 1], e2[:, 0])
    a = np.abs(np.angle(np.exp(1j * dphi)))
    p1, p2 = np.linalg.norm(e1, axis=1), np.linalg.norm(e2, axis=1)
    sa = np.sqrt(2) * np.sqrt(es.ANG_RES_PIXEL**2 + (es.MS_TERM / np.minimum(p1, p2))**2)
    d = (a / sa)**2
    return np.maximum(0, d + 2 * np.sqrt(np.maximum(d, 1)) * rng_T.normal(0, 1, len(e1)))


def main():
    # 1. parameters
    check('evaluation seeds 500-599 (100)', R.SEEDS == list(range(500, 600)))
    check('calibration seeds 600-699 (j = i + 100)', R.CAL_SEEDS == list(range(600, 700)))
    check('closure seeds are the v4.0 seeds 250-299 with calibration i + 50',
          R.CLOSURE_SEEDS == list(range(250, 300)) and R.CLOSURE_CAL == 50)
    check('new seeds disjoint from all earlier seeds 50-499 (incl. v4.0c pilot 450-457, 460)', not (set(R.SEEDS + R.CAL_SEEDS) & set(R.EARLIER_SEEDS)) and {450, 457, 460} <= set(R.EARLIER_SEEDS))
    check('variants L0, L1, L2; cap 6.25 mm', R.VARIANTS == ('L0', 'L1', 'L2') and FV.D_CAP == 6.25)
    check('budgets 0.98/0.97; G0 budgets 0.98/0.97/0.965', R.EPS == (0.98, 0.97) and R.EPS_G0 == (0.98, 0.97, 0.965))
    check('fixed full-tag threshold 9', R.T_FIX == 9.0)

    # 2. fit-term variants
    G.apply(G.VELO)
    s = synthetic()
    d0f = FV.ORIGINAL(s)[0]
    check('L0 replica equals the frozen fit term bit for bit (synthetic sample)', np.array_equal(FV.dchi2_variant(s, 'L0')[0], d0f))
    check('L0 replica: fit-success flag identical', np.array_equal(FV.dchi2_variant(s, 'L0')[1], FV.ORIGINAL(s)[1]))
    check('L1 equals the transverse term alone', np.array_equal(FV.dchi2_variant(s, 'L1')[0], t_part(s)))
    dmin = np.abs(s['z'][:, None] - endcap_sim.DISK_Z[None, :]).min(axis=1)
    d2 = FV.dchi2_variant(s, 'L2')[0]
    near = dmin <= 6.25
    check('L2 equals L0 wherever the nearest band is within 6.25 mm', np.array_equal(d2[near], d0f[near]))
    check('L2 differs from L0 for some vertices beyond 6.25 mm', bool((d2[~near] != d0f[~near]).any()) and (~near).any())
    check('L2 never exceeds L0 by construction of the cap in expectation (mean)', d2[~near].mean() < d0f[~near].mean())
    try:
        FV.dchi2_variant(s, 'L3'); bad = False
    except ValueError:
        bad = True
    check('unknown variant rejected', bad)

    # 3. installation
    st = FV.install('L1')
    import fitterm_v33 as ft
    check('install(L1) replaces the function used by fitterm_v33 and run_v33',
          endcap_sim.compute_dchi2_endcap is not FV.ORIGINAL and R.R33.endcap_sim.compute_dchi2_endcap is not FV.ORIGINAL
          and np.array_equal(ft.dchi2_3d(s, 'true'), FV.dchi2_variant(s, 'L1')[0]))
    FV.install('L0')
    check('install(L0) restores the frozen function object', endcap_sim.compute_dchi2_endcap is FV.ORIGINAL
          and FV.state()['frozen_function'])
    for v in R.VARIANTS:
        check(f'set_state({v}): VELO geometry, MS term and variant exact', R.set_state(v) and R.state_ok(v))
    R.set_state('L2'); endcap_sim.MS_TERM = R.MS0 * 0.5
    check('tampered MS term detected', not R.state_ok('L2'))
    endcap_sim.MS_TERM = R.MS0; FV._STATE['variant'] = 'L1'
    check('variant bookkeeping mismatch detected', not R.state_ok('L2'))
    check('restore() returns the reference geometry and L0', R.restore() and FV.state()['frozen_function'])

    # 4. spawn workers
    import multiprocessing as mp
    with mp.get_context('spawn').Pool(2) as p:
        pr = p.map(R._probe, list(R.VARIANTS))
    for v, q in zip(R.VARIANTS, pr):
        check(f'spawn worker {v}: geometry, MS term, variant', q['ok'] and q['state'] == G.expected_state(G.VELO)
              and q['ms'] == R.MS0 and q['fv']['variant'] == v and q['fv']['frozen_function'] == (v == 'L0'))

    # 5. G0 on an exact copy of the published rows
    ref = R.R4b.load_v40V()

    def to_row(q):
        r = {}
        for k in R.R4b.V40_KEYS:
            if k in R.R4b.FLAGS:
                r[k] = q[k] == 'True'
            elif k in R.R4b.THR:
                r[k] = None if q[k] in ('', 'None') else float(q[k])
            else:
                r[k] = float(q[k])
        r.update(arm=q['arm'], x=int(q['x']), seed_i=int(q['seed_i']), cal_seed_j=int(q['cal_seed_j']), variant='L0')
        return r

    per = [dict(seed_i=i, cal_seed_j=i + 50, identity_l0=True, worker_state_ok=True, ms_term=R.MS0,
                rows={'L0': [to_row(ref[(i, a, x)]) for a in R.ARMS for x in R.X_GRID]}) for i in R.CLOSURE_SEEDS]
    check('G0 passes on an exact copy', R.g0_check(per)[0])
    p2 = copy.deepcopy(per); p2[2]['rows']['L0'][3]['ul_full'] *= 1 + 1e-8
    check('G0 fails on a 1e-8 change', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['identity_l0'] = False
    check('G0 fails when the L0 identity check fails', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['rows']['L0'][0] = copy.deepcopy(p2[0]['rows']['L0'][1])
    check('G0 fails on a duplicated row', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[1]['rows']['L0'][2]['cal_seed_j'] = 999
    check('G0 fails on a wrong calibration seed in one row', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[1]['rows']['L0'][2]['variant'] = 'L1'
    check('G0 fails on a wrong variant label', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['rows']['L0'][0]['t1ho_0.970'] += 1e-12
    check('G0 fails on a changed stage-1 threshold', not R.g0_check(p2)[0])

    # 6. G1 stage-1 identity and G2 on synthetic rows
    def syn_seed(i):
        o = dict(seed_i=i, cal_seed_j=i + 100, identity_l0=True, worker_state_ok=True, ms_term=R.MS0, rows={},
                 extras={}, timing=dict(n_cand=100, t_pos_us=1.0, t_full_us=2.0))
        for v in R.VARIANTS:
            rows = []
            for a in R.ARMS:
                for x in R.X_GRID:
                    r = dict(arm=a, x=x, seed_i=i, cal_seed_j=i + 100, variant=v, ul_full=1.0, ul_pos=0.99,
                             scanw_dev=0.0, scanw_same_t=True, B_full=0.5, S_full=700.0, B_pos=0.4, S_pos=690.0)
                    for j, e in enumerate(R.EPS):
                        k = ek(e)
                        for suf in ('', 'ho'):
                            r[f'ffit{suf}_{k}'] = 0.87 - 0.04 * j; r[f'ell{suf}_{k}'] = 0.005
                            r[f'ul2s{suf}_{k}'] = 1.004; r[f't1{suf}_{k}'] = -2.0 - j
                            r[f't2s{suf}_{k}'] = 20.0; r[f'B2s{suf}_{k}'] = 0.5
                        r[f'eps1_{k}'] = e + 0.001; r[f'eps1ho_{k}'] = e + 0.0005; r[f't1ho_in_cal_{k}'] = True
                    rows.append(r)
            o['rows'][v] = rows
            o['extras'][v] = {x: dict(S_fix=800.0, B_fix=1.0, UL_fix=3 / 800) for x in R.X_GRID}
        return o

    ps = [syn_seed(i) for i in R.SEEDS]
    check('G1 passes on consistent synthetic rows', R.g1_check(ps)[0])
    p2 = copy.deepcopy(ps); p2[5]['rows']['L1'][4]['ffitho_0.970'] += 1e-12
    check('G1 fails when a stage-1 quantity differs between variants', not R.g1_check(p2)[0])
    p2 = copy.deepcopy(ps); p2[5]['rows']['L2'][4]['t1_0.980'] += 1e-9
    check('G1 fails when t1 differs between variants', not R.g1_check(p2)[0])
    p2 = copy.deepcopy(ps); p2[0]['identity_l0'] = False
    check('G1 fails when the L0 identity flag is false', not R.g1_check(p2)[0])
    p2 = copy.deepcopy(ps); p2[0]['cal_seed_j'] = 460
    check('G1 fails on a calibration seed outside 600-699', not R.g1_check(p2)[0])
    p2 = copy.deepcopy(ps); p2[0]['rows']['L2'].pop(0); p2[0]['rows']['L2'].append(copy.deepcopy(p2[0]['rows']['L2'][0]))
    check('G1 fails on a duplicated row', not R.g1_check(p2)[0])
    check('G2 passes with no ceiling hits', R.g2_check(ps)[0])
    p2 = copy.deepcopy(ps)
    for o in p2[:6]:
        o['rows']['L1'][0]['t2sho_0.970'] = 100.0
    check('G2 fails at 6/100 (> 5%)', not R.g2_check(p2)[0])
    p2 = copy.deepcopy(ps)
    for o in p2[:5]:
        o['rows']['L1'][0]['t2sho_0.970'] = 100.0
    check('G2 passes at 5/100 (= 5%)', R.g2_check(p2)[0])
    agg = R.aggregate(ps)
    check('aggregate runs and reports timing', agg['timing']['t_full_us'] == 2.0)

    # 7. predictions and verdict
    def agg_with(rul=None, rho97=1.005, rho98=1.004, ff=0.83):
        a = {}
        rul = rul or {}
        for v in R.VARIANTS:
            for arm in R.ARMS:
                for x in R.X_GRID:
                    base = {'M': 0.986, 'T': 1.22, 'M0': 0.986}[arm]
                    if arm == 'T' and v == 'L1':
                        base = 1.05
                    if arm == 'M' and v == 'L1':
                        base = 0.995
                    if arm == 'M' and x == 100:
                        base = 1.005
                    a[f'var={v},arm={arm},x={x}'] = {'R_UL': rul.get((v, arm, x), base), 'rhoho_0.970': rho97,
                                                     'rhoho_0.980': rho98, 'ffitho_0.970': ff}
        a['timing'] = dict(t_pos_us=1.0, t_full_us=2.0, n_cand=100)
        return a

    gates = dict(g0_passed=True, g1_passed=True, g2_passed=True)
    P = R.evaluate_predictions(agg_with(), True, True); st = {p['id']: p['status'] for p in P}
    check('all predictions confirmed on the nominal synthetic aggregate', all(v == 'CONFIRMED' for v in st.values()))
    check('verdict SUPPORTED', R.overall_verdict(gates, P) == 'SUPPORTED')
    P = R.evaluate_predictions(agg_with({('L0', 'M', 0): 1.0}), True, True); st = {p['id']: p['status'] for p in P}
    check('C1 refuted at R_UL = 1 exactly', st['C1'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with({('L1', 'M', 0): 0.986}), True, True); st = {p['id']: p['status'] for p in P}
    check('C2 refuted when the gap is unchanged', st['C2'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with({('L1', 'M', 0): 1.014}), True, True); st = {p['id']: p['status'] for p in P}
    check('C2 refuted when the gap is equal in size on the other side (|0.014| vs |0.014|)', st['C2'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with({('L1', 'M', 0): 1.0139999999}), True, True); st = {p['id']: p['status'] for p in P}
    check('C2 confirmed just inside', st['C2'] == 'CONFIRMED')
    for lab, v2, exp in (('just below', 0.9909999999, 'CONFIRMED'), ('exactly at', 0.991, 'REFUTED'),
                         ('just above', 0.9910000001, 'REFUTED')):
        P = R.evaluate_predictions(agg_with({('L2', 'M', 0): v2}), True, True); st = {p['id']: p['status'] for p in P}
        check(f'C3 boundary {lab} (0.986 vs {v2}): {exp}', st['C3'] == exp)
    P = R.evaluate_predictions(agg_with(rho97=1.01), True, True); st = {p['id']: p['status'] for p in P}
    check('C4 and S5 refuted at rho = 1.01 exactly', st['C4'] == 'REFUTED' and st['S5'] == 'REFUTED')
    check('verdict PARTIAL when C4 refuted only', R.overall_verdict(gates, P) == 'PARTIAL')
    P = R.evaluate_predictions(agg_with({('L0', 'M', 0): 1.02, ('L1', 'M', 0): 1.03}), True, True)
    st = {p['id']: p['status'] for p in P}
    check('verdict NOT SUPPORTED when C1 and C2 refuted', st['C1'] == 'REFUTED' and st['C2'] == 'REFUTED'
          and R.overall_verdict(gates, P) == 'NOT SUPPORTED')
    for lab, ffv, exp in (('just inside', 0.8293887583 + 0.0199999999, 'CONFIRMED'), ('at', 0.8493887583, 'REFUTED')):
        P = R.evaluate_predictions(agg_with(ff=ffv), True, True)
        check(f'S1 boundary {lab}: {exp}', {p['id']: p['status'] for p in P}['S1'] == exp)
    P = R.evaluate_predictions(agg_with({('L0', 'T', 0): 1.10}), True, True)
    check('S2 refuted at R_UL(T) = 1.10 exactly', {p['id']: p['status'] for p in P}['S2'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with({('L1', 'T', 0): 1.12}), True, True)
    check('S3 refuted at a drop of exactly 0.10', {p['id']: p['status'] for p in P}['S3'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with(rho98=1.005), True, True)
    check('S4 refuted at rho_ho(0.98) = 1.005', {p['id']: p['status'] for p in P}['S4'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with({('L2', 'M', 400): 0.991}), True, True)
    check('D1 refuted when L2 differs by 0.005 at one x', {p['id']: p['status'] for p in P}['D1'] == 'REFUTED')
    rr = {('L0', 'M', x): 0.99 for x in R.X_GRID}
    P = R.evaluate_predictions(agg_with(rr), True, True)
    check('D2 refuted when R_UL - 1 never changes sign', {p['id']: p['status'] for p in P}['D2'] == 'REFUTED')
    rr = {('L0', 'M', x): v for x, v in zip(R.X_GRID, (0.99, 1.0, 0.99, 0.99, 1.0, 0.99))}
    P = R.evaluate_predictions(agg_with(rr), True, True)
    check('D2 refuted when R_UL only touches 1 (0.99 -> 1.00 -> 0.99)', {p['id']: p['status'] for p in P}['D2'] == 'REFUTED')
    rr = {('L0', 'M', x): v for x, v in zip(R.X_GRID, (0.99, 1.0, 1.01, 0.99, 0.99, 0.99))}
    P = R.evaluate_predictions(agg_with(rr), True, True)
    check('D2 confirmed when R_UL is below 1 at one x and above 1 at another', {p['id']: p['status'] for p in P}['D2'] == 'CONFIRMED')
    P = R.evaluate_predictions({}, False, True)
    check('NOT EVALUATED when gates fail', all(p['status'] == 'NOT EVALUATED' for p in P)
          and R.overall_verdict(dict(gates, g1_passed=False), P).startswith('NOT EVALUATED'))
    P = R.evaluate_predictions(agg_with(), True, False)
    check('INDETERMINATE (ceiling) on G2 failure', R.overall_verdict(dict(gates, g2_passed=False), P) == 'INDETERMINATE (ceiling)')
    R.restore()
    print(f"\n{N[0]} passed, {N[1]} failed")
    sys.exit(1 if N[1] else 0)


if __name__ == '__main__':
    main()
