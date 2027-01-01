"""Rebuild every count inlined in the SCHMIDT-2025-CH4 recipe from public files. Not a recipe: it reads files and takes a minute or two.

Usage:  python -I -X utf8 rebuild_counts.py GLAUX_DIR ADAIR_DIR OUT.json          (needs numpy)
  GLAUX_DIR  GLAUx XML files named in WORKS below (github.com/perseids-publications/glaux-trees, public/xml; CC BY-SA 4.0;
             Keersmaekers 2021, doi 10.18653/v1/2021.lchange-1.6)
  ADAIR_DIR  cleaned_texts_v2_docs from Adair, doi 10.5281/zenodo.24602716 (CC BY-SA 4.0; from Perseus and First1KGreek)
The output is adapted from those texts and carries the same licence, CC BY-SA 4.0.

Rules
- Tokens: every GLAUx <word> except punctuation (postag u...), forms with no letter or digit, and bracketed placeholder nodes.
  No word in these files has an empty lemma. Crasis follows GLAUx, which splits the TF's "ta + alethe" into two words, as the book does.
- The TF (sentences 18.3.63 and 18.3.64 of 0526-001, 90 words) is cut out first and is in no window, count or lookup.
- Windows: consecutive, non-overlapping, 90 words, within one work; the incomplete window at the end of a work is dropped.
- "Rare, up to N": the lemma occurs at most N times in Josephus, this instance included. A Josephus window's own words are first
  taken out of the reference count. Held-out tests use a reference without the whole held-out part.
- Eusebius: ten works below. His words get lemmas from a form-to-commonest-lemma table built from the six other GLAUx authors;
  exact accented form first, then the form without accents. Josephus is treated the same way, starting from the GLAUx word forms.
  (Adair's cleaned Josephus is not used: it leaves out speeches, which hold most of Josephus' uses of "phylon", a TF word.)
"""
import collections, html, json, re, sys, unicodedata
import numpy as np

WORKS = {"Josephus": ["0526-001", "0526-002", "0526-003", "0526-004"], "Herodotus": ["0016-001"],
         "Dionysius": ["0081-001", "0081-006", "0081-012"], "Dio": ["0385-001"], "Polybius": ["0543-001"],
         "Appian": ["0551-009", "0551-014", "0551-017"], "Clement": ["0555-001", "0555-002", "0555-006"]}
EUSEBIUS = "HE VC LC MP CM ET EP PE DE Theoph".split()
Count = collections.Counter


def read_glaux(path):
    out, sub = [], ""
    for m in re.finditer(r'<sentence [^>]*subdoc="([^"]*)"|<word [^>]*>', open(path, encoding="utf8").read()):
        if m[1] is not None:
            sub = m[1]; continue
        g = dict(re.findall(r'(\w+)="([^"]*)"', m[0])); form = html.unescape(g.get("form", ""))
        if g.get("postag", "")[:1] != "u" and re.search(r"\w", form) and form[0] != "[":
            out.append((form, html.unescape(g.get("lemma", "")), sub))
    return out


def strip(w): return w.strip("'\u2019\u1fbd\u02bc\u2018`.,;\u00b7:\"\u201c\u201d()[]<>\u2014-\u2020*")
def plain(w): return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if not unicodedata.combining(c)).replace("\u03c2", "\u03c3")
def accented(w):                                   # grave = acute; only the first accent is kept
    w = unicodedata.normalize("NFD", w.lower()).replace("\u0300", "\u0301")
    at = [i for i in (w.find("\u0301"), w.find("\u0342")) if i >= 0]
    if at: w = w[:min(at)+1] + w[min(at)+1:].replace("\u0301", "")
    return unicodedata.normalize("NFC", w)


def read_adair(path):
    t = re.sub(r"\[[^\]\n]*\]\n", "\n", open(path, encoding="utf8").read())      # section labels
    w = (strip(x) for x in re.findall("[\\w'\u2019\u1fbd\u02bc\u0300-\u036f]+", t))
    return [x for x in w if re.search("[\u0370-\u03ff\u1f00-\u1fff]", x) and not re.search("[A-Za-z0-9]", x)]


def windows(texts): return [t[k:k+90] for t in texts for k in range(0, len(t)-89, 90)]
def hist(v): return np.bincount(np.array(v, int)).tolist()
def is_name(l): return l[:1] != l[:1].lower()
def rare(y, ref, n, own=False, names=True):
    c = Count(y) if own else {}
    return sum((names or not is_name(x)) and ref[x]-(c[x] if own else 0) < n for x in y)


