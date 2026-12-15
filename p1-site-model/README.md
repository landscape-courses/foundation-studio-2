# P1 site model: Amelia Gorman Park

Base maps, source data, the Rhino site file and the form-blending script for P1.
This file is the source of truth for model specs; tasks and emails point here.

## Specs
- **Scale:** 1" = 20' (1:240).
- **Layers:** one 1 ft contour per board, 0.05" thick. The vertical scale is true.
- **Frame:** 22" × 22" (440 ft), turned 29° to follow the park and split at the middle into a north and a south half.
  The ground runs from 76 to 197 ft. The model has no base: the north half starts at 80 ft and the south at 85 ft. Board *n* has its
  top at 80 + *n* ft north and 85 + *n* ft south: 116 boards north (5.8"), 106 south (5.3"). The first board is the whole U, so the
  lowest ground by Broadway in the north half, about 11% of it, is raised to 81 ft, by 5 ft at most.
- **Notch and insert:** 15" × 6" (300 × 120 ft) in each half, open at the cut line. Coordinates and diagrams:
  `scripts/model_diagrams.py`.
- **Notch floor:** the table, at 80 ft north and 85 ft south. The notch goes all the way through. It matches "Insert bottom at" in the blend script.
  `FLOOR` in `scripts/build_laser.py` holds it.
