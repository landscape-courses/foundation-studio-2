#! python 3
"""BLEND FORM: set your landform into the slope of Amelia Gorman Park.

The script lays a grid of points over the notch. At each point it reads two heights,
the existing ground and your form, and mixes them:

    new height = ground + weight x (target - ground)

The weight is 0 at the edges, so the new ground meets the old ground there.
It grows to 1 over the blend width, and from there inward you see your full form.
Each point has one height, so the form cannot have overhangs. Everything is in feet.

INPUTS
  Terrain     existing ground (mesh)
  Form        your landform (surface, polysurface, SubD or mesh), drawn at any size
  Notch       outline of the notch (closed curve)
  CutLine     the line between the two halves; the notch side on this line is left open
  Size        length of the form's longer side, in feet. This sets its scale.
  Rotation    turn, in degrees
  MoveX       move uphill (+) or downhill (-) from the middle of the notch, in feet
  MoveY       move along the slope, in feet
  Height      raise (+) or sink (-) the form, in feet. At 0 its lowest point is at
              ground level under its center.
  Grid        distance between grid points, in feet (2 works well)
  Blend       blend width, in feet
  FollowHill  False: the form keeps its own shape and cuts into the hill
              True:  the form's height is added to the slope, so it follows the hill
  Contours    True draws the 1 ft contours. Turn it on last.
  MakeSolid   True makes a closed solid for 3D printing

OUTPUTS
  Ground (mesh), Slope (percent at each mesh point), Flow (lines that run downhill),
  ContourLines, Solid, Report (text)
"""
import math
import System
import Rhino.Geometry as rg
from scriptcontext import sticky


def get_shape(item):
    """Grasshopper may send the ID of a Rhino object instead of its shape. Look the shape up."""
    if isinstance(item, System.Guid):
        found = ghdoc.Objects.Find(item)
        return found.Geometry if found else None
    return item


def remember(name, key, make):
    """Keep a slow result from the last run and reuse it while its key stays the same."""
    old = sticky.get("blend_form_" + name)
    if old is None or old[0] != key:
        old = (key, make())
        sticky["blend_form_" + name] = old
    return old[1]


def to_mesh(shapes):
    """Turn the form into one mesh. The mesh is fine enough for any drawing size."""
    whole = rg.Mesh()
    for s in shapes:
        if isinstance(s, rg.Mesh):
            whole.Append(s)
            continue
        box = s.GetBoundingBox(True)
        p = rg.MeshingParameters()
        p.MaximumEdgeLength = box.Diagonal.Length / 80
        p.MinimumEdgeLength = box.Diagonal.Length / 1000
        brep = s.ToBrep() if hasattr(s, "ToBrep") else s
        for part in rg.Mesh.CreateFromBrep(brep, p) or []:
            whole.Append(part)
    return whole


def place(form, size, rotation, x, y, z):
    """Scale and turn the form, then set its center at x, y and its lowest point at z."""
    box = form.GetBoundingBox(True)
    scale = size / max(box.Max.X - box.Min.X, box.Max.Y - box.Min.Y)
    base = rg.Point3d(box.Center.X, box.Center.Y, box.Min.Z)
    placed = form.DuplicateMesh()
    placed.Transform(rg.Transform.Scale(base, scale))
    placed.Transform(rg.Transform.Rotation(math.radians(rotation), rg.Vector3d.ZAxis, base))
    placed.Transform(rg.Transform.Translation(x - base.X, y - base.Y, z - base.Z))
    return placed, scale


def height_reader(mesh):
    """Make a function that looks straight down at x, y and gives the height it sees, or None."""
    box = mesh.GetBoundingBox(True)
    top = box.Max.Z + 10
    down = rg.Vector3d(0, 0, -1)
    left, right, front, back = box.Min.X, box.Max.X, box.Min.Y, box.Max.Y

    def read(x, y):
        if not (left <= x <= right and front <= y <= back):
            return None                     # nothing here, so skip the slower look
        t = rg.Intersect.Intersection.MeshRay(mesh, rg.Ray3d(rg.Point3d(x, y, top), down))
        return top - t if t >= 0 else None
    return read


def ease(distance, width):
    """0 at the edge, 1 at the blend width, with a smooth curve between."""
    t = min(1.0, max(0.0, distance / width)) if width > 0 else float(distance > 0)
    return t * t * (3 - 2 * t)


def open_sides(box, cut_line):
    """Find which sides of the notch lie on the cut line."""
    cx, cy = box.Center.X, box.Center.Y
    middles = {"left": (box.Min.X, cy), "right": (box.Max.X, cy),
               "bottom": (cx, box.Min.Y), "top": (cx, box.Max.Y)}
    if cut_line is None:
        return []
    flat = rg.Curve.ProjectToPlane(cut_line, rg.Plane.WorldXY)
    found = []
    for side, (x, y) in middles.items():
        p = rg.Point3d(x, y, 0)
        t = flat.ClosestPoint(p)[1]
        if flat.PointAt(t).DistanceTo(p) < 1:
            found.append(side)
    return found


