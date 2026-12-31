"""Di Lazzaro et al. 2020, Entropy 22:926. Inputs typed from its Tables 1-3, Figure 2 and Section 2."""
import numpy as np
from itertools import permutations
from scipy import stats as S
# Table 1: Arizona, Oxford, Zurich
y = [np.array(a, float) for a in ([591, 690, 606, 701], [795, 730, 745], [733, 722, 635, 639, 679])]
e = [np.array(a, float) for a in ([30, 35, 41, 33], [65, 45, 55], [61, 56, 57, 45, 51])]
def wls(e):
    w = [1 / s ** 2 for s in e]; W = np.array([a.sum() for a in w]); m = np.array([(a * b).sum() / a.sum() for a, b in zip(w, y)])
    B = (W * (m - (W * m).sum() / W.sum()) ** 2).sum(); R = sum((a * (b - c) ** 2).sum() for a, b, c in zip(w, y, m))
    return S.f.sf(B / 2 / (R / 9), 2, 9), S.chi2.sf(B, 2)
pu = S.f_oneway(*y).pvalue; pr = S.f_oneway(*[a / s for a, s in zip(y, e)]).pvalue; pw, pc = wls(e)
print(f"Table 2 means: unweighted {pu:.4f} (0.0400); age/error ANOVA {pr:.4f} (0.0043)")
print(f"inverse-variance ANOVA {pw:.3f}; known-error chi2 on the weighted laboratory means {pc:.4f}")
assert abs(pu - .0400) < 5e-5 and abs(pr - .0043) < 5e-5 and .088 < pw < .091
# the ratio test when every true age is the same: it responds to the size of the errors
g = np.random.default_rng(2)
rej = np.mean([S.f_oneway(*[g.normal(690, s) / s for s in e]).pvalue < .05 for _ in range(3000)])
print(f"equal true ages, age/error ANOVA rejects in {rej:.1%} of simulations"); assert rej > .99
same = S.f_oneway(*[700 / s for s in e]).pvalue; print(f"twelve identical ages of 700: age/error ANOVA p {same:.4f}"); assert abs(same - .0013) < 5e-5
# Riani et al. 2013, Appendix: z = y/v; Arizona errors x 1.77 (from a variance ratio of 3.13) for the modified weights
pm = S.f_oneway(y[0] / e[0] / 1.77, y[1] / e[1], y[2] / e[2]).pvalue; print(f"modified weights {pm:.4f} (0.0497)"); assert abs(pm - .0497) < 5e-5

# 1989 Table 2 chi-squared compares the laboratory MEANS
M = np.array([646, 750, 676.]); E = np.array([31, 30, 24.]); w = 1 / E ** 2
q = (w * (M - (w * M).sum() / w.sum()) ** 2).sum(); print(f"1989 chi2 on the three means {q:.2f}, p {S.chi2.sf(q, 2):.3f}"); assert 6.3 < q < 6.4
# Table 3 pairs combine to the four Arizona values and errors printed in 1989
for (a, s, b, t), old in zip([(606, 41, 574, 45), (753, 51, 632, 49), (676, 59, 540, 57), (701, 47, 701, 47)], [(591, 30), (690, 35), (606, 41), (701, 33)]):
    W = 1 / s ** 2 + 1 / t ** 2; r = (a / s ** 2 + b / t ** 2) / W, W ** -.5; print('pair -> %.0f+/-%.0f' % r, old)
    assert (round(r[0]), round(r[1])) == old

# Laboratory offsets, Shroud against controls (1989 Table 2)
for n, L in {'Oxford-Arizona': [(104, 31, 30), (13, 32, 30), (-15, 46, 35), (33, 43, 30)], 'Oxford-Zurich': [(74, 30, 24), (-1, 30, 23), (40, 35, 30), (70, 30, 34)]}.items():
    v = [a * a + b * b for _, a, b in L]; W = sum(1 / a for a in v[1:]); D = sum(l[0] / a for l, a in zip(L[1:], v[1:])) / W; s = W ** -.5
    p = 2 * S.norm.sf(abs(L[0][0] - D) / (v[0] + s * s) ** .5)
    print(f"{n}: Shroud {L[0][0]}+/-{v[0] ** .5:.0f}; controls {D:.0f}, 95% {D - 1.96 * s:.0f} to {D + 1.96 * s:.0f}; difference p {p:.2f}"); assert p > .05

# Position along the strip: order Oxford, Zurich, Arizona 1 (Figure 2); widths from mass (52, 52.8, 39.6 mg) and 300 mg / 73 mm
wd = np.array([52, 52.8, 39.6]) / (300 / 73) / 10; L0 = np.r_[0, np.cumsum(wd)]; Y = np.r_[y[1], y[2], y[0]]
def reg(x):
    x = x - x.mean(-1, keepdims=True); c = Y - Y.mean(); b = x @ c / (x * x).sum(-1)
    r = ((c - b[..., None] * x) ** 2).sum(-1); return b, b / np.sqrt(r / 10 / (x * x).sum(-1))
b, t = reg(np.repeat(L0[:3] + wd / 2, [3, 5, 4])[None]); print(f"each laboratory at one point: slope {b[0]:.0f} yr/cm, t {t[0]:.2f}"); assert -46 < b[0] < -44
seg = [np.array(list(permutations(L0[i] + wd[i] * (np.arange(n) + .5) / n))) for i, n in enumerate((3, 5, 4))]
i, j, k = [a.ravel() for a in np.meshgrid(*[range(len(s)) for s in seg], indexing='ij')]
b, t = reg(np.concatenate([seg[0][i], seg[1][j], seg[2][k]], 1)); c = S.t.ppf(.975, 10)
print(f"{len(b)} orders within laboratories: slope {b.min():.0f} to {b.max():.0f}, median {np.median(b):.0f}; t<0 in {np.mean(t < 0):.0%}, significant in {np.mean(abs(t) > c):.0%}")
assert (t < 0).all() and .8 < np.mean(abs(t) > c) < .9
print('ALL CHECKS PASSED')
