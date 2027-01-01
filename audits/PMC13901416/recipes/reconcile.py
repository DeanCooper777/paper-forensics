"""PMC13901416 (10.3390/biology15242333): recompute the printed numbers. scipy/numpy only; no files, no network."""
import numpy as np
from scipy import stats as s

def chi2(t):
    r = s.chi2_contingency(np.array(t), correction=False)
    return r[0], r[1]

def odds(a, b, c, d):
    o = a * d / (b * c); e = np.sqrt(1/a + 1/b + 1/c + 1/d)
    return o, o * np.exp(-1.96 * e), o * np.exp(1.96 * e)

# 1. Table 5: genotype counts, CASES ONLY (female n=68, male n=76)
F_H, M_H = (28, 24, 16), (34, 38, 4)    # HCRTR1 CC, TC, TT
F_N, M_N = (52, 12, 4), (38, 26, 12)    # NPSR1 AA, AT, TT
assert sum(F_H) == sum(F_N) == 68 and sum(M_H) == sum(M_N) == 76
# Section 3.6 ORs all come from female cases vs male cases
for name, got, rep in [
    ("HCRTR1 TT vs CC, F vs M", odds(16, 28, 4, 34), (4.86, 1.46, 16.17)),
    ("HCRTR1 TT vs rest, F vs M", odds(16, 52, 4, 72), (5.54, 1.75, 17.49)),
    ("NPSR1 TT vs AA, M vs F", odds(12, 38, 4, 52), (4.11, 1.23, 13.68)),
    ("NPSR1 AT+TT vs AA, M vs F", odds(38, 38, 16, 52), (3.25, 1.59, 6.66)),
    ("NPSR1 AA vs AT+TT, F vs M ('within females')", odds(52, 16, 38, 38), (3.25, 1.59, 6.66)),
]:
    print(name, "got %.2f (%.2f-%.2f)" % got, "printed", rep)
    assert abs(got[0] - rep[0]) < 0.011 and abs(got[1] - rep[1]) < 0.02 and abs(got[2] / rep[2] - 1) < 0.01
xh, ph = chi2([F_H, M_H]); xn, pn = chi2([F_N, M_N])
xa, pa = chi2([[80, 56], [106, 46]])    # HCRTR1 alleles from the genotype counts
print(f"genotype chi2 HCRTR1 {xh:.2f} p={ph:.4f}; NPSR1 {xn:.2f} p={pn:.4f}; HCRTR1 allele {xa:.2f} p={pa:.4f}")
assert abs(xh - 10.53) < .01 and abs(xn - 10.92) < .01 and 0.004 < pn < ph < 0.006 and pa > 0.05

# 2. Which sex split of cases/controls? Table 4 subgroup means
m_case, f_case, m_ctl, f_ctl = 28.05, 35.86, 13.37, 12.75
def pooled(a, b, na, nb): return (a * na + b * nb) / (na + nb)
c_res, c_met = pooled(m_case, f_case, 76, 68), pooled(m_case, f_case, 68, 76)
k_res, k_met = pooled(m_ctl, f_ctl, 24, 32), pooled(m_ctl, f_ctl, 32, 24)
print(f"pooled case mean: Results split {c_res:.2f}, Methods split {c_met:.2f}, printed 32.18")
print(f"pooled control mean: Results split {k_res:.2f}, Methods split {k_met:.2f}, printed 13.10")
assert abs(c_met - 32.18) < 0.02 < abs(c_res - 32.18) and abs(k_met - 13.10) < 0.01 < abs(k_res - 13.10)
# Table 2 BMI rows and occupation rows
assert sum((10, 24, 14, 22, 6)) == 76 and sum((2, 20, 35, 9, 2)) == 68   # female cases, male cases
assert 10 + 14 == 24 and 28 + 4 == 32                                      # female controls, male controls
assert sum((2, 12, 4, 12, 2)) == 32 and sum((10, 4, 2, 6, 2)) == 24       # but BMI control rows follow Results

# Neither split reproduces the overall means by sex (printed 23.2 male, 29.7 female)
for name, a, b, n1, n2, rep in [("male", m_case, m_ctl, 76, 68, 23.2), ("female", f_case, f_ctl, 68, 76, 29.7)]:
    r_, m_ = pooled(a, b, n1, 100 - n1), pooled(a, b, n2, 100 - n2)
    print(f"{name} overall mean: Results split {r_:.2f}, Methods split {m_:.2f}, printed {rep}")
    assert abs(r_ - rep) > .1 and abs(m_ - rep) > .1
# Rows that follow the Results split: occupation (cases), age, education, locality
assert 8 + 60 == 46 + 22 == 44 + 24 == 68 and 50 + 26 == 62 + 14 == 30 + 46 == 56 + 20 == 76