def blend(xs, ys, ground, target, is_open, box, width):
    """Mix the two lists of heights. target holds None where there is no form."""
    nx, ny = len(xs), len(ys)

    # the rim: points just outside the form, next to a point inside it
    rim = rg.PointCloud()
    for j in range(ny):
        for i in range(nx):
            if target[j * nx + i] is None and any(
                    target[b * nx + a] is not None
                    for b in range(max(0, j - 1), min(ny, j + 2))
                    for a in range(max(0, i - 1), min(nx, i + 2))):
                rim.Add(rg.Point3d(xs[i], ys[j], 0))

    new = list(ground)                       # no form: the ground stays as it is
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            k = j * nx + i
            if target[k] is None:
                continue
            weight = 1.0
            # closed sides of the notch
            if "left" not in is_open: weight *= ease(x - box.Min.X, width)
            if "right" not in is_open: weight *= ease(box.Max.X - x, width)
            if "bottom" not in is_open: weight *= ease(y - box.Min.Y, width)
            if "top" not in is_open: weight *= ease(box.Max.Y - y, width)
            # the edge of the form itself
            if rim.Count and weight > 0:
                p = rg.Point3d(x, y, 0)
                weight *= ease(p.DistanceTo(rim.PointAt(rim.ClosestPoint(p))), width)
            new[k] = ground[k] + weight * (target[k] - ground[k])
    return new


def grid_mesh(xs, ys, heights):
    mesh = rg.Mesh()
    nx = len(xs)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            mesh.Vertices.Add(x, y, heights[j * nx + i])
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            a = j * nx + i
            mesh.Faces.AddFace(a, a + 1, a + nx + 1, a + nx)
    mesh.Normals.ComputeNormals()
    return mesh


def slopes(xs, ys, z):
    """Slope in percent at each point: rise over run, from the points on either side."""
    nx, ny, out = len(xs), len(ys), []
    for j in range(ny):
        b, t = max(0, j - 1), min(ny - 1, j + 1)
        for i in range(nx):
            l, r = max(0, i - 1), min(nx - 1, i + 1)
            gx = (z[j * nx + r] - z[j * nx + l]) / (xs[r] - xs[l])
            gy = (z[t * nx + i] - z[b * nx + i]) / (ys[t] - ys[b])
            out.append(100 * math.hypot(gx, gy))
    return out


def flow_lines(xs, ys, z, spacing=15):
    """Drop water on the ground every few feet and let it run straight downhill."""
    nx, ny = len(xs), len(ys)
    dx, dy = xs[1] - xs[0], ys[1] - ys[0]
    step = min(dx, dy) / 2

    def look(x, y):
        """Height and downhill direction at any point, from the four grid points around it."""
        i = min(nx - 2, int((x - xs[0]) / dx))
        j = min(ny - 2, int((y - ys[0]) / dy))
        u, v = (x - xs[i]) / dx, (y - ys[j]) / dy
        a, b, c, d = z[j * nx + i], z[j * nx + i + 1], z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
        gx = ((b - a) * (1 - v) + (d - c) * v) / dx
        gy = ((c - a) * (1 - u) + (d - b) * u) / dy
        return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v, gx, gy

    lines = []
    for m in range(int((xs[-1] - xs[0]) / spacing)):
        for n in range(int((ys[-1] - ys[0]) / spacing)):
            x, y = xs[0] + (m + 0.5) * spacing, ys[0] + (n + 0.5) * spacing
            h, gx, gy = look(x, y)
            path = [rg.Point3d(x, y, h + 0.2)]          # lifted a little so it can be seen
            for _ in range(2000):
                g = math.hypot(gx, gy)
                if g < 0.001:
                    break                               # flat: the water stops
                x, y = x - step * gx / g, y - step * gy / g
                if not (xs[0] <= x <= xs[-1] and ys[0] <= y <= ys[-1]):
                    break                               # it has left the notch
                lower, gx, gy = look(x, y)
                if lower >= h:
                    break                               # the bottom of a hollow
                h = lower
                path.append(rg.Point3d(x, y, h + 0.2))
            if len(path) > 2:
                lines.append(rg.PolylineCurve(path))
    return lines


def solid_mesh(xs, ys, heights, bottom):
    """Close the ground with four walls and a flat bottom."""
    nx, ny = len(xs), len(ys)
    n = nx * ny
    mesh = grid_mesh(xs, ys, heights)
    under = grid_mesh(xs, ys, [bottom] * n)
    under.Flip(True, True, True)
    mesh.Append(under)                                  # point k on top is point k + n below
    loop = ([i for i in range(nx)] + [j * nx + nx - 1 for j in range(1, ny)]
            + [(ny - 1) * nx + i for i in range(nx - 2, -1, -1)] + [j * nx for j in range(ny - 2, 0, -1)])
    for a, b in zip(loop, loop[1:] + loop[:1]):
        mesh.Faces.AddFace(a, a + n, b + n, b)
    mesh.Normals.ComputeNormals()
    return mesh


