"""PMC13838275 (10.1371/journal.pone.0364182): checks from typed aggregates only. No files, no network.

Sources: [T2]..[T8] = printed tables; [DS] = arm-by-time counts from the authors' shared dataset;
[FIT] = output of the auditor's random-intercept logistic models on that dataset (typed in, NOT refitted here).
"""
import math
from scipy.stats import norm, t as tdist

Z = 1.959964
def p_from(or_, bound):            # two-sided Wald p using one confidence limit
    return 2 * norm.sf(abs(math.log(or_)) / (abs(math.log(or_ / bound)) / Z))
def did(c0, c1, i0, i1):           # each (events, n); percentage points
    f = lambda x: 100 * x[0] / x[1]
    return (f(i1) - f(i0)) - (f(c1) - f(c0))

# 1. Upper limits: (label, OR, lower, printed upper, printed p) [T3, T4, T5, T6]
bad = [("ANC>=1 adj T3/T8", 15.3, .55, 40.1, .108), ("ANC4+ adj T3/T8", 3.8, .09, 95.6, .478),
       ("ANC timing adj T3/T8", 3.4, .06, 87.6, .549), ("donor practice crude T4", 12.8, 1.10, 13.6, .046),
       ("donor practice adj T4", 54.6, .41, 72.2, .109), ("donor knowledge crude T5", 35, .13, 95.0, .209),
       ("donor knowledge adj T5", 35, .13, 96.0, .210), ("convulsion pregnancy adj T6", 10.2, .81, 98, .072),
       ("foul discharge crude T6", 8.1, .45, 97.8, .156)]
print("1. Upper limits")
for n, o, l, u, p in bad:
    U, pl, pu = o * o / l, p_from(o, l), p_from(o, u)
    print(f"  {n:28s} printed {u:6} implied {U:7.0f} | p printed {p} from lower {pl:.3f} from upper {pu:.4f}")
    assert U > 100 > u and abs(pl - p) < .01 and abs(pu - p) > abs(pl - p)
good = [("ANC>=1 crude", 3.6, .22, 59.1), ("skilled provider know crude", 5.5, .35, 86.3),
        ("BPCR practice crude", 6.2, .59, 64.5), ("BPCR knowledge crude", 5.6, .74, 42.3), ("GEE ANC>=1", 21.8, 2.7, 174.8)]
for n, o, l, u in good:            # neighbours with the same layout are symmetric
    assert abs(o * o / l / u - 1) < .02, n

# 2. BPCR knowledge difference-in-differences [T5]
c0, c1, i0, i1 = (189, 387), (186, 387), (88, 385), (199, 385)
print("2. BPCR knowledge: control change %.1f, DiD %.1f (printed 0.7 and 28.1)" % (100 * (186 - 189) / 387, did(c0, c1, i0, i1)))
assert round(48.1 - 48.8, 1) == -.7 and round(28.8 - (48.1 - 48.8), 1) == 29.5 and round(28.8 - .7, 1) == 28.1

# 3. Table 3 denominators: headed 387/385; percentages need these [T2 note, DS]
print("3. Table 3 denominators")
t3 = {"delivery": [(115, 269, 42.8), (145, 267, 54.3), (150, 293, 51.2), (174, 293, 59.4)],
      "ANC>=1": [(126, 269, 46.8), (221, 269, 82.2), (159, 293, 54.3), (280, 293, 95.6)],
      "ANC4+": [(6, 269, 2.3), (84, 221, 38.0), (10, 293, 3.4), (119, 279, 42.7)],
      "timing": [(41, 126, 32.5), (197, 220, 89.6), (43, 159, 27.0), (271, 279, 97.1)]}
for k, rows in t3.items():
    for j, (x, n, pc) in enumerate(rows):
        assert abs(100 * x / n - pc) <= .11 and abs(100 * x / (387, 387, 385, 385)[j] - pc) > .5, (k, j)
