"""Reconcile PMC12132927 (10.1371/journal.pone.0322905). Self-contained: numpy and scipy only, no files or network."""

def part1():
    import numpy as np
    # HC values vs (D, DtrH, P). "printed": Table S3 (S1 Appendix). "mine": TYPED IN from reproduce/reproduce.py (lemma splitting).
    printed = {"5":(2.86,2.89,2.99), "6":(1.10,.28,4.13), "12":(2.04,.06,3.54), "23":(3.82,3.47,4.83)}
    mine    = {"5":(2.90,1.33,3.69), "6":(4.95,4.72,5.82), "12":(3.57,3.51,3.79), "23":(1.47,2.01,4.84)}
    # p-values as headed in the raw-output block of the workbook embedded in the S1 Appendix (sheet knowen_HC, row 8, exp(-x))
    raw     = {"5":(.32,.99,.51), "6":(.05,.10,.12), "12":(.20,.31,.74), "23":(.58,.98,.30)}
    table1  = {"5":(.20,.31,.74), "6":(.58,.98,.30), "12":(.32,.99,.51), "23":(.05,.10,.12)}
    match = {c: min(table1, key=lambda k: np.abs(np.subtract(table1[k], raw[c])).sum()) for c in raw}
    assert match == {"5":"12", "6":"23", "12":"5", "23":"6"}
    d = lambda m: sum(np.abs(np.subtract(mine[c], printed[m[c]])).sum() for c in mine)
    same, swap = d({c:c for c in mine}), d(match); assert swap < same/2
    # Fig 2: label pixel positions read from the published image; affine fit of (HC_D, HC_DtrH, HC_P) -> pixels on 13 non-Joshua anchors
    A = np.array([(2.13,3.96,8.00,413,90),(3.99,3.92,6.75,480,220),(3.53,3.56,5.30,482,280),(3.54,3.63,4.27,480,350),(2.70,2.46,1.70,350,527),(5.67,6.95,2.37,672,478),(6.61,7.01,4.06,718,380),(6.02,5.80,4.63,641,362),(4.98,5.13,2.99,567,459),(3.62,3.76,2.85,463,442),(2.91,1.72,4.38,342,378),(-.40,.94,4.22,145,370),(5.59,6.14,2.77,641,463)])
    B = np.linalg.lstsq(np.c_[A[:,:3], np.ones(len(A))], A[:,3:], rcond=None)[0]
    fig = {"5":(245,433), "6":(486,316), "12":(371,460)}
    dist = {c: (round(float(np.hypot(*(np.r_[printed[c],1]@B - fig[c])))), round(float(np.hypot(*(np.r_[printed[match[c]],1]@B - fig[c]))))) for c in fig}
    assert all(b < 35 and a > 100 for a, b in dist.values())
    print("raw-output label -> Table 1 column:", match, "; total HC gap to rerun: as printed %.1f, relabelled %.1f" % (same, swap), "; Fig 2 distance px (as printed, relabelled):", dist)

def part2():
    import numpy as np
    # Table 3: p vs D, DtrH, P
    T = {"Deut 4":(.29,.61,.007),"Lev 26":(.011,.020,.024),"Ark 1":(.038,.044,.018),"Ark 2":(.57,.84,.46),"Chr":(6.4e-4,5.197e-6,4.957e-8),"Late Abraham":(.036,.010,2.084e-5),"Gibeah":(.019,.006,5.183e-5),"Early Jacob":(.13,.10,1.664e-3),"Esther":(.0517,.0561,1.443e-3),"Proverbs":(4.524e-6,3.578e-7,1.961e-11)}
    # "none of the three" needs all three rejected, so its p-value is the largest of the three
    m = sorted((max(v), k) for k, v in T.items()); raw = [k for p, k in m if p <= .05]
    assert raw == ["Proverbs","Chr","Gibeah","Lev 26","Late Abraham","Ark 1"]
    holm = []; 
    for i, (p, k) in enumerate(m):
        if p*(len(m)-i) > .05: break
        holm.append(k)
    bh = max([i+1 for i, (p, k) in enumerate(m) if p <= .05*(i+1)/len(m)], default=0)
    assert holm == ["Proverbs","Chr"] and bh == 2
    assert min(T["Ark 2"]) > .05 and T["Esther"][0] > .05 and T["Esther"][1] > .05
    allp = sorted((p, k, c) for k, v in T.items() for p, c in zip(v, ("D","DtrH","P"))); h30 = []
    for i, x in enumerate(allp):
        if x[0]*(30-i) > .05: break
        h30.append(x[1:])
    assert [k for k, c in h30 if c == "P"] == ["Proverbs","Chr","Late Abraham","Gibeah","Esther","Early Jacob"] and not any(k == "Ark 1" for k, c in h30)
    rej = 19+18+4; assert rej == 41 and 41+31+28 == 100   # Table S4 TN: wrong-corpus pairings rejected
    print("Holm over all 30 tests keeps:", h30, "; wrong pairings rejected in Table S4: 41/100")
    print("excluded from all three at 0.05:", raw, "; after Holm over 10 texts:", holm, "; BH count:", bh, "; Ark 2 rejected by none; Esther not rejected by D or DtrH")