def main(glaux, adair, out):
    D = {a: [read_glaux(f"{glaux}/{w}.xml") for w in ws] for a, ws in WORKS.items()}
    aj = D["Josephus"][0]; tf = [w for w in aj if w[2] in ("18.3.63", "18.3.64")]; assert len(tf) == 90
    D["Josephus"][0] = aj = [w for w in aj if w[2] not in ("18.3.63", "18.3.64")]
    L = {a: [[w[1] for w in t] for t in ts] for a, ts in D.items()}; TF = [w[1] for w in tf]
    J = Count(x for t in L["Josephus"] for x in t); top = [w for w, _ in J.most_common(25)]
    win = {a: windows(t) for a, t in L.items()}; R = {"tf": {}, "hist": {}}
    for n in (5, 10, 25):
        s = set(top[:n]); R["tf"][f"top{n}"] = sum(x in s for x in TF)
        R["hist"][f"top{n}"] = {a: hist([sum(x in s for x in y) for y in w]) for a, w in win.items()}
    late = [w[1] for w in aj if int(w[2].split(".")[0]) > 10]
    for n in (4, 15):
        for tag, names in (("", True), ("_nonames", False)):
            R["tf"][f"rare{n}{tag}"] = rare(TF, J, n, names=names)
            R["hist"][f"rare{n}{tag}"] = {a: hist([rare(y, J, n, a == "Josephus", names) for y in w]) for a, w in win.items()}
        for tag, part in (("_War_out", L["Josephus"][3]), ("_Ant11_20_out", late)):
            ref = J-Count(part); R["tf"][f"rare{n}{tag}"] = rare(TF, ref, n)
            R["hist"][f"rare{n}{tag}"] = {a: hist([rare(y, ref, n) for y in (windows([part]) if a == "Josephus" else w)]) for a, w in win.items()}
    # Joint fit: top5, top25, rare4, rare15 all within 2 words of the TF's counts. [windows that fit, all windows]
    s5, s25 = set(top[:5]), set(top); goal = np.array([R["tf"][k] for k in ("top5", "top25", "rare4", "rare15")])
    four = lambda y, own: [sum(x in s5 for x in y), sum(x in s25 for x in y), rare(y, J, 4, own), rare(y, J, 15, own)]
    R["joint"] = {a: [int(sum((abs(np.array(four(y, a == "Josephus"))-goal) <= 2).all() for y in w)), len(w)] for a, w in win.items()}
    # Partial change: words 31-60 of each Josephus window replaced by the first 30 words of another author's window (cycled in order).
    # Counted: windows with more rare words than all but the top 5% (at most) of unaltered Josephus windows.
    R["altered"] = {}
    for n in (4, 15):
        h = R["hist"][f"rare{n}"]["Josephus"]; c = np.cumsum(h)/sum(h); hi = (c >= .95).argmax()
        refs = [Count(y) for y in win["Josephus"]]
        def flagged(donor):
            k = 0
            for i, y in enumerate(win["Josephus"]):
                z = y if donor is None else y[:30]+donor[i % len(donor)][:30]+y[60:]
                k += sum(J[x]-refs[i][x] < n for x in z) > hi
            return int(k)
        R["altered"][f"rare{n}"] = {"unaltered": flagged(None), **{a: flagged(w) for a, w in win.items() if a != "Josephus"}}
    # Eusebius: [TF count, Josephus windows, Eusebius windows]
    A, B = collections.defaultdict(Count), collections.defaultdict(Count)
    for a, ts in D.items():
        if a != "Josephus":
            for t in ts:
                for f, l, _ in t:
                    f = strip(f)
                    if f: A[accented(f)][l] += 1; B[plain(f)][l] += 1
    A, B = ({k: c.most_common(1)[0][0] for k, c in d.items()} for d in (A, B))
    find = lambda w: A.get(accented(w)) or B.get(plain(w))
    jf = [[f for f in (strip(w[0]) for w in t) if f] for t in D["Josephus"]]
    ef = [read_adair(f"{adair}/eusebius_{w}_cleaned.txt") for w in EUSEBIUS]; tff = [strip(w[0]) for w in tf]
    R["unknown"] = {k: round(sum(find(w) is None for t in v for w in t)/sum(map(len, v)), 4) for k, v in (("Josephus", jf), ("Eusebius", ef))}
    R["eusebius"] = {}
    for mode in ("drop", "form", "rare", "words"):
        def conv(t):
            if mode == "words": return [plain(w) for w in t]
            z = (find(w) or ("" if mode == "drop" else "?"+plain(w)) for w in t); return [x for x in z if x]
        j, e, t = [conv(x) for x in jf], [conv(x) for x in ef], conv(tff); K = Count(x for y in j for x in y)
        if mode == "form":
            tp = [w for w, _ in K.most_common(25)]
            for n in (5, 10, 25):
                f = lambda y: sum(x in tp[:n] for x in y); R["eusebius"][f"top{n}"] = [f(t), hist(map2(f, windows(j))), hist(map2(f, windows(e)))]
        if mode == "rare": K = Count({k: v for k, v in K.items() if k[0] != "?"})
        for n in (4, 15):
            R["eusebius"][f"{mode}_{n}"] = [rare(t, K, n), hist([rare(y, K, n, True) for y in windows(j)]), hist([rare(y, K, n) for y in windows(e)])]
            if mode in ("drop", "form"):
                K2 = K-Count(j[3]); R["eusebius"][f"{mode}_War_out_{n}"] = [rare(t, K2, n), hist([rare(y, K2, n) for y in windows([j[3]])]), hist([rare(y, K2, n) for y in windows(e)])]
        R.setdefault("tf_rare_words", {})[mode] = {x: K[x] for x in t if K[x] < 15}
    json.dump(R, open(out, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))


def map2(f, v): return [f(y) for y in v]


if __name__ == "__main__":
    main(*sys.argv[1:4])
