"""PMC13825779 reconciliation. Self-contained; inputs typed from the article text, Table 1 and Figures 1-4."""
import math
from scipy.stats import chi2_contingency, fisher_exact, norm

Z = 1.959964

def p_range(est, lo, hi, dec, log):
    """Smallest and largest Wald P compatible with the printed (rounded) estimate and CI."""
    h = 0.5 * 10 ** -dec
    f = math.log if log else (lambda x: x)
    ps = []
    for e in (est - h, est, est + h):
        for l in (lo - h, lo + h):
            for u in (hi - h, hi + h):
                se = (f(u) - f(l)) / (2 * Z)
                ps.append(2 * norm.sf(abs(f(e)) / se))
    return min(ps), max(ps)

def rr(a, n, c, m):
    r = (a / n) / (c / m)
    se = math.sqrt(1/a - 1/n + 1/c - 1/m)
    return r, r * math.exp(-Z*se), r * math.exp(Z*se), chi2_contingency([[a, n-a], [c, m-c]], correction=False)[1]

def interaction(a, b):
    """Two-subgroup z test on log RR from printed RR and CI."""
    s = [(math.log(x[2]) - math.log(x[1])) / (2 * Z) for x in (a, b)]
    return 2 * norm.sf(abs(math.log(a[0] / b[0])) / math.hypot(*s))

# --- flow (Results; Fig 1)
assert 1107 - 483 - 135 == 489 and 98 + 6 + 4 + 9 == 117 and 489 - 117 == 372
assert 186 - 3 == 183 and 186 - 4 == 182

# --- primary (Fig 2)
r, l, u, p = rr(69, 186, 88, 186)
print(f"primary crude RR {r:.3f} ({l:.3f}-{u:.3f}) chi2 P={p:.4f}; reported GEE 0.77 (0.62-0.95) P=0.013")
assert abs(p - 0.046) < 0.001
fe = fisher_exact([[69, 117], [88, 98]])[1]
print(f'Fisher exact P={fe:.4f}'); assert abs(fe - 0.059) < 0.001
# ILLUSTRATION ONLY: reported/crude variance of log RR, against what family clustering could do.
v = ((math.log(.95/.62)) / math.log(u/l)) ** 2
print(f"reported/crude variance ratio {v:.2f}")
# Table 1 lists 85 + 99 = 184 singletons, so about 188 multiples, treated here as 94 pairs; d pairs split between arms
# is NOT reported; illustrative only. GLS information relative to independence.
for d in (47, 63):
    for icc in (.3, .5, .7):
        info = (184 + 2*d/(1-icc) + 2*(94-d)/(1+icc)) / 372
        print(f"  split pairs {d}/94, ICC {icc}: variance ratio {1/info:.2f}")
assert min(1/((184 + 2*63/(1-i) + 2*31/(1+i))/372) for i in (.5, .7)) < v

# --- missing outcomes: subgroup denominators (Fig 2) and worst case events
assert 94 + 90 == 54 + 130 == 184 and 94 + 89 == 55 + 128 == 183
assert (71 - 69, 91 - 88) == (186 - 184, 186 - 183) == (2, 3)
assert 54 + 15 == 69 and 169 + 15 == 184                 # PCA: BPD + death (Fig 4)
assert 77 + 12 - 1 == 88 and 172 + 12 - 1 == 183         # TCA: one infant counted in both BPD and death
print("complete case crude", [round(x, 3) for x in rr(69, 184, 88, 183)])
x = rr(71, 186, 88, 186)
print("missing PCA=event, missing TCA=no event, crude", [round(i, 3) for i in x])
assert x[3] > .05

# --- text against figure (each internally consistent, so two different model fits)
rows = [
 # label, text(est,lo,hi,P), figure(est,lo,hi,P), log scale
 ("best case RR (SA4)", (.78,.64,.95,.015), (.81,.66,1.01,.056), True),
 ("worst case RR (SA5)", (.78,.64,.94,.008), (.80,.65,.99,.039), True),
 ("mechanical ventilation days", (-4.11,-8.10,-.12,.043), (-3.88,-8.01,.25,.066), False),
 ("noninvasive ventilation days", (-3.63,-6.73,-.54,.021), (-2.35,-5.94,1.24,.199), False),
 ("oxygen days", (-.81,-3.14,1.54,.50), (-.67,-3.09,1.74,.586), False),
 ("blood transfusions", (.42,.05,.79,.027), (-.04,-.36,.28,.804), False),
]
for name, t, f, lg in rows:
    for tag, q in (("text", t), ("figure", f)):
        a, b = p_range(*q[:3], 2, lg)
        print(f"{name:30s}{tag:7s}{q}  P from CI {a:.3f}-{b:.3f}")
        assert a - .002 <= q[3] <= b + .002, (name, tag)
