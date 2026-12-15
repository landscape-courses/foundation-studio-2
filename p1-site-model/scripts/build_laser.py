"""Write the laser files for the P1 site model: pancake layers, insert template, cut sheets.
Run from the repo root (about 3 minutes; add a folder to also write preview PNGs there):
  uv run --no-project --with rhino3dm --with numpy --with shapely --with contourpy --with scipy --with matplotlib p1-site-model/scripts/build_laser.py [preview folder]
Writes in p1-site-model/3d/:
  pancake_layers_22in.3dm        feet, real size: every board in place, as outlines and as 1 ft solids
  insert_template_22in.3dm       feet, real size: the notch floor, its three walls and the ground line along them
  cut-sheets/cut_north.3dm, cut_south.3dm, cut_insert_template.3dm
                                 inches at 1" = 20', one 32" x 18" bed frame per blank, on the school's laser layers
The model has no base: it starts one board above FLOOR and the notch goes through to the table.
Board n has its top at elevation FLOOR + n, so the contour runs along its top edge and the stack never stands above
the ground. Ends with a check of everything it wrote."""
import hashlib, os, pickle, sys, tempfile
import numpy as np, contourpy, rhino3dm as r3
from scipy import fft
from shapely import STRtree, contains_xy, set_precision
from shapely.affinity import affine_transform, translate
from shapely.geometry import LineString, MultiLineString, Polygon, box
from shapely.ops import linemerge, polylabel, unary_union
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from scrub_3dm import scrub

# ---- the numbers to change ----
FLOOR = {"north": 80, "south": 85}   # elevation of the table, ft: the same as "Insert bottom at" in blend_form.py
CLEAR = 1 / 32                       # extra room in the notch on each of its three closed sides, inches
BOARD = [(28, 17.75), (28, 17.75), (28, 8.5)]   # how one 44" x 28" board is cut down, inches; the lab turns away anything over 18" x 32"
# -------------------------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT + "/3d/"; SHEETS = OUT + "cut-sheets/"
S, T = 20, 0.05                      # feet per inch, board thickness in inches
H, X0, X1, DEPTH = 220, -157.5, 142.5, 120   # frame and notch, ft, same numbers as build_3dm.py
BED, MARGIN, GAP = (32, 18), 0.25, 0.125     # the school's bed and margin; clear space between pieces, inches
THIN, SLIT = 2.5, 1.5                # ft: parts thinner than 1/8" are trimmed, slits narrower than 0.075" are filled
KEEP_OFF = 0.625                     # ft: registration lines stay 1/32" off a cut line
PLIES = 4                            # boards in the template's floor block
D = np.load(ROOT + "/data/dem_local_22in_rot29.npy"); U = np.arange(-H, H + 1.)   # feet, 1 ft grid, row 0 = bottom
BASE, TOP = int(np.floor(D.min())), int(np.floor(D.max()))
number = lambda half, z: z - FLOOR[half]
geoms = lambda g: [] if g.is_empty else list(getattr(g, "geoms", [g]))
polys = lambda g: [p for p in geoms(g) if p.geom_type == "Polygon"]
grow = lambda g, r: g.buffer(r, join_style="mitre", mitre_limit=2)

def solid(g):
    """Drop what a laser cannot cut well: thin parts, slits, and pieces or holes under 1/4" wide."""
    g = grow(grow(grow(grow(g, SLIT / 2), -SLIT / 2), -THIN / 2), THIN / 2)
    big = lambda p: p.area >= 100 and not p.buffer(-2.5).is_empty
    return unary_union([Polygon(p.exterior, [r for r in p.interiors if big(Polygon(r))]) for p in polys(g) if big(p)])

# ---- 1. pancake layers ----
CG = contourpy.contour_generator(U, U, D, fill_type="OuterOffset")
def above(z):
    P, O = CG.filled(z, 1e9)
    return unary_union([Polygon(p[o[0]:o[1]], [p[o[k]:o[k + 1]] for k in range(1, len(o) - 1)]).buffer(0) for p, o in zip(P, O)])

