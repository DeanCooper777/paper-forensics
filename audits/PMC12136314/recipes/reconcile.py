"""Self-contained checks for PMC12136314 (10.1371/journal.pone.0323185). No files, no network."""


def validation_unit():
    import numpy as np
    # (a) split: Table S15 training images vs Table S19 "13 images that are split from training manuscripts"
    train = {"4Q27":6, "4Q161":2, "4Q267":2, "4Q375":2, "5/6Hev1b":1, "11Q5":9}
    test  = {"4Q27":2, "4Q161":2, "4Q267":2, "4Q375":1, "5/6Hev1b":1, "11Q5":5}
    assert sum(test.values()) == 13 and all(train[k] > 0 for k in test)   # every test image has a training sibling
    # (b) accepted 2-sigma range (Table S7, incl. minor peaks) and the auditor's OWN rerun estimates (years, negative = BCE):
    #     mean predicted date with one IMAGE left out, and with the whole MANUSCRIPT left out. Rerun needs the public deposit.
    D = {"4Q23":(-230,-55,-165,-164), "4Q47":(-210,-100,-130,-126), "4Q70":(-320,-200,-202,-149), "4Q161":(-90,60,-57,-60), "4Q176":(-210,-60,-163,-164), "4Q201":(-165,-1,-117,-132), "4Q255_4Q433a":(-170,-50,-104,-103), "4Q504":(-230,-150,-162,-151), "4Q521":(-230,-100,-155,-153), "4Q541":(-210,-55,-96,-96), "11Q5":(-35,120,1,-69), "Mas1k":(-50,65,-68,-110), "5_6Hev1b":(10,205,-131,-131), "Xhev_Se2":(-45,75,-62,-62), "4Q2":(-155,10,-110,-110), "4Q3":(-200,-50,-71,-71), "4Q27":(-200,-50,-136,-157), "4Q30":(-260,-165,-139,-136), "4Q114":(-230,-160,-166,-166), "4Q206":(-235,-120,-130,-121), "4Q259":(-210,-55,-137,-126), "4Q267":(-210,-55,-129,-128), "4Q375":(-205,-50,-96,-82), "4Q416":(-205,-50,-153,-158)}
    v = np.array(list(D.values()), float); assert len(v) == 24
    mid = v[:,:2].mean(1)
    base = np.array([np.delete(mid, i).mean() for i in range(24)])
    mae = lambda p: float(np.abs(p-mid).mean())
    img, ms, b = mae(v[:,2]), mae(v[:,3]), mae(base)
    assert abs(img-43.4) < 0.5 and abs(ms-54.2) < 0.5 and abs(b-67.2) < 0.1
    print(f"13/13 test images share a training manuscript; rerun MAE image-out {img:.0f}, manuscript-out {ms:.0f}, mean-date baseline {b:.0f} y")