def part3():
    import numpy as np
    from scipy.stats import beta, fisher_exact
    # Table 1 / S1 workbook sheet knowen_HC: chapter, expert label, p vs D, DtrH, P (rounded; labels as printed)
    T = """Deut6 D .97 .94 .27;Deut12 D .45 .03 .0525;Deut13 D .64 .75 .17;Deut15 D .19 .33 .14;Deut16 D .38 .28 .26;Deut18 D .54 .41 .26;Deut19 D .47 .35 .10;Deut26 D .87 .74 .49;Deut28 D .23 .07 .000241;Deut8 H .37 .36 .10;Deut9 H .16 .33 .0473;Deut10 H .61 .86 .41;Deut11 H .90 .74 .17;Deut27 H .30 .66 .23;1Kgs8 H .02 .04 .01;2Kgs17 H .53 .91 .12;2Kgs22 H .18 .78 .20;2Kgs23 H .14 .41 .25;2Kgs24 H .22 .66 .40;2Kgs25 H .08 .49 .27;2Sam7 H .13 .50 .03;Josh1 H .34 .99 .24;Josh5 H .20 .31 .74;Josh6 H .58 .98 .30;Josh12 H .32 .99 .51;Josh23 H .0497 .10 .12;Judg2 H .86 .83 .13;Judg6 H .18 .34 .17;Ex6 P .12 .25 .28;Ex16 P .12 .11 .02;Ex25 P .00292 .00034 .51;Ex26 P .00507 .0000257 .30;Ex27 P .00256 .00378 .73;Ex28 P .000768 .00009 .39;Ex29 P .00118 .00005 .90;Ex30 P .02 .00209 .74;Ex31 P .11 .49 .98;Ex35 P .00326 .000355 .80;Ex36 P .00177 .0000394 .48;Ex37 P .00121 .000362 .13;Ex38 P .00167 .000359 .34;Ex39 P .01 .0000735 .36;Ex40 P .04 .01 .64;Gen17 P .07 .11 .22;Lev1 P .01 .01 .74;Lev2 P .02 .07 .77;Lev3 P .0029 .00482 .58;Lev4 P .01 .0012 .19;Lev8 P .01 .000205 .83;Lev9 P .03 .02 .81"""
    R = [(a, b, [float(x) for x in c]) for a, b, *c in (r.split() for r in T.split(";"))]
    assert len(R) == 50
    i = {"D":0, "H":1, "P":2}; ok = lambda r: np.argmax(r[2]) == i[r[1]]
    ci = lambda k, n: "%d/%d = %.0f%% (%.0f-%.0f)" % (k, n, 100*k/n, 100*beta.ppf(.025, k, n-k+1), 100*beta.ppf(.975, k+1, n-k))
    S = [r for r in R if r[0] != "1Kgs8"]; q = [r for r in S if r[1] != "P"]
    assert sum(map(ok, S)) == 41 and sum(map(ok, R)) == 42 and sum(map(ok, q)) == 20
    pr = sum((np.argmax(r[2]) == 2) == (r[1] == "P") for r in S); assert pr == 46
    none = sum(min(r[2]) > .05 for r in R if r[1] != "P"); one = sum(sum(x > .05 for x in r[2]) == 1 for r in R if r[1] != "P"); assert (none, one) == (22, 0)
    uniq = sum(r[2][0] <= .05 and r[2][1] <= .05 and r[2][2] > .05 for r in R if r[1] == "P"); assert uniq == 17
    f = [(r[1], "D" if r[2][0] > r[2][1] else "H") for r in q]; t = [[f.count((a, b)) for b in "DH"] for a in "DH"]; assert t == [[7,2],[3,15]]
    c = np.array([[sum(r[1] == a and np.argmax(r[2]) == j for r in S) for j in range(3)] for a in "DHP"]); prec = c.diagonal()/c.sum(0)
    assert np.allclose(prec, [7/11, 13/15, 21/23])
    rec = c.diagonal()/c.sum(1); fpr = (c.sum(0)-c.diagonal())/(49-c.sum(1)); assert np.allclose(rec/(rec+fpr), [.89,.92,.93], atol=.006)   # reproduces Table S7 "precision"
    book = 9+13+22   # rule: Deuteronomy chapter -> D, Joshua-Kings -> DtrH, Genesis-Leviticus -> P (5 DtrH chapters are in Deuteronomy)
    print("all", ci(41,49), "; D+DtrH", ci(20,27), "; always DtrH 18/27; P or not P", ci(pr,49), "; book-of-origin rule", ci(book,49), "; within D/DtrH book rule 22/27")
    print("D/DtrH forced two-way", t, "Fisher one-sided p = %.4f" % fisher_exact(t, alternative="greater")[1], "; D/DtrH chapters rejected by none %d/28, left with one corpus %d/28; P chapters left with P only %d/22" % (none, one, uniq))
    print("precision D, DtrH, P", prec.round(2), "vs Table S7 0.89, 0.92, 0.93; D/DtrH misclassified", 27-20, "of 27 (text: 4 of 28)")