def half_box(s, x0, x1, d): return box(x0, min(0, s * d), x1, max(0, s * d))
def notch(s): return half_box(s, X0 - CLEAR * S, X1 + CLEAR * S, DEPTH + CLEAR * S)

layers = {}                          # half -> {z: region in ft}
for name, s in (("north", 1), ("south", -1)):
    half, hole = half_box(s, -H, H, H), notch(s); R = {}; over = Polygon()
    for z in range(TOP, FLOOR[name], -1):           # the first board is the whole U, so ground below it is raised to it
        g = half if z == FLOOR[name] + 1 else above(z).simplify(0.2).buffer(0).intersection(half)
        g = g.difference(hole)
        g = solid(solid(g).union(over)).intersection(half)      # every board holds up the one above it
        g = g.difference(hole)
        g = unary_union(polys(set_precision(g.union(over), 0.001)))          # no doubled points
        if not g.is_empty: R[z] = over = g
    layers[name] = dict(sorted(R.items()))

# ---- 2. pieces, in inches: outline to cut, lines and numbers to etch ----
FONT = FontProperties(family="DejaVu Sans", weight="normal")
def words(text, height, x, y):
    """Text as closed outlines, centered on x, y. The laser cannot read fonts."""
    r = [np.array(p) for p in TextPath((0, 0), text, size=100, prop=FONT).to_polygons(closed_only=True)]
    a = np.concatenate(r); k = height / 73; lo, hi = a.min(0), a.max(0)          # 73: height of a digit at size 100
    return [LineString((p - (lo + hi) / 2) * k + (x, y)) for p in r]

def label(text, inside, sizes=(0.35, 0.25, 0.18, 0.12)):
    """The largest text that fits in the region, near its widest place."""
    for p in sorted(polys(inside), key=lambda p: -p.area):
        x0, y0, x1, y1 = p.bounds; c = polylabel(p, 0.02); spots = [(c.x, c.y)]
        for x in np.linspace(x0, x1, 22)[1:-1]:                 # long thin parts: the middle of 20 upright slices
            spots += [(x, (l.bounds[1] + l.bounds[3]) / 2) for l in geoms(p.intersection(LineString([(x, y0), (x, y1)])))]
        for h in sizes:
            for x, y in spots:
                t = words(text, h, x, y)
                if p.contains(MultiLineString(t).envelope): return t
    return None

class Piece:
    def __init__(self, name, cut, etch, text): self.name, self.cut, self.etch, self.text = name, cut, etch, text
    def moved(self, m): return Piece(self.name, *(f(m) for f in (
        lambda m: affine_transform(self.cut, m), lambda m: [affine_transform(g, m) for g in self.etch], lambda m: [affine_transform(g, m) for g in self.text])))

inch = lambda g: affine_transform(g, [1 / S, 0, 0, 1 / S, 0, 0])
pieces, open_labels = {}, []
for half, R in layers.items():
    pieces[half] = []
    for z, g in R.items():
        up = R.get(z + 1, Polygon()); parts = sorted(polys(g), key=lambda p: -p.area)
        for k, p in enumerate(parts):
            name = f"{half[0].upper()}{number(half, z)}" + ("abcdefgh"[k] if len(parts) > 1 else "")
            line = up.boundary.intersection(p.buffer(-KEEP_OFF))            # the edge of the next board up
            line = linemerge(line) if line.geom_type == "MultiLineString" else line
            etch = [inch(l) for l in geoms(line) if l.geom_type == "LineString" and l.length > 2.5]
            text = label(name, inch(p.intersection(up).buffer(-KEEP_OFF)))  # under the next board, so it is hidden
            if not text:
                open_labels.append(name)
                text = label(name, inch(p).buffer(-0.03).difference(unary_union(etch).buffer(0.02)), (0.25, 0.18, 0.12, 0.09, 0.07))
            assert text, f"no room for a number on {name}"
            pieces[half].append(Piece(name, inch(p), etch, text))

