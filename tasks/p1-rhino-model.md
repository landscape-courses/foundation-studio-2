# Task: Build the P1 site model files in Rhino

**Status:** the files are final. A test cut on the school's laser remains.
**Tools:** Rhino 8, with the Rhino MCP server where connected. Specs, sources and file list: [p1-site-model/README.md](../p1-site-model/README.md).
**Parent:** [p1-site-model.md](p1-site-model.md).

## Done
- `p1-site-model/3d/gorman_site_22in.3dm`: 1 ft contours, terrain mesh, notches, cut line, frame, park boundary, context
  and a 6 ft figure.
- `p1-site-model/3d/blend_form.gh` and `blend_form.py`: fit a student's form to the full site, and cut the north or south
  insert from it.
- `3d/pancake_layers_22in.3dm`, `3d/insert_template_22in.3dm` and `3d/cut-sheets/`, written by `scripts/build_laser.py`. Contents, sheet
  count and cutting steps: [README](../p1-site-model/README.md#cut-the-model). The Fabrication Lab takes Rhino files, so there is no `.dxf`.

## To do
1. **Test cut** on the school's laser: power for 0.05" chipboard, and a 15" × 6" piece in the insert template. If the fit is off,
   change `CLEAR` in `build_laser.py`, run it again and update the README table from its report.

## Done when
- The test cut fits.
