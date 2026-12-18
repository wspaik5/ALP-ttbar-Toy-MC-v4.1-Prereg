#!/usr/bin/env python3
"""v4.1 Pre-Registration PDF generator. Reads only published v4.0 / v4.0b reference values (variant L0),
the v4.1 analytic expectation, the pre-freeze closure (G0) result, the smoke log and the logic-test
output. No quantity of a registered seed (500-699) is read; none exists at freeze."""
import os, io, json, re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, KeepTogether, Image as RLImage)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

_DIR = os.path.dirname(os.path.abspath(__file__))
DOI = '10.5281/zenodo.25194501'
V40C = '10.5281/zenodo.25236454'
V40B_POST = '10.5281/zenodo.25177633'
V40B_PRE = '10.5281/zenodo.25147235'
V40_POST = '10.5281/zenodo.25116853'
V40_PRE = '10.5281/zenodo.25037192'
DATE = '2026-12-18'
AUTHOR = 'Won Shik Paik'

AN = json.load(open(os.path.join(_DIR, 'analytic_expectations_v41.json')))
REF = AN['published_reference_L0']
CLO = json.load(open(os.path.join(_DIR, 'v41_prefreeze_closure.json')))
SMOKE = open(os.path.join(_DIR, 'smoke_run.log')).read()
LT = re.search(r'(\d+) passed, (\d+) failed', open(os.path.join(_DIR, 'logic_tests_v41_output.txt')).read())
FITMD5 = __import__('hashlib').md5(open(os.path.join(_DIR, 'fitterm_v41.py'), 'rb').read()).hexdigest()


def rf(arm, x, k):
    return REF[f'{arm},x={x}'][k]

# ── styles (as v4.0) ──
for name, path in [('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                   ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                   ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
                   ('DejaVu-BoldItalic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf')]:
    pdfmetrics.registerFont(TTFont(name, path))
registerFontFamily('DejaVu', normal='DejaVu', bold='DejaVu-Bold', italic='DejaVu-Italic', boldItalic='DejaVu-BoldItalic')
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1'); LTGREEN = HexColor('#e8f5e9')
sTitle = ParagraphStyle('T', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE, alignment=TA_CENTER, spaceAfter=4*mm)
sSub = ParagraphStyle('S', fontName=FONT, fontSize=10, leading=13, textColor=GREY, alignment=TA_CENTER, spaceAfter=6*mm)
sSubMain = ParagraphStyle('SM', parent=sSub, fontSize=11, textColor=BLUE)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE, spaceBefore=7*mm, spaceAfter=3*mm, keepWithNext=1)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE, spaceBefore=4*mm, spaceAfter=2*mm, keepWithNext=1)
sBody = ParagraphStyle('B', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=2*mm)
sBullet = ParagraphStyle('Bu', parent=sBody, leftIndent=6*mm, firstLineIndent=-3*mm, spaceAfter=1.5*mm)
sCap = ParagraphStyle('C', fontName=FONTI, fontSize=8, leading=10, textColor=GREY, spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFoot = ParagraphStyle('F', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY, alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Bx', parent=sBody, backColor=LTYELLOW, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sGreen = ParagraphStyle('G', parent=sBody, backColor=LTGREEN, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)
lp, ffit, epss = "λ<sub>pos</sub>", "f<sub>fit</sub>", "ε*"
ULf, UL2, ell = "UL<sub>full</sub>", "UL<sub>2s</sub>", "ℓ"
t1ho, rhoho, ffho, e1ho = "t<sub>1</sub><super>ho</super>", "ρ<super>ho</super>", "f<sub>fit</sub><super>ho</super>", "ε<sub>1</sub><super>ho</super>"
X0 = "X/X<sub>0</sub>"
nb, nf = "N<sub>conv</sub>", "N<sub>fit</sub>"


def P(t, s=sBody):
    return Paragraph(t, s)


def H(c):
    return [P(x, sTH) for x in c]


def table(h, rows, w):
    t = Table([h] + rows, colWidths=w, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return t


def pc(v, d=2):
    return f"{(v - 1) * 100:+.{d}f}%"


XS = [0, 25, 50, 100, 200, 400]
sRUL = "R<sub>UL</sub>"
rho = "ρ"


def fig():
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=200)
    a = ax[0]
    for arm, c, lab in (('M', '#1f4e79', 'arm M (measured z in the fit term)'), ('T', '#c0504d', 'arm T (true z in the fit term)')):
        y = [rf(arm, x, 'R_UL') for x in XS]
        e = [rf(arm, x, 'R_UL_sd') / np.sqrt(rf(arm, x, 'n_seeds')) for x in XS]
        a.errorbar(range(len(XS)), y, yerr=e, fmt='o-', color=c, ms=3.5, lw=1.2, capsize=2, label=lab)
    a.axhline(1.0, color='#777777', lw=0.8, ls=':')
    a.text(0.05, 1.015, 'P better ↓ / F better ↑', fontsize=5.5, color='#555555')
    a.set_xticks(range(len(XS))); a.set_xticklabels([str(x) for x in XS])
    a.set_xlabel('overlay strength x', fontsize=7); a.set_ylabel(r'$R_{UL}$ = UL$_{pos}$ / UL$_{full}$', fontsize=7)
    a.set_title('(a) published reference, variant L0 (100 seeds)', fontsize=7.5, loc='left')
    a.tick_params(labelsize=6); a.legend(fontsize=5.5, frameon=False, loc='upper left')
    a = ax[1]
    Z = AN['band_centres_mm']
    zz = np.linspace(10, 180, 3401)
    d = np.min(np.abs(zz[:, None] - np.array(Z)[None, :]), axis=1)
    a.plot(zz, d, color='#1f4e79', lw=1.1, label='nearest-band distance (L0, L1)')
    a.plot(zz, np.minimum(d, AN['d_cap_mm']), color='#c0504d', lw=1.1, ls='--', label='capped at 6.25 mm (L2)')
    a.axvspan(AN['region_where_cap_acts_mm'][0], 180, color='#c0504d', alpha=0.12, lw=0)
    a.text(150, 15.5, f"cap acts on\n{AN['fraction_of_fiducial_range_where_cap_acts'] * 100:.1f}% of the range", fontsize=5.5,
           color='#a03030')
    a.set_xlim(10, 180); a.set_ylim(0, 18.5)
    a.set_xlabel('vertex z (mm)', fontsize=7); a.set_ylabel('distance entering Δχ²$_L$ (mm)', fontsize=7)
    a.set_title('(b) where variant L2 differs from L0', fontsize=7.5, loc='left')
    a.tick_params(labelsize=6); a.legend(fontsize=5.5, frameon=False, loc='upper left')
    fig.tight_layout()
    bb = io.BytesIO(); fig.savefig(bb, format='png'); plt.close(fig); bb.seek(0)
    return bb


OUT = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v4.1_Pre-Registration_Position-Only-Full-and-Two-Stage-Material-Tags-'
                   f'in-Simplified-LHCb-VELO-Geometry_{DATE}.pdf')
doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v4.1 Pre-Registration', author=AUTHOR)
S = []
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v4.1 — Pre-Registration", sTitle))
S.append(P("Position-Only, Full and Two-Stage Material Tags in a Simplified LHCb VELO Geometry, "
           "with Three Variants of the Longitudinal Fit Term", sSubMain))
S.append(P(f"{AUTHOR} (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;DOI: {DOI}"
           f"&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>Predecessors: v4.0 post-registration, DOI {V40_POST}; "
           f"v4.0b post-registration, DOI {V40B_POST}", sSub))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY)); S.append(Spacer(1, 4*mm))

