"""PMC8826015 / NCT03547167: recompute reported numbers. Values are typed from the sources named in comments."""
import math
from scipy.stats import beta


def cp(x, n):
    """Clopper-Pearson 95% CI in percent; one-sided 95% upper limit when x = 0 (matches the zero cells)."""
    if x == 0:
        return 0.0, 100 * (1 - 0.05 ** (1 / n))
    return 100 * beta.ppf(.025, x, n - x + 1), 100 * beta.ppf(.975, x + 1, n - x)


def near(a, b, d=1):
    return abs(a - b) <= 0.5 * 10 ** -d + 1e-6


# --- Paper Tables 2 and 3: (count, %, CI low, CI high) for V114 then PCV13; None = no CI printed
T2 = [  # n = 1134, 378
    (960, 84.7, 82.4, 86.7, 312, 82.5, 78.3, 86.2),      # any AE
    (893, 78.7, None, None, 272, 72.0, None, None),      # injection site
    (707, 62.3, None, None, 238, 63.0, None, None),      # systemic
    (925, 81.6, 79.2, 83.8, 293, 77.5, 73.0, 81.6),      # vaccine-related AE
    (555, 48.9, None, None, 176, 46.6, None, None),      # related systemic
    (49, 4.3, 3.2, 5.7, 12, 3.2, 1.7, 5.5),              # any SAE
    (0, 0, 0, .3, 0, 0, 0, .8),                          # related SAE
    (3, .3, .1, .8, 2, .5, .1, 1.9),                     # deaths
    (860, 75.8, 73.2, 78.3, 260, 68.8, 63.8, 73.4),      # pain
    (246, 21.7, 19.3, 24.2, 84, 22.2, 18.1, 26.8),       # swelling
    (171, 15.1, 13.0, 17.3, 53, 14.0, 10.7, 17.9),       # erythema
    (389, 34.3, 31.5, 37.1, 139, 36.8, 31.9, 41.9),      # fatigue
    (327, 28.8, 26.2, 31.6, 100, 26.5, 22.1, 31.2),      # myalgia
    (300, 26.5, 23.9, 29.1, 94, 24.9, 20.6, 29.5),       # headache
    (144, 12.7, 10.8, 14.8, 44, 11.6, 8.6, 15.3),        # arthralgia
]
T3 = [  # n = 1036, 345
    (787, 76.0, 73.2, 78.5, 264, 76.5, 71.7, 80.9),
    (739, 71.3, None, None, 241, 69.9, None, None),
    (528, 51.0, None, None, 179, 51.9, None, None),
    (766, 73.9, 71.2, 76.6, 250, 72.5, 67.4, 77.1),
    (447, 43.1, None, None, 151, 43.8, None, None),
    (3, .3, .1, .8, 3, .9, .2, 2.5),                     # any SAE
    (0, 0, 0, .3, 1, .3, 0, 1.6),                        # related SAE
    (0, 0, 0, .3, 0, 0, 0, .9),                          # deaths
    (713, 68.8, 65.9, 71.6, 231, 67.0, 61.7, 71.9),
    (305, 29.4, 26.7, 32.3, 111, 32.2, 27.3, 37.4),
    (234, 22.6, 20.1, 25.3, 88, 25.5, 21.0, 30.5),
    (312, 30.1, 27.3, 33.0, 106, 30.7, 25.9, 35.9),
    (250, 24.1, 21.6, 26.9, 88, 25.5, 21.0, 30.5),
    (220, 21.2, 18.8, 23.9, 73, 21.2, 17.0, 25.9),
    (124, 12.0, 10.1, 14.1, 38, 11.0, 7.9, 14.8),
]
bad = []
for name, rows, ns in (("T2", T2, (1134, 378)), ("T3", T3, (1036, 345))):
    for i, r in enumerate(rows):
        for (x, p, lo, hi), n in zip((r[:4], r[4:]), ns):
            if not near(100 * x / n, p):
                bad.append((name, i, x, n, p, 100 * x / n))
            if lo is not None:
                a, b = cp(x, n)
                if not (near(a, lo) and near(b, hi)):
                    bad.append((name, i, x, n, (lo, hi), (a, b)))
print("Tables 2-3 cells not reproduced:", bad)
assert not bad

# --- Paper Table 1: vaccinated 1133 + 379 = 1512; partitions (V114, PCV13)
parts = {
    "sex": [(581, 200), (552, 179)],
    "age": [(329, 105), (351, 112), (453, 162)],
    "race": [(580, 191), (445, 148), (43, 18), (33, 11), (15, 8), (17, 3)],
    "ethnicity": [(982, 337), (135, 39), (8, 1), (8, 2)],
    "site": [(439, 148), (694, 231)],
    "risk factors": [(285, 96), (620, 207), (228, 76)],
    "risk x age": [(131, 49), (147, 40), (51, 16), (99, 26), (194, 63), (58, 23), (55, 21), (279, 104), (119, 37)],
}
for k, v in parts.items():
    assert tuple(map(sum, zip(*v))) == (1133, 379), k
single = [(165, 56), (163, 53), (157, 51), (57, 20), (50, 18), (28, 9)]
assert tuple(map(sum, zip(*single))) == (620, 207)

