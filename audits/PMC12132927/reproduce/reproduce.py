"""Independent rerun for the audit of PMC12132927 (10.1371/journal.pone.0322905).

Regenerates the numbers that need the Hebrew text: the Joshua rerun, same-corpus block rejection,
equal-length cuts, length-matched calibration and the Ark 1 chapters one by one.
This is NOT the authors' code. It follows the formulas in their S1 Appendix (steps 1-5, gamma0 = 0.35).
Their exact word splitting is not published, so three splittings are run to show how much it matters.

Data: Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb
      Lemma data CC BY 4.0; the underlying Westminster Leningrad Codex text is in the public domain.
      Pinned commit: see COMMIT. 14 XML files (about 15 MB) are downloaded once to DATA_DIR and parsed as data only.
Run:  python reproduce.py [DATA_DIR]       (needs numpy and scipy; about a minute on 8 cores; fixed seeds)
"""
import itertools, os, re, sys, tempfile, urllib.request, zlib
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import binom, t as tdist

COMMIT = "4dce9f80036439b86ac403201bda54546591a969"
URL = "https://raw.githubusercontent.com/openscriptures/morphhb/" + COMMIT + "/wlc/%s.xml"
BOOKS = "Gen Exod Lev Deut Josh Judg 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Esth Prov".split()
NS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"
MODES = ("lemma", "suffix", "word")   # prefixes split off; plus pronoun suffixes counted; whole words unsplit
CUT, DRAWS, SEED = 560, 400, 20250603

# Corpora, Section 2.1 of the paper. 2 Kgs 17 is verses 1-21 only.
D = [("Deut", c) for c in (6, 12, 13, 15, 16, 18, 19, 26, 28)]
H = [("Deut", c) for c in (8, 9, 10, 11, 27)] + [("1Kgs", 8)] + [("2Kgs", c) for c in (17, 22, 23, 24, 25)] + [("2Sam", 7)] \
    + [("Josh", c) for c in (1, 5, 6, 12, 23)] + [("Judg", 2), ("Judg", 6)]
P = [("Exod", c) for c in (6, 16, *range(25, 32), *range(35, 41))] + [("Gen", 17)] + [("Lev", c) for c in (1, 2, 3, 4, 8, 9)]
CORP = {"D": D, "DtrH": H, "P": P}
# P narration verses, reference only (S1 Appendix 3.1)
NARR = """Gen 1:1-31;2:1-3;5:3-28,30-32;6:9-22;9:1-17,28-29;10:2-7,20,22-23,31;11:11-26,29-32;12:5;13:6,12;16:3,15-16;21:2-5;22:20-24;23:1-20;25:7-10,13-17,20;26:20,34-35;27:46;28:1-9;35:9-15,27-29;36:40-43;37:1;46:6-7;47:28;49:29-33;50:12-13
Exod 1:1-4,7,13-14;2:23-25;7:1-13,19-22;8:1-3,11-15;9:8-12;11:9-10;12:40-42;13:20;14:1-4,8-10,15-18,21-23,27-29;15:22;19:1;24:16-17"""
ALL = ":1-999"
# Disputed texts, Section 3.2
TEXTS = {"Deut 4": "Deut 4"+ALL, "Lev 26": "Lev 26"+ALL, "Ark 1": "1Sam 4"+ALL+";5"+ALL+";6"+ALL, "Ark 2": "2Sam 6"+ALL,
  "Chr": "1Chr 12:8-15,23-40;" + ";".join("%d%s" % (c, ALL) for c in range(22, 29)) + ";29:1-21\n2Chr 19" + ALL + ";20:1-30;29:3-999;30" + ALL + ";31:1-21;33:11-17;34:3-7;36:22-23",
  "Late Abraham": "Gen 14"+ALL+";15"+ALL+";20"+ALL+";22"+ALL+";24"+ALL, "Gibeah": "Judg 19"+ALL+";20"+ALL+";21"+ALL,
  "Early Jacob": "Gen 25:7,24-26;28:10-22;29:15-30;30:25-42;31:1-22,46-47",
  "Esther": "Esth " + ";".join("%d%s" % (c, ALL) for c in range(1, 11)), "Proverbs": "Prov " + ";".join("%d%s" % (c, ALL) for c in range(10, 32))}