def run(Terrain, Forms, Notch, CutLine, Size, Rotation, MoveX, MoveY, Height, Grid, Blend,
        FollowHill=False, Contours=False, MakeSolid=False):
    notes = []
    box = Notch.GetBoundingBox(True)
    width, depth = box.Max.X - box.Min.X, box.Max.Y - box.Min.Y

    # 1. the grid, fitted so that its outer points sit exactly on the notch outline
    nx = max(2, round(width / max(Grid, 1))) + 1
    ny = max(2, round(depth / max(Grid, 1))) + 1
    xs = [box.Min.X + width * i / (nx - 1) for i in range(nx)]
    ys = [box.Min.Y + depth * j / (ny - 1) for j in range(ny)]
    points = [(x, y) for y in ys for x in xs]

    # 2. the existing ground
    read_ground = height_reader(Terrain)
    key = (Terrain.DataCRC(0), Notch.DataCRC(0), nx, ny)
    ground = remember("ground", key, lambda: [read_ground(x, y) for x, y in points])
    ground_slope = remember("slope", key, lambda: slopes(xs, ys, ground))
    if None in ground:
        raise ValueError("The notch reaches past the terrain. Check the Terrain and Notch inputs.")

    # 3. place the form and read its height; None means the form is not there
    x, y = box.Center.X + MoveX, box.Center.Y + MoveY
    under_center = read_ground(x, y)
    if under_center is None:
        raise ValueError("The form is off the terrain. Bring MoveX and MoveY closer to 0.")
    base = under_center + Height
    form = remember("form", [f.DataCRC(0) for f in Forms], lambda: to_mesh(Forms))
    placed, scale = place(form, Size, Rotation, x, y, base)
    read_form = height_reader(placed)
    target = [read_form(x, y) for x, y in points]
    if all(t is None for t in target):
        notes.append("The form does not touch the notch. Move it or make it larger.")

    # 4. the switch: keep the form's own shape, or add its height to the slope
    if FollowHill:
        target = [None if t is None else g + (t - under_center) for g, t in zip(ground, target)]

    # 5. blend, then measure
    new = blend(xs, ys, ground, target, open_sides(box, CutLine), box, Blend)
    mesh = grid_mesh(xs, ys, new)
    slope = slopes(xs, ys, new)
    flow = flow_lines(xs, ys, new)

    # 6. extras, only when switched on
    bottom = math.floor(min(ground)) - 1                # one board below the lowest ground
    if min(new) < bottom + 1:
        notes.append("The form digs %.1f ft below the lowest ground in the notch, so the insert would "
                     "hit the base of the site model. Raise it or make it smaller." % (min(ground) - min(new)))
    contours, solid = [], None
    if Contours:
        contours = list(rg.Mesh.CreateContourCurves(
            mesh, rg.Point3d(0, 0, math.floor(min(new))), rg.Point3d(0, 0, math.ceil(max(new))), 1.0, 0.001))
    if MakeSolid:
        solid = solid_mesh(xs, ys, new, min(bottom, math.floor(min(new)) - 1))

    change = [n - g for n, g in zip(new, ground)]
    report = ["Form is %.0f ft long (%.3g x your drawing)" % (Size, scale),
              "New ground: %.1f to %.1f ft" % (min(new), max(new)),
              "Highest fill %.1f ft, deepest cut %.1f ft" % (max(change), -min(change)),
              "Steepest slope %.0f%% (existing ground %.0f%%)" % (max(slope), max(ground_slope)),
              "Insert bottom at %d ft" % bottom] + ["CHECK: " + n for n in notes]
    return mesh, slope, flow, contours, solid, "\n".join(report), notes


# ---- this part runs inside the Grasshopper component ----
if "ghenv" in globals():
    from Grasshopper.Kernel import GH_RuntimeMessageLevel as Level
    forms = [get_shape(f) for f in (Form if isinstance(Form, (list, tuple)) else [Form])]
    forms = [f for f in forms if f is not None]
    Terrain, Notch, CutLine = get_shape(Terrain), get_shape(Notch), get_shape(CutLine)
    if Terrain is not None and Notch is not None and forms:
        Ground, Slope, Flow, ContourLines, Solid, Report, notes = run(
            Terrain, forms, Notch, CutLine, Size, Rotation, MoveX, MoveY, Height, Grid, Blend,
            FollowHill, Contours, MakeSolid)
        for n in notes:
            ghenv.Component.AddRuntimeMessage(Level.Warning, n)
    else:
        Report = ("No form yet. Put a surface, polysurface or mesh on the layer my_form, or wire your loft in. "
                  "For a SubD, run ToNURBS first." if not forms else "Connect Terrain and Notch.")
        ghenv.Component.AddRuntimeMessage(Level.Warning, Report)
