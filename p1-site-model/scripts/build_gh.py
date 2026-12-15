"""Build p1-site-model/3d/blend_form.gh from 3d/blend_form.py: the script component, its sliders and its previews.
Run inside Rhino 8 with _RunPythonScript after any change to blend_form.py. (IronPython, uses the Grasshopper SDK.)"""
import clr, os, System, io
clr.AddReference("Grasshopper")
import Grasshopper as GH
import Grasshopper.Kernel as K
import Rhino
from System.Drawing import PointF, Color

HERE = globals().get("FOLDER") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "3d")
doc = K.GH_Document()
server = GH.Instances.ComponentServer

def add(obj, x, y, nick=None):
    obj.CreateAttributes()
    if nick: obj.NickName = nick
    obj.Attributes.Pivot = PointF(x, y)
    doc.AddObject(obj, False)
    return obj

def emit(guid): return server.EmitObject(System.Guid(guid))

def pipeline(layer, x, y, nick):
    p = GH.Kernel.Special.GH_GeometryPipeline()
    p.LayerFilter = layer; p.IncludeHidden = True; p.IncludeLocked = True
    T = Rhino.DocObjects.ObjectType
    p.TypeFilter = T.Mesh | T.Brep | T.Surface | T.Extrusion | T.SubD | T.Curve
    p.Hidden = True
    return add(p, x, y, nick)

def slider(nick, lo, hi, value, decimals, x, y):
    s = GH.Kernel.Special.GH_NumberSlider()
    s.CreateAttributes()
    s.Slider.Minimum = System.Decimal(lo); s.Slider.Maximum = System.Decimal(hi)
    s.Slider.DecimalPlaces = decimals
    if decimals == 0: s.Slider.Type = GH.GUI.Base.GH_SliderAccuracy.Integer
    s.SetSliderValue(System.Decimal(value))
    s.NickName = nick; s.Attributes.Pivot = PointF(x, y); doc.AddObject(s, False)
    return s

def toggle(nick, x, y):
    t = GH.Kernel.Special.GH_BooleanToggle(); t.Value = False
    return add(t, x, y, nick)

def panel(text, x, y, w, h, nick=""):
    p = GH.Kernel.Special.GH_Panel(); add(p, x, y, nick)
    p.UserText = text; p.Attributes.Bounds = System.Drawing.RectangleF(x, y, w, h)
    return p

def group(nick, color, *items):
    g = GH.Kernel.Special.GH_Group(); g.CreateAttributes(); g.NickName = nick; g.Colour = color
    doc.AddObject(g, False)
    for i in items: g.AddObject(i.InstanceGuid)

# ---- the script component ----
py = add(emit("719467e6-7cf5-4848-99b0-c5dd57e5442c"), 600, 400, "Blend form")
INPUTS = ["Terrain", "Site", "LayerForm", "WiredForm", "Area", "Rotation", "VerticalScale", "Raise", "Grid", "EdgeEase",
          "FollowHill", "Contours", "MakeSolid"]
OUTPUTS = ["Ground", "Slope", "Flow", "ContourLines", "Solid", "Report"]
SIDE = K.GH_ParameterSide
for side, names in ((SIDE.Input, INPUTS), (SIDE.Output, OUTPUTS)):
    params = py.Params.Input if side == SIDE.Input else py.Params.Output
    for p in list(params):
        if p.Name != "out": py.Params.UnregisterParameter(p, True)
    for n in names:
        p = py.CreateParameter(side, params.Count)
        p.Name = p.NickName = n
        try: p.VariableName = n
        except Exception: pass
        p.Optional = True
        p.Access = K.GH_ParamAccess.list if n in ("LayerForm", "WiredForm") else K.GH_ParamAccess.item
        (py.Params.RegisterInputParam if side == SIDE.Input else py.Params.RegisterOutputParam)(p)
py.VariableParameterMaintenance()
py.SetSource(io.open(os.path.join(HERE, "blend_form.py"), encoding="utf-8").read())
py.Hidden = True
IN = dict((p.NickName, p) for p in py.Params.Input)
OUT = dict((p.NickName, p) for p in py.Params.Output)