# ---- 3. insert template: a tray with the size of the notch, its walls cut to the ground line ----
def ground(x, y):
    u, v = np.clip(np.asarray(x, float) + H, 0, 2 * H), np.clip(np.asarray(y, float) + H, 0, 2 * H)
    i, j = np.minimum(u.astype(int), 2 * H - 1), np.minimum(v.astype(int), 2 * H - 1); u, v = u - i, v - j
    return (D[j, i] * (1 - u) + D[j, i + 1] * u) * (1 - v) + (D[j + 1, i] * (1 - u) + D[j + 1, i + 1] * u) * v

def edges(half):
    """The three closed sides of the notch, each as points (x, y, ground) read left to right from outside the model."""
    s = 1 if half == "north" else -1; b = notch(s).bounds; x0, x1, d = b[0], b[2], s * DEPTH + s * CLEAR * S
    e = {"west": ((x0, 0), (x0, d)), "back": ((x0, d), (x1, d)), "east": ((x1, d), (x1, 0))}      # clockwise in the north half
    out = {}
    for k, (a, c) in e.items():
        if s > 0: a, c = c, a                               # from outside, the north half reads the other way round
        n = int(np.hypot(c[0] - a[0], c[1] - a[1])) + 1; x, y = np.linspace(a[0], c[0], n), np.linspace(a[1], c[1], n)
        out[k] = np.column_stack([x, y, ground(x, y)])
    return out

pieces["insert_template"] = tpl = []
for half in layers:
    A, f = half[0].upper(), FLOOR[half]; nb = notch(1).bounds; w, d = (nb[2] - nb[0]) / S, nb[3] / S
    for k in range(PLIES): tpl.append(Piece(f"{A} floor {k + 1}", box(0, 0, w, d), [], words(f"{A} floor {f} ft", .35, w / 2, d / 2)))
    tpl.append(Piece(f"{A} spacer", box(0, 0, w, d), [], words(f"{A} spacer", .35, w / 2, d / 2)))      # holds the notch open while the model is glued
    for side, e in edges(half).items():
        u = np.hypot(e[:, 0] - e[0, 0], e[:, 1] - e[0, 1]) / S; h = (e[:, 2] - f) / S + PLIES * T; L = u[-1]
        back_left = (side == "west") == (half == "north")           # which end of a side wall meets the back wall
        for ply in ("inner", "outer"):                              # two boards per wall, lapped at the corners
            o = ply == "outer"
            a, c = (T * o, T * o) if side == "back" else ((T * (1 + o), 0) if back_left else (0, T * (1 + o)))
            outline = LineString(list(zip([-a, *u, L + c], [h[0], *h, h[-1]]))).simplify(0.004)
            wall = Polygon([(-a, 0), *outline.coords, (L + c, 0)]); etch, text = [], []
            if o:                                                   # the outer face carries the elevations, every 5 ft
                inside = wall.buffer(-1 / 32)
                for z in range(f, int(e[:, 2].max()) + 1):
                    y = (z - f) / S + PLIES * T
                    if z % 5 and z != f: continue
                    level = [l for l in geoms(LineString([(-a, y), (L + c, y)]).intersection(inside)) if l.length > .25]; etch += level
                    if z % 10 == 0 or z == f:
                        for l in level:
                            x = l.bounds[2] - .3 if h[-1] > h[0] else l.bounds[0] + .3      # at the uphill end
                            t = words(str(z), .14, x, y + .11)
                            if inside.contains(MultiLineString(t).envelope): text += t
            spot = wall.buffer(-.04).difference(unary_union([*etch, *(Polygon(t).envelope for t in text)]).buffer(.03)) if etch else wall.buffer(-.04)
            t = label(f"{A} {side} {ply}", spot, (.14, .11, .09, .07)); assert t, (half, side, ply)
            tpl.append(Piece(f"{A} {side} {ply}", wall, etch, text + t))