S.append(P("1. Abstract", sH1))
S.append(P(
    f"In the simplified Run 3 LHCb VELO geometry of v4.0, the position-only tag (P: λ<sub>pos</sub>) gave a slightly lower "
    f"toy UL proxy than the full material tag (F: λ, which adds the fit term Δχ²<sub>3D</sub>) when the fit term uses the "
    f"measured vertex position (arm M): {sRUL} = UL<sub>pos</sub>/UL<sub>full</sub> = {rf('M', 0, 'R_UL'):.4f} over 100 "
    f"published seeds. With the true vertex position in the fit term (arm T) the full tag is clearly better, "
    f"{sRUL} = {rf('T', 0, 'R_UL'):.3f}. v4.1 returns to the VELO after the v4.0b detour and asks, as planned in the v4.0 "
    f"post-registration, whether the longitudinal part of the fit term, Δχ²<sub>L</sub>, accounts for this ordering. "
    f"With geometry, 17 MeV ALP and every response rule fixed, the fit term is run in three variants on the same events: "
    f"as published (L0), with Δχ²<sub>L</sub> removed (L1), and with the band distance entering Δχ²<sub>L</sub> capped "
    f"at 6.25 mm, half the module spacing (L2). P, F and the two-stage method (TS, held-out stage-1 threshold at "
    f"ε* = 0.98 and 0.97) are compared across the pile-up overlay settings on 100 new evaluation seeds."))
S.append(P(
    f"Four Core predictions: P beats F in arm M (replication); removing Δχ²<sub>L</sub> closes the P–F gap (mechanism); "
    f"the cap changes the comparison by less than 0.005 (it acts only on the last {AN['fraction_of_fiducial_range_where_cap_acts'] * 100:.1f}% "
    f"of the fiducial range); and the 3% held-out two-stage cost stays under 1% at every overlay up to x = 200. "
    f"Background and signal at a fixed full-tag threshold, and the measured processing time per candidate, are reported "
    f"without predictions."))
S.append(P(
    f"<b>No pilot.</b> Seeds 500–699 have not been run, and variants L1 and L2 have not been run on any seed except in a "
    f"smoke test on the unregistered seed 0 (calibration seed 1), which printed PASS/FAIL only. During code testing the "
    f"timing of seed 0 was printed (disclosed in §4.2); no timing prediction is made. Before freezing, gate G0 ran variant "
    f"L0 through the v4.1 worker path and reproduced the {CLO['g0']['n_rows']} published v4.0 VELO rows exactly.", sBox))