# Printed in Table S3 (HC vs D, DtrH, P) under these Joshua headings
S3 = {5: (2.86, 2.89, 2.99), 6: (1.10, .28, 4.13), 12: (2.04, .06, 3.54), 23: (3.82, 3.47, 4.83)}

# Printed p-values, Table 3, for the calibration
T3 = {"Lev 26": (.011, .020, .024), "Ark 1": (.038, .044, .018), "Late Abraham": (.036, .010, 2.084e-5), "Gibeah": (.019, .006, 5.183e-5)}

# Fixed blocks of P chapters whose HC values are typed into recipe 1
FIXED = [tuple(("Exod", c) for c in (25, 26, 27)), tuple(("Exod", c) for c in (35, 36, 37)), tuple(("Lev", c) for c in (1, 2, 3, 4))]

def fetch(d):
    os.makedirs(d, exist_ok=True)
    for b in BOOKS:
        f = os.path.join(d, b + ".xml")
        if not os.path.exists(f):
            r = urllib.request.Request(URL % b, headers={"User-Agent": "paper-audit-client/1.0"})
            data = urllib.request.urlopen(r, timeout=60).read()
            with open(f, "wb") as o: o.write(data)

def tokens(w, mode):
    lem = [x.strip().rstrip("+") for x in w.attrib["lemma"].split("/")]
    mor = w.attrib.get("morph", "H")[1:].split("/")
    lem = [re.sub(r"\s*[a-z]$", "", x) if x[:1].isdigit() else x for x in lem]      # drop homonym letters
    for i in range(len(lem)):
        m = mor[i] if i < len(mor) else ""
        if m[:2] in ("Np", "Ng"): lem[i] = "<" + m[:2] + ">"                         # names, gentilics -> one code each
    if mode == "word": return ["/".join(lem)]
    return lem + (mor[len(lem):] if mode == "suffix" else [])

class Data:
    def __init__(s, d, mode):
        s.v = {}
        for b in BOOKS:
            for v in ET.parse(os.path.join(d, b + ".xml")).getroot().iter(NS + "verse"):
                _, c, n = v.attrib["osisID"].split(".")
                s.v.setdefault((b, int(c)), {})[int(n)] = [x for w in v.findall(NS + "w") for x in tokens(w, mode) if x]
        s.doc = {k: s.span(*k, 1, 21 if k == ("2Kgs", 17) else 999) for k in D + H + P}
        s.extra = {"D": Counter(), "DtrH": Counter(), "P": s.refs(NARR)}
        s.text = {k: s.refs(r) for k, r in TEXTS.items()}
        s.ark = {c: s.span("1Sam", c, 1, 999) for c in (4, 5, 6)}
        ix = {w: i for i, w in enumerate(sorted({x for v in s.v.values() for t in v.values() for x in t}))}
        def vec(c):
            a = np.zeros(len(ix), int)
            for w, n in c.items(): a[ix[w]] = n
            return a
        s.doc, s.extra, s.text, s.ark = ({k: vec(c) for k, c in q.items()} for q in (s.doc, s.extra, s.text, s.ark))
    def span(s, b, c, lo, hi): return Counter(x for n, t in s.v[b, c].items() if lo <= n <= hi for x in t)
    def refs(s, txt):
        out = Counter()
        for line in txt.splitlines():
            b, rest = line.split(" ", 1)
            for part in rest.split(";"):
                c, vs = part.split(":")
                for r in vs.split(","):
                    a, _, z = r.partition("-"); out += s.span(b, int(c), int(a), int(z or a))
        return out

