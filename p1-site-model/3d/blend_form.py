#! python 3
"""BLEND FORM: set your landform into the slope of Amelia Gorman Park.

Draw your form on the site, or anywhere else at any size. The script stretches it to
fill the whole site (300 x 240 ft) and reads heights on a grid of points.

How the form meets the ground without a step at the edge:
  1. Stretch a smooth sheet between the four edges of the form, and another between the
     four edges of the existing ground.
  2. The relief is how far the form rises or dips from its own sheet. At the edges it is 0.
  3. Set that relief on the ground's sheet. Any difference in height between the form and
     the ground at the edges is now spread over the whole site, so no terrace is left.
  4. Close to the edge, ease into the existing ground, so the slopes meet as well.
Each point has one height, so the form cannot have overhangs. Everything is in feet.

INPUTS
  Terrain        existing ground (mesh)
  Site           outline of the full site (closed curve)
  LayerForm      your landform from the layer my_form (surface, polysurface or mesh)
  WiredForm      your landform from Grasshopper. If something is wired here, it is used
                 and the layer is ignored.
  Area           what to show: 0 the full site, 1 the north insert, 2 the south insert.
                 An insert is your full design cut along the cut line.
  Rotation       turn the form before it is fitted, in degrees
  VerticalScale  1 keeps the form's relief. 0.5 is half as high and deep, 2 is twice.
  Raise          lift (+) or sink (-) the middle of the site, in feet. It fades to 0 at the edges.
  Grid           distance between grid points, in feet (2 works well)
  EdgeEase       how far from the edge the ground eases into the form, in feet (10 works well;
                 a wide ease brings a terrace back)
  FollowHill     False: the form replaces the hill.
                 True:  the form's relief is added to the hill, so its bumps and walls stay.
  Contours       True draws the 1 ft contours. Turn it on last.
  MakeSolid      True makes a closed solid for 3D printing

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


def fit(form, rotation, box):
    """Turn the form, then stretch it to fill the site on plan. Its lowest point goes to 0."""
    fitted = form.DuplicateMesh()
    fitted.Transform(rg.Transform.Rotation(math.radians(rotation), rg.Vector3d.ZAxis, rg.Point3d.Origin))
    b = fitted.GetBoundingBox(True)
    sx = (box.Max.X - box.Min.X) / (b.Max.X - b.Min.X)
    sy = (box.Max.Y - box.Min.Y) / (b.Max.Y - b.Min.Y)
    sz = math.sqrt(sx * sy)                             # height grows with the plan
    fitted.Transform(rg.Transform.Translation(-b.Min.X, -b.Min.Y, -b.Min.Z))
    fitted.Transform(rg.Transform.Scale(rg.Plane.WorldXY, sx, sy, sz))
    fitted.Transform(rg.Transform.Translation(box.Min.X, box.Min.Y, 0))
    return fitted, sx, sy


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


def fill_gaps(xs, ys, z):
    """Where the form is missing (None), use the height of the nearest point that has one."""
    nx = len(xs)
    have = [k for k, h in enumerate(z) if h is not None]
    if len(have) == len(z):
        return z
    cloud = rg.PointCloud([rg.Point3d(xs[k % nx], ys[k // nx], 0) for k in have])
    return [h if h is not None else z[have[cloud.ClosestPoint(rg.Point3d(xs[k % nx], ys[k // nx], 0))]]
            for k, h in enumerate(z)]


def stretch_sheet(xs, ys, z):
    """A smooth sheet held at the heights of the four edges, like a soap film on a wire frame.
    Every inner point is moved, again and again, to the average of its four neighbors.
    This runs on a coarser grid (about 6 ft) to be quick, then fills in the points between."""
    nx, ny = len(xs), len(ys)
    mx = min(nx, max(3, round((xs[-1] - xs[0]) / 6) + 1))
    my = min(ny, max(3, round((ys[-1] - ys[0]) / 6) + 1))
    cols = [round(i * (nx - 1) / (mx - 1)) for i in range(mx)]
    rows = [round(j * (ny - 1) / (my - 1)) for j in range(my)]
    s = [[z[j * nx + i] for i in cols] for j in rows]
    rim = s[0] + s[-1] + [row[0] for row in s] + [row[-1] for row in s]
    for row in s[1:-1]:
        row[1:-1] = [sum(rim) / len(rim)] * (mx - 2)
    for _ in range(150):
        for j in range(1, my - 1):
            row, above, below = s[j], s[j + 1], s[j - 1]
            for i in range(1, mx - 1):                  # 1.88 moves a little past the average: it settles faster
                row[i] += 1.88 * ((row[i - 1] + row[i + 1] + above[i] + below[i]) / 4 - row[i])

    out = []
    b = 0
    for j in range(ny):
        while rows[b + 1] < j: b += 1
        v = (j - rows[b]) / (rows[b + 1] - rows[b])
        line = [p * (1 - v) + q * v for p, q in zip(s[b], s[b + 1])]
        a = 0
        for i in range(nx):
            while cols[a + 1] < i: a += 1
            u = (i - cols[a]) / (cols[a + 1] - cols[a])
            out.append(line[a] * (1 - u) + line[a + 1] * u)
    return out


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


def flow_lines(xs, ys, z, spacing=20):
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


def run(Terrain, Site, Forms, Area, Rotation, VerticalScale, Raise, Grid, EdgeEase,
        FollowHill=False, Contours=False, MakeSolid=False):
    notes = []
    box = Site.GetBoundingBox(True)
    width, depth = box.Max.X - box.Min.X, box.Max.Y - box.Min.Y

    # 1. the grid: outer points sit on the site outline, and the middle row on the cut line
    nx = max(2, round(width / max(Grid, 1))) + 1
    ny = 2 * max(1, round(depth / 2 / max(Grid, 1))) + 1
    xs = [box.Min.X + width * i / (nx - 1) for i in range(nx)]
    ys = [box.Min.Y + depth * j / (ny - 1) for j in range(ny)]
    points = [(x, y) for y in ys for x in xs]

    # 2. the existing ground and its sheet. Outer points are read a hair inside, where the mesh is
    def read_all(mesh):
        read = height_reader(mesh)
        return [read(min(max(x, xs[0] + 0.001), xs[-1] - 0.001), min(max(y, ys[0] + 0.001), ys[-1] - 0.001))
                for x, y in points]

    key = [Terrain.DataCRC(0), Site.DataCRC(0), nx, ny]

    def read_ground():
        z = read_all(Terrain)
        if None in z:
            raise ValueError("The site reaches past the terrain. Check the Terrain and Site inputs.")
        return z, stretch_sheet(xs, ys, z)
    ground, ground_sheet = remember("ground", key, read_ground)

    # 3. fit the form to the site, and find its relief: its height above its own sheet
    def read_relief():
        fitted, sx, sy = fit(to_mesh(Forms), Rotation, box)
        z = read_all(fitted)
        if all(h is None for h in z):
            raise ValueError("The form has no area when seen from above.")
        z = fill_gaps(xs, ys, z)
        return [h - s for h, s in zip(z, stretch_sheet(xs, ys, z))], sx, sy
    relief, sx, sy = remember("form", key + [Rotation] + [f.DataCRC(0) for f in Forms], read_relief)

    # 4. the switch: set the relief on the hill itself, or on the smooth sheet that replaces it
    under = ground if FollowHill else ground_sheet

    # 5. put it together
    across = [min(x - xs[0], xs[-1] - x) for x in xs]   # distance to the nearest edge
    along = [min(y - ys[0], ys[-1] - y) for y in ys]
    edge_x, edge_y = [ease(d, EdgeEase) for d in across], [ease(d, EdgeEase) for d in along]
    mid_x, mid_y = [ease(d, width / 2) for d in across], [ease(d, depth / 2) for d in along]
    new = []
    for k, g in enumerate(ground):
        i, j = k % nx, k // nx
        target = under[k] + VerticalScale * relief[k] + Raise * mid_x[i] * mid_y[j]
        new.append(g + edge_x[i] * edge_y[j] * (target - g))

    # 6. an insert is one half of the result, cut along the middle row
    middle = ny // 2
    first, last = {0: (0, ny), 1: (middle, ny), 2: (0, middle + 1)}[int(Area or 0)]
    ys = ys[first:last]
    new, ground = new[first * nx:last * nx], ground[first * nx:last * nx]

    # 7. build the mesh and measure it
    mesh = grid_mesh(xs, ys, new)
    slope = slopes(xs, ys, new)
    flow = flow_lines(xs, ys, new)
    bottom = math.floor(min(ground)) - 1                # one board below the lowest ground
    if min(new) < bottom + 1:
        notes.append("The form digs %.1f ft below the lowest ground here, so the insert would hit the "
                     "base of the site model. Raise it or lower VerticalScale." % (min(ground) - min(new)))
    if len(Forms) > 1:
        notes.append("%d objects are used together as one form. If one is the example, delete it." % len(Forms))

    # 8. extras, only when switched on
    contours, solid = [], None
    if Contours:
        contours = list(rg.Mesh.CreateContourCurves(
            mesh, rg.Point3d(0, 0, math.floor(min(new))), rg.Point3d(0, 0, math.ceil(max(new))), 1.0, 0.001))
    if MakeSolid:
        solid = solid_mesh(xs, ys, new, min(bottom, math.floor(min(new)) - 1))

    change = [n - g for n, g in zip(new, ground)]
    report = ["Showing the " + ("full site", "north insert", "south insert")[int(Area or 0)],
              "Form rises %.0f ft above and dips %.0f ft below its sheet"
              % (VerticalScale * max(relief), max(0, -VerticalScale * min(relief))),
              "New ground: %.1f to %.1f ft" % (min(new), max(new)),
              "Highest fill %.1f ft, deepest cut %.1f ft" % (max(change), max(0, -min(change))),
              "Steepest slope %.0f%%" % max(slope),
              "Insert bottom at %d ft" % bottom]
    if max(sx, sy) / min(sx, sy) > 1.1:
        report.append("Stretched %.1f times more %s the hill. Draw your form 5 wide (up the hill) by 4 to avoid this."
                      % (max(sx, sy) / min(sx, sy), "up" if sx > sy else "along"))
    return mesh, slope, flow, contours, solid, "\n".join(report + ["CHECK: " + n for n in notes]), notes


# ---- this part runs inside the Grasshopper component ----
if "ghenv" in globals():
    from Grasshopper.Kernel import GH_RuntimeMessageLevel as Level

    def shapes(items):
        items = items if isinstance(items, (list, tuple)) else [items]
        return [s for s in map(get_shape, items) if s is not None]

    forms = shapes(WiredForm) or shapes(LayerForm)
    Terrain, Site = get_shape(Terrain), get_shape(Site)
    if Terrain is not None and Site is not None and forms:
        Ground, Slope, Flow, ContourLines, Solid, Report, notes = run(
            Terrain, Site, forms, Area, Rotation, VerticalScale, Raise, Grid, EdgeEase,
            FollowHill, Contours, MakeSolid)
        for n in notes:
            ghenv.Component.AddRuntimeMessage(Level.Warning, n)
    else:
        Report = ("No form yet. Put a surface, polysurface or mesh on the layer my_form, or wire your loft in. "
                  "For a SubD, run ToNURBS first." if not forms else "Connect Terrain and Site.")
        ghenv.Component.AddRuntimeMessage(Level.Warning, Report)