# ---- 4. nesting: largest first, each at the place and turn that keeps the blank shortest ----
CELL = 0.05; PAD = GAP / 2 + 0.036       # the pad also covers the rounding to cells
def nest(items, board):
    cache, bins = {}, []
    def mask(i, r, shape):
        if (i, r) not in cache:
            c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][r]; p = affine_transform(items[i].cut, [c, -s, s, c, 0, 0]); b = p.bounds
            fat = translate(p, -b[0], -b[1]).buffer(PAD, quad_segs=2)
            nx, ny = int(np.ceil((b[2] - b[0] + 2 * PAD) / CELL)), int(np.ceil((b[3] - b[1] + 2 * PAD) / CELL))
            X, Y = np.meshgrid((np.arange(nx) + .5) * CELL - PAD, (np.arange(ny) + .5) * CELL - PAD)
            cache[i, r] = contains_xy(fat, X, Y), [c, -s, s, c, -b[0], -b[1]], (b[2] - b[0], b[3] - b[1]), {}
        m, t, size, F = cache[i, r]; full = tuple(fft.next_fast_len(a + b) for a, b in zip(shape, m.shape))
        if full not in F: F[full] = np.conj(fft.rfft2(m, full, workers=-1))
        return m, t, size, F[full], full
    def place(i, b):
        best = None
        if b["free"] < items[i].cut.area: return False
        for r in range(4):
            m, t, (w, h), F, full = mask(i, r, b["grid"].shape); ny, nx = (a - c + 1 for a, c in zip(b["grid"].shape, m.shape))
            if w > b["w"] or h > b["h"] or nx < 1 or ny < 1: continue
            hit = fft.irfft2(fft.rfft2(b["grid"], full, workers=-1) * F, full, workers=-1)[:ny, :nx]
            ok = np.argwhere(hit < .5)
            ok = ok[(ok[:, 1] * CELL + w <= b["w"] + 1e-9) & (ok[:, 0] * CELL + h <= b["h"] + 1e-9)]
            if len(ok):
                j, k = ok[np.lexsort((ok[:, 0], ok[:, 1]))[0]]; score = (k * CELL + w, j * CELL + h)
                if best is None or score < best[0]: best = score, j, k, m, t
        if best is None: return False
        _, j, k, m, t = best; b["grid"][j:j + m.shape[0], k:k + m.shape[1]] += m
        x, y = k * CELL + MARGIN, j * CELL + MARGIN                 # y runs down from the top of the blank
        b["items"].append(items[i].moved([t[0], t[1], t[2], t[3], t[4] + x, t[5] + y - b["blank"][1]])); b["free"] -= items[i].cut.area
        return True
    for i in sorted(range(len(items)), key=lambda i: -items[i].cut.area):
        if any(place(i, b) for b in bins): continue
        for n, (w, h) in enumerate(board):
            w2, h2 = w - 2 * MARGIN, h - 2 * MARGIN
            bins.append(dict(blank=(w, h), w=w2, h=h2, free=w2 * h2, items=[], grid=np.zeros((int(np.ceil((h2 + 2 * PAD) / CELL)) + 1, int(np.ceil((w2 + 2 * PAD) / CELL)) + 1), np.float32)))
        assert any(place(i, b) for b in bins[-len(board):]), f"{items[i].name} fits no blank"
    return bins