def hc(A, B, g0=.35):
    """HC-discrepancy: exact two-sided binomial allocation p per word, then the Higher Criticism maximum."""
    use = (A + B) > 0; a, b = A[use], B[use]; n = a + b
    ra, rb = a.sum() - a, b.sum() - b; q = ra / (ra + rb); mu = n * q; d = abs(a - mu)
    p = np.sort(np.minimum(1, binom.cdf(np.floor(mu - d + 1e-9), n, q) + binom.sf(np.ceil(mu + d - 1e-9) - 1, n, q)))
    N = len(p); u = np.arange(1, N + 1) / N; k = max(1, int(g0 * N))
    return float((np.sqrt(N) * (u - p) / np.sqrt(u * (1 - u) + 1e-300))[:k].max())

def test(S, x, name, leave=(), full=False):
    """HC and one-sided t-test p (S1 step 5) of text x against a corpus, leaving out the chapters in `leave`."""
    docs = [S.doc[k] for k in CORP[name] if k not in leave]; tot = sum(docs) + S.extra[name]
    h = hc(x, tot); s = [hc(d, tot - d + x) for d in docs]; n = len(s)
    if full: return h, s
    return h, float(tdist.sf((h - np.mean(s)) / (np.std(s, ddof=1) * np.sqrt(1 + 1 / n)), n - 1))

def cut(x, n, g): return g.multivariate_hypergeometric(x, n)
def join(S, ks): return sum(S.doc[k] for k in ks)

_S = {}
def job(a):
    d, mode, kind, x, y = a
    if mode not in _S: _S[mode] = Data(d, mode)
    S = _S[mode]; g = np.random.default_rng([SEED, zlib.crc32(repr(a[1:]).encode())])
    if kind == "loo":                                     # x = corpus, all chapters, each left out of its own corpus
        return {k: [test(S, S.doc[k], c, (k,)) for c in CORP] for k in CORP[x]}
    if kind == "block":                                   # x = corpus, y = (chapters joined, cut length or 0, draws, part)
        m, n, r, _ = y; ks = CORP[x]; out = []
        for _ in range(r):
            b = [ks[i] for i in g.choice(len(ks), m, replace=False)]; t = join(S, b)
            out.append(test(S, cut(t, n, g) if n else t, x, b)[1] <= .05)
        return out
    if kind == "match":                                   # same-corpus blocks as long as disputed text x (within 15%)
        c, r, _ = y; ks = CORP[c]; L = int(S.text[x].sum()); out = []; tries = 0
        while len(out) < r and tries < 50000:
            tries += 1; b = []; n = 0
            for i in g.permutation(len(ks)):
                b.append(ks[i]); n += S.doc[ks[i]].sum()
                if n >= .85 * L: break
            if n <= 1.15 * L and len(ks) - len(b) >= 5: out.append(test(S, join(S, b), c, b)[1])
        return out
    if kind == "text": return [test(S, S.text[x], c)[1] for c in CORP] + [int(S.text[x].sum())]
    if kind == "cut": return [[test(S, t, c)[1] for c in CORP] for t in (cut(S.text[x], CUT, g) for _ in range(y[1]))]
    if kind == "fixed": return test(S, join(S, x), "P", x, full=True) + test(S, join(S, x), "P", x)[1:]
    if kind == "ark": return [test(S, S.ark[x], c)[1] for c in CORP]