- **Clearance:** the notch is cut 1/32" wider on each closed side, 15 1/16" × 6 1/32". Inserts stay 15" × 6".
- **Laser bed:** 18" × 32", usable 17.5" × 31.5". Boards are cut down before they go in: see [Cut the model](#cut-the-model).
- **Material:** Blick All-Purpose Chipboard, 14-ply, 0.05", 28" × 44", item 13115-2226,
  https://www.dickblick.com/items/chipboard-28-x-44-x-14-ply/ ($2.14 at 25+).
- **Park:** about 82 → 192 ft (110 ft rise).

**Order for both models** (purchased, from the studio's $1,000 materials fund):

| Item | Qty | Cost |
|---|---|---|
| Chipboard, 28" × 44", item 13115-2226 | 120 sheets (26 for both halves and the insert templates) | $256.80 |
| Elmer's Glue-All, 16 oz, item 23886-1006 | 8 bottles (beads and dots, not a full spread) | $58.40 |
| Van Aken Plastalina, 4.5 lb, ivory, item 33268-1095 | 6 blocks (27 lb) | $106.62 |
| **Total** before tax and shipping | | **$421.82** |

## Sources
- **Elevation:** USGS 3DEP 1 m DEM, from the `3DEPElevation` ImageServer `exportImage` endpoint, fetched 2026-11-04.
  Units are metres (NAVD88), resampled to 1 ft cells.
- **Context:** © OpenStreetMap contributors, via osmnx, fetched 2026-11-04. Buildings, streets, paths, park boundary.
- **Coordinates:** EPSG:2263 (NY State Plane Long Island, US ft). The model is centered at (1002950, 251037).

## Files
- `base-map/gorman_base_<size>in.svg`: base map at true model size. Each layer is its own group. There's a PNG preview next to it.
- `data/dem_3dep_1010ft.npy`: DEM, 1010 × 1010 cells of 1 ft, values in metres, row 0 = north.
- `data/contours_1ft_<size>in.geojson`: contour lines, with `elev_ft` and `index` (10 ft) attributes.
- `data/{buildings,streets,paths,park}_<size>in.geojson`: OSM context, clipped to the frame.
- `scripts/base_map.py <size> [ft_per_in] [interval_ft] [rot_deg]`: regenerates the maps, the data and the sheet estimate.
  Current set: `base_map.py 22 20 1 29`, a 22" (440 ft) frame turned 29° so its edges follow the park. Rotated outputs
  carry `_rot29` and use local feet with the origin at the frame center; `data/dem_local_22in_rot29.npy` is the frame's
  1 ft elevation grid, in feet (row 0 = bottom). The 30" north-up set is an earlier version. Run it with the `workflows/osm-map` venv from `workflows/osm-map/`,
  so osmnx reuses its OSM cache there.
- `3d/gorman_site_22in.3dm`: the Rhino base file for students. Feet, real size, in the local frame above. Every layer is
  locked except `Default` and `my_form`, which holds an example form (`data/example_form.3dm`). The existing terrain inside the
  site is on its own hidden layer, `terrain_center_existing`, for reference. `contours_1ft` holds one line per contour at its true elevation, with the 10 ft lines dark and heavy.
  Contour pieces under 10 ft long are left out as survey noise. Building heights are placeholders.
  Written and checked by `scripts/build_3dm.py`; close the file in Rhino before running it.
- `3d/blend_form.gh`: Grasshopper definition that sets a student's form into the slope (Rhino 8).
  `3d/blend_form.py` is its script; `scripts/build_gh.py` writes the `.gh` from it, so run that after editing the script.
- `3d/pancake_layers_22in.3dm`: every board in its place, feet, real size, layers `L001…` per half. Outlines and 1 ft solids.
- `3d/insert_template_22in.3dm`: the notch of each half, feet, real size: its floor, its three walls and the ground line along
  them. Same position as the site file, so it can be imported to check an insert in Rhino.
- `3d/cut-sheets/cut_north.3dm`, `cut_south.3dm`, `cut_insert_template.3dm`: laser files in inches at 1" = 20'.
- `scripts/build_laser.py`: writes and checks the five files above. The notch floor, the clearance in the notch and the board
  cut-down are the settings at its top. Close the files in Rhino before running it.

## Cut the model
The laser files follow the SSA laser template (2026) and its instructions: inches, the template's layer names, one 32" × 18" bed
frame per blank with the material at its top left, 1/4" margin, pieces at least 1/8" apart, numbers as closed outlines. Red cuts,
magenta etches. `Engrave - Blue` is empty.

| File | Pieces | Blanks 28" × 17.75" | Blanks 28" × 8.5" | Boards | Cut line |
|---|---|---|---|---|---|
| `cut_insert_template.3dm` (both halves) | 22 | 4 | 1 | 2 | 60 ft |
| `cut_north.3dm` | 122 | 24 | 11 | 12 | 401 ft |
| `cut_south.3dm` | 108 | 24 | 9 | 12 | 379 ft |
| **Total** | 252 | 52 | 21 | **26 of the 120 bought** | 840 ft |

The 94 boards left make about 19 solid laser-cut inserts, at 4 to 5 boards each.

1. Cut each 28" × 44" board into blanks by hand: 17.75" + 17.75" + 8.5" along the 44" side. The lab turns away anything over 18" × 32".
2. Cut a small test first, to set the power and to try the fit of a 15" × 6" piece.
3. Cut the insert template first, then the boards. Each sheet's title gives its blank size. Print the bed frame as the window.
4. Every piece has its number: `N45` is board 45 of the north half, and `N6a`, `N6b` are two pieces of one board. Nearly all the
   numbers are covered by the next board.
5. Stack in order from 1, on a flat table, with the piece marked "spacer" in the notch. It is the size of the notch and keeps the
   thin Broadway arm from bending. Keep glue off it and lift it out when the glue is dry. The magenta line on each board is the edge of the next one. Line up the frame and notch edges
   against a square corner; the line is left out there.

**Insert template, one per half.** Glue the four floor boards into a block. Glue the inner walls around its three sides, then the outer walls,
with the numbers facing out and all bottoms flush. The inside is the same size as the notch, clearance included, and open at the cut line. The top of the walls is the ground line,
so a smooth insert meets it at the edges, and a stepped chipboard insert is flush or up to one board lower.

## Blend a form into the slope (students)
1. Open `gorman_site_22in.3dm` in Rhino 8, then open `blend_form.gh` in Grasshopper. An example form is already on the layer `my_form`.
2. Delete the example and put your form on `my_form`. Draw it on the site or anywhere else, at any size: the script stretches
   it to fill the whole site, 300 × 240 ft. Draw it 5 wide (up the hill) by 4 to keep its proportions, on a slope that rises 1 in 3. The site
   rises 101 ft over 300 ft from its low edge to its high edge (34%), so level areas drawn on flat ground come out at about 34%. You can also wire your loft
   into the box "or wire your loft or a SubD in here"; the layer is then ignored. For a SubD, right-click that box and choose Set one Geometry.
3. Turn off the layer `my_form` to see the result. Use the Shaded display.
4. Adjust **Vertical scale** and **Raise middle**. The site is treated as a void: the old ground inside it is not used, and your form
   always meets the terrain around it.
5. **Edge bend** rounds the form where it meets the slope outside. 0 leaves a crease; keep it small, about 10 ft.
6. Read the slope colors, the blue flow lines and the report.
7. Set **Show** to your section's half to see your insert. It is your full design, cut along the cut line.
8. When the form is settled, turn on **Draw 1 ft contours**. Right-click an output to bake it.
9. To 3D print, set **Show** to your half, turn on **Make print solid**, bake it and scale the copy by 1.27. Export it as STL and read it
   in the slicer as millimeters; that is 1" = 20'. It should measure 381 × 152 mm. Split it to fit the printer.

If Grasshopper is wired by hand: add a Python 3 Script component, paste `blend_form.py`, and name the inputs and outputs as the
note at its top lists them. Set `LayerForm` and `WiredForm` to List Access.

## Scoping log (2026-11-04, Zihao + Claude)
This is how the specs were reached. The outcome is in the Specs section above.
1. **Started at 1/16" = 1' with a 1 ft contour per board.** With 100 ft of context the model came to
   about 35" square with 121 layers, and both models needed about 140 sheets. Too big.
2. **1/32" = 1' with a 2 ft contour per board.** That gave a 17.5" model, and a 25" version covered about 800 ft.
   Smaller models make 3D-printed inserts practical, and more context is welcome.
3. **Blick only.** Its 14-ply board is 0.05", not 1/16". At 1/32" = 1' that would mean a 1.6 ft contour.
   Switched to **1" = 40'** so that one board is exactly 2 ft.
4. **Settled on 20" × 20"** (800 ft) rather than 25" (1,000 ft). It fits on one sheet with spare room,
   needs 30 sheets for both models, and the park (about 9") still fits a 10" printer bed.
5. The proposal went to Shahab by email. 6" rotated void and flush datum agreed (see Specs). Still open: the void's exact position
   (see [tasks/p1-site-model.md](../tasks/p1-site-model.md)).
6. **2026-11-09: moved to 1" = 20'.** 3.6" read too short. At 1" = 20' one board is 1 ft, so the model is about 6.3" tall.
   The 17.5" × 31.5" laser bed means stitching layers in any case, so the model went to 30" × 30" (half a block of context).
   Order: 120 sheets, 8 bottles of glue, 27 lb of clay. The void grows to 8" (160 ft) to keep a useful piece of the slope.