def nested(half):
    """Nesting takes a minute or two, so the result is kept in the temp folder until a piece changes."""
    key = hashlib.md5(b"".join(p.cut.wkb for p in pieces[half]) + repr((BOARD, GAP, MARGIN, PAD, CELL, [(p.name, len(p.etch), len(p.text)) for p in pieces[half]])).encode()).hexdigest()
    f = os.path.join(tempfile.gettempdir(), f"p1_nest_{key}.pkl")
    if not os.path.exists(f):
        bins = [{k: b[k] for k in ("blank", "items")} for b in nest(pieces[half], BOARD) if b["items"]]
        with open(f, "wb") as o: pickle.dump(bins, o)
    with open(f, "rb") as o: return pickle.load(o)

# ---- 5. write the files ----
def new_file(units, tolerance, about):
    m = r3.File3dm(); m.Settings.ModelUnitSystem = units; m.Settings.ModelAbsoluteTolerance = tolerance; m.Strings["about"] = about
    return m

def add_layer(m, name, rgb, parent=None, locked=False, visible=True, weight=0.0):
    l = r3.Layer(); l.Name = name; l.Color = l.PlotColor = (*rgb, 255); l.Locked = locked; l.Visible = visible; l.PlotWeight = weight
    if parent is not None: l.ParentLayerId = m.Layers[parent].Id
    return m.Layers.Add(l)

def attr(layer, name=""):
    a = r3.ObjectAttributes(); a.LayerIndex = layer; a.Name = name; return a

curve = lambda pts, z=0.0: r3.PolylineCurve([r3.Point3d(float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else z) for p in pts])
rings = lambda p: [p.exterior, *p.interiors]
CREDIT = "Amelia Gorman Park, P1 site model. Elevation: USGS 3DEP 1 m DEM, ft NAVD88. Made by p1-site-model/scripts/build_laser.py."

def write(m, path):
    assert m.Write(path, 8), f"could not write {path}: close it in Rhino first"
    scrub(path)

m = new_file(r3.UnitSystem.Feet, 0.01, CREDIT + " Feet, real size, same position as gorman_site_22in.3dm. Layer n has its top at elevation n + %d ft in the north half and n + %d ft in the south." % (FLOOR["north"], FLOOR["south"]))
for half, R in layers.items():
    top = add_layer(m, half, (90, 80, 65)); group = [add_layer(m, half + k, c, top) for k, c in ((" outlines", (90, 80, 65)), (" solids", (214, 196, 165)))]
    for z, g in R.items():
        ids = [add_layer(m, f"L{number(half, z):03d}", c, p) for p, c in zip(group, ((90, 80, 65), (190, 168, 132) if z % 10 == 0 else (214, 196, 165)))]
        for p in polys(g):
            for r in rings(p): m.Objects.AddCurve(curve(r.coords, z), attr(ids[0], f"{half} L{number(half, z):03d}, top at {z} ft"))
            c = list(p.exterior.coords); c = c if p.exterior.is_ccw else c[::-1]
            e = r3.Extrusion.Create(curve(c, z - 1), 1.0, True); b = e.GetBoundingBox(); assert abs(b.Min.Z - z + 1) < .01 and abs(b.Max.Z - z) < .01
            for r in p.interiors: assert e.AddInnerProfile(curve(list(r.coords)[::-1] if r.is_ccw else r.coords)), "hole"
            m.Objects.AddExtrusion(e, attr(ids[1], f"{half} L{number(half, z):03d}"))
write(m, OUT + "pancake_layers_22in.3dm")

