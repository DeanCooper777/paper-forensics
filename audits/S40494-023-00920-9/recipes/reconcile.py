"""Checks for 10.1186/s40494-023-00920-9. Standard library only; values typed from the paper."""


def internal_counts():
    # Checks that agree, plus the sherd percentages
    words = ["Ath","ArwR","lAl","yhw","ArwR","tmt","ArwR","ArwR","mt","tmt","ArwR","Ath","lyhw","ArwR"]
    t = "".join(words).lower()
    tally = {c: t.count(c) for c in "ahwylmrt"}
    print(len(words), len(t), tally)
    assert len(words) == 14 and len(t) == 48
    assert tally == dict(a=9, h=4, w=8, y=2, l=3, m=3, r=12, t=7)
    i = 1; spans = []
    for w in words:
        spans.append((i, i + len(w) - 1)); i += len(w)
    assert spans == [(1,3),(4,7),(8,10),(11,13),(14,17),(18,20),(21,24),(25,28),(29,30),(31,33),(34,37),(38,40),(41,44),(45,48)]
    assert 65 + 21 + 10 == 96 and 96 + 4 == 100     # bones
    assert round(0.2 / 11 * 1000) == 18             # pixel size, micrometres
    assert round(110 * 35 / 1000, 1) in (3.8, 3.9)  # enclosure, dunams
    assert 8 + 6 == 14 and 12 + 4 == 16             # biblical phrase counts as printed
    assert 2 + 7 + 1 + 1 + 1 == 12                  # five resh forms
    # video depth labels: first -3.10, last 1.15, 0.05 mm steps, 86 frames
    assert round((1.15 + 3.10) / 0.05) + 1 == 86
    # sherds: 95 + 4.75 + 0.25 per cent of 268
    s = [268 * p / 100 for p in (95, 4.75, 0.25)]
    print([round(x, 2) for x in s], "one sherd =", round(100 / 268, 2), "%")
    assert 95 + 4.75 + 0.25 == 100 and s[2] < 1 and round(100 / 268, 2) == 0.37


def uncertain_letters():
    # Brackets in the transliteration vs in the captions of Tables 2-9
    translit = "'th 'rwr l'l yhw 'rwr tmt 'rwr 'rwr mt t[m][t] ['] rwr 'th lyhw ['] rwr".replace("] r", "]r")
    assert translit.count("[") == 4                 # footnote 9: "Four letters are faint"
    tables = {"aleph 7", "aleph 9", "waw 3", "mem 3", "resh 8", "resh 9", "taw 7"}
    assert len(tables) == 7
    # Body text: aleph 7 belongs to 'atah, which is never bracketed in the transliteration
    matched = {"mem 3", "taw 7", "aleph 9"}         # second tmt; lower 'arur
    table_only = tables - matched
    union = len(tables) + (4 - len(matched))        # plus the other bracketed 'arur aleph
    print("printed 4, tables", len(tables), "union", union)
    assert table_only == {"aleph 7", "waw 3", "resh 8", "resh 9"} and union == 8


def scan_sources():
    # Scan-file family named in each caption of Tables 2-9 (F flattened, H high-pass, B side B, O other)
    src = {"aleph": "FFOFHFBFH", "he": "OHBB", "waw": "HFFFBHFF", "yod": "OH",
           "lamed": "FOH", "mem": "OFB", "resh": "FFFFFHFFFFFF", "taw": "FFFBBFO"}
    n = {k: sum(s.count(k) for s in src.values()) for k in "FHBO"}
    print(n)
    assert [len(s) for s in src.values()] == [9, 4, 8, 2, 3, 3, 12, 7]
    assert sum(n.values()) == 48                    # printed letter total
    assert n == {"F": 27, "H": 8, "B": 7, "O": 6} and 48 - n["F"] == 21


def latest_date():
    # Conclusion: "no later than ca. 1250 BCE"; Note: Galil "close to ... (ca. 1208 BCE)"
    limit, galil = 1250, 1208                       # BCE: smaller is later
    print("Galil's date is later than the limit by about", limit - galil, "years")
    assert galil < limit and limit - galil == 42


def small_mismatches():
    # 1. Waw stems: "Four out of eight", then W2-4, 6, 8
    stems = [2, 3, 4, 6, 8]
    assert len(stems) == 5 != 4
    # 2. Table 10 entry cited for taw vs entries printed
    t10 = [1, 2, 3, 4, 5, 6, 7, 8]                   # item numbers printed in Table 10
    assert 9 not in t10
    # 3. Same series, two slice numbers, one depth; same file, two signs
    depth = {26: -0.15, 30: -0.15, 33: 0.15, 34: 0.25, 35: 0.35, 37: 0.55}
    assert depth[26] == depth[30]
    step = (depth[37] - depth[33]) / 4
    assert abs(step - 0.1) < 1e-9                   # other labels step 0.1 mm per slice
    mem3, taw5 = 0.08, -0.08                        # both from "Ebal side B -0.08.tif"
    assert mem3 == -taw5
    # 4. Size from printed scale bars (pixels read from the images, +/- about 2%)
    size = {"Fig. 4 left": (482, 575, 75, 3.5), "Fig. 4 right": (545, 647, 75, 3.5),
            "video 0.35 mm": (1483, 1763, 175, 3.0)}
    for k, (w, h, bar, mm) in size.items():
        a, b = w / bar * mm, h / bar * mm
        print(k, round(a, 1), "x", round(b, 1), "mm; printed ca. 20 x 20")
        assert 22 < a < 26 and 26 < b < 31


if __name__ == "__main__":
    for check in (internal_counts, uncertain_letters, scan_sources, latest_date, small_mismatches):
        print("--", check.__name__)
        check()
    print("All checks passed.")