def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), "morphhb_" + COMMIT[:8])
    fetch(d); J = []; part = 50; long = ("Lev 26", "Ark 1", "Late Abraham", "Gibeah")
    for m in MODES:
        J += [(d, m, "loo", c, 0) for c in CORP] + [(d, m, "text", t, 0) for t in TEXTS] + [(d, m, "ark", c, 0) for c in (4, 5, 6)]
        for c in CORP:
            for k in ((3,) if c == "D" else (3, 4, 5)): J += [(d, m, "block", c, (k, 0, part, s)) for s in range(DRAWS // part)]
            J += [(d, m, "block", c, (3, CUT, part, s)) for s in range(DRAWS // part)]
        J += [(d, m, "cut", t, (0, 10, s)) for t in TEXTS if t != "Ark 2" for s in range(3)]
    J += [(d, m, "match", t, (c, part, s)) for m in MODES for t in long for c in CORP for s in range(DRAWS // part)]
    J += [(d, "suffix", "fixed", b, 0) for b in FIXED]
    with ProcessPoolExecutor() as ex: R = dict(zip([j[1:] for j in J], ex.map(job, J, chunksize=2)))
    get = lambda m, k, x, *h: sum((v for j, v in R.items() if j[:3] == (m, k, x) and j[3][:len(h)] == h), [])
    names = list(CORP); f = lambda v: " ".join("%.3g" % x for x in v)
    for m in MODES:
        print("\n===== word splitting: %s =====" % m)
        loo = {k: v for c in CORP for k, v in R[m, "loo", c, 0].items()}
        ok = [sum(int(np.argmax([p for _, p in loo[k]])) == i for k in CORP[c]) for i, c in enumerate(names)]
        print("chapters attributed as labelled (D, DtrH, P):", ok, "= %d/50" % sum(ok))
        mine = {c: [h for h, _ in loo["Josh", c]] for c in S3}
        gap = lambda q: sum(np.abs(np.subtract(mine[c], S3[o])).sum() for c, o in zip(S3, q))
        best = min(itertools.permutations(S3), key=gap)
        print("Joshua: gap to Table S3 as printed %.1f; best of 24 relabellings %.1f:" % (gap(tuple(S3)), gap(best)), dict(zip(S3, best)))
        for c in S3: print("  Josh %-2d rerun HC %s | p %s -> %s" % (c, f(mine[c]), f(p for _, p in loo["Josh", c]), names[int(np.argmax([p for _, p in loo["Josh", c]]))]))
        print("rejected by OWN corpus at 0.05, %d random draws:" % DRAWS)
        for c in names:
            print("  %-4s" % c, ", ".join("%d chapters %.0f%%" % (k, 100 * np.mean(get(m, "block", c, k, 0))) for k in ((3,) if c == "D" else (3, 4, 5))),
                  "; 3 chapters cut to %d tokens %.1f%%" % (CUT, 100 * np.mean(get(m, "block", c, 3, CUT))))
        print("disputed texts: tokens | full-length p vs D, DtrH, P | cut to %d tokens, share of 30 draws rejected" % CUT)
        for t in TEXTS:
            z = np.array(get(m, "cut", t)) if t != "Ark 2" else None
            print("  %-12s %5d | %s | %s" % (t, R[m, "text", t, 0][3], f(R[m, "text", t, 0][:3]), "" if z is None else f((z <= .05).mean(0))))
        print("Ark 1 chapters singly, p vs D, DtrH, P:", "; ".join("1 Sam %d: %s" % (c, f(R[m, "ark", c, 0])) for c in (4, 5, 6)))
    print("\n===== fixed P blocks vs the rest of P (suffix splitting; inputs of recipe 1) =====")
    for b in FIXED:
        h, v, q = R["suffix", "fixed", b, 0]; print("  %s %d-%d: HC %.3f, p %.4f, others %s" % (b[0][0], b[0][1], b[-1][1], h, q, [round(x, 3) for x in v]))
    print("\n===== length-matched calibration =====\nshare of same-corpus blocks of similar length with p at or below: the text's rerun p / its printed Table 3 p")
    for m in MODES:
        for t in long:
            o = R[m, "text", t, 0]; q = {c: np.array(get(m, "match", t, c)) for c in names}
            print("  %-6s %-12s" % (m, t), "; ".join("%s %.3f / %.3f (n=%d)" % (c, (q[c] <= o[i]).mean(), (q[c] <= T3[t][i]).mean(), len(q[c])) if len(q[c]) else c + " too few chapters" for i, c in enumerate(names)))

if __name__ == "__main__": main()
