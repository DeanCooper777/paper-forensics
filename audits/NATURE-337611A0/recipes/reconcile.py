"""Damon et al. 1989, Nature 337:611-615. Inputs typed from the authorised web reprint (Tables 1-3)."""
import numpy as np
from scipy import stats as S

# Table 2: laboratory means (yr BP) and errors, order Arizona, Oxford, Zurich
T2 = {1: ([646, 750, 676], [31, 30, 24]), 2: ([927, 940, 941], [32, 30, 23]),
      3: ([1995, 1980, 1940], [46, 35, 30]), 4: ([722, 755, 685], [43, 30, 34])}
PRINTED = {1: (691, 31, 689, 16, 6.4, 5), 2: (936, 5, 937, 16, .1, 90),
           3: (1972, 16, 1964, 20, 1.3, 50), 4: (721, 20, 724, 20, 2.4, 30)}
def combine(x, e):
    x = np.array(x, float); w = 1 / np.array(e, float) ** 2
    m = (w * x).sum() / w.sum(); q = (w * (x - m) ** 2).sum()
    return m, w.sum() ** -.5, q, S.chi2.sf(q, len(x) - 1)
for k, (x, e) in T2.items():
    m, s, q, p = combine(x, e); u = np.mean(x); us = np.std(x, ddof=1) / 3 ** .5
    print(f"sample {k}: unweighted {u:.1f}+/-{us:.1f}, weighted {m:.1f}+/-{s:.1f}, chi2 {q:.2f}, p {p:.3f}; printed {PRINTED[k]}")
    P = PRINTED[k]
    assert abs(u - P[0]) < 1 and abs(us - P[1]) < 1 and abs(m - P[2]) < 1 and abs(s - P[3]) < 1 and abs(q - P[4]) < .06

# Table 1, sample 1: do the individual results give the Table 2 means?
T1 = {'Arizona': ([591, 690, 606, 701], [30, 35, 41, 33], 646), 'Oxford': ([795, 730, 745], [65, 45, 55], 750),
      'Zurich': ([733, 722, 635, 639, 679], [61, 56, 57, 45, 51], 676)}
for n, (x, e, t) in T1.items():
    m, s, q, p = combine(x, e); print(f"{n}: {m:.1f}+/-{s:.1f}, within-laboratory chi2 {q:.2f} p {p:.3f}"); assert abs(m - t) < 1
assert round(combine(*T1['Arizona'][:2])[1]) == 17          # Table 2 prints 31
q17 = combine([646, 750, 676], [17, 30, 24]); print('Arizona error 17 instead of 31: chi2 %.2f p %.3f' % q17[2:])

# "none of the measurements differs from its appropriate mean value by more than two standard deviations"
z = [abs(a - PRINTED[1][0]) / b for a, b in zip(*T2[1])]
z += [abs(a - PRINTED[k][2]) / b for k in (2, 3, 4) for a, b in zip(*T2[k])]
print('largest deviation of 12 laboratory means: %.2f sd' % max(z)); assert max(z) < 2

# Interval: t with 5 d.f. (paper) against 2 d.f. (three means only)
t5, t2 = S.t.ppf(.975, 5), S.t.ppf(.975, 2)
print('t5 %.2f -> %.0f-%.0f BP; t2 %.2f -> %.0f-%.0f BP' % (t5, 691 - 31 * t5, 691 + 31 * t5, t2, 691 - 31 * t2, 691 + 31 * t2))
assert round(t5, 1) == 2.6 and round(t2, 1) == 4.3
# IntCal20 (Reimer et al. 2020) curve ages at the crossing years, central curve only
C = {1222: 824, 1270: 767, 1390: 615, 1391: 610, 1404: 558, 1405: 555}
assert C[1270] <= 691 + 31 * t5 and C[1390] >= 691 - 31 * t5 > C[1391]
assert C[1222] <= 691 + 31 * t2 and C[1404] >= 691 - 31 * t2 > C[1405]
print('IntCal20 outer limits: t5 AD 1270-1390, t2 AD 1222-1404')

# Coverage of mean +/- t5*SE for three laboratories, before and after seeing scatter near the observed 6.35
g = np.random.default_rng(1); E = np.array([31, 30, 24.]); w = 1 / E ** 2
for tau in (0, 42, 80, 100):
    x = g.normal(0, np.sqrt(E ** 2 + tau ** 2), (600000, 3)); m = x.mean(1); s = x.std(1, ddof=1) / 3 ** .5
    q = (w * (x - ((x * w).sum(1) / w.sum())[:, None]) ** 2).sum(1); ok = abs(m) < t5 * s; near = abs(q - 6.35) < .3
    print(f"extra lab scatter {tau}: t5 coverage {ok.mean():.3f} overall, {ok[near].mean():.3f} when chi2 is near 6.35")
    assert .86 < ok.mean() < .89

# Size of the change needed for first-century linen (IntCal20 at AD 30: 1971 +/- 15 BP)
F = lambda a: np.exp(-a / 8033); T = 1971
need = (F(691) - F(T)) / (1 - F(T)); ex = F(691) / F(T) - 1; gap = F(646) / F(750) - 1
print(f"modern (pre-bomb) carbon needed {need:.0%}; extra 14C needed {ex:.1%}; Arizona-Oxford gap {gap:.1%} in 14C")
print('1532 thread needed %.0f%%' % (100 * (F(691) - F(T)) / (F(299) - F(T))))
assert .61 < need < .63 and .17 < ex < .176 and .0125 < gap < .0135
print('ALL CHECKS PASSED')
