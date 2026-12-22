# Landscape Foundation Studio II

A landscape studio co-taught by Zihao Zhang and Shahab Albahar, in two projects of 14 sessions
each on movement and choreography: P1 Move Vertically (Amelia Gorman Park) and P2 Move Horizontally
(St. Nicholas Ave, 110th to 125th). Credit both instructors on the syllabus and on co-authored lectures.

Public repo in the `landscape-courses` org, served by GitHub Pages from `main` at
`https://landscape-courses.github.io/foundation-studio-2/`. Hand-authored static HTML.

**Semester:** Spring 2027, Monday and Thursday. First class (S01): Thu 2027-01-28. Before that date
the course is in pre-semester prep; from it, count the teaching week from today's date. Session
dates live in `index.html`.

## How prep works
The instructors prepare by talking, often from a phone. State lives in `weeks/` so every session
starts from the files.

- `weeks/00-course.md` holds the whole course: frame, schedule, projects, grading.
  `weeks/week-NN.md` holds one week's sessions, created when that week is first discussed. A week
  with no file has nothing pending and its page is the record. Each
  has three sections: **Open** (raised, awaiting a decision), **Decided** (conclusions),
  **To build** (decided, and the page has yet to show it).
- Pre-semester, talk defaults to `00-course.md` and the syllabus is free to change. In semester,
  talk defaults to the coming week's file, and a change to the syllabus is raised on its own for a yes.

**Discuss (议)** is the default for any message about course content.
- Read the file first. A passing thought goes into Open with its date and who raised it, answered
  in one line.
- Each decision is restated in one sentence, written to Decided, committed and pushed at once, so
  the session can end at any moment with everything settled already saved.
- Replies fit a phone: one question at a time, a few lines, numbered options.
- Discuss edits `weeks/` only. Close by naming what sits in To build.
- Course facts come from the instructors; ask for what is missing.
- Grades, student names and student work belong in a private repo or shared drive.

**Build (建)** starts when an instructor says build, in a fresh session.
- Read the file's Decided and To build, and `assets/deck/deck-spec.md` for a lecture deck. Make the
  page, push, reply with its live URL, then clear from the file what the page now shows; delete
  the file once it is empty.

`tasks/` holds work orders that belong to no week, such as the P1 site model; each states its
status, steps and what done means.

Shahab reviews P1 in Word: `py -X utf8 _prep/build-p1-docx.py` builds the copy from the pages. Run it after a round of P1
edits. His Word edits are made in the pages, then the copy is rebuilt.

## Repo rules
- Start every session with `git pull`.
- Routine work goes straight to `main`, directly or through an agent: `weeks/` notes, a page you own,
  typo fixes, nav edits across all pages.
- `weeks/` notes are pushed at once. Page edits are committed as they are made and pushed as one round when the
  instructor says so. Review them on the local server, run from `landscape-courses/`:
  `py ../zihao-site/_local/dev-server.py 8151`. After a push, check that the live page matches the local one.
- When a fact changes, grep the whole repo for its old form and update every copy in the same commit: study pages and
  their flow charts and drawings, `index.html`, `resources.html`, `p1-site-model/`, `weeks/`, `tasks/`.
- A change the other instructor should see before it goes live goes on a branch and a PR, which
  they merge after review: the syllabus (`index.html`) once the semester starts, shared CSS/JS,
  the deck system, and any rewrite of a page the other authored.
- Every internal path starts with `/foundation-studio-2/`, the Pages subpath.
- The repo is self-contained: CSS, JS, deck system and images are copied in.
- Head and side-panel nav are inline in every page, so a nav edit goes to all pages in one pass.
  Add nav sections (Lectures, Workshops) as pages are built.
- Run find-and-replace across HTML with sed in Bash; PowerShell double-encodes UTF-8.
- Colors and fonts are variables in `assets/css/tokens.css`; pages write `var(--…)`.
- Images: AVIF q65, long edge ≤1920, `width`/`height` on every `<img>`, `loading="lazy"` below the
  fold, in `assets/img/<slug>/`. Originals stay outside the repo.
