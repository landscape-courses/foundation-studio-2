"""Write p1-site-model/3d/gorman_site_22in.3dm, the Rhino base file for P1, from the 22" map data.
Run from the repo root:
  uv run --no-project --with rhino3dm --with numpy --with shapely p1-site-model/scripts/build_3dm.py
Feet at real size, in the local frame of base_map.py: origin at the frame center, x from Broadway to
Wadsworth Terrace, z = elevation (NAVD88). Prints a check of each layer against the DEM."""
import json, os
import numpy as np, rhino3dm as r3
from shapely.geometry import LineString, Polygon, shape
from shapely.ops import linemerge, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + "/3d/gorman_site_22in.3dm"
H = 220                              # half the frame: 22" at 1" = 20'
X0, X1, DEPTH = -157.5, 142.5, 120   # the notch, same numbers as model_diagrams.py
STEP = 2                             # terrain mesh spacing, ft
MIN_LEN = 10                         # a contour shorter than this is 1/2" at scale: DEM noise, left out
BLOCK = 30                           # building height above mean ground, a placeholder

D = np.load(ROOT + "/data/dem_local_22in_rot29.npy")   # feet, 1 ft grid, row 0 = bottom

def ground(x, y):
    """Elevation at any point, read between the DEM's 1 ft cells."""
    u, v = np.clip(np.asarray(x) + H, 0, 2 * H), np.clip(np.asarray(y) + H, 0, 2 * H)
    i, j = np.minimum(u.astype(int), 2 * H - 1), np.minimum(v.astype(int), 2 * H - 1); u, v = u - i, v - j
    return (D[j, i] * (1 - u) + D[j, i + 1] * u) * (1 - v) + (D[j + 1, i] * (1 - u) + D[j + 1, i + 1] * u) * v

def features(name):
    for f in json.load(open(f"{ROOT}/data/{name}_22in_rot29.geojson"))["features"]:
        yield shape(f["geometry"]), f["properties"]

m = r3.File3dm()
m.Settings.ModelUnitSystem = r3.UnitSystem.Feet
m.Settings.ModelAbsoluteTolerance = 0.01
m.Strings["about"] = ("Amelia Gorman Park, P1 site model. Feet, real size; scale to 1 in = 20 ft (1:240) only on export. "
    "Origin at the frame center, which is EPSG:2263 (1002950, 251037); the file is turned 29 degrees counterclockwise from north up. "
    "Elevation: USGS 3DEP 1 m DEM, ft NAVD88. Context: (c) OpenStreetMap contributors.")

LAYERS = {}
def layer(name, rgb, visible=True, locked=True):
    l = r3.Layer(); l.Name = name; l.Color = (*rgb, 255); l.Visible = visible; l.Locked = locked
    LAYERS[name] = m.Layers.Add(l)

layer("Default", (0, 0, 0), locked=False)     # first, so it is the current layer and my_form can be hidden
layer("my_form", (217, 112, 63), visible=False, locked=False)
layer("contours_1ft", (165, 150, 125)); layer("contour_labels", (70, 60, 45), visible=False)
layer("terrain", (205, 200, 188))
layer("terrain_center_existing", (205, 200, 188), visible=False)
layer("full_site", (31, 111, 197)); layer("notch_north", (31, 111, 197)); layer("notch_south", (31, 111, 197))
layer("cut_line", (217, 112, 63)); layer("frame", (34, 34, 34)); layer("park_boundary", (179, 38, 30))
layer("buildings", (217, 210, 200)); layer("streets", (120, 120, 120)); layer("paths", (60, 110, 71))
layer("scale_figure_6ft", (20, 20, 20), locked=False)

def attr(name, label="", color=None, weight=None, **user):
    a = r3.ObjectAttributes(); a.LayerIndex = LAYERS[name]; a.Name = label
    if color: a.ColorSource = r3.ObjectColorSource.ColorFromObject; a.ObjectColor = (*color, 255)
    if weight: a.PlotWeightSource = r3.ObjectPlotWeightSource.PlotWeightFromObject; a.PlotWeight = weight
    for k, v in user.items(): a.SetUserString(k, str(v))
    return a