m = new_file(r3.UnitSystem.Feet, 0.01, CREDIT + " Insert template. Feet, real size, same position as gorman_site_22in.3dm.")
for half in layers:
    f = FLOOR[half]; b = notch(1 if half == "north" else -1); e = edges(half)
    top = add_layer(m, half, (31, 111, 197)); L = {k: add_layer(m, half + " " + k, c, top) for k, c in (("notch floor", (31, 111, 197)), ("edge heights", (217, 112, 63)), ("walls", (200, 215, 235)), ("labels", (60, 60, 60)))}
    m.Objects.AddCurve(curve(b.exterior.coords, f), attr(L["notch floor"], f"{half} notch floor, {f} ft"))
    run = np.concatenate([e["west"][::-1] if half == "north" else e["west"], (e["back"][::-1] if half == "north" else e["back"])[1:], (e["east"][::-1] if half == "north" else e["east"])[1:]])
    m.Objects.AddCurve(curve(run), attr(L["edge heights"], f"{half} ground along the notch"))
    wall = r3.Mesh()
    for x, y, z in run: wall.Vertices.Add(x, y, f); wall.Vertices.Add(x, y, z)
    for k in range(len(run) - 1): wall.Faces.AddFace(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1)
    wall.Normals.ComputeNormals(); m.Objects.AddMesh(wall, attr(L["walls"], f"{half} notch walls"))
    c = b.centroid; m.Objects.AddTextDot(f"{half} floor {f} ft", r3.Point3d(c.x, c.y, f), attr(L["labels"]))
    for k in (0, len(e["west"]) - 1, len(run) - len(e["east"]), len(run) - 1):      # the four ends of the three walls
        x, y, z = run[k]; m.Objects.AddTextDot(f"{z:.1f} ft", r3.Point3d(x, y, z), attr(L["labels"]))
write(m, OUT + "insert_template_22in.3dm")