def part4():
    import numpy as np
    from scipy.stats import t
    # Rerun outputs (public OSHB lemmas, method of S1 Appendix steps 1-5, gamma0 = 0.35): HC of a block of P chapters vs the rest of P,
    # then the leave-one-out HC of each remaining P chapter. TYPED IN from reproduce/reproduce.py (suffix splitting); only the p-values are recomputed here.
    B = {"Exod 25-27 (1858 lemmas)": (7.818, [3.666,6.231,6.195,3.484,3.636,1.886,3.366,4.428,5.36,4.843,5.181,4.174,4.597,3.692,3.936,3.961,5.559,3.153,3.146]),
         "Exod 35-37 (2053)": (7.756, [3.666,6.231,4.648,4.994,3.783,6.195,3.484,3.636,1.886,4.843,5.181,4.174,4.597,3.692,3.936,3.961,5.559,3.153,3.146]),
         "Lev 1-4 (1941)": (8.293, [3.666,6.231,4.648,4.994,3.783,6.195,3.484,3.636,1.886,3.366,4.428,5.36,4.843,5.181,4.174,4.597,3.153,3.146])}
    for k, (x, s) in B.items():
        n = len(s); p = t.sf((x-np.mean(s))/(np.std(s, ddof=1)*np.sqrt(1+1/n)), n-1)
        assert p < 0.005; print(k, "p vs its own corpus P = %.4f" % p)
    # published lengths: 50 test chapters median 590 lemmas (Table S2); texts rejected by all three corpora (Table 3)
    L = {"Lev 26":1004, "Ark 1":1512, "Late Abraham":3420, "Gibeah":2605, "Proverbs":7063}
    assert min(L.values())/590 > 1.6
    print({k: round(v/590, 1) for k, v in L.items()}, "times the median test chapter; Ark 2 =", round(569/590, 1))

def part5():
    import numpy as np
    # Table 3 lengths
    assert 1512 + 569 == 2081   # Ark 1 + Ark 2 = printed Chronicles length; embedded workbook has "=1512+569" with Chr1=1512, Chr2=569
    # Table S3 smallest-HC attribution (image, values vs D, DtrH, P) for the expert-DtrH and expert-P chapters where it matters
    H = {"Deut8":(1.85,2.78,4.84),"Deut9":(2.67,2.85,5.32),"Deut10":(1.02,1.46,3.82),"Deut11":(-.09,1.88,4.59),"Josh5":(2.86,2.89,2.99),"Judg2":(-.004,1.59,4.72),"Judg6":(2.78,2.82,4.63)}
    P = {"Exod6":(3.09,3.10,4.11),"Exod16":(3.53,3.56,5.30),"Gen17":(3.54,3.63,4.27)}
    assert all(np.argmin(v) == 0 for v in {**H, **P}.values())
    k = 50-len(H)-len(P); assert k == 40
    print("smallest-HC accuracy %d/50 = %.0f%% (text: 84%%); Chronicles length 2081 = Ark 1 + Ark 2" % (k, 100*k/50))

if __name__ == "__main__":
    for f in (part1, part2, part3, part4, part5):
        f(); print()
    print("all assertions passed")
