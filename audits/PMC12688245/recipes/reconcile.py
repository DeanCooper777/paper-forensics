"""Reconciliation for 10.1080/21645515.2025.2588874 (PMC12688245) / NCT03537508.
All inputs are typed in from the named source. No network or file access."""
import math
from scipy.stats import beta

TOL = 0.0501  # one-decimal rounding


def cp(k, n):  # Clopper-Pearson, the paper's stated method for proportions
    lo = 0.0 if k == 0 else 100 * beta.ppf(0.025, k, n - k + 1)
    hi = 100.0 if k == n else 100 * beta.ppf(0.975, k + 1, n - k)
    return lo, hi


def wilson(k, n, z=1.959964):
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def newcombe(a, m, b, n):  # Wilson score difference, no continuity correction (stated method)
    p, q = a / m, b / n
    (l1, u1), (l2, u2) = wilson(a, m), wilson(b, n)
    d = p - q
    return (100 * d, 100 * (d - math.hypot(p - l1, u2 - q)), 100 * (d + math.hypot(u1 - p, q - l2)))


# 1. Co-primary results. Counts: Supp Table S17 (dose 4), S16 (dose 3).
#    Differences and CIs: registry primary outcome analyses; Figures 1 and 2 print them to 1 decimal.
primary = {
    "dose4 A": (398, 501, 173, 223, 1.86, -4.38, 8.64),
    "dose4 C": (514, 530, 210, 238, 8.75, 4.80, 13.60),
    "dose4 Y": (504, 523, 215, 233, 4.09, 0.68, 8.44),
    "dose4 W": (527, 540, 241, 250, 1.19, -1.18, 4.45),
    "dose3 A": (664, 852, 277, 409, 10.21, 4.98, 15.59),
    "dose3 C": (827, 835, 384, 421, 7.83, 5.31, 10.96),
    "dose3 Y": (846, 861, 388, 423, 6.53, 4.01, 9.62),
    "dose3 W": (871, 883, 407, 438, 5.72, 3.44, 8.57),
}
for name, (a, m, b, n, *rep) in primary.items():
    got = newcombe(a, m, b, n)
    assert all(abs(x - y) < 0.0051 for x, y in zip(got, rep)), (name, got)
    assert rep[1] > -10, name  # margin: Statistical methods
print("OK co-primary: 8/8 differences and CIs reproduced; all lower limits > -10")

# 2. Routine-vaccine response-rate comparisons. Counts: Supp Table S6. Results and margins: Table 2.
routine = {
    "HepB": (754, 765, 341, 348, 0.57, -0.95, 2.75, 10),
    "PRP 0.15": (873, 882, 405, 420, 2.55, 0.89, 4.84, 5),
    "PRP 1.0": (805, 882, 360, 420, 5.56, 1.90, 9.60, 10),
    "Polio1 y1": (839, 839, 412, 412, 0, -0.46, 0.92, 5),
    "Polio2 y1": (838, 838, 406, 406, 0, -0.46, 0.94, 5),
    "Polio3 y1": (854, 854, 415, 415, 0, -0.45, 0.92, 5),
    "Rotavirus": (603, 663, 298, 321, -1.88, -5.26, 2.00, 10),
    "Measles": (646, 662, 293, 301, 0.24, -1.73, 2.90, 10),
    "Mumps": (630, 660, 294, 301, -2.22, -4.44, 0.53, 10),
    "Rubella": (648, 662, 295, 301, -0.12, -1.89, 2.32, 10),
    "Varicella": (638, 662, 285, 301, 1.69, -0.96, 5.05, 10),
    "PRP 1.0 y2": (292, 297, 123, 125, -0.08, -2.57, 4.08, 10),
    "Polio1 y2": (286, 286, 122, 122, 0, -1.33, 3.05, 5),
    "Polio2 y2": (291, 291, 122, 122, 0, -1.30, 3.05, 5),
    "Polio3 y2": (289, 289, 122, 122, 0, -1.31, 3.05, 5),
    "PT": (269, 273, 119, 121, 0.19, -2.35, 4.46, 10),
    "FHA": (264, 273, 117, 121, 0.01, -3.48, 5.14, 10),
    "PRN": (263, 273, 118, 121, -1.18, -4.55, 3.67, 10),
    "FIM": (268, 273, 118, 121, 0.65, -2.24, 5.32, 10),
}
for name, (a, m, b, n, d, lo, hi, margin) in routine.items():
    got = newcombe(a, m, b, n)
    assert all(abs(x - y) < 0.0051 for x, y in zip(got, (d, lo, hi))), (name, got)
    assert lo > -margin, name