# 3. A predictor that defines the outcome separates it: no finite ML slope
x = np.arange(0, 60); y = (x >= 20).astype(float); ll = []
for b in (0.077, 0.5, 2, 10, 40):                    # 0.077 = ln(1.08)
    eta = b * (x - 19.5)
    ll.append(float(np.sum(y * eta - np.logaddexp(0, eta))))
print("log-likelihood by EAT-26 slope", [round(v, 4) for v in ll])
assert all(np.diff(ll) > 0) and ll[-1] > -1e-6

# 4. Section 3.9 CIs
printed = {"HCRTR1 F": (2.6, 1.20, 3.68), "HCRTR1 M": (.85, .42, 7.72), "NPSR1 M": (2.75, 1.55, 4.89),
           "NPSR1 F": (.45, .22, 3.92), "EAT-26 F": (1.08, 1.02, 3.14), "EAT-26 M": (1.05, 1.01, 5.09)}
bad = []
for k, (o, lo, hi) in printed.items():
    hmin, hmax = (o - .005) ** 2 / (lo + .005), (o + .005) ** 2 / (lo - .005)
    if k == "HCRTR1 F": hmin, hmax = 2.55 ** 2 / 1.205, 2.65 ** 2 / 1.195
    ok = hmin - .005 <= hi <= hmax + .005
    print(f"{k}: printed upper {hi}, implied {o*o/lo:.2f} (rounding range {hmin:.2f}-{hmax:.2f})")
    if not ok: bad.append(k)
assert len(bad) == 5 and "NPSR1 M" not in bad

# With the first digit of the upper limit corrected, the four intervals give the printed p-values
for o, lo, hi, rep, dp in [(.85, .42, 1.72, .65, 2), (.45, .22, .92, .028, 3), (1.08, 1.02, 1.14, .008, 3), (1.05, 1.01, 1.09, .014, 3)]:
    ps = [2 * s.norm.sf(abs(np.log(o + d)) / (np.log((hi + e) / (lo + f)) / 3.92))
          for d in (-.005, 0, .005) for e in (-.005, 0, .005) for f in (-.005, 0, .005)]
    p0 = 2 * s.norm.sf(abs(np.log(o)) / (np.log(hi / lo) / 3.92))
    print(f"corrected {o} ({lo}-{hi}): p={p0:.4f}, rounding range {min(ps):.4f}-{max(ps):.4f}, printed {rep}")
    assert min(ps) <= rep <= max(ps)

# 5. Table 4 t statistics
def t_se(m1, e1, m2, e2): return abs(m1 - m2) / np.hypot(e1, e2)
rows = {"total": (23.2, 1.3, 29.7, 1.9, 2.82), "cases": (28.05, 1.108, 35.86, 1.8, 3.713),
        "anorexia": (12.6, .864, 15.35, 1.361, 2.166), "binge": (5.4, .621, 7.4, .782, 1.722),
        "bulimia": (4.48, .535, 5.16, .558, .87)}
for k, (a, b, c, d, rep) in rows.items():
    t = t_se(a, b, c, d)
    print(f"{k}: t treating +/- as SE {t:.3f} (p={2*s.t.sf(t,198):.4f}); printed {rep} (p={2*s.t.sf(rep,198):.4f})")
assert abs(t_se(*rows["total"][:4]) - 2.82) < .01
assert 2 * s.t.sf(t_se(*rows["anorexia"][:4]), 198) > .05 and 2 * s.t.sf(1.722, 198) > .05

assert s.t.sf(t_se(*rows["anorexia"][:4]), 198) < .05 and s.t.sf(1.722, 198) < .05   # one-sided
z = np.log(16 * 34 / (28 * 4)) / np.sqrt(1/16 + 1/28 + 1/4 + 1/34)
assert abs(2 * s.norm.sf(z) - .010) < .0005          # HCRTR1 TT vs CC: Abstract 0.001, text 0.01

# 6. Table 3 chi-squares reproduce with 100 (or, for K-pop, 98/90) per sex
for t, rep in [([[10, 8, 82], [34, 42, 24]], 67.94), ([[18, 6, 70, 6], [36, 2, 28, 34]], 45.6),
               ([[88, 12], [10, 80]], 112.12), ([[30, 70], [78, 22]], 46.37), ([[26, 26, 8, 40], [44, 4, 22, 30]], 28.72)]:
    assert abs(chi2(t)[0] - rep) < .02
assert chi2([[14, 86], [14, 86]])[0] == 0            # body image row prints 0.54

# 7. BH q-values in Table 3 equal 0.0001 * 6 / rank, in table order
q = [0.0001 * 6 / r for r in range(1, 6)]
assert np.allclose(q, [.0006, .0003, .0002, .00015, .00012])

# 8. F(3,54) in an ordinary 4 x 2 layout vs homozygous HCRTR1 cases in Table 5
assert 54 + 4 * 2 == 62 and 28 + 16 + 34 + 4 == 82
print("ALL CHECKS PASSED")