- `resources.html` lists every file and link for students; a new one gets a row there.
- Pages are topic-named: `studies/` (studio briefs), `lectures/`, `workshops/`.

## Syllabus (`index.html`)
- The weekly schedule is the only copy of the calendar: the Calendar panel on every page (`nav.js`)
  reads it from there. One `tbody.study` per study, whose heading holds the only link to its page;
  one row per class day with `data-date`. A handoff day has two rows: the due row under the study
  that is due, and a "Start" row under the next study.
- Course-specific slots still read `[TODO: …]`; `grep -n TODO index.html` lists them.
- Policy prose is LAAR 61400's, verbatim: Support of Program Mission, Grading Criteria and scale,
  Classroom Expectations with the Agentic AI stance, Support Resources, the footer, in LAAR 61400's
  section order. Source: `zihaoooo/zihao-site` → `teaching/laar61400/index.html`. A policy change
  is made there first, then copied here. The course-specific parts are Attendance's meeting-pattern
  sentence and the grade-breakdown weights (bar width = the percentage).

## Study pages (`studies/`)
- Each numbered study has one big question, the thinking the whole study is for, in the box above
  the learning objectives (`p.st-question`). The brief gives the work without repeating the question.
- The top of a page is the title with its due date in a pill, the brief in one to three plain paragraphs, and two or
  three learning objectives in a box. An objective names the concept or skill learned, as a short noun phrase
  ("Scale and level of detail"); the tasks go in the brief. Each fact appears once on the page.
- Each P1 page has a flow chart of its steps above the question box (`ol.st-flow`, four or five steps, accent red for
  what the student works on, gray for the rest). A change to the steps updates it in the same commit.
- `p1-catalog.html` is the standard for format and language; copy its markup. Its language is Zihao's: short
  steps in order, direct verbs, plain words, statements where a question would do.
- One entry per class day, under a row with the week, the date and the class activity, activities split by
  `&middot;`. Say what to bring (in bold, with scale), what to do in class, what to consider (one or two
  things) and what we will discuss or decide.
  - Every class has something to bring or hand in, named with its format and scale.
  - One activity: one short paragraph.
  - Several activities: one bullet each (`ul.st-list`).
  - Several deliverables, as on most due days: "Bring:", one bullet each, then a sentence or two on the review.
- What students make is a **probe**: a small artifact made in order to think, since designers think with material.
  The question belongs to the study, and students find the smaller ones themselves.
  The syllabus explains this once, in How to Learn in This Studio (`index.html#how-to-learn`). The probes live in
  `assets/data/p1-probes.json`, a few words each, and the Calendar panel (`nav.js`) puts each under its day with a checkbox. Scale and size stay on
  the study page. A change to what a class asks for updates the study page and the data file in the same commit. Keep each `id`
  once the semester starts, since students' checks are saved by it.
- The Calendar panel shows one project, set by `PROJECT` in `nav.js`; the syllabus shows the whole semester.
- Slope is rise over run: 1:3, or "1 in 3" in a sentence, is 33%. P1 forms are modeled on a 1 in 3 base from 1.1 on, because
  level areas modeled flat tilt with the hill in the 1.3 Grasshopper file.
- Each study develops the same design further, so a brief never holds a later drawing to an earlier model.
- Keep facts exact when copy editing: deliverables, counts, scales, dates, links, shaded items.
- On study pages, a handoff day appears only on the study that is due.
- The site model page gives only its due date, since the team plans its own build.
- Dates come from the schedule in `index.html`, so a schedule change updates the study page's
  `data-date` entries in the same commit.
- `<mark class="st-ask">` shades an item the instructors have yet to confirm; unwrap it once confirmed.
  Styles: `assets/css/study.css`.

## Patterns to copy
- Lecture pages and nav: `landscape-courses/design-research` → `lectures/*.html`.
- Week and workshop pages: `landscape-courses/agentic-design-workflows` → `workshops/SPEC.md` and
  `workshops/folders-and-claude.html`; copy the spec in with the first such page.
- On Zihao's machine these sit beside this repo (`../agentic-design-workflows/`, `../../zihao-site/`).