os.makedirs(SHEETS, exist_ok=True); CUT, ETCH, ENGRAVE = "Cut - Red", "Etch - Magenta", "Engrave - Blue"; plan = {}
for half in pieces:
    plan[half] = sheets = sorted(nested(half), key=lambda b: (BOARD.index(b["blank"]), min(int("".join(c for c in p.name if c.isdigit()) or 0) for p in b["items"])))
    m = new_file(r3.UnitSystem.Inches, 0.001, CREDIT + " Inches at 1 in = 20 ft, for 0.05 in chipboard. One 32 x 18 in bed per blank. The layers follow the SSA laser template.")
    L = {n: add_layer(m, n, c, locked=k, weight=w) for n, c, k, w in (("Material Outline", (0, 0, 0), True, -1.0), (CUT, (255, 0, 0), False, 0.0),
         (ETCH, (255, 0, 255), False, 0.0), (ENGRAVE, (0, 0, 255), False, 0.0), ("TEMPLATE BACKGROUND", (0, 0, 0), True, -1.0))}
    for n, b in enumerate(sheets):
        ox, oy = n % 6 * 38, -(n // 6) * 26; w, h = b["blank"]; at = lambda g: [(p[0] + ox, p[1] + oy) for p in g.coords]
        rect = lambda a, b, layer, name: m.Objects.AddCurve(curve([(p[0] + ox, p[1] + oy) for p in ((a, -a), (b[0] - a, -a), (b[0] - a, a - b[1]), (a, a - b[1]), (a, -a))]), attr(L[layer], name))
        rect(0, BED, "TEMPLATE BACKGROUND", "bed"); rect(MARGIN, BED, "TEMPLATE BACKGROUND", "bed margin"); rect(0, (w, h), "Material Outline", "material"); rect(MARGIN, (w, h), "Material Outline", "material margin")
        t = words(f"{half.replace('_', ' ')}  sheet {n + 1} of {len(sheets)}  chipboard {w} x {h} in", .6, 0, 1.2); x0 = MultiLineString(t).bounds[0]
        for g in t: m.Objects.AddCurve(curve([(p[0] - x0 + ox, p[1] + oy) for p in g.coords]), attr(L["TEMPLATE BACKGROUND"], "title"))
        for p in b["items"]:
            for r in rings(p.cut): m.Objects.AddCurve(curve(at(r)), attr(L[CUT], p.name))
            for g in p.etch: m.Objects.AddCurve(curve(at(g)), attr(L[ETCH], p.name + " line"))
            for g in p.text: m.Objects.AddCurve(curve(at(g)), attr(L[ETCH], p.name + " number"))
    write(m, f"{SHEETS}cut_{half}.3dm")

# ---- 6. read the files back and check them ----
def read(path):
    f = r3.File3dm.Read(path); full = {l.Index: l.FullPath for l in f.Layers}
    for o in f.Objects:
        g = o.Geometry
        yield full[o.Attributes.LayerIndex], o.Attributes.Name, ([(p.X, p.Y, p.Z) for p in g.ToPolyline()] if isinstance(g, r3.PolylineCurve) else g)

X, Y = np.meshgrid(U, U); C = (X[:-1, :-1] + .4, Y[:-1, :-1] + .4); want = np.floor(ground(*C)); stack = {}; area = {}
for path, name, g in read(OUT + "pancake_layers_22in.3dm"):
    if "outlines" not in path: continue
    assert g[0] == g[-1], name
    half, z = path.split("::")[0], g[0][2]; stack.setdefault(half, {}).setdefault(int(round(z)), []).append(Polygon([p[:2] for p in g]))      # holes come after their outline
for half, R in stack.items():
    zs = sorted(R); assert zs == list(range(FLOOR[half] + 1, zs[-1] + 1)), "a layer is missing"
    for z, v in list(R.items()):
        out = [v[0]]
        for p in v[1:]: out = [o.difference(p) for o in out] if out[-1].contains(p) else out + [p]
        R[z] = unary_union(out)
    stack[half] = R; area[half] = sum(g.area for g in R.values()) / S**2
    hang = max(R[z + 1].difference(R[z]).area for z in zs[:-1]); assert hang < 1, hang
    height = np.full(want.shape, float(FLOOR[half])); 
    for z in zs: height[contains_xy(R[z], *C)] = z
    inside = contains_xy(notch(1 if half == "north" else -1), *C); ours = (C[1] > 0) if half == "north" else (C[1] < 0)
    assert (height[inside] == FLOOR[half]).all(), "notch floor"
    e = np.abs(height - want)[ours & ~inside]; hole = notch(1 if half == "north" else -1)
    cutout = max(R[z].intersection(hole).area for z in zs if z > FLOOR[half]); assert cutout < .01
    edge = min(v[:, 2].min() for v in edges(half).values()); 
    if int(edge) - 1 != FLOOR[half]: print(f"NOTE: the {half} floor differs from blend_form.py, whose print solid ends at {int(edge) - 1} ft")
    print(f"{half}: {len(zs)} boards, {len(zs) * T:.2f} in tall, top at {zs[-1]} ft; off the ground's 1 ft step: {100 * (e > 0).mean():.2f}% of the area, over 1 ft {100 * (e > 1).mean():.2f}%, most {e.max():.0f} ft; table at {FLOOR[half]} ft, lowest notch edge {edge:.2f} ft")
boards = {}
for half, sheets in plan.items():
    cut, mark = {}, {}; length = [0, 0]
    for path, name, g in read(f"{SHEETS}cut_{half}.3dm"):
        if path not in (CUT, ETCH): continue
        n = int(round(-g[0][1] // 26 if g[0][1] < -26 else 0)) * 6 + int(g[0][0] // 38); line = LineString([p[:2] for p in g]); length[path == ETCH] += line.length
        w, h = sheets[n]["blank"]; ox, oy = n % 6 * 38, -(n // 6) * 26
        assert box(ox + MARGIN, oy - h + MARGIN, ox + w - MARGIN, oy - MARGIN).buffer(1e-6).contains(line), (half, n, name, "outside the margin")
        if path == CUT: assert line.is_ring and line.is_simple, (name, "open or crossing"); cut[name] = (n, cut[name][1].difference(Polygon(line))) if name in cut else (n, Polygon(line))      # a second ring is a hole
        else:
            assert name.endswith("line") or line.is_closed; mark.setdefault(n, []).append((name, line))
    assert sorted(cut) == sorted(p.name for p in pieces[half]), "pieces missing"
    numbered = {k.rsplit(" ", 1)[0] for v in mark.values() for k, _ in v if k.endswith("number")}; assert numbered == set(cut), "a piece has no number"
    if half in area: assert abs(sum(p.area for _, p in cut.values()) - area[half]) < .05, "area"
    gap, clear = 9, 9
    for n in range(len(sheets)):
        P = [p for k, p in cut.values() if k == n]; names = [a for a, (k, _) in cut.items() if k == n]; tree = STRtree([p.boundary for p in P])
        for i, p in enumerate(P):
            for j in range(i): gap = min(gap, p.distance(P[j]))
        for name, l in mark.get(n, []):
            own = P[names.index(name.rsplit(" ", 1)[0])]; assert own.contains(l), name; clear = min(clear, min(p.boundary.distance(l) for p in P))
    kinds = {k: sum(b["blank"] == k for b in sheets) for k in dict.fromkeys(BOARD)}
    boards[half] = max(int(np.ceil(v / BOARD.count(k))) for k, v in kinds.items())
    print(f"cut_{half}: {len(cut)} pieces on {len(sheets)} blanks {kinds} from {boards[half]} boards; least gap {gap:.3f} in, etch to cut {clear:.3f} in; cut {length[0] / 12:.0f} ft, etch {length[1] / 12:.0f} ft")
    assert gap > 1 / 16
    ids = {}
    for k, (n, _) in cut.items(): ids.setdefault(n + 1, []).append(k)
print("boards in all:", sum(boards.values()), boards, "| numbers left in view:", open_labels)
for f in (OUT + "pancake_layers_22in.3dm", OUT + "insert_template_22in.3dm", *(f"{SHEETS}cut_{h}.3dm" for h in pieces)): print(f"{os.path.getsize(f) / 1e6:.2f} MB", os.path.relpath(f, ROOT))

# ---- 7. previews, drawn from the files ----
if len(sys.argv) > 1:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection, PolyCollection
    for half, sheets in plan.items():
        L = {}
        for path, _, g in read(f"{SHEETS}cut_{half}.3dm"): L.setdefault(path, []).append([p[:2] for p in g])
        for tag, (x, y, size) in {"all": ((-1, 228), (-((len(sheets) - 1) // 6) * 26 - 20, 3), 24), "sheet1": ((-1, 33), (-19, 2.5), 18)}.items():
            fig, a = plt.subplots(figsize=(size, size * (y[1] - y[0]) / (x[1] - x[0])))
            for k, c in (("TEMPLATE BACKGROUND", "#999"), ("Material Outline", "#333"), (ETCH, "#f0f"), (CUT, "#f00")): a.add_collection(LineCollection(L.get(k, []), colors=c, linewidths=.6))
            a.set_xlim(x); a.set_ylim(y); a.set_aspect(1); a.axis("off"); fig.subplots_adjust(0, 0, 1, 1); fig.savefig(f"{sys.argv[1]}/{half}_{tag}.png", dpi=90); plt.close(fig)
    fig, axes = plt.subplots(2, 1, figsize=(16, 17)); ca, cb = np.cos(np.radians(-25)), np.sin(np.radians(-25))
    for a, half in zip(axes, stack):                        # seen from the cut line
        s = 1 if half == "north" else -1
        for z, ps in sorted(stack[half].items()):
            for p in polys(ps):
                q = np.array(p.exterior.coords) * s; q = np.column_stack([q[:, 0] * ca - q[:, 1] * cb, (q[:, 0] * cb + q[:, 1] * ca) * .55])
                for lift in (-1, 0): a.add_collection(PolyCollection([q + (0, z + lift)], fc="#e6d6b8" if lift == 0 else "#a08a62", ec="#6b5a3c", lw=.35))
        a.set_title(half); a.autoscale(); a.set_aspect(1); a.axis("off")
    fig.tight_layout(); fig.savefig(sys.argv[1] + "/stack.png", dpi=80)