def expert_evaluation():
    import numpy as np
    from scipy.stats import binomtest
    # Table S11 (S7 Appendix), 135 rows: Enoch reading min,max ; authors' palaeographic min,max ; 1 = judged "realistic"
    R = np.array([[-50,-1,-50,-1,1],[-140,-1,-50,-1,1],[-200,-100,-175,-125,1],[-40,10,-25,25,1],[-190,-100,-150,-100,1],[-40,130,-50,-1,1],[-310,-100,-75,-25,0],[-40,10,-50,-1,1],[-10,120,-25,25,1],[-40,20,-50,-1,1],[-30,20,-75,-25,1],[30,120,-200,-150,0],[-30,10,-50,-1,1],[-190,-60,-50,-1,0],[-40,10,-150,-100,0],[-80,120,-1,50,1],[30,120,-1,50,1],[-40,10,-100,-50,0],[-190,-150,-175,-125,1],[-210,-150,-175,-125,1],[-200,-50,-50,-1,1],[-140,70,25,75,1],[30,120,-75,-25,0],[-40,90,-25,25,1],[-190,20,-100,-50,1],[-50,120,25,75,1],[-30,-10,-75,-25,1],[-40,10,1,50,1],[-190,-100,-100,-50,1],[-50,30,-75,-25,1],[-30,20,-50,-1,1],[-30,90,-50,-1,1],[-30,10,-50,-1,1],[-50,10,-50,-1,1],[-190,-150,-50,-1,0],[-40,-10,-75,-25,1],[-10,120,25,75,1],[10,120,25,75,1],[-30,60,-100,-50,0],[-200,-150,-175,-125,1],[-300,-240,-250,-150,1],[-200,-110,-175,-125,1],[-40,80,-50,-1,1],[-190,-1,-125,-75,1],[-40,70,-50,-1,1],[-50,120,-50,-1,1],[-50,70,-50,-1,1],[-150,-1,-150,-100,1],[-40,80,-50,-1,1],[-190,-80,-100,-50,1],[-190,-110,-100,-50,0],[-170,-60,-50,-1,0],[-100,30,-75,-25,1],[-30,70,-50,-1,1],[-30,20,-50,-1,1],[-190,-110,-75,-25,0],[-40,30,-50,-1,1],[-40,20,-50,-1,1],[-40,10,-75,-25,1],[-50,20,-50,-1,1],[-190,-100,-100,-50,1],[-170,20,-50,-1,1],[-40,20,-75,-25,1],[-50,10,-75,-25,1],[-170,-40,-75,-25,1],[-30,60,-75,-25,1],[-30,110,-75,-25,1],[-160,80,-50,-1,1],[-40,-1,-75,-25,1],[-30,110,-50,-1,1],[-70,-60,-125,-25,1],[-40,40,-50,-1,1],[-300,-240,-100,-50,0],[-30,20,-50,-1,1],[-190,-100,-125,-75,0],[-30,70,-75,-25,1],[-200,-110,-125,-75,1],[-200,-110,-100,-1,0],[-40,60,-50,-1,1],[-30,10,-75,-25,0],[-30,20,-50,-1,1],[-40,80,-50,-1,1],[-190,-110,-150,-100,1],[-190,-50,-100,-50,1],[-30,120,-50,-1,1],[-160,120,-50,-1,1],[-30,20,-75,-25,1],[-30,20,-50,-1,1],[-40,20,-50,-1,1],[-40,70,-25,25,1],[-10,120,-50,-1,1],[-30,10,-100,-50,0],[-40,-10,-150,-100,0],[-160,20,-50,-1,1],[-30,20,-50,-1,1],[-30,20,-50,-1,1],[-30,120,-50,-1,1],[-30,120,-50,-1,1],[30,120,-75,-25,0],[-40,70,-75,-25,1],[-30,20,-50,-1,1],[-30,20,-75,-25,1],[-190,-110,-50,-1,0],[-30,80,-50,-1,1],[-200,-110,-100,-50,0],[-50,10,-50,-1,1],[-30,10,-125,-75,0],[-30,20,-50,-1,1],[-40,30,-150,-100,0],[-50,20,-125,-75,0],[-200,-110,-150,-100,1],[-200,-100,-125,-75,1],[-200,-120,-125,-75,1],[-200,-50,-75,-25,1],[-200,-120,-150,-100,1],[-50,10,-125,-75,0],[-40,120,50,100,1],[-40,120,134,134,0],[-200,-150,-25,25,0],[-160,120,-50,-1,1],[10,120,25,75,1],[30,120,-1,50,1],[30,120,-1,50,1],[-30,20,25,75,0],[-80,20,-50,-1,1],[-40,120,-1,50,1],[-40,120,-50,-1,1],[-40,-1,-25,25,1],[-90,120,-25,25,1],[-50,30,-1,50,1],[-200,-100,25,75,0],[-30,20,-50,-1,1],[-50,120,25,75,1],[-200,-110,-175,-125,1],[-40,120,75,125,1]])
    n = len(R); real = int(R[:,4].sum()); assert (n, real) == (135, 107)
    M = (R[:,None,0] <= R[None,:,3]) & (R[:,None,1] >= R[None,:,2])   # row prediction vs column palaeography: any overlap
    obs = int(np.trace(M)); assert obs == 109          # 107 + 2 of the 4 "indecisive" rows
    exp = M.mean()*n; assert abs(exp-78.1) < 0.1       # expected overlap if predictions are shuffled among manuscripts
    rng = np.random.default_rng(0)
    S = [M[np.arange(n), rng.permutation(n)].sum() for _ in range(20000)]
    assert max(S) < obs                                # so Enoch IS better than shuffled
    c = int(((R[:,2] <= 0) & (R[:,3] >= -100)).sum()); assert c == 115   # same answer, 100-1 BCE, for every manuscript
    c90 = int(((R[:,2] <= -10) & (R[:,3] >= -100)).sum()); assert c90 == 109   # 90-year constant range (Enoch's median width)
    c200 = int(((R[:,2] <= -101) & (R[:,3] >= -200)).sum()); assert c200 == 25  # constant 200-101 BCE
    st = np.arange(-310, 202); H = (st[:,None] <= R[:,3]) & (st[:,None]+99 >= R[:,2]); sc = []
    for _ in range(3000):                              # choose the best 99-year window on one half, score it on the other
        p = rng.permutation(n); t, e = p[:67], p[67:]; k = H[:,t].sum(1); sc.append(H[np.ix_(k == k.max(), e)].mean())
    half = float(np.mean(sc)); assert 0.82 < half < 0.85
    p50 = binomtest(107, 135, 0.5).pvalue; assert abs(p50/4.44e-12 - 1) < 0.01  # printed p-value is a test against 50%
    print(f"overlap {obs}/135; shuffled {exp:.1f}/135 = {exp/n:.1%}; constant 100-1 BCE {c}/135 = {c/n:.1%}; 100-10 BCE {c90}/135; 200-101 BCE {c200}/135 = {c200/n:.1%}; split-half window {half:.1%}; p vs 0.5 = {p50:.3g}")