print("OK routine vaccines: 19/19 rate differences reproduced; all margins met")

# 3. GMC ratios. GMCs: Supp Table S6 / registry. Ratios and lower limits: Table 2.
#    Tolerance allows for GMCs being rounded to 3 significant figures.
gmc = [  # (G1 GMC, G2 GMC, reported ratio, reported lower limit, margin)
    (272, 308, .881, .728, 2/3), (75.8, 78.6, .964, .880, 2/3), (95.7, 98.6, .970, .887, 2/3),
    (39.4, 42.1, .938, .830, 2/3), (309, 311, .996, .892, 2/3),
    (2.26, 1.93, 1.17, 1.05, .5), (.607, .544, 1.12, 1.02, .5), (1.46, 1.33, 1.10, 1.01, .5),
    (1.54, 1.26, 1.23, 1.11, .5), (4.01, 3.34, 1.20, 1.09, .5), (2.47, 1.97, 1.26, 1.09, .5),
    (3.48, 3.40, 1.02, .946, .5), (1.88, 1.61, 1.17, 1.06, .5), (6.95, 7.17, .970, .870, .5),
    (1.95, 1.82, 1.07, .983, .5), (2.21, 2.00, 1.10, 1.01, .5), (3.36, 2.98, 1.13, 1.03, .5),
    (1.59, 1.30, 1.22, 1.09, .5),
    (3.81, 3.44, 1.11, .980, .5), (.771, .751, 1.03, .927, .5), (2.08, 2.00, 1.04, .933, .5),
    (2.70, 2.46, 1.10, .980, .5), (9.65, 9.51, 1.01, .912, .5), (7.41, 6.37, 1.16, 1.03, .5),
    (5.40, 6.04, .894, .806, .5), (3.53, 3.62, .976, .871, .5), (7.80, 9.20, .847, .752, .5),
    (2.60, 2.92, .890, .799, .5), (6.19, 5.86, 1.06, .945, .5), (6.49, 6.01, 1.08, .967, .5),
    (3.88, 3.41, 1.14, .999, .5),
]
for g1, g2, r, lo, margin in gmc:
    assert abs(g1 / g2 - r) / r < 0.01 and lo > margin, (g1, g2, r)
print("OK GMC ratios: 31/31 agree within rounding; all margins met")

# 4. Safety. Table 3 (percent, CI) and registry adverse events module.
N1, N2 = 1727, 867
for k, n, pct, lo, hi in [
    (99, N1, 5.7, 4.7, 6.9), (38, N2, 4.4, 3.1, 6.0),   # SAE, whole study; registry 99 and 38
    (39, N1, 2.3, 1.6, 3.1), (11, N2, 1.3, 0.6, 2.3),   # SAE within 30 days
    (13, N1, 0.8, 0.4, 1.3), (5, N2, 0.6, 0.2, 1.3),    # AESI, whole study
    (930, N1, 53.9, 51.5, 56.2), (467, N2, 53.9, 50.5, 57.2),  # unsolicited AE
    (1050, N1, 60.8, 58.5, 63.1), (526, N2, 60.7, 57.3, 63.9),  # MAAE
]:
    l, h = cp(k, n)
    assert max(abs(100 * k / n - pct), abs(l - lo), abs(h - hi)) < TOL, (k, n)
