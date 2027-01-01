"""PMC7192400 / NCT01702428: paper vs registry reconciliation. All inputs typed from the sources named in comments."""
from scipy.optimize import brentq
from scipy.stats import beta, norm


def cp(x, n):
    """Clopper-Pearson exact 95% CI, percent."""
    lo = 0.0 if x == 0 else beta.ppf(.025, x, n - x + 1)
    hi = 1.0 if x == n else beta.ppf(.975, x + 1, n - x)
    return 100 * lo, 100 * hi


def score_ci(x1, n1, x2, n2, corr):
    """Score CI for p1-p2, percent. corr=1: Miettinen-Nurminen; corr=0: Mee (no N/(N-1) factor)."""
    p1, p2, z2 = x1 / n1, x2 / n2, norm.ppf(.975) ** 2
    N = n1 + n2

    def stat(d):
        # constrained MLE of p2 by maximising the likelihood through its score root
        def score(q):
            return x1/(q+d) - (n1-x1)/(1-q-d) + x2/q - (n2-x2)/(1-q)
        lo, hi = max(0, -d) + 1e-10, min(1, 1 - d) - 1e-10
        q = brentq(score, lo, hi)
        v = (q+d)*(1-q-d)/n1 + q*(1-q)/n2
        return (p1 - p2 - d) ** 2 / (v * (N/(N-1) if corr else 1)) - z2
    d0 = p1 - p2
    return 100*brentq(stat, d0-.2, d0-1e-9), 100*brentq(stat, d0+1e-9, d0+.2)


def near(a, b, dp):
    """a rounds to b at dp decimals (either tie direction)."""
    return abs(a - b) <= 0.5 * 10 ** -dp + 1e-9


def counts(n, pct, lo, hi):
    """Integer counts whose rounded percentage and exact CI both match the printed values."""
    c = [x for x in range(round(n*(pct-.1)/100), min(n, round(n*(pct+.1)/100)) + 1)
         if near(100*x/n, pct, 1) and near(cp(x, n)[0], lo, 1) and near(cp(x, n)[1], hi, 1)]
    assert c, (n, pct, lo, hi)
    return c


# --- Flow. Registry participant flow (STARTED/COMPLETED, lots 1-3 then MMR II); paper Results para 1.
start, done = [1239, 1232, 1243, 1289], [1175, 1162, 1190, 1232]
assert sum(start) == 5003 and sum(start[:3]) == 3714 and sum(done) == 4759
assert 5016 - 13 == 5003  # registry recruitmentDetails: 13 of 5016 got a number but no vaccine
drops = [[2,33,1,0,3,0,1,3,21], [0,41,0,0,5,1,0,0,23], [0,37,1,0,0,0,0,1,14], [0,44,0,1,2,0,0,0,10]]
assert [sum(d) for d in drops] == [64, 70, 53, 57] == [a-b for a, b in zip(start, done)]
# Figure 1: exclusions leave the according-to-protocol immunogenicity cohorts
assert [a - b for a, b in zip(start, [131, 134, 113, 127])] == [1108, 1098, 1130, 1162]
print("flow reconciles")

# --- Table 1 vs registry baseline (lots summed; registry ancestry categories collapsed)
t1 = [(1816, 48.9, 618, 47.9), (2814, 75.8, 970, 75.3), (169, 4.6, 70, 5.4),
      (127, 3.4, 46, 3.6), (95, 2.6, 31, 2.4), (509, 13.7, 172, 13.3)]
for a, pa, b, pb in t1:
    assert near(100*a/3714, pa, 1) and near(100*b/1289, pb, 1)
assert sum(r[0] for r in t1[1:]) == 3714 and sum(r[2] for r in t1[1:]) == 1289
assert 607+594+615 == 1816 and 932+938+944 == 2814 and 60+52+57 == 169 and 25+37+33 == 95
assert (14+6+7) + (21+25+21) + (1+2+2) + (8+10+10) == 127 and 9+26+1+10 == 46
assert (170+155+162) + (5+6+2) + (3+1+5) == 509 and 163+7+2 == 172
print("Table 1 reconciles")

# --- Table 2 (same values in registry pooled primary outcomes); Ns from Table 2 footnote a
T2 = {"measles": (3248, 98.2, 97.6, 98.6, 1137, 98.0, 97.0, 98.7, .18, -.68, 1.25),
      "mumps": (3187, 98.4, 97.9, 98.8, 1107, 97.6, 96.5, 98.4, .81, -.10, 1.96),
      "rubella": (3245, 97.3, 96.7, 97.9, 1135, 98.5, 97.6, 99.1, -1.15, -2.00, -.15)}
for ag, (n1, p1, l1, h1, n2, p2, l2, h2, d, dl, dh) in T2.items():
    hits = []
    for x1 in counts(n1, p1, l1, h1):
        for x2 in counts(n2, p2, l2, h2):
            if near(100*(x1/n1 - x2/n2), d, 2):
                for corr in (0, 1):
                    lo, hi = score_ci(x1, n1, x2, n2, corr)
                    if abs(lo-dl) < .0101 and abs(hi-dh) < .0101:
                        hits.append((x1, x2, "MN" if corr else "Mee", round(lo, 2), round(hi, 2)))
    assert hits, ag
    assert l1 >= 90 and dl >= -5
    print(ag, "SRR, exact CIs and difference CI reproduced by", hits)

