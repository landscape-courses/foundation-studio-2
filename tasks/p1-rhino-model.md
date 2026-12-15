# Task: Test the P1 site model files

**Status:** the files are made and live. What remains needs the school's laser, Rhino or a student's computer.
**Specs, files and steps:** [p1-site-model/README.md](../p1-site-model/README.md).

## To do
1. **Test cut** on the school's laser: power for 0.05" chipboard, and a 15" × 6" piece in the insert template. If the fit is
   off, change `CLEAR` in `scripts/build_laser.py`, run it again and update the README table from its report.
2. Open the laser files in Rhino and look them over. They were checked by script only.
3. The report in `blend_form.py` warns that a deep insert "would hit the base of the site model". The model has no base, so it
   should say the table. Edit the text, then run `scripts/build_gh.py` so the `.gh` matches.
4. Try the Grasshopper file with a real student form, a SubD, a student laptop and a Mac, and open a print solid in a slicer.

## Done when
- The test cut fits and a student's own form goes through the Grasshopper file to an insert.
