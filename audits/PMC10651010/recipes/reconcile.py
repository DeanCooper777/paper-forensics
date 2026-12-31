"""PMC10651010 (Gezer chronology): self-contained checks. The stratigraphic phase model is NOT rebuilt."""
import numpy as np
from scipy.stats import chi2

# Table 3: stratum, lab number, 14C age, 1 sigma
T3 = [("7","Beta-436536",2730,30),("7","GrM-13324",2761,15),("7","GrM-13325",2762,15),("7","OZX993",2815,20),
 ("7","OZZ478",2850,25),("7","Beta-436537",2830,30),("7","OZZ479",2840,25),("7","OZX994",2845,20),("7","OZV267",2860,20),
 ("8","OZZ477",2785,25),("8","OZX995",2815,25),("8","Beta-436539",2800,30),("8","Beta-436538",2940,30),("8","Beta-436540",2980,30),
 ("9","Beta-436533",2830,30),
 ("10A","Beta-436535",2900,30),("10A","Beta-436534",2910,30),("10A","OZZ480",2895,25),("10A","OZX996",2945,25),
 ("10B","GrM-10988",2875,18),("10B","OZZ481",2865,25),("10B","OZX997",2940,25),
 ("11","GrM-10990",2873,18),("11","OZV272",2930,25),("11","OZV273",2955,20),("11","OZV270",2990,20),("11","OZV275",2990,20),
 ("12B","GrM-13322",2961,15),("12B","Beta-436532",2970,30),("12B","GrM-10986",2979,17),("12B","SANU-60015",3005,32),
 ("12B","ETH-92839",2977,22),("12B","GrM-13319",3005,15),("12B","GrM-13317",3092,15),("12B","GrM-13321",3090,15)]
d = {r[1]: r[2:] for r in T3}
n = lambda p: sum(r[1].startswith(p) for r in T3)
# Methods, Radiocarbon dating: 35 dates; ANSTO 15, Groningen 9, Beta 9
assert (len(T3), n("OZ"), n("GrM"), n("Beta")) == (35, 15, 9, 9)

def combine(*ks):
    a = np.array([d[k][0] for k in ks], float); w = 1/np.array([d[k][1] for k in ks], float)**2
    m = (a*w).sum()/w.sum(); q = ((a-m)**2*w).sum()
    return m, w.sum()**-.5, q, chi2.sf(q, len(ks)-1)

# Five same-seed pairs combined in the S1 Appendix code, then the sixth asterisked pair
for p in (("OZX993","OZZ478"),("OZX994","OZZ479"),("OZX995","OZZ477"),("OZX996","OZZ480"),("GrM-10988","OZZ481"),("GrM-10990","OZV272")):
    m, s, q, pv = combine(*p); print("pair", p, f"{m:.1f}+/-{s:.1f} chi2={q:.2f} p={pv:.3f}"); assert pv > .05
# Four measurements (three or more seeds) from Stratum 7 destruction debris, locus 81002
m, s, q, pv = combine("OZX993","OZZ478","GrM-13324","GrM-13325")
print(f"locus 81002: chi2={q:.2f} df=3 p={pv:.4f}"); assert pv < .01
# Same deposit 94052, two seeds of different species, one measured on humics
m, s, q, pv = combine("GrM-13319","GrM-13317"); print(f"locus 94052 GrM pair: chi2={q:.2f} p={pv:.5f}"); assert pv < .001

# IntCal20 (Reimer et al. 2020): cal BP, 14C age, sigma; every 10 years, 2720-3060 cal BP
C = np.array([(2720,2534,12),(2730,2573,11),(2740,2588,11),(2750,2621,11),(2760,2672,11),(2770,2692,11),(2780,2710,11),
 (2790,2734,12),(2800,2739,12),(2810,2739,18),(2820,2733,18),(2830,2720,18),(2840,2719,18),(2850,2749,17),(2860,2771,17),
 (2870,2782,19),(2880,2805,17),(2890,2822,18),(2900,2815,16),(2910,2803,18),(2920,2807,17),(2930,2819,16),(2940,2827,18),
 (2950,2829,17),(2960,2852,15),(2970,2878,18),(2980,2873,16),(2990,2866,18),(3000,2889,16),(3010,2906,18),(3020,2898,18),
 (3030,2901,17),(3040,2904,17),(3050,2897,18),(3060,2906,15)], float)
def cal95(a, s):
    g = np.arange(775, 1110); bp = g+1949.
    v = s*s+np.interp(bp, C[:,0], C[:,2])**2
    p = np.exp(-(a-np.interp(bp, C[:,0], C[:,1]))**2/2/v)/np.sqrt(v); p /= p.sum()
    o = np.argsort(-p); k = o[:np.searchsorted(np.cumsum(p[o]), .954)+1]
    return int(g[k].max()), int(g[k].min())
# The three retained Stratum 8 measurements, all locus 71037
m, s, q, pv = combine("OZX995","OZZ477","Beta-436539"); r = cal95(m, s)
print(f"Stratum 8 retained: {m:.0f}+/-{s:.1f} chi2={q:.2f} p={pv:.2f}; unmodelled 95.4% {r[0]}-{r[1]} BC")
assert pv > .05 and 995 <= r[0] <= 1015 and 897 <= r[1] <= 917

# S1 Table, 95.4% ranges (BC) by model: End 7, Start 8, Transition 8 to 7
S1 = {"A":((977,848),(1077,951),(1006,933)),"B":((970,857),(1023,942),(991,930)),"C":((969,838),(1022,935),(987,923)),
      "B+offset":((925,827),(1009,927),(980,918))}
for k, (e7, s8, t87) in S1.items():
    inside = e7[0] >= 830 >= e7[1]
    print(f"{k:9s} End 7 {e7} contains 830 BC: {inside}; Start 8 {s8} before 900 BC: {s8[1] > 900}")
    assert inside == (k == "B+offset") and s8[1] > 900 and t87[1] > 900
# Discussion: gap between Transition 8 to 7 and 925 BC is <10 y (95.4%) and <20 y (68.3%, 969-940)
assert 930-925 < 10 and 940-925 < 20
print("all checks passed")
