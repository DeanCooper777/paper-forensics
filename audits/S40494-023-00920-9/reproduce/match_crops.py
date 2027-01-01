"""Compare the paper's 'flattened' letter crops (Tables 2-9) with its public scan video.

Tests only which depth a crop comes from. It says nothing about whether a mark is a letter.
Needs: numpy scipy pymupdf pillow. Usage: python match_crops.py paper.pdf additional_file_1.gif
Boxes (x, y, width, height in video pixels) were found by search, then fixed. Each crop is
compared with all 86 frames at that one place. Frame n is labelled -3.10 + 0.05 n mm.
The seven other 'flattened' crops (2:4A, 4:4A, 4:7A, 4:8A, 8:10A, 8:11A, 8:12A) had no match
above 0.85 in our searches and are not tested here.
"""
import sys
import numpy as np
import pymupdf
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

# table entry: (image number in the PDF, printed depth in mm, box)
CROPS = {
    "2:1A": (389, .35, (1102.5, 395.1, 237.0, 270.9)), "2:2A": (393, .35, (1106.3, 503.9, 238.9, 301.4)),
    "2:6A": (400, .25, (1259.4, 1106.6, 159.4, 219.5)), "2:8A": (387, -.05, (1198.9, 260.4, 201.6, 229.1)),
    "4:2A": (519, .15, (508.5, 471.7, 88.8, 147.9)), "4:3A": (530, .05, (794.3, 556.8, 172.5, 277.3)),
    "6:1A": (585, .55, (1269.4, 489.1, 178.2, 183.0)), "7:2A": (675, .35, (267.0, 785.2, 219.0, 187.3)),
    "8:1A": (815, .35, (729.5, 415.8, 119.4, 161.1)), "8:2A": (810, .35, (460.2, 398.6, 123.5, 187.8)),
    "8:3A": (809, .35, (336.0, 459.4, 135.8, 310.2)), "8:4A": (812, .35, (912.3, 778.0, 134.3, 201.5)),
    "8:5A": (800, -.15, (1109.4, 1170.3, 160.7, 196.6)), "8:7A": (821, -.15, (762.7, 854.5, 144.1, 254.1)),
    "8:8A": (818, -.15, (828.5, 1066.4, 106.5, 198.2)), "8:9A": (807, .35, (328.2, 539.0, 92.5, 192.7)),
    "9:1A": (861, .35, (1252.7, 486.4, 132.3, 218.3)), "9:2A": (858, .35, (913.8, 431.7, 159.7, 149.4)),
    "9:3A": (859, .35, (325.5, 892.5, 184.1, 144.2)), "9:6A": (860, .35, (1238.1, 1109.0, 116.7, 109.0)),
}


def detail(a):
    a = a - gaussian_filter(a, 4)
    return a - a.mean()


def scores(crop, frames, box):
    h, w = crop.shape
    yy, xx = np.mgrid[8:h - 8:3, 8:w - 8:3]
    t = detail(crop[8:h - 8:3, 8:w - 8:3])
    x, y, bw, bh = box
    out = []
    for f in frames:
        p = detail(map_coordinates(f, [y + bh * yy / h, x + bw * xx / w], order=1))
        out.append(float((p * t).sum() / np.sqrt((p * p).sum() * (t * t).sum())))
    return np.array(out)


def main(pdf, gif):
    im = Image.open(gif)
    assert im.n_frames == 86
    frames = []
    for i in range(86):
        im.seek(i)
        frames.append(np.asarray(im.convert("RGB"))[:, :, 0].astype(float))
    doc = pymupdf.open(pdf)
    agree, differ = [], []
    for name, (ref, printed, box) in CROPS.items():
        px = pymupdf.Pixmap(doc, ref)
        crop = np.frombuffer(px.samples, np.uint8).reshape(px.height, px.width, px.n)[:, :, 0].astype(float)
        r = scores(crop, frames, box)
        best, said = int(r.argmax()), round((printed + 3.10) / .05)
        (agree if best == said else differ).append(name)
        print(f"{name}  printed {printed:+.2f} mm (r={r[said]:.2f})  best {best * .05 - 3.10:+.2f} mm (r={r[best]:.2f})")
        assert r[best] > .85
    print(len(agree), "agree:", agree)
    print(len(differ), "differ:", differ)
    assert len(agree) == 14 and differ == ["2:8A", "6:1A", "8:1A", "8:3A", "8:4A", "9:6A"]


if __name__ == "__main__":
    main(*sys.argv[1:3])