# Lot Ns (registry lot-level outcomes) sum to pooled Ns
assert 1083+1069+1096 == 3248 and 1062+1047+1078 == 3187 and 1083+1067+1095 == 3245
# Lot-to-lot (registry and Supplementary Table 2): pairwise SRR-difference CIs within [-5, 5]; GMC-ratio CIs within [0.67, 1.5]
srr = [(-1.69,.58),(-.35,1.98),(-.98,1.50),(-1.05,1.09),(-.50,1.81),(-.53,1.79),(-1.3,1.58),(-1.86,.86),(-2.02,.74)]
gmc = [(.91,1.06),(.90,1.05),(.91,1.06),(.87,1.00),(.97,1.11),(1.04,1.19),(1.01,1.15),(.94,1.07),(.87,.99)]
assert all(-5 <= a and b <= 5 for a, b in srr) and all(.67 <= a and b <= 1.5 for a, b in gmc)
# Adjusted GMC ratios (Table 2), allowing for rounding of the printed GMCs
for a, b, r, lo in [(3165.2, 3215.4, .98, .93), (76.4, 73.0, 1.05, .99), (52.5, 60.0, .87, .83)]:
    assert (a-.05)/(b+.05) <= r+.005 and (a+.05)/(b-.05) >= r-.005 and lo >= .67
print("primary margins met; GMC ratios agree")

# --- Safety. Registry counts (lots 1-3, pooled, N pooled, MMR II, N) vs percentages in paper Results
S = {"pain": ([331,315,273], 919, 3555, 25.9, 349, 1242, 28.1),
     "redness": ([296,273,301], 870, 3555, 24.5, 313, 1242, 25.2),
     "irritability": ([764,729,765], 2258, 3566, 63.3, 819, 1243, 65.9),
     "convulsion/meningeal": ([4,1,5], 10, 3566, .3, 3, 1243, .2),
     "NOCD": ([40,39,49], 128, 3714, 3.4, 48, 1289, 3.7)}
for k, (lots, x, n, p, y, m, q) in S.items():
    assert sum(lots) == x and near(100*x/n, p, 1) and near(100*y/m, q, 1), k
assert 21+28+28 == 77 and near(100*77/3714, 2.1, 1) and near(100*25/1289, 1.9, 1)  # SAEs "<=2.1%"
assert near(100*235/3566, 6.6, 1) and near(100*250/3566, 7.0, 1)  # measles-like / varicella-like rash maxima
print("local/general AEs, rash maxima, NOCD, SAE reconcile")

# --- Does NOT reconcile: any fever D0-D42, MMR-RIT. Paper 34.7%; registry 404+422+418 = 1244 of 3566
assert 404+422+418 == 1244 and near(100*412/1243, 33.1, 1)  # MMR II arm agrees
assert not near(100*1244/3566, 34.7, 1) and near(100*1244/3566, 34.9, 1)
fits = [x for x in range(1200, 1290) if near(100*x/3566, 34.7, 1)]
assert not near(100*1244/3714, 34.7, 1)  # total vaccinated cohort as denominator does not fit either
print(f"MISMATCH fever: 1244/3566 = {100*1244/3566:.2f}% vs 34.7%; 34.7% needs {fits[0]}-{fits[-1]} children")

# --- Coadministered vaccines: subset arithmetic (paper); exact CIs (registry and Supplementary Table 3)
assert 1081 + 1039 == 2120
for n, p, l, h in [(1492, 92.2, 90.7, 93.5), (540, 90.9, 88.2, 93.2),  # VZV, both sources
                   (748, 88.8, 86.3, 90.9), (271, 87.1, 82.5, 90.8),   # HAV, Suppl. Table 3: seronegative at D0
                   (783, 88.9, 86.5, 91.0), (285, 87.4, 82.9, 91.0)]:  # HAV, registry N
    counts(n, p, l, h)
# PCV13, Supplementary Table 4: adjusted GMCs (MMR-RIT, MMR II), ratio, lower limit; margin 0.5
pcv = [(2.26,2.39,.94,.85), (.50,.50,.99,.91), (1.62,1.84,.88,.79), (2.09,2.28,.92,.83), (5.82,5.76,1.01,.92),
       (5.81,5.92,.98,.89), (3.66,3.89,.94,.86), (2.30,2.32,.99,.90), (6.51,7.15,.91,.81), (2.08,2.26,.92,.84),
       (4.71,4.88,.97,.87), (4.19,4.37,.96,.87), (2.18,2.30,.95,.85)]
for a, b, r, lo in pcv:
    assert (a-.005)/(b+.005) <= r+.005 and (a+.005)/(b-.005) >= r-.005 and lo >= .5
# Supplementary Tables 5 and 6: count, N, printed percentage
for x, n, p in [(1043,3566,29.2), (378,1243,30.4), (489,3566,13.7), (162,1243,13.0), (106,3566,3.0), (25,1243,2.0),
                (235,3566,6.6), (77,1243,6.2), (250,3566,7.0), (85,1243,6.8), (10,3566,.3), (3,1243,.2),
                (4,3566,.1), (2,1243,.2), (1857,3714,50.0), (618,1289,47.9), (225,3714,6.1), (85,1289,6.6),
                (77,3714,2.1), (25,1289,1.9), (375,3714,10.1), (134,1289,10.4), (128,3714,3.4), (48,1289,3.7)]:
    assert near(100*x/n, p, 1), (x, n, p)
print("coadministered vaccines and Supplementary Tables 2-6 reconcile")
print("ALL ASSERTIONS PASSED")