S.append(P("2. Motivation", sH1))
S.append(P(
    f"In the toy, F adds λ = Δχ²<sub>3D</sub>/2 to the position term; Δχ²<sub>3D</sub> = Δχ²<sub>T</sub> + Δχ²<sub>L</sub>, "
    f"where Δχ²<sub>T</sub> tests the transverse opening angle and Δχ²<sub>L</sub> = (distance to the nearest band / σ<sub>z</sub>)<super>2</super> "
    f"plus fixed-seed noise. A conversion sits in a band, so its Δχ²<sub>L</sub> is small; a signal decay away from a band "
    f"has a large one. Arm T computes the distance from the true vertex z, arms M and M0 from the measured z<sub>m</sub>. "
    f"In the VELO every vertex is within 6.25 mm of a band except beyond z = 168.75 mm, and the pixel-quality resolution "
    f"is about 1 mm, so the measured distance carries less information than the true one. The reference values "
    f"(Figure 1a) show F far ahead of P with the true distance and slightly behind with the measured one. If "
    f"Δχ²<sub>L</sub> computed from the measured position is what costs F its advantage, removing it should bring F "
    f"back to P (R<sub>UL</sub> → 1); if it is Δχ²<sub>T</sub> or the scan, the gap should stay."))
S.append(P(
    f"<b>Plan of record.</b> This is the design recommended in the v4.0 post-registration (§9.1) with three choices "
    f"fixed here: 100 evaluation seeds; budgets 0.98 and 0.97 only; the L2 cap at 6.25 mm on the band distance before "
    f"division by σ<sub>z</sub>. The v4.0b post-registration added one item: background and signal at a fixed full-tag "
    f"threshold, reported without a prediction.", sBox))
S.append(RLImage(fig(), width=170*mm, height=170*mm * 2.7 / 7.2))
S.append(P("Figure 1. (a) Published reference (variant L0; v4.0 seeds 250–299 and v4.0b configuration A1, seeds 350–399): "
           "R<sub>UL</sub> by overlay strength for arms M and T; error bars are standard errors. (b) Distance to the nearest "
           "band along the fiducial range; the cap of L2 changes it only in the shaded region beyond the last module.", sCap))