lost = [n for n, t, f, _ in rows if t[3] < .05 <= f[3]]
print("significant in text, not in figure:", lost)
assert len(lost) == 4

# --- subgroups (Fig 2): interaction P from printed RRs
sub = {
 "sex F v M": ((.84,.60,1.18), (.80,.61,1.06)),
 "GA <28 v >=28": ((.78,.63,.96), (.81,.57,1.15)),
 "antenatal steroids Y v N": ((.77,.62,.97), (1.31,.70,2.45)),
 "mech vent N v Y": ((.72,.46,1.13), (.87,.72,1.06)),
 "DR intubation N v Y": ((.76,.59,1.00), (.91,.65,1.28)),
}
for k, (a, b) in sub.items():
    q = interaction(a, b); print(f"interaction {k}: P={q:.2f}"); assert q > .05
f, m = rr(30, 90, 43, 89), rr(39, 94, 45, 94)
ci = 2 * norm.sf(abs(math.log(f[0]/m[0])) / math.hypot(*[math.log(q[2]/q[1])/(2*Z) for q in (f, m)]))
print(f"crude sex interaction P={ci:.2f}"); assert abs(ci - .36) < .01
print("crude female", [round(i, 3) for i in rr(30, 90, 43, 89)], "crude male", [round(i, 3) for i in rr(39, 94, 45, 94)])

# --- maternal age: Table 1 against Fig 2 denominators
assert 43 > 37                       # Fig 2 PCA >=35 y exceeds the Table 1 count
assert 149+37 == 143+43 == 186 and 141+43 == 184 and 147+36 == 183
assert 141 <= 143 and 43 <= 43 and 147 <= 149 and 36 <= 37   # fits once the arms are exchanged

# --- percentages, Table 1 and Figs 2-4 (events, n, printed %)
pct = [(149,186,80.1),(37,186,19.9),(143,186,76.9),(43,186,23.1),(124,186,66.7),(132,186,71.0),(85,186,45.7),(99,186,53.5),
 (65,186,34.9),(78,186,41.9),(160,186,86.0),(158,186,84.9),(73,186,39.2),(66,186,35.5),(96,186,51.6),(56,186,30.1),
 (130,186,69.9),(13,186,7.0),(172,186,92.5),(173,186,93.0),(1,186,.5),(24,186,12.9),(28,186,15.1),(6,186,3.2),(9,186,4.8),
 (122,180,67.8),(122,176,69.3),(69,186,37.1),(88,186,47.3),(69,183,37.7),(87,182,47.8),(71,186,38.2),(91,186,48.9),
 (56,141,39.7),(70,147,47.6),(13,43,30.2),(18,36,50.0),(39,94,41.5),(45,94,47.9),(30,90,33.3),(43,89,48.3),(34,54,63.0),
 (43,55,78.0),(35,130,26.9),(45,128,35.2),(32,65,49.2),(43,77,55.8),(37,119,31.1),(45,106,42.5),(60,158,38.0),(78,155,50.3),
 (9,26,34.6),(10,28,35.7),(28,72,38.9),(34,65,52.3),(41,112,36.6),(54,118,45.8),(48,80,60.0),(60,85,70.6),(21,104,20.2),
 (28,98,28.6),(17,23,73.9),(22,27,81.5),(52,161,32.3),(66,156,42.3),(22,38,57.9),(26,34,76.5),(37,136,27.2),(52,139,37.4),
 (18,23,78.3),(72,134,53.7),(51,161,31.7),(16,49,32.7),(14,174,8.0),(12,175,6.9),(3,14,21.4),(3,12,25.0),(9,175,5.1),
 (13,175,7.4),(60,172,34.9),(53,172,30.8),(9,60,15.0),(9,53,17.0),(39,176,22.2),(36,175,20.6),(15,185,8.1),(12,185,6.5),
 (54,169,32.0),(77,172,44.8),(23,169,13.6),(21,172,12.2),(31,169,18.3),(56,172,32.6),(3,81,3.7),(9,87,10.3),(81,186,43.5),
 (87,186,47.0),(6,175,3.4),(9,175,5.1),(100,186,53.8),(86,186,46.2),(44,118,37.3),(35,121,28.9),(3,116,2.6),(3,121,2.5)]
bad = [(a, n, q, round(100*a/n, 2)) for a, n, q in pct if abs(100*a/n - q) > .0501]
print(f"percentages checked {len(pct)}; not matching:", bad)
assert len(bad) <= 4
print("crude IVH", [round(i, 3) for i in rr(9, 175, 13, 175)], "printed adjusted 1.18")
print("crude death", [round(i, 3) for i in rr(15, 185, 12, 185)])
print("ALL ASSERTIONS PASSED")