# ---- geometry, read from the layers of gorman_site_22in.3dm ----
terrain = pipeline("terrain_center_existing", 60, 20, "existing terrain layer")
site = pipeline("full_site", 60, 80, "full_site layer")
form = pipeline("my_form", 60, 140, "my_form layer")
# the layer pipeline cannot see SubDs, and a loft made in Grasshopper is on no layer: both come in here
wired = K.Parameters.Param_Geometry(); wired.Optional = True; wired.Hidden = True; add(wired, 120, 225, "or wire your loft or a SubD in here")
IN["Terrain"].AddSource(terrain); IN["Site"].AddSource(site); IN["LayerForm"].AddSource(form); IN["WiredForm"].AddSource(wired)
area = GH.Kernel.Special.GH_ValueList(); area.ListItems.Clear()
for n, v in (("Full site", "0"), ("North insert", "1"), ("South insert", "2")):
    area.ListItems.Add(GH.Kernel.Special.GH_ValueListItem(n, v))
area.SelectItem(0); add(area, 60, 300, "Show"); IN["Area"].AddSource(area)

# ---- sliders ----
place, y = [], 400
for nick, lo, hi, v, d, name in (("Rotation, degrees", -180, 180, 0, 0, "Rotation"), ("Vertical scale", 0.1, 3, 1, 2, "VerticalScale"),
        ("Raise middle, ft", -40, 40, 0, 1, "Raise"), ("Grid, ft", 1, 10, 2, 0, "Grid"), ("Edge ease, ft", 0, 60, 10, 0, "EdgeEase")):
    s = slider(nick, lo, hi, v, d, 20, y); IN[name].AddSource(s); place.append(s); y += 26
follow = toggle("Follow the hill", 60, y + 50); IN["FollowHill"].AddSource(follow)
cont = toggle("Draw 1 ft contours", 60, y + 130); IN["Contours"].AddSource(cont)
solid = toggle("Make print solid", 60, y + 160); IN["MakeSolid"].AddSource(solid)

# ---- previews ----
grad = GH.Kernel.Special.GH_GradientControl(); add(grad, 820, 290, "Slope colors")
G = grad.Gradient; G.GripCount
while G.GripCount: G.RemoveGrip(0)
for t, c in ((0, (226, 238, 214)), (.2, (190, 214, 150)), (.333, (246, 220, 120)), (.5, (235, 150, 70)), (1, (170, 40, 40))):
    G.AddGrip(System.Double(t), Color.FromArgb(*c))
for k, v in ((0, 0.0), (1, 100.0)):
    q = grad.Params.Input[k]; q.PersistentData.ClearData(); q.PersistentData.Append(K.Types.GH_Number(v))
grad.Params.Input[2].AddSource(OUT["Slope"])
paint = add(emit("d2cedf38-1149-4adc-8dbf-b06571cb5106"), 1150, 230, "Colored ground")
paint.Params.Input[0].AddSource(OUT["Ground"]); paint.Params.Input[1].AddSource(grad.Params.Output[0])
def curves(name, y, nick):
    c = K.Parameters.Param_Curve(); add(c, 1010, y, nick); c.AddSource(OUT[name]); return c
flow = curves("Flow", 380, "Flow lines"); lines = curves("ContourLines", 460, "1 ft contours")
def show(param, rgb, y):
    """Draw a curve output in its own color."""
    s = GH.Kernel.Special.GH_ColourSwatch(); s.SwatchColour = Color.FromArgb(*rgb); add(s, 1150, y + 25, "Color")
    v = add(emit("537b0419-bbc2-4ff4-bf08-afe526367b2c"), 1330, y, "Show " + param.NickName)
    v.Params.Input[0].AddSource(param); v.Params.Input[1].AddSource(s); param.Hidden = True
show(flow, (31, 111, 197), 380); show(lines, (60, 45, 30), 460)
body = K.Parameters.Param_Mesh(); add(body, 1010, 540, "Print solid"); body.AddSource(OUT["Solid"]); body.Hidden = True
report = panel("", 800, 600, 330, 130, "Report"); report.AddSource(OUT["Report"])
key = panel("Slope colors\npale green 0%, green 20%, yellow 33% (1:3), orange 50% (1:2), red 100% and over", 800, 100, 330, 60, "Key")

group("1  Open gorman_site_22in.3dm. Put your form on the layer my_form", Color.FromArgb(90, 140, 175, 210), terrain, site, form, wired)
group("2  Full site, or one insert", Color.FromArgb(90, 140, 175, 210), area)
group("3  Fit and blend", Color.FromArgb(90, 225, 170, 120), *place)
group("4  Off: the form replaces the hill. On: it is added to the hill", Color.FromArgb(90, 225, 170, 120), follow)
group("5  Last: turn on when the form is settled", Color.FromArgb(90, 170, 190, 140), cont, solid)

path = os.path.join(HERE, "blend_form.gh")
gio = K.GH_DocumentIO(doc)
print("saved", gio.SaveQuiet(path), path)
