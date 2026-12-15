# Task: Build the P1 site model files in Rhino

**Status:** open. The site file and the blend script are done; the laser files remain.
**Tools:** Rhino 8, with the Rhino MCP server where connected. Specs, sources and file list: [p1-site-model/README.md](../p1-site-model/README.md).
**Parent:** [p1-site-model.md](p1-site-model.md).

## Done
- `p1-site-model/3d/gorman_site_22in.3dm`: 1 ft contours, terrain mesh, notches, cut line, frame, park boundary, context
  and a 6 ft figure.
- `p1-site-model/3d/blend_form.gh` and `blend_form.py`: fit a student's form to the full site, and cut the north or south
  insert from it.

## To do
1. **Decide the notch floor.** The print solid ends one board below the lowest ground in the notch: 80 ft in the north half,
   85 ft in the south half. Confirm these, then cut the notches to the same elevations.
2. **Pancake layers.** For each 1 ft level, make the closed region above that level for each half, with its notch cut out.
   Name the layers `L01…`. Each one is one 0.05" board.
3. **Insert template.** The notch outline with its edge heights, so every insert is checked against the same size and depth.
   Students need it by Thu 2/25.
4. **Cut sheets.** Nest the pieces on 28" × 44" sheets at 1" = 20', within the 17.5" × 31.5" laser bed. Cut lines red,
   etch lines blue, a layer number on every piece. Compare the sheet count with the README.
5. **Export** to `p1-site-model/3d/`: laser `.dxf` per sheet in `cut-sheets/`, and `insert_template_22in.3dm`. Link files over
   about 10 MB from the shared drive instead.

6. **Update the 1.2 Fit page.** `studies/p1-fit.html` still tells students to settle the scale and place the form in the notch.
   The blend script stretches the form to fill the whole site, and the insert is cut from it. Zihao will pick this up.

## Done when
- The cut sheets and the insert template are in `3d/` or on the shared drive, and linked in the README.
- The sheet count is recorded in the README.
- The parent task is updated.
