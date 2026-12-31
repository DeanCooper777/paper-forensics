"""PMC10127610 (10.1128/mbio.00499-23): recompute the tests and reconcile the counts. scipy only."""
from scipy.stats import chi2_contingency, fisher_exact

def chi(t, yates):
    r = chi2_contingency(t, correction=yates)
    return float(r[0]), float(r[1])
def fis(t):
    return float(fisher_exact(t)[1])
def pct(a, b):
    return 100 * a / b

# --- Table 1: rows as unvaccinated, partial, full, total ---
T1 = {
 'year': [(24,1,1,26),(9,1,6,16),(10,3,4,17),(2,3,2,7),(0,3,2,5),(1,1,2,4),(2,3,2,7)],
 'age': [(14,12,12,38),(8,1,5,14),(13,0,0,13),(9,1,1,11),(4,1,1,6)],
 'presentation': [(21,5,9,35),(16,3,5,24),(9,6,2,17),(0,0,1,1),(2,1,2,5)],
 'microbiology': [(17,11,11,39),(31,4,8,43)]}
P1 = {
 'year': [(50.0,6.7,5.3,31.7),(18.8,6.7,31.6,19.5),(20.8,20.0,21.1,20.7),(4.2,20.0,10.5,8.5),(0,20.0,10.5,6.1),(2.1,6.7,10.5,4.9),(4.2,20.0,10.5,8.5)],
 'age': [(29.2,80.0,63.2,46.3),(16.7,6.7,26.3,17.1),(27.1,0,0,15.9),(18.8,6.7,5.3,13.4),(8.3,6.7,5.3,7.3)],
 'presentation': [(43.8,33.3,47.4,42.7),(33.3,20.0,26.3,29.3),(18.8,40.0,10.5,20.7),(0,0,5.3,1.2),(4.2,6.7,10.5,6.1)],
 'microbiology': [(35.4,73.3,57.9,47.6),(64.6,26.7,42.1,52.4)]}
N = (48, 15, 19, 82)
for k, rows in T1.items():
    assert tuple(map(sum, zip(*rows))) == N, k
    for r, p in zip(rows, P1[k]):
        assert sum(r[:3]) == r[3]
        assert all(abs(pct(a, n) - q) < 0.06 for a, n, q in zip(r, N, p)), (k, r)
print('Table 1: all totals and percentages reconcile')

# --- MenDeVAR status: Results text, Table 2, Fig 2, Fig 4 ---
# (match, no match, insufficient data, inadequate DNA)
un = (20, 0, 14, 14)   # text: 20 and 14; Fig 4a: no red segment, 'inadequate DNA' segment = remainder
pa = (7, 2, 6, 0)      # text; Fig 4b
fu = (0, 2, 15, 2)     # text; Table 2 rows; Fig 4c
assert (sum(un), sum(pa), sum(fu)) == (48, 15, 19)
print('undetermined: unvaccinated', un[2]+un[3], '(abstract says 14); full', fu[2]+fu[3], '(abstract says 17)')
assert un[2] + un[3] == 28 and fu[2] + fu[3] == 17

# --- main test: 'chi2 = 14.08; P = 0.0002' for 0/19 vs 20/48 [printed 22.7%] ---
printed = [[0, 19], [20, 28]]
typed = [[0, 17], [20, 14]]      # inadequate-DNA cases dropped; 34 = 20 + 14 insufficient data (derived, not printed as a denominator)
for name, t in (('printed', printed), ('inadequate DNA excluded', typed)):
    for y in (False, True):
        print(name, 'Yates' if y else 'Pearson', 'chi2=%.2f P=%.5f' % chi(t, y))
    print('   Fisher P=%.5f' % fis(t))
assert round(chi(printed, False)[0], 2) == 11.29 and round(chi(printed, True)[0], 2) == 9.38
assert round(chi(typed, True)[0], 2) == 14.08 and round(chi(typed, True)[1], 4) == 0.0002
assert round(pct(20, 48), 1) == 41.7 and round(pct(10, 44), 1) == 22.7

# --- age test: 'chi2 = 13.73; P = 0.0002' ---
age = [[14, 24], [34, 10]]       # <1 y, >=1 y ; no dose, any dose (Table 1)
print('age test Pearson chi2=%.2f P=%.5f' % chi(age, False))
assert round(chi(age, False)[0], 2) == 13.73

# --- handling of undetermined cases ---
det = [[0, 2], [20, 0]]
wgs = [[0, 11], [11, 6]]         # culture/WGS isolates only, 11 of 17 read from Fig 3 colours only
print('determined only Fisher P=%.5f; WGS only Fisher P=%.5f' % (fis(det), fis(wgs)))
assert round(fis(det), 4) == 0.0043 and fis(wgs) < 0.001
for base, n1, n0 in (('all cases', 19, 48), ('inadequate DNA excluded', 17, 34)):
    k = next(k for k in range(n1 + 1) if fis([[k, n1-k], [20, n0-20]]) >= 0.05)
    print(base, ': Fisher P first >=0.05 with', k, 'full-vaccinated cases reclassified as matches (unvaccinated held at 20), P=%.3f' % fis([[k, n1-k], [20, n0-20]]))
    if n1 == 19: assert k == 3
    else: assert k == 5

# --- doses: Table 3, Results ---
partial_1 = 8 + 3; partial_2 = 1 + 3; full_2 = 17; full_3 = 2
assert partial_1 + partial_2 == 15 and full_2 + full_3 == 19
two_plus = partial_2 + full_2 + full_3
vp_two_plus = 1 + 2              # Results: 1 exact-match and 2 cross-reactive cases 'received 2 doses'
print('children with >=2 doses', two_plus, 'of whom vaccine-preventable', vp_two_plus)
assert (two_plus, vp_two_plus) == (23, 3)
for t in ([[3, 20], [20, 28]], [[3, 18], [20, 14]]):
    print('>=2 doses vs none', t, 'Fisher P=%.4f' % fis(t))

# --- calendar time, Table 1 ---
print('cases in 2015/16-2017/18: unvaccinated %d/48 (%.1f%%), full %d/19 (%.1f%%)' % (43, pct(43,48), 11, pct(11,19)))
assert 24+9+10 == 43 and 1+6+4 == 11

# --- Table 2 clonal complexes, in row order ---
cc = [None,'32','461','269','35',None,None,'269','213','461',None,'213','32','213',None,None,'461','213','41/44']
assert len(cc) == 19 and cc.count('41/44') == 1 and sum(c is not None for c in cc) == 13
days = {'60849': 313}            # Table 2, 2 doses; Table 3 limit for full status is 9 months
assert days['60849'] > 9 * 30.44

# --- in-text percentages, unvaccinated paragraph (n = 48) ---
for a, printed_p in ((17, 40), (31, 74)):
    print(f'{a}/48 = {pct(a,48):.1f}% (printed {printed_p}%)')
    assert abs(pct(a, 48) - printed_p) > 1
nhba2_text, nhba2_fig4b = 3, 2    # Results para 8 '3/11'; Fig 4b bar, read from the figure
assert nhba2_text != nhba2_fig4b
print('ALL CHECKS PASSED')