def carbon_dated_misses():
    # accepted 14C ranges (Table S7, widest reading incl. minor peaks) vs blind Enoch readings (Table S11) and authors' palaeographic windows
    D = {"4Q27":((-200,-50),(-30,20),(-75,-25)), "4Q161":((-90,60),(-40,80),(-50,-1)), "4Q267":((-210,-55),(-170,20),(-50,-1)),
         "4Q375":((-205,-50),(-30,20),(-50,-1)), "5/6Hev1b":((10,205),(-40,120),(50,100)), "11Q5":((-35,120),(10,120),(25,75))}
    ov = lambda a,b: a[0] <= b[1] and a[1] >= b[0]
    miss = [k for k,(c,e,p) in D.items() if not ov(c,e)]
    assert miss == ["4Q27", "4Q375"]
    assert 107-6 == 101 and 135-6 == 129 and round(100*101/129) == 78   # all six were scored realistic
    assert all(ov(D[k][1], D[k][2]) for k in miss)     # yet both overlap the palaeographic window and are scored "realistic"
    print("Enoch reading misses the accepted 14C range entirely:", miss, "of 6 14C-dated manuscripts in the 135")


def late_manuscripts():
    import numpy as np
    # Fig S26: 14C accepted range without minor peaks (OxCal ranges, Table S21) and Enoch bar, read from the figure (+/-1 y)
    D = {"4Q23":(-210,-97,-191,-171), "4Q47":(-209,-104,-197,-164), "4Q70":(-317,-203,-281,-212), "4Q161":(-54,27,-112,16), "4Q176":(-209,-102,-203,-145), "4Q201":(-162,-41,-140,-49), "4Q255_4Q433a":(-167,-51,-168,-58), "4Q504":(-211,-151,-190,-173), "4Q521":(-211,-104,-192,-174), "4Q541":(-209,-95,-198,-169), "11Q5":(7,120,109,127), "Mas1k":(-46,62,-119,12), "5_6Hev1b":(10,204,-193,84), "Xhev_Se2":(-45,75,-160,4), "4Q2":(-121,10,-180,-59), "4Q3":(-199,-89,-187,-120), "4Q27":(-198,-50,-190,-115), "4Q30":(-233,-169,-225,-194), "4Q114":(-211,-160,-194,-175), "4Q206":(-232,-150,-193,-172), "4Q259":(-206,-100,-183,-139), "4Q267":(-209,-98,-191,-153), "4Q375":(-201,-88,-182,-117), "4Q416":(-202,-91,-194,-161)}
    v = np.array(list(D.values()), float); assert len(v) == 24
    err = v[:,2:].mean(1) - v[:,:2].mean(1)
    late = v[:,1] > 5                         # ranges reaching into the first century CE or later
    assert late.sum() == 6
    a, l, e, bias = abs(err).mean(), abs(err[late]).mean(), abs(err[~late]).mean(), err[late].mean()
    m = v[:,:2].mean(1); bl = abs(np.array([np.delete(m, i).mean() for i in range(24)]) - m)[late].mean(); assert abs(bl-141) < 0.5
    hev = abs(err[list(D).index("5_6Hev1b")]); assert abs(hev-161) < 1
    ov = np.maximum(0, np.minimum(v[:,1], v[:,3]) - np.maximum(v[:,0], v[:,2]))
    f_ai, f_c = (ov/(v[:,3]-v[:,2])).mean(), (ov/(v[:,1]-v[:,0])).mean()
    assert abs(a-30.7) < 0.5 and abs(l-78) < 1 and abs(e-15) < 0.7 and abs(f_ai-.86) < .01 and abs(f_c-.445) < .01
    print(f"midpoint MAE all {a:.1f}, six late {l:.0f} (mean error {bias:.0f}), other 18 {e:.0f}; mean-date baseline for the six {bl:.0f}; 5/6Hev1b alone {hev:.0f}; overlap {f_ai:.0%} of Enoch range, {f_c:.0%} of 14C range")


def biblical_authors_claim():
    # 4Q114: 2168 +/- 15 BP. Percentages from Table S1 / S3 plot: older range 355-285 BCE, accepted range 230-160 BCE
    older, accepted = 49.5, 45.9
    assert older > accepted
    # auditor's IntCal20 calibration (1-year grid), share of total probability: 230-160 BCE; 170-160 BCE; all after 160 BCE
    peak, late, tail = 0.4696, 0.0243, 0.0221
    share = late/peak; assert abs(share-0.052) < 0.002
    share_tail = (late+tail)/(peak+tail); assert abs(share_tail-0.094) < 0.002
    # 4Q109: Enoch 300-240 BCE (Table S11); book placed at "the end of the third century BCE" (Sect 6). 4Q373 got the same reading.
    r109, r373, pal373 = (-300,-240), (-300,-240), (-100,-50)
    assert r109 == r373 and r373[1] < pal373[0]
    print(f"rejected peak {older}% vs accepted {accepted}%; {share:.0%} of the accepted range is at 170 BCE or later ({share_tail:.0%} counting the tail after 160)")


if __name__ == "__main__":
    for f in (validation_unit, expert_evaluation, carbon_dated_misses, late_manuscripts, biblical_authors_claim):
        print(f.__name__); f()
    print("ALL CHECKS PASSED")