assert 387 - 118 == 269 and 385 - 92 == 293 and 118 + 92 == 210
print("  first-pregnancy women absent: 118 + 92 = 210 of 772 (%.1f%%)" % (100 * 210 / 772))
print("  ANC4+ on one denominator (women with an earlier pregnancy): DiD %.1f, printed 3.6" % did((6, 269), (84, 269), (10, 293), (119, 293)))
dl = did((115, 268), (213, 380), (146, 294), (223, 382))   # second delivery-place item, asked of all women at endline [DS]
print("  delivery using item asked of all women at endline: DiD %.1f, printed -3.3" % dl); assert dl < 0
assert did((115, 269), (145, 267), (150, 293), (174, 293)) < 0

# 4. Knowledge results: printed adjusted v. fits with all women (n=1544 records) and without first pregnancies (n=1124)
print("4. Adjusted interaction: printed | fit without first pregnancies | fit with all 772 [FIT]")
fits = [("overall danger signs", (6.8, 1.43, 32.5, .016), (6.57, 1.38, 31.26, .018), (3.90, .83, 18.20, .084)),
        ("BPCR knowledge", (7.0, 1.0, 47.4, .047), (7.15, 1.04, 49.28, .046), (5.50, .78, 38.98, .088)),
        ("pregnancy danger signs", (4.0, 1.2, 13.8, .027), (3.83, 1.11, 13.14, .033), (2.72, .82, 9.08, .103)),
        ("postpartum danger signs", (5.4, 1.0, 28.0, .045), (5.25, 1.00, 27.47, .049), (3.71, .73, 18.90, .115)),
        ("delivery danger signs", (5.1, .85, 31.0, .074), (5.18, .85, 31.67, .075), (3.48, .69, 17.63, .132))]
for n, pr, mg, al in fits:
    print(f"  {n:24s} {pr} | {mg} | {al}")
    assert abs(math.log(pr[0] / mg[0])) < .06 < abs(math.log(pr[0] / al[0])), n
    assert abs(p_from(al[0], al[2]) - al[3]) < .004 and al[3] > .05
crude = [("overall", 3.5, 3.57), ("BPCR", 5.6, 5.57), ("pregnancy", 2.8, 2.76), ("delivery", 3.4, 3.40), ("postpartum", 3.4, 3.47)]
assert all(abs(a / b - 1) < .03 for _, a, b in crude)      # printed crude ORs match the fit on ALL women
for n, all_, sub in [("overall", [(249, 387), (312, 387), (163, 385), (318, 385)], [(203, 269), (213, 269), (146, 293), (242, 293)]),
                     ("BPCR", [c0, c1, i0, i1], [(165, 269), (133, 269), (81, 293), (151, 293)])]:   # [T4, T5, DS]
    print(f"  unadjusted DiD {n}: all women {did(*all_):.1f}, without first pregnancies {did(*sub):.1f}")
    assert did(*sub) > did(*all_) + 5
for p in (.016, .027, .045, .047):                         # 20 clusters: t reference with 18 df
    print("  printed p %.3f -> t(18) p %.3f" % (p, 2 * tdist.sf(norm.isf(p / 2), 18)))
assert 2 * tdist.sf(norm.isf(.047 / 2), 18) > .05

# 5. 'At least two signs in each phase' (text) v. coded as two of three phases [DS]
print("5. Overall knowledge: coded rule DiD %.1f; all three phases %.1f" % (
    did((249, 387), (312, 387), (163, 385), (318, 385)), did((166, 387), (262, 387), (103, 385), (271, 385))))

# 6. First-trimester ANC if endline codes 1-4 are trimesters (code 1 = first) [DS]; printed DiD 13 [T3]
tri = did((41, 126), (97, 220), (43, 159), (133, 279))
print("6. ANC timing as trimesters: control %.1f%%, intervention %.1f%%, DiD %.1f" % (100 * 97 / 220, 100 * 133 / 279, tri))
assert round(tri, 1) == 9.1 and 220 - 23 == 197 and 279 - 8 == 271
print("   without code 4: control %.1f%%, intervention %.1f%%" % (100 * 97 / 197, 100 * 133 / 271))

# 7. Small table slips [T6, DS]
assert round(100 * 122 / 360, 1) == 33.9 and round(100 * 114 / 373, 1) == 30.6 and round(100 * 144 / 373, 1) == 38.6
print("7. Postpartum headache: 122/360 = 33.9 (printed 39.9); 114/373 = 30.6 (printed 144 (30.6))")
print("ALL ASSERTIONS PASSED")