S.append(P("3. Experimental Design", sH1))
cfg = [
    ["Geometry", "v4.0 simplified VELO (13 bands, z = 10–180 mm), material scale as published (v4.0b s = 1)"],
    ["Fit-term variants", "L0 as published; L1 Δχ²<sub>L</sub> removed (transverse term and its noise unchanged); "
                          "L2 band distance min(d, 6.25 mm) before division by σ<sub>z</sub> (fitterm_v41.py)"],
    ["Evaluation seeds", "i = 500–599 (100, new); every variant runs on the same events of each seed"],
    ["Calibration seeds", "j = i + 100 = 600–699 (new); used only to set the held-out stage-1 threshold"],
    ["Excluded seeds", "50–449 (v3.5–v4.0b) and 450–457, 460 (v4.0c exploratory pilot); 461–499 left unused for clarity"],
    ["G0 seeds", "v4.0 seeds 250–299 with calibration i + 50, budgets 0.98/0.97/0.965, variant L0 only"],
    ["Methods", "P (λ<sub>pos</sub>), F (λ), TS (stage 1 λ<sub>pos</sub> ≥ t<sub>1</sub> keeping ε*, then F); budgets ε* = 0.98, 0.97, in-sample and held-out"],
    ["Arms, overlay", "T, M (primary), M0; x ∈ {0, 25, 50, 100, 200, 400}; v3.2 overlay unchanged; τ<sub>0</sub> (fit-noise scale) as published in every variant"],
    ["Code path", "run_v40_prereg.py and the v3.7–v3.2 chain imported unchanged; new: fitterm_v41.py, run_v41_prereg.py"],
    ["Workers", "spawn; geometry, MS term and variant set and verified inside each worker before and after each variant"],
]
S.append(table(H(["Item", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in cfg], [34*mm, 136*mm]))
S.append(P("3.1 Quantities", sH2))
S.append(P(
    f"{sRUL} = UL<sub>pos</sub>/UL<sub>full</sub> (below 1: P better), a mean of per-seed ratios; the UL proxy is "
    f"max(3, 2√B)/S over the registered mass windows. The TS cost is {rho}({'ε*'}) = UL<sub>2s</sub>/UL<sub>full</sub>; "
    f"f<sub>fit</sub> is the fraction of base conversions passing stage 1. Stage 1 uses λ<sub>pos</sub> only, so t<sub>1</sub>, "
    f"the retention and f<sub>fit</sub> are identical in the three variants by construction (checked exactly in G1). "
    f"<b>Reported without predictions:</b> S<sub>full</sub>, B<sub>full</sub>, S<sub>pos</sub>, B<sub>pos</sub>; "
    f"S<sub>fix</sub>, B<sub>fix</sub> and UL<sub>fix</sub> at the fixed threshold λ ≥ 9 without a mass window (9 was the "
    f"full-tag threshold of every published v4.0 VELO seed in arm M at x = 0), arm M, every x and variant; and the median "
    f"processing time per candidate of λ<sub>pos</sub> and of the full tag (fit term and λ), 5 repeats per seed, variant "
    f"L0, arm M, x = 0, on the run hardware. The toy's arrays are not a reconstruction; these times are not CPU costs of a "
    f"real experiment."))
S.append(P("3.2 Gates", sH2))
gates = [
    ["G0", "Reproduction", "Variant L0 through the v4.1 worker path on seeds 250–299 (calibration i + 50) reproduces every "
     "published v4.0 VELO row: values relative 1e-9, thresholds and flags exactly, every (seed, arm, x) once, j = i + 50; "
     "the L0 fit term equals the frozen function bit for bit on both samples of every seed. On failure the run stops "
     "(exit code 2) before any seed 500–699 is run."],
    ["G1", "Structure", "Per variant on seeds 500–599: the v4.0 structural checks (retention ≥ ε* in-sample, f<sub>fit</sub> "
     "ordered, window scan equal to the published scan, 0 ≤ ℓ ≤ 1, UL<sub>2s</sub> ≤ UL<sub>full</sub>/(1 − ℓ), held-out "
     "threshold a calibration value, finite values); every (seed, arm, x) once with j = i + 100 and the variant label; "
     "seeds disjoint from each other and from 50–499; worker state exact; t<sub>1</sub>, t<sub>1</sub><super>ho</super>, "
     "ε<sub>1</sub>, ε<sub>1</sub><super>ho</super> and f<sub>fit</sub> identical across L0, L1, L2 in every row; L0 identity flag true."],
    ["G2", "Ceiling", "For every variant, arm, x, budget and threshold mode: at most 5% of seeds with the two-stage optimum at λ = 100 and B &gt; 0."],
]
S.append(table(H(["ID", "Gate", "Criterion"]), [[P(a, sTDB), P(b, sTD), P(c, sTDL)] for a, b, c in gates], [12*mm, 24*mm, 134*mm]))

S.append(P("4. Pre-Freeze Work (Disclosed)", sH1))
S.append(P("4.1 Analytic Expectation and Published Reference", sH2))
rows = [[P(str(x), sTD)] + [P(v, sTD) for v in (
    f"{rf('M', x, 'R_UL'):.4f} ({rf('M', x, 'R_UL_sd'):.3f})", f"{rf('T', x, 'R_UL'):.3f} ({rf('T', x, 'R_UL_sd'):.3f})",
    f"{rf('M', x, 'rho_ho_097'):.4f} ({rf('M', x, 'rho_ho_097_sd'):.4f})", f"{rf('M', x, 'rho_ho_098'):.4f}",
    f"{rf('M', x, 'ffit_ho_097'):.4f}")] for x in XS]
S.append(table(H(["x", "R<sub>UL</sub>, arm M (sd)", "R<sub>UL</sub>, arm T (sd)", "ρ<super>ho</super>(0.97), M (sd)",
                  "ρ<super>ho</super>(0.98), M", "f<sub>fit</sub><super>ho</super>(0.97), M"]), rows,
               [14*mm, 34*mm, 32*mm, 36*mm, 26*mm, 28*mm]))
S.append(P("Table 1. Published reference, variant L0, 100 seeds (v4.0 seeds 250–299 and v4.0b A1 seeds 350–399, both "
           "public); per-seed standard deviations in brackets. analytic_expectations_v41.json.", sCap))
S.append(P(
    f"The cap of L2 acts only where the nearest band is more than 6.25 mm away: between z = "
    f"{AN['region_where_cap_acts_mm'][0]:.2f} and 180 mm, {AN['fraction_of_fiducial_range_where_cap_acts'] * 100:.2f}% of the "
    f"fiducial range (largest nearest-band distance {AN['max_nearest_band_distance_mm']:.1f} mm). There the capped "
    f"Δχ²<sub>L</sub> before noise is still at least (6.25/σ<sub>z</sub>)², about 39 at σ<sub>z</sub> = 1 mm; its "
    f"contribution to λ is half of that, about 19.5. Whether a candidate passes also depends on the position term and the "
    f"noise, so the effect of the cap on the verdicts is tested by C3 and D1, not assumed."))
S.append(P("4.2 Pre-Freeze Runs", sH2))
g0 = CLO['g0']
for t in [
    f"• <b>G0 (closure mode, v4.0 seeds 250–299, variant L0 in every worker):</b> {g0['n_rows']} rows, "
    f"{g0['n_mismatches']} mismatches, maximum relative deviation {g0['max_rel_deviation']:g}; L0 identity "
    f"{'exact' if g0['identity_l0'] else 'NOT exact'}; every (seed, arm, x) once with j = i + 50: "
    f"{'yes' if all(g0['row_checks'].values()) else 'NO'}; {CLO['runtime_s']:.0f} s.",
    f"• <b>Smoke test (pre-freeze seed 0, calibration seed 1):</b> {'PASS' if 'PASS' in SMOKE else 'FAIL'}; worker probes for "
    f"all three variants, then all variants through the registered path; PASS/FAIL only.",
    f"• <b>Logic tests:</b> {LT.group(1)} passed, {LT.group(2)} failed: the L0 replica is bit-identical to the frozen fit "
    f"term, L1 equals the transverse term alone, L2 equals L0 within 6.25 mm and differs beyond; installation reaches every "
    f"published caller; worker state and tampering; G0/G1/G2 failure modes including a stage-1 quantity that differs "
    f"between variants; every prediction boundary and the verdict map.",
    "• <b>Disclosure.</b> While testing the worker code before freezing, one run of the unregistered seed 0 (calibration "
    "seed 1) printed the timing record of that seed (median time per candidate 0.51 µs for λ<sub>pos</sub> and 0.68 µs "
    "for the full tag, 20 261 candidates). Because this was seen, no prediction on timing is made; timing is reported "
    "descriptively. No other quantity of variants L1 or L2 was printed or inspected on any seed.",
    f"• <b>Seed range moved before publication (disclosed).</b> The first draft of this pre-registration (not published) reserved evaluation seeds 450–549 and calibration seeds 550–649. Before publication, the v4.0c exploratory pilot (DOI {V40C}) was published; it used seeds 450–457 (evaluation) and 460 (calibration) with the published fit term (L0), arm M, x = 0, to build near/far material-category mass templates after the full-tag cut. To keep every registered seed unseen, the ranges were moved to 500–599 and 600–699 and G0, the smoke test and the logic tests were rerun with the changed runner. Nothing else in the design changed.",
    "• <b>Data at freeze:</b> seeds 500–699 have not been run.",
]:
    S.append(P(t, sBullet))

S.append(P("5. Hypothesis and Predictions", sH1))
S.append(P(
    "<b>Hypothesis.</b> In this toy, the slight advantage of the position-only tag over the full tag in the VELO comes "
    "from the longitudinal fit term computed from the measured vertex position: removing it closes the gap, while capping "
    "the band distance changes nothing of note; and the 3% two-stage operating point stays under 1% cost up to x = 200.", sGreen))
PR = [
    ["C1", "Core", f"mean {sRUL} &lt; 1 (L0, arm M, x = 0)"],
    ["C2", "Core", f"|{sRUL}(L1) − 1| &lt; |{sRUL}(L0) − 1| (arm M, x = 0)"],
    ["C3", "Core", f"|{sRUL}(L2) − {sRUL}(L0)| &lt; 0.005 (arm M, x = 0)"],
    ["C4", "Core", "ρ<super>ho</super>(0.97) &lt; 1.01 at x = 0, 25, 50, 100 and 200 (L0, arm M)"],
    ["S1", "Secondary", "|f<sub>fit</sub><super>ho</super>(0.97) − 0.8293887583| &lt; 0.02 (L0, M, x = 0); reference: mean of the 50 published v4.0 seeds 250–299"],
    ["S2", "Secondary", f"{sRUL}(L0, arm T, x = 0) &gt; 1.10"],
    ["S3", "Secondary", f"{sRUL}(L1, T, x = 0) &lt; {sRUL}(L0, T, x = 0) − 0.10"],
    ["S4", "Secondary", "ρ<super>ho</super>(0.98) &lt; 1.005 (L0, M, x = 0)"],
    ["S5", "Secondary", "ρ<super>ho</super>(0.97) &lt; 1.01 for L0, L1 and L2 (M, x = 0)"],
    ["D1", "Diagnostic", f"|{sRUL}(L2) − {sRUL}(L0)| &lt; 0.005 at every x (arm M)"],
    ["D2", "Diagnostic", f"{sRUL} (L0, arm M, rounded) is below 1 at some x and above 1 at another x in 0 … 400; values equal to 1 count as neither"],
]
S.append(table(H(["ID", "Tier", "Criterion (means over seeds 500–599)"]),
               [[P(a, sTDB), P(b, sTD), P(c, sTDL)] for a, b, c in PR], [12*mm, 22*mm, 136*mm]))
S.append(P("5.1 Rationale and Margins", sH2))
for t in [
    f"<b>C1.</b> Published value {rf('M', 0, 'R_UL'):.4f} with per-seed sd {rf('M', 0, 'R_UL_sd'):.3f}; with 100 new seeds the "
    f"standard error is about {rf('M', 0, 'R_UL_sd') / 10:.4f}, so the direction is expected to replicate.",
    f"<b>C2 (the open question).</b> The registered reading of the v4.0 post-registration: the gap ({1 - rf('M', 0, 'R_UL'):.3f} "
    f"in the reference) closes when Δχ²<sub>L</sub> is removed. It is judged by the size of the gap, |R<sub>UL</sub> − 1|, so "
    f"over-shooting to the other side by more than the original gap counts as not closing. Variants share the events, "
    f"so the comparison is paired.",
    f"<b>C3, D1.</b> The cap acts on {AN['fraction_of_fiducial_range_where_cap_acts'] * 100:.1f}% of the range, where the "
    f"capped Δχ²<sub>L</sub> is still large before noise (§4.1); C3 and D1 test its effect on the verdicts. Overlay inflates σ<sub>z</sub>, which makes the "
    f"capped term smaller but leaves it large. The margin 0.005 is about 40% of the per-seed sd of R<sub>UL</sub>; paired "
    f"differences are expected to be much smaller.",
    f"<b>C4, S4, S5.</b> Reference ρ<super>ho</super>(0.97) rises from {rf('M', 0, 'rho_ho_097'):.4f} at x = 0 to "
    f"{rf('M', 200, 'rho_ho_097'):.4f} at x = 200 (per-seed sd {rf('M', 200, 'rho_ho_097_sd'):.4f}) and is "
    f"{rf('M', 400, 'rho_ho_097'):.4f} at x = 400, which C4 excludes; ρ<super>ho</super>(0.98) = {rf('M', 0, 'rho_ho_098'):.4f}. "
    f"Stage 1 is the same in every variant, but UL<sub>full</sub> and stage 2 change with the fit term, so S5 asks whether the "
    f"cost bound holds for L1 and L2 as well.",
    f"<b>S1.</b> f<sub>fit</sub> does not depend on the fit term. The registered reference is 0.8293887583, the mean over "
    f"the 50 published v4.0 seeds 250–299 (L0, arm M, x = 0), used exactly by the code; the 100-seed mean in Table 1 is "
    f"{rf('M', 0, 'ffit_ho_097'):.4f} (sd {rf('M', 0, 'ffit_ho_097_sd'):.4f}).",
    f"<b>S2, S3.</b> With the true vertex position the full tag is clearly better (reference {rf('T', 0, 'R_UL'):.3f}, sd "
    f"{rf('T', 0, 'R_UL_sd'):.3f}). If that advantage comes from Δχ²<sub>L</sub>, removing it in arm T removes most of "
    f"it; the margin 0.10 is about half the advantage. S3 is the arm-T counterpart of C2.",
    f"<b>D2.</b> In the reference R<sub>UL</sub> − 1 changes sign between x = 50 and 100, 100 and 200, and 200 and 400; D2 "
    f"asks only whether a change recurs: it is confirmed only if the rounded R<sub>UL</sub> is below 1 at one x and above 1 at "
    f"another, so a curve that only touches 1 (e.g. 0.99 → 1.00 → 0.99) is REFUTED. The intervals are reported.",
]:
    S.append(P(t, sBody))
S.append(P("5.2 Interpretation Map and Decision Rules", sH2))
imap = [
    ["C1–C4 ✓", "SUPPORTED", "P beats F with the measured fit term because of Δχ²<sub>L</sub>; the cap is irrelevant; "
     "the two-stage operating point is robust up to x = 200."],
    ["C1 ✗ and C2 ✗", "NOT SUPPORTED", "The P–F ordering does not replicate and Δχ²<sub>L</sub> does not explain it."],
    ["otherwise", "PARTIAL", "For example: the ordering replicates but Δχ²<sub>L</sub> is not the cause (C2 ✗), or the "
     "operating point fails at some x ≤ 200 (C4 ✗)."],
]
S.append(table(H(["Core outcome", "Verdict", "Reading"]), [[P(a, sTD), P(b, sTDB), P(c, sTDL)] for a, b, c in imap],
               [32*mm, 30*mm, 108*mm]))
for t in [
    "• <b>Order.</b> G0 on seeds 250–299 (L0), then seeds 500–599 with calibration 600–699, all three variants per seed; "
    "G1 and G2 before any prediction.",
    "• <b>Gate failures.</b> G0 fails: v41_g0_failure.json, exit code 2, verdict NOT EVALUATED (code failure). A worker-state "
    "mismatch: v41_state_failure.json, exit code 2. G1 fails: every prediction NOT EVALUATED. G2 fails: every prediction "
    "NOT EVALUABLE, verdict INDETERMINATE (ceiling); all values are still reported.",
    "• <b>Margins.</b> Means and every derived difference or ratio are rounded to 10 decimals, and the same rounded number "
    "is compared and reported; a value equal to a margin is REFUTED. C1, C2, S2, S3 and the sign test of D2 are strict.",
    "• <b>Verdict.</b> NOT EVALUATED if G0 or G1 fails; INDETERMINATE if G2 fails or any of C1–C4 is not evaluable; "
    "SUPPORTED if C1–C4 are confirmed; NOT SUPPORTED if C1 and C2 are both refuted; PARTIAL otherwise.",
    "• <b>Reporting.</b> Every variant, arm, x, budget and threshold mode is reported, with the fixed-threshold quantities "
    "and timing, including values no prediction uses.",
]:
    S.append(P(t, sBullet))

S.append(P("6. Interpretive Limits", sH1))
for t in [
    "• The VELO geometry is the one-dimensional line-of-flight caricature of v4.0 at η = 2 with azimuth averaged; the "
    "fit term is the toy's, not an LHCb vertex fit, and the variants are diagnostic changes to it, not proposals for an analysis.",
    "• Resolutions, the 3.8 T field and the generator are those of the earlier toy; the VELO region is nearly field-free and "
    "its vertex resolution is much better than the toy's ~1 mm (v4.2).",
    "• The UL proxy is max(3, 2√B)/S; while a seed's B ≤ 2.25 it reduces to 3/S, so orderings can reflect signal "
    "efficiency more than background rejection. S and B are reported separately for this reason.",
    "• Timing is of the toy's array operations on the run hardware and is not a reconstruction cost.",
]:
    S.append(P(t, sBullet))

S.append(P("7. Archived Code and Outputs", sH1))
S.append(P(
    f"run_v41_prereg.py (registered runner: --closure, --smoke, full run), fitterm_v41.py (md5 {FITMD5}), "
    "logic_tests_v41.py and its output, analytic_expectations_v41.py with its JSON, v41_prefreeze_closure.json, "
    "closure_run.log, smoke_run.log, generate_v41_prereg.py; unchanged and MD5-verified: run_v40b_prereg.py, "
    "run_v40_prereg.py, velo_geom_v40.py, v40_prereg_per_seed.csv, v40b_prereg_per_seed.csv, run_v37_prereg.py … "
    "run_v32_prereg.py, fitterm_v33.py, pileup_v32.py, v3x reference data, and frozen/. The registered run writes "
    "v41_prereg_results.json, v41_prereg_per_seed.csv, v41_prereg_timing.csv and v41_prereg_prediction_scorecard.csv."))

S.append(P("8. Future Directions", sH1))
S.append(P("Plan only: criteria, margins and validation of later studies are fixed in their own pre-registrations. "
           "Order: v4.1 → v4.0c follow-up → v4.2 → later items.", sBox))
S.append(P("8.1 Planned studies", sH2))
for t in [
    "• <b>v4.1 (this pre-registration).</b> Registered run on seeds 500–599 after publication; the post-registration "
    "reports every variant, arm and overlay setting, the fixed-threshold background and signal, and the timing record.",
    f"• <b>v4.0c follow-up — material categories in a joint mass fit (next, before v4.2).</b> The idea follows the "
    "rare-decay strategy described by E. Smith [S1] and used in LHCb B → μ<super>+</super>μ<super>−</super> "
    "measurements [L2]: rather than keeping only the cleanest candidates, split them into categories of different "
    "background level and fit all categories together. In the toy the category is set by the distance of the vertex to "
    f"material: a candidate is <i>near</i> if its reconstructed z lies within the band half-width plus 2σ<sub>z</sub> of "
    f"the centre of any material band, and <i>far</i> otherwise. The exploratory v4.0c pilot (DOI {V40C}) found, after the full-tag cut λ ≥ 9 and with the "
    "same candidates, an expected-limit indicator 7.3% lower for the joint near/far fit than for a single mass spectrum "
    "(0.005796 vs 0.006254; arm M, x = 0, configuration A1, eight seeds, fixed templates, no sampling interval). The "
    "pre-registered follow-up will (a) freeze the category rule and mass bins on calibration seeds; (b) evaluate on "
    "a new, unused seed range; (c) use one background model shared by the categories, with normalisation and shape "
    "variations; (d) add one non-zero overlay setting; (e) report the ratio of expected limits with its precision, "
    "and also the diagnostic with the final full-tag threshold released (categories kept), where the pilot's indicator "
    "rose to 0.011957. It keeps the "
    "v4.1 geometry and response, so it can reuse the v4.1 code path and, if useful, its fit-term variants.",
    "• <b>v4.2 — VELO-like response.</b> Vertex resolution of the VELO scale (much better than the toy's ~1 mm) and "
    "the nearly field-free VELO region, one change at a time, then an η scan. Because finer resolution separates "
    "near- and far-material vertices more cleanly, v4.2 will also show whether the category gain grows or shrinks.",
    "• <b>Later.</b> A stage-1 score with a cheap kinematic term, to move f<sub>fit</sub> itself; and a non-uniform "
    "material change (thinner modules with the foil unchanged, or the reverse), where the normalised conversion "
    "density of the tag does change (both from v4.0b).",
]:
    S.append(P(t, sBullet))
S.append(P("8.2 Relevance to LHCb and FCC-ee", sH2))
for t in [
    "• <b>LHCb.</b> Displaced-vertex searches at LHCb reject vertices in detector material using a material map of "
    "the VELO [V3], as in the A′ → μ<super>+</super>μ<super>−</super> search [L1]. The questions here — how much the "
    "longitudinal fit term adds to a material tag (v4.1) and whether vertices near material are better kept in their "
    "own category than vetoed (v4.0c follow-up) — are toy versions of choices such a search makes. The geometry "
    "follows the Upgrade I VELO [V1, V5] only in outline.",
    "• <b>FCC-ee.</b> Vertex detectors studied for FCC-ee are much thinner than the VELO [F3, F4, F7], and tt̄ "
    "running is planned at a representative √s ≈ 365 GeV [F1]. v4.0b showed that in this toy lighter material "
    "reduces the number of conversions almost in proportion but leaves the fraction sent to the full fit unchanged. "
    "Whether a category fit still helps when conversions are rare is a natural extension once the VELO-based "
    "follow-up is done.",
]:
    S.append(P(t, sBullet))
S.append(P("8.3 Possible implications", sH2))
for t in [
    "• <b>If C2 is confirmed</b> (removing Δχ²<sub>L</sub> moves R<sub>UL</sub> towards 1), the small advantage of the "
    "position-only tag with measured positions would trace to the longitudinal term, and a full tag would need that "
    "term built with care for the vertex resolution. If C2 is refuted, the cause lies elsewhere, for example in the "
    "position term itself.",
    "• <b>If the category gain survives</b> independent seeds and a shared background model, material proximity would "
    "be useful twice: as a cut and as a fit category. A veto discards signal near material; a category keeps it with "
    "its own background level. A null result would equally be informative: it would show that the cut already uses "
    "most of the material information.",
    "• <b>Cost.</b> In v4.0 and v4.0b the two-stage method kept the held-out cost below about 1% while still sending "
    "~83% of candidates to the full fit. A category fit acts after the selection and needs no extra full fit per candidate.",
    "• <b>Scope.</b> All of these are statements about a toy model. They can motivate questions for full simulation "
    "but are not predictions for LHCb or FCC-ee sensitivity.",
]:
    S.append(P(t, sBullet))

S.append(P("9. DOI Chain", sH1))
chain = [("<b>v4.1 prereg</b>", DOI, "Position-only, full and two-stage tags with three fit-term variants (this document)"),
         ("v4.0c pilot", V40C, "Material categories in a joint dielectron mass fit — exploratory pilot (not pre-registered)"),
         ("v4.0b post-reg", V40B_POST, "FCC-ee-motivated material-budget scan — results (PARTIAL)"),
         ("v4.0b prereg", V40B_PRE, "FCC-ee-motivated material-budget scan in the simplified LHCb VELO geometry"),
         ("v4.0 post-reg", V40_POST, "Two-stage discriminator in a simplified Run 3 LHCb VELO geometry — results (SUPPORTED)"),
         ("v4.0 prereg", V40_PRE, "Two-stage discriminator at a 3% loss budget in a simplified Run 3 LHCb VELO geometry")]
S.append(table(H(["Version", "DOI", "Description"]), [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                                                       for a, b, c in chain], [28*mm, 50*mm, 92*mm]))

REFS = ["[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
        "[V1] LHCb Collaboration, The LHCb Upgrade I, JINST 19 (2024) P05065, arXiv:2305.10515.",
        "[V3] M. Alexander et al., Mapping the material in the LHCb vertex locator using secondary hadronic interactions, "
        "JINST 13 (2018) P06008, arXiv:1803.07466.",
        "[V5] LHCb VELO Upgrade group, The LHCb VELO Upgrade Module Construction, LHCb-DP-2024-001, arXiv:2404.13615.",
        "[L1] LHCb Collaboration, Search for A′ → μ<super>+</super>μ<super>−</super> decays, Phys. Rev. Lett. 124 (2020) "
        "041801, arXiv:1910.06926.",
        "[L2] LHCb Collaboration, Evidence for the decay B<super>0</super> → μ<super>+</super>μ<super>−</super> and improved "
        "measurements of the decay B<sub>s</sub><super>0</super> → μ<super>+</super>μ<super>−</super>, arXiv:2611.00230 (2026).",
        "[F1] FCC Collaboration, Future Circular Collider Feasibility Study Report, Volume 1, arXiv:2505.00272 (2025).",
        "[F3] A. Ilg, F. Palla, Design, performance and future prospects of vertex detectors at the FCC-ee, arXiv:2506.02675 (2025).",
        "[F4] A. Ilg, A. Macchiolo, F. Palla, The vertexing challenge at FCC-ee, arXiv:2502.04071 (2025).",
        "[F7] The IDEA detector concept for FCC-ee, arXiv:2502.21223 (2025).",
        "[S1] E. Smith, What monsters are lurking inside quantum loops?, Beyond Standard (beyondstandard.org), 1 December 2026.",
        f"[I1] {AUTHOR}, v4.0 post-registration, DOI: {V40_POST}. [I2] {AUTHOR}, v4.0b post-registration, DOI: {V40B_POST}. "
        f"[I3] {AUTHOR}, v4.0c exploratory pilot, DOI: {V40C}."]
S.append(KeepTogether([P("10. References", sH1), P(REFS[0])]))
for r in REFS[1:]:
    S.append(P(r))
S.append(Spacer(1, 5*mm)); S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Pre-registration DOI {DOI}.", sFoot))
doc.build(S)
print(OUT)