def polyline(pts, a):
    m.Objects.AddCurve(r3.PolylineCurve([r3.Point3d(*map(float, p)) for p in pts]), a)

def drape(line, lift=0.0):
    """Points every 2 ft or less along a line, set on the ground."""
    n = max(1, int(np.ceil(line.length / 2)))
    p = [line.interpolate(d) for d in sorted({*np.linspace(0, line.length, n + 1), *(line.project(type(line.interpolate(0))(c)) for c in line.coords[1:-1])})]
    if line.is_ring: p[-1] = p[0]
    return [(q.x, q.y, float(ground(q.x, q.y)) + lift) for q in p]

# contours: one line per level and place, at its true elevation; 10 ft lines are dark and heavy
dropped, kept = 0, []
for g, p in features("contours_1ft"):
    if g.length < MIN_LEN: dropped += 1; continue
    z = p["elev_ft"]; index = z % 10 == 0; s = g.simplify(0.05); kept.append((z, s))
    polyline([(x, y, z) for x, y in s.coords], attr("contours_1ft", f"{z:.0f} ft" + (" index" if index else ""),
             (45, 35, 22) if index else None, 0.5 if index else 0.13, elev_ft=f"{z:.0f}"))
    if index and g.length > 100:
        q = g.interpolate(.5, normalized=True); m.Objects.AddTextDot(f"{z:.0f}", r3.Point3d(q.x, q.y, z), attr("contour_labels"))

# terrain: a quad mesh every 2 ft, with extra lines on the notch sides so the notch can be opened cleanly
gx = np.unique([*np.arange(-H, H + 1, STEP), X0, X1]).astype(float); gy = np.arange(-H, H + 1, STEP).astype(float)
Z = ground(*np.meshgrid(gx, gy))
def terrain(name, keep=lambda x, y: True):
    mesh = r3.Mesh(); ids = {}
    def vertex(j, i):
        if (j, i) not in ids: ids[j, i] = len(ids); mesh.Vertices.Add(gx[i], gy[j], float(Z[j, i]))
        return ids[j, i]
    for j in range(len(gy) - 1):
        for i in range(len(gx) - 1):
            if keep((gx[i] + gx[i + 1]) / 2, (gy[j] + gy[j + 1]) / 2):
                mesh.Faces.AddFace(vertex(j, i), vertex(j, i + 1), vertex(j + 1, i + 1), vertex(j + 1, i))
    mesh.Normals.ComputeNormals(); mesh.Compact(); m.Objects.AddMesh(mesh, attr(name, name)); return mesh
inside = lambda x, y: X0 < x < X1 and -DEPTH < y < DEPTH
terrain("terrain", lambda x, y: not inside(x, y))      # around the site; the center is its own hidden layer
terrain("terrain_center_existing", inside)

# outlines, set on the ground. full_site is both notches together: the area a student designs
polyline(drape(LineString([(X0, -DEPTH), (X1, -DEPTH), (X1, DEPTH), (X0, DEPTH), (X0, -DEPTH)])), attr("full_site", "full site 300 x 240 ft", weight=0.5))
for name, s in (("notch_north", 1), ("notch_south", -1)):
    polyline(drape(LineString([(X0, 0), (X1, 0), (X1, s * DEPTH), (X0, s * DEPTH), (X0, 0)])), attr(name, name, weight=0.5))
polyline(drape(LineString([(-H, 0), (H, 0)])), attr("cut_line", "cut line", weight=0.7))
polyline(drape(LineString([(-H, -H), (H, -H), (H, H), (-H, H), (-H, -H)])), attr("frame", "frame 440 ft", weight=0.5))
for g, _ in features("park"): polyline(drape(LineString(g.exterior.coords)), attr("park_boundary", "park boundary", weight=0.5))

# streets and paths: short map segments joined into long lines
for name in ("streets", "paths"):
    g = linemerge(unary_union([s for s, _ in features(name)]))   # the map lists two-way segments twice
    for l in getattr(g, "geoms", [g]): polyline(drape(l, 0.1), attr(name, name[:-1]))

