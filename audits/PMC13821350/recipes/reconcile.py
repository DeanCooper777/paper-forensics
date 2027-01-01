"""PMC13821350: recompute printed numbers. Inputs were typed from the article XML, the Figure and the eFigure."""
from math import log, sqrt
from itertools import product
from scipy.stats import norm, t

Z = norm.ppf(0.975)

def wald(o, lo, hi):
    se = log(hi / lo) / (2 * Z)
    z = log(o) / se
    return se, z, 2 * norm.sf(abs(z))

# Table 3: OR, CI low, CI high, P
T3 = {
    "AVPU 3": (1.21, .27, 5.42, .80), "AVPU 6": (9.01, 1.32, 61.73, .03),
    "glucose 3": (.80, .52, 1.20, .31), "glucose 6": (2.5, .87, 7.47, .09),
    "resus 3": (.93, .42, 2.08, .86), "resus 6": (4.81, 1.26, 18.39, .02),
    "triage 3": (.66, .09, 4.53, .68), "triage 6": (.26, .03, 1.96, .19),
    "oxygen 3": (1.88, 1.17, 3.01, .01), "oxygen 6": (1.69, .93, 3.11, .09),
    "airway 3": (2.52, .67, 9.40, .17), "airway 6": (3.03, .73, 12.66, .13),
    "fluids 3": (.83, .57, 1.21, .32), "fluids 6": (1.08, .49, 2.37, .85),
}
# Results text, "Oxygen Administration" paragraph, 6 months
TX = {
    "oxygen 6": (1.54, .92, 2.58, .01), "airway 6": (1.68, .67, 4.18, .27),
    "fluids 6": (1.38, .80, 2.39, .24), "glucose 6": (2.13, .85, 5.34, .11),
    "triage 6": (1.14, .69, 1.88, .60),
}

# 1. Table 3 is internally consistent (Wald P from OR and CI, tolerance for rounding)
for k, (o, lo, hi, p) in T3.items():
    assert abs(wald(o, lo, hi)[2] - p) < .02, k
sig = sorted(k for k, v in T3.items() if v[1] > 1 or v[2] < 1)
assert sig == ["AVPU 6", "oxygen 3", "resus 6"]
print("Table 3 consistent; CIs excluding 1:", sig)

# 2. Text 6-month set differs from Table 3 but is internally consistent, except oxygen P
for k, (o, lo, hi, p) in TX.items():
    a, b = wald(o, lo, hi), wald(*T3[k][:3])
    assert T3[k][0] != o and lo < 1 < hi and T3[k][1] < 1 < T3[k][2]
    assert a[0] < b[0]                     # every text SE is smaller than the table SE
    assert (abs(a[2] - p) < .02) == (k != "oxygen 6")
    print(f"{k}: text {o} (P {p}, recomputed {a[2]:.3f}, SE {a[0]:.2f}); table {T3[k][0]} (SE {b[0]:.2f})")

# 3. Oxygen at 3 months: lower limit 1.12 (abstract, text) vs 1.17 (Table 3)
assert abs(sqrt(1.17 * 3.01) - 1.88) < .005 and sqrt(1.125 * 3.015) < 1.875
print("oxygen 3 mo: 1.17 fits OR 1.88; 1.12 does not, even with rounding")

# 4. Fragility of the three significant results, over all rounding of printed inputs
for k in sig:
    o, lo, hi, _ = T3[k]
    zs = [wald(o + a, lo + b, hi + c)[1] for a, b, c in product((-.005, .005), repeat=3)]
    pmin = 2 * norm.sf(max(zs))
    assert pmin > .05 / 14                 # 7 outcomes x 2 time points
    z = wald(o, lo, hi)[1]
    print(f"{k}: z {z:.2f}, normal P {2*norm.sf(z):.3f} (min {pmin:.4f}), t9 P {2*t.sf(z, 9):.3f}, t8 P {2*t.sf(z, 8):.3f}")
# Benjamini-Hochberg on the 14 printed P values
ps = sorted(v[3] for v in T3.values())
assert not any(p <= .05 * (i + 1) / 14 for i, p in enumerate(ps))
print("None passes Bonferroni 0.05/14 = %.4f or BH at 5%%" % (.05 / 14))

# 5. Visit counts
N = 76749
assert 11954 + 46858 + 18937 == N + 1000   # Results text
assert 11954 + 45858 + 18935 == N - 2      # Figure
assert 11954 + 45858 + 18937 == N          # Figure implementation count + text postimplementation count
print("visits: text sums to 77 749, Figure to 76 747; 45 858 with 18 937 gives 76 749")

# 6. Table 2 percentages and totals
T2 = [([40405, 36283, 61], [52.6, 47.3, .1]), ([4903, 71528, 318], [6.4, 93.2, .4]),
      ([21876, 54766, 107], [28.5, 71.4, .1]), ([10702, 8060, 57987], [13.9, 10.5, 75.6]),
      ([52638, 24111], [68.6, 31.4])]
for n, p in T2:
    assert sum(n) == N and all(abs(100 * a / N - b) <= .051 for a, b in zip(n, p))
assert 11369 + 9346 + 1161 == 21876 and 24020 + 25939 + 2679 == 52638
print("Table 2 reconciles")

# 7. Table 4: (deaths, n, printed %) pre and post, printed difference
T4 = {"DKA": (3, 680, .44, 0, 664, 0, -.44), "RTI": (30, 7136, .42, 32, 11425, .28, -.14),
      "diarrhea": (7, 2122, .33, 8, 3020, .26, -.07), "asthma": (2, 775, .26, 5, 867, .58, .32),
      "pneumonia": (6, 1869, .32, 17, 3287, .52, .20), "PPH": (0, 98, 0, 0, 331, 0, 0),
      "overall": (47, 11954, .39, 59, 18937, .31, -.08)}
for k, (a, n, pa, b, m, pb, d) in T4.items():
    assert abs(100 * a / n - pa) <= .0051 and abs(100 * b / m - pb) <= .0051 and abs(pb - pa - d) < 1e-9, k
rows = [v for k, v in T4.items() if k != "overall"]
pre, post = sum(r[1] for r in rows), sum(r[4] for r in rows)
dpre, dpost = sum(r[0] for r in rows), sum(r[3] for r in rows)
assert (pre, post, dpre, dpost) == (12680, 19594, 48, 62)
print(f"Table 4 percentages reconcile; rows sum to {pre} and {post} (overall 11954, 18937), deaths {dpre} and {dpost} (47, 59)")
assert 25939 > 11954  # Table 2 GCS "Before intervention" vs Figure baseline visits (Oct-Nov 2020)
print("GCS assessments before intervention 25939 exceed the 11954 baseline visits")