# --- Flow: registry participantFlowModule; paper Results "91.6% completing", "91.2% received PPSV23"
assert 1135 + 380 == 1515 and 1038 + 97 == 1135 and 350 + 30 == 380
assert 34 + 59 + 4 == 97 and 12 + 1 + 15 + 2 == 30
assert near(100 * (1038 + 350) / 1515, 91.6) and near(100 * (1035 + 346) / 1515, 91.2)
# one PCV13 participant received V114: as-randomized to as-treated denominators
assert (1133 + 1, 379 - 1) == (1134, 378) and (1035 + 1, 346 - 1) == (1036, 345)

# --- FLAG: Results text, OPA GMT ratios for 13 shared serotypes "ranging from 0.75 for serotype 7F to 1.85 for serotype 18C"
# Supplementary Figure 1a, Day 30: serotype: (V114 GMT, PCV13 GMT, printed ratio)
OPA = {"1": (270.4, 261.2, 1.03), "3": (199.2, 155.9, 1.28), "4": (1423.1, 2593.0, .55), "5": (564.9, 710.9, .79),
       "6A": (12900.5, 11498.0, 1.12), "6B": (10208.7, 7094.2, 1.44), "7F": (5688.4, 7625.5, .75),
       "9V": (3324.8, 4043.2, .82), "14": (5213.4, 5863.0, .89), "18C": (5700.5, 3082.7, 1.85),
       "19A": (5313.1, 5883.5, .90), "19F": (3270.1, 3286.5, .99), "23F": (4847.0, 3882.1, 1.25)}
for s, (a, b, r) in OPA.items():
    # ratio range allowed by the one-decimal rounding of the printed GMTs
    assert (a - .05) / (b + .05) <= r + .005 and (a + .05) / (b - .05) >= r - .005, s
low = min(OPA, key=lambda s: OPA[s][2])
second = sorted(OPA, key=lambda s: OPA[s][2])[1]
print("lowest OPA GMT ratio: serotype", low, OPA[low][2], "| next: serotype", second, OPA[second][2])
assert low == "4" and OPA["4"][2] == .55 and OPA["4"][2] < .75 and second == "7F"
assert max(OPA, key=lambda s: OPA[s][2]) == "18C"
# independent check with observed GMTs (registry primary outcome; Supplementary Table 5)
assert round(1416.0 / 2576.1, 2) == .55
# IgG sentence, Supplementary Figure 2a: 0.52 (serotype 4) to 1.53 (18C) does reconcile
IGG = [.76, 1.18, .52, .83, 1.10, 1.49, .73, .82, .94, 1.53, .84, .99, 1.21]
assert min(IGG) == .52 and max(IGG) == 1.53

# --- Deaths and disposition: paper Figure 1 vs registry participantFlowModule (V114, PCV13)
fig1 = {"randomized": (1135, 380), "PCV": (1133, 379), "PPSV23": (1035, 346), "completed": (1038, 350),
        "discontinued": (97, 30), "lost": (59, 15), "withdrawal": (34, 12), "deaths": (4, 2), "screen failure": (0, 1)}
registry = {"randomized": (1135, 380), "PCV": (1133, 379), "PPSV23": (1035, 346), "completed": (1038, 350),
            "discontinued": (97, 30), "lost": (59, 15), "withdrawal": (34, 12), "deaths": (4, 2), "screen failure": (0, 1)}
assert fig1 == registry
assert 2012 - 497 == 1515 and 494 + 1 + 1 + 1 == 497                         # Figure 1 screening
assert (1135 - 1035, 380 - 346) == (100, 34)                                # Figure 1: not vaccinated with PPSV23
# Table 2 (Day 1 to Month 6) has 3 and 2 deaths, a subset of the trial totals; timing of the other V114 death is not stated
assert all(t2 <= total for t2, total in zip((3, 2), fig1["deaths"]))
# Per-protocol n by visit (Day 1, Day 30, Month 6, Month 7): Figure 1 vs largest n in Supplementary Table 7 (serotype 1 GMC row)
f_pp = [(1104, 1019, 947, 844), (369, 343, 316, 283)]
s_pp = [(1105, 1020, 947, 844), (370, 343, 316, 283)]
diff = [tuple(b - a for a, b in zip(x, y)) for x, y in zip(f_pp, s_pp)]
print("Supplementary Table 7 n minus Figure 1 PP n:", diff)
assert diff == [(1, 1, 0, 0), (1, 0, 0, 0)]                                 # does not reconcile: off by one in three cells

# --- Registry record only: three posted entries do not fit their own CI; the paper's values do
assert near(100 * 100 / 378, 26.5) and not near(100 * 100 / 378, 25.5)       # PCV13 myalgia: registry 25.5
assert round(math.sqrt(3.36 * 3.94), 2) == 3.64                              # 7F IgG Month 7: registry 3.46, Suppl. Table 7 3.64
assert near(cp(184, 332)[0], 49.9) and not near(cp(184, 332)[0], 49.0)       # 9V OPA >=4-fold: registry lower limit 49.0

# --- 6A, Supplementary Table 5, Month 6 to Month 7 fourfold OPA rise (V114, PCV13). Methods does not list 6A in PPSV23
PPSV23 = "1 2 3 4 5 6B 7F 8 9N 9V 10A 11A 12F 14 15B 17F 18C 19A 19F 20 22F 23F 33F".split()
assert len(PPSV23) == 23 and "6A" not in PPSV23
assert near(100 * 32 / 818, 3.9) and near(100 * 16 / 270, 5.9)
print("All assertions passed")