# buildings: plain closed blocks from the lowest ground at the footprint up to a placeholder height
for g, _ in features("buildings"):
    for p in getattr(g, "geoms", [g]):
        if p.area < 20: continue
        z = [q[2] for q in drape(LineString(p.exterior.coords))]; lo, hi = min(z), max(np.mean(z) + BLOCK, max(z) + 10)
        c = list(p.exterior.coords)
        if not p.exterior.is_ccw: c.reverse()
        e = r3.Extrusion.Create(r3.PolylineCurve([r3.Point3d(x, y, lo) for x, y in c]), float(hi - lo), True)
        b = e.GetBoundingBox()
        assert abs(b.Min.Z - lo) < .01 and abs(b.Max.Z - hi) < .01, (lo, hi, b.Min.Z, b.Max.Z)
        m.Objects.AddExtrusion(e, attr("buildings", "building, placeholder height"))

# a 6 ft person at the foot of the slope, just outside the notch on the cut line
x, y = -165.0, 0.0; z = float(ground(x, y)); body = [(-.3, 0), (-.35, 2.8), (-.8, 3.2), (-.8, 4.9), (-.25, 5.1), (-.35, 5.5), (-.2, 6), (.2, 6), (.35, 5.5), (.25, 5.1), (.8, 4.9), (.8, 3.2), (.35, 2.8), (.3, 0), (-.3, 0)]
for turn in (0, 1):
    polyline([(x + a * (1 - turn), y + a * turn, z + h) for a, h in body], attr("scale_figure_6ft", "6 ft person", weight=0.35))

# the example form: Zihao's test surface, drawn on the site
for o in r3.File3dm.Read(ROOT + "/data/example_form.3dm").Objects:
    m.Objects.AddBrep(o.Geometry, attr("my_form", "EXAMPLE: delete it when you add your own form"))

assert m.Write(OUT, 8), "could not write the file: close it in Rhino first"
from scrub_3dm import scrub; scrub(OUT)

# ---- read the file back and check it ----
f = r3.File3dm.Read(OUT); names = {l.Index: l.Name for l in f.Layers}; count = {}; pts = []
for o in f.Objects:
    n = names[o.Attributes.LayerIndex]; count[n] = count.get(n, 0) + 1
    if n == "contours_1ft": pts += [(p.X, p.Y, p.Z) for p in o.Geometry.ToPolyline()]
P = np.array(pts); err = abs(ground(P[:, 0], P[:, 1]) - P[:, 2])
fine = np.arange(-H, H + 1); X, Y = np.meshgrid(fine, fine); i = np.searchsorted(gx, X).clip(1, len(gx) - 1); j = np.searchsorted(gy, Y).clip(1, len(gy) - 1)
u = (X - gx[i - 1]) / (gx[i] - gx[i - 1]); v = (Y - gy[j - 1]) / (gy[j] - gy[j - 1])
dz = abs((Z[j - 1, i - 1] * (1 - u) + Z[j - 1, i] * u) * (1 - v) + (Z[j, i - 1] * (1 - u) + Z[j, i] * u) * v - D)
print("units", f.Settings.ModelUnitSystem, "| size MB", round(os.path.getsize(OUT) / 1e6, 2)); print("objects", count)
print(f"contours kept {len(kept)}, dropped {dropped}; levels {P[:,2].min():.0f}-{P[:,2].max():.0f}, {len(set(P[:,2]))} levels, {len(P)} points; DEM {D.min():.1f}-{D.max():.1f}")
print(f"contour points vs DEM: mean {err.mean():.3f}, max {err.max():.2f} ft | terrain mesh vs DEM: mean {dz.mean():.3f}, 99% {np.percentile(dz, 99):.2f}, max {dz.max():.2f} ft")
ks = [s for _, s in kept]
from shapely import STRtree
a, b = STRtree(ks).query(ks, predicate="crosses"); print("contours that cross:", len(a) // 2)