# Events: Supp Table S20 "During the study" 140 and 53; registry SAE event totals 140 and 53.
# S20 30-day SAE events by vaccination visit add up to the any-dose row.
assert 10 + 8 + 21 + 8 + 2 == 49 and 7 + 2 + 3 + 0 + 3 == 15
# AESI: Supp Table S19 "13 participants ... 17 AESIs" and "5 participants ... 6 AESIs";
# registry SAE terms febrile convulsion, seizure, infantile spasms, seizure-like, epilepsy.
assert 11 + 4 + 1 + 1 == 17 and 4 + 1 + 1 == 6   # events, S19 and registry
assert 8 + 3 + 1 + 1 == 13 and 3 + 1 + 1 == 5    # participants, registry terms
# Related SAEs: article Safety text "two participants"; S19 one per group.
assert 1 + 1 == 2
# Deaths: one in Group 1, none in Group 2 in Table 3, S19 and registry.
print("OK safety: SAE, AESI, related SAE and death counts agree")

# 5. Flow. Supp Figure S2 discontinuations (AE, PD, LFU, VW) against registry drop reasons.
g1a, g1b, g2a, g2b = (2, 41, 47, 167), (0, 24, 39, 96), (0, 35, 43, 96), (1, 13, 17, 53)
assert [a + b for a, b in zip(g1a, g1b)] == [2, 65, 86, 263]
assert [a + b for a, b in zip(g2a, g2b)] == [1, 48, 60, 149]
for randomized, drops, completed in [(1167, g1a, 910), (579, g1b, 420), (588, g2a, 414), (293, g2b, 209)]:
    assert randomized - sum(drops) == completed
assert 910 + 420 == 1330 and 414 + 209 == 623 and 1330 + 623 == 1953 and 1746 + 881 == 2627
print("OK flow: arms, discontinuations and completers agree with registry")

# 6. DOES NOT RECONCILE: anti-polio 3 at 1:8 after the 15-month vaccinations.
s13_polio3 = (296, 297, 124, 125)   # Supp Table S13, Anti-polio 3 row
s13_prp015 = (296, 297, 124, 125)   # Supp Table S13, PRP >=0.15 row, directly below
s6_polio3 = (289, 289, 122, 122)    # Supp Table S6; same denominators and 100% in registry
s13_polio3_gmt_M = (289, 122)       # Supp Table S13, Anti-polio 3 GMT row
assert s13_polio3 != s6_polio3 and s13_polio3 == s13_prp015
assert (s13_polio3[1], s13_polio3[3]) != s13_polio3_gmt_M == (s6_polio3[1], s6_polio3[3])
print("MISMATCH S13 anti-polio 3: 296/297, 124/125 vs 289/289, 122/122 in S6 and registry")

# 7. DOES NOT RECONCILE: Supp Figure S2, Group 2b, V06 "Included in SafAS5, N=425".
randomized_2b, dose4_2b, blood_v06_2b, safas5_2b, safas5_2a = 293, 231, 201, 425, 425
assert safas5_2b > randomized_2b > dose4_2b > blood_v06_2b and safas5_2b == safas5_2a
print("MISMATCH Figure S2: Group 2b SafAS5 N=425 exceeds the 293 randomized; equals Group 2a value")

# 8. Context for needs_review: GMCs 30 days after the 15-month vaccinations, Supp Table S13.
#    Ratio CIs are approximate, derived here from the printed CIs on the log scale.
s13 = {"PRP": ((25.8, 22.5, 29.6), (46.7, 36.5, 59.8)), "PT": ((149, 135, 165), (206, 175, 244)),
       "PRN": ((150, 132, 170), (240, 197, 291))}
for name, (x, y) in s13.items():
    r = x[0] / y[0]
    se = math.hypot(math.log(x[2] / x[1]), math.log(y[2] / y[1])) / (2 * 1.96)
    hi = r * math.exp(1.96 * se)
    assert x[2] < y[1] and hi < 1
    print(f"NOTE {name}: Group 1b/2b GMC ratio {r:.2f} (approx 95% CI {r*math.exp(-1.96*se):.2f} to {hi:.2f})")
print("DONE")
