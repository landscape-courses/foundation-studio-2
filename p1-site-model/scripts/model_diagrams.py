"""Diagrams for studies/p1-site-model.html: the split map, the axon of one half with its insert, the section.
Run from the repo root with the workflows/osm-map venv; writes PNGs to the folder given as argument,
then encode to AVIF q65 in assets/img/p1-site-model/.
Frame: 22" at 1" = 20' (440 ft), turned 29 deg to the park; local feet, origin at the frame center."""
import json, sys, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
OUT = sys.argv[1]; S = "p1-site-model/data/"
D = np.load(S + "dem_local_22in_rot29.npy"); H = 220; U = np.arange(D.shape[0]) - H; X, Y = np.meshgrid(U, U)
# insert: the park within each half (14.7" x 6.1" north, 6.4" south), squared off and rounded up to whole inches
X0, X1, DEPTH = -157.5, 142.5, 140; SIZE = '15" × 7"'
OR, BL, INK, BLD = "#d9703f", "#1f6fc5", "#222", "#d9d2c8"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})

def rings(name):
    for f in json.load(open(S + name + "_22in_rot29.geojson"))["features"]:
        g = f["geometry"]; c = g["coordinates"]
        yield from {"Polygon": c[:1], "MultiPolygon": [p[0] for p in c], "LineString": [c], "MultiLineString": c}[g["type"]]

def text(a, x, y, s, c, size=15, **k):
    a.text(x, y, s, color=c, fontsize=size, weight="bold", bbox=dict(fc="white", ec="none", alpha=.88, pad=3), **k)

# 1. map
f, a = plt.subplots(figsize=(11, 11)); f.subplots_adjust(0, 0, 1, 1)
for r in rings("buildings"): a.add_patch(Polygon(r, fc=BLD, ec="none"))
lv = np.arange(np.ceil(D.min()), D.max())
a.contour(X, Y, D, lv, colors="#b3a996", linewidths=.45); a.contour(X, Y, D, lv[lv % 10 == 0], colors="#555", linewidths=.9)
for r in rings("park"): a.plot(*zip(*[p[:2] for p in r]), color="#b3261e", lw=1.6, ls=(0, (5, 3)))
for s, n in ((1, "North half"), (-1, "South half")):
    e, w, d = H - 4, 3, DEPTH + 4   # U outline, open at the cut line
    a.add_patch(Polygon([(x, s * y) for x, y in ((-e, 3), (X0 - w, 3), (X0 - w, d), (X1 + w, d), (X1 + w, 3), (e, 3), (e, e), (-e, e))], fill=False, ec=OR, lw=4))
    a.add_patch(Rectangle((X0, 7 if s > 0 else -DEPTH), X1 - X0, DEPTH - 7, fc=BL, alpha=.13, ec="none"))
    a.add_patch(Rectangle((X0, 7 if s > 0 else -DEPTH), X1 - X0, DEPTH - 7, fill=False, ec=BL, lw=4))
    text(a, -8, s * 180, n + ": U-shaped group model", OR, ha="center", va="center")
    text(a, -8, s * 72, "Insert, " + SIZE, BL, ha="center", va="center")
text(a, -205, 0, "Broadway", INK, 12, rotation=90, ha="center", va="center"); text(a, 205, 0, "Wadsworth Terrace", INK, 12, rotation=270, ha="center", va="center")
t = np.radians(29); a.annotate("", (190 - 26 * np.sin(t), 150 + 26 * np.cos(t)), (190, 150), arrowprops=dict(arrowstyle="-|>", color=INK, lw=2)); a.text(192, 140, "N", fontsize=13, weight="bold", ha="center")
a.set_xlim(-H, H); a.set_ylim(-H, H); a.axis("off"); f.savefig(OUT + "/map.png", dpi=150); plt.close(f)

# 2. axon (plan oblique from the cut line): layers stacked bottom to top, each shifted up by its height
Zb = np.floor(D.min()); north = Y >= 0; ins = north & (X >= X0) & (X <= X1) & (Y <= DEPTH); floor = np.floor(D[ins].min())
f, a = plt.subplots(figsize=(11, 10.2)); f.subplots_adjust(0, 0, 1, 1)
def stack(m_of, z0, z1, dy, fc, ec, dark):
    for k, z in enumerate(np.arange(z0, z1)):
        m = m_of(z).astype(float)
        if not m.any(): break
        p = np.pad(m, 1); u = np.arange(-H - 1, H + 2)
        a.contourf(u, u + dy + (z - Zb), p, [.5, 2], colors=[fc], zorder=k + 1)
        a.contour(u, u + dy + (z - Zb), p, [.5], colors=[dark if z % 10 == 0 else ec], linewidths=.9 if z % 10 == 0 else .4, zorder=k + 1.1)
ground = lambda z: (D >= z) | (z == Zb)
stack(lambda z: north & ground(z) & ~(ins & (z > floor)), Zb, D.max(), 0, "#efe7da", "#b9ab94", "#7a6b54")
DROP = -262
stack(lambda z: ins & ((D >= z) | (z == floor)), floor, D.max(), DROP, "#dbe8f6", "#8db1d8", BL)
a.annotate("", (-8, 8), (-8, -62), arrowprops=dict(arrowstyle="-|>,head_width=.5,head_length=.9", color=BL, lw=3), zorder=999)
text(a, -H + 4, 352, "U-shaped group model, one per section", OR, 16, va="center", zorder=999)
text(a, X0, DROP - 22, "Insert, one per student", BL, 16, va="center", zorder=999)
a.set_xlim(-H - 12, H + 12); a.set_ylim(DROP - 40, 372); a.set_aspect(1); a.axis("off"); f.savefig(OUT + "/axon.png", dpi=150); plt.close(f)

# 3. section along the cut line
f, a = plt.subplots(figsize=(11, 4.4)); f.subplots_adjust(.065, .13, .99, .93); z = np.floor(D[H])
a.fill_between(U, Zb, z, step="mid", color="#e8e1d6", lw=0); a.fill_between(U, floor, z, where=(U >= X0) & (U <= X1), step="mid", color=BL, alpha=.28, lw=0); a.step(U, z, where="mid", color=INK, lw=1)
a.plot([X0, X0, X1, X1], [z[U == -157][0], floor, floor, z[U == 142][0]], color=BL, lw=2)
text(a, -215, 100, "Broadway", INK, 12); text(a, 215, 200, "Wadsworth Terrace", INK, 12, ha="right"); text(a, 60, 108, "Insert", BL, 15, ha="center")
a.set_xlim(-H, H); a.set_ylim(Zb, 212); a.set_aspect(1); a.set_ylabel("elevation, ft"); a.set_xlabel("feet"); [a.spines[s].set_visible(False) for s in ("top", "right")]
f.savefig(OUT + "/section.png", dpi=150); print("floor", floor, "base", Zb, "top", D.max())

for s, half in ((1, "north"), (-1, "south")):
    h = Y * s >= 0; i = h & (X >= X0) & (X <= X1) & (Y * s <= DEPTH); fl = np.floor(D[i].min()); n = int(np.ceil(D[i].max() - fl))
    sh = lambda m, z0: sum((m & ((D > z0 + k) | (k == 0))).sum() for k in range(int(np.ceil(D[m].max() - z0)) + 1)) / 400 * 1.3 / (28 * 44)
    print(half, "insert:", n, "layers + base,", round((n + 1) * .05, 1), "in tall,", round(sh(i, fl), 1), "sheets; U:", round(sh(h, Zb) - sh(i, fl), 1), "sheets")
