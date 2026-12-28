# Landscape Foundation Studio II

A landscape studio co-taught by Zihao Zhang and Shahab Albahar, in two projects of 14 sessions
each on movement and choreography: P1 Move Vertically (Amelia Gorman Park) and P2 Move Horizontally
(St. Nicholas Ave, 110th to 125th). Credit both instructors on the syllabus and on co-authored lectures.

Public repo, served by GitHub Pages from `main` at
`https://landscape-courses.github.io/foundation-studio-2/`. Hand-authored static HTML.

**Semester:** Spring 2027, Monday and Thursday. First class (S01): Thu 2027-01-28. Before that date
the course is in pre-semester prep; from it, count the teaching week from today's date. Session
dates live in `index.html`.

## Ambition
By the final review, a student shapes a hill and an avenue from the body outward. Their sections and
models show a visitor where the climb is hard, where it rests, what it reveals and where the water
goes, and they can say what each study taught them to try next.

Two studios set the bar; the aim is ten times higher:
- **[The Halprin workshops](https://www.kqed.org/arts/11316687/halprins-experiments-in-environment-still-radical-50-years-later)**
  (1966, 1968, 1971) had dancers and architects work from scores both specific and open-ended. This
  studio goes further when that discovery ends in ground that can be graded, drained and built.
- **[ETH Zurich's Robotic Landscapes studio](https://doi.org/10.15302/J-LAF-20180208)** (2017) designed
  terrain by procedure on a lidar model of a whole valley. This studio goes further when students shape
  landform by hand and by computer, and judge both by the body and the water.

For each brief, lecture or page, find the best of its kind and aim past it. Tenfold is the ambition;
report what students actually gained. These files record the best way so far, and a better idea
is welcome: try it small and show it.

## How prep works
The instructors prepare by talking, often from a phone. Every thought is caught, every decision is
saved the moment it is made, and an instructor decides when a page changes for students.

- `weeks/00-course.md` holds the whole course: frame, schedule, projects, grading.
  `weeks/week-NN.md` holds one week's sessions, created when that week is first discussed. A week
  with no file has nothing pending and its page is the record. Each has three sections: **Open**
  (raised, with its date and who raised it), **Decided** (conclusions), **To build** (decided, and
  the page has yet to show it).
- Pre-semester, talk defaults to `00-course.md` and the syllabus is free to change. In semester,
  talk defaults to the coming week's file, and a change to the syllabus is raised on its own for a yes.
- **Discuss (议)** is the default for talk about course content. Read the file first and keep it
  complete enough to end the session at any moment. Replies fit a phone. Drafts are welcome.
- **Build (建)** turns what is decided into pages when an instructor says so. It ends with the live
  URL and the built items cleared from the file; an empty file is deleted.
- Course facts come from the instructors; ask for anything missing.
- Grades, student names and student work belong in a private repo or shared drive.

`tasks/` holds work orders that belong to no week, such as the P1 site model; each states its
status and what done means.

Shahab reviews P1 in Word: `py -X utf8 _prep/build-p1-docx.py` builds the copy from the pages. Run it after a round of P1
edits. Word edits go into the pages, then the copy is rebuilt.

## Repo rules
- Start every session with `git pull`.
- Routine work goes straight to `main`: `weeks/` notes, a page you own, typo fixes, nav edits across all pages.
- `weeks/` notes are pushed at once. Page edits are pushed as one round when the instructor says so. A push
  publishes every commit on `main`, so until then they stay uncommitted or on a branch. Review them on the local
  server, run from `landscape-courses/`: `py ../zihao-site/_local/dev-server.py 8151`. After a push, check that
  the live page matches the local one.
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
- Policy prose is LAAR 61400's, verbatim: Support of Program Mission, Grading Criteria and scale,
  Classroom Expectations with the Agentic AI stance, Support Resources, the footer, in LAAR 61400's
  section order. Source: `zihaoooo/zihao-site` → `teaching/laar61400/index.html`. A policy change
  is made there first, then copied here. The course-specific parts are Attendance's meeting-pattern
  sentence, the note on Completeness and probes under the criteria, and the grade-breakdown weights (bar width = the percentage).

## Study pages (`studies/`)
A student reads a page once and knows the question, what to bring, and what class will decide.
`p1-catalog.html` is the mark to pass for format, markup and language: Zihao's short steps, direct verbs and plain words.

- Each numbered study has one big question, the thinking the whole study is for, in `p.st-question`. The brief
  gives the work, two or three learning objectives name a concept or skill, and each fact appears once.
- Each P1 page has a flow chart of its steps (`ol.st-flow`, accent red for what the student works on). A change to the
  steps updates it in the same commit.
- One entry per class day: what to bring, in bold with format and scale, what to do, what to consider, and what we
  will discuss or decide. Every class has something to bring or hand in.
- What students make is a **probe**: a small artifact made in order to think. The question belongs to the study,
  and students find the smaller ones themselves. The syllabus explains this once (`index.html#how-to-learn`).
  Probes live in `assets/data/p1-probes.json`, a few words each, and the Calendar panel (`nav.js`) puts each under its
  day with a checkbox; scale and size stay on the study page. A change to what a class asks for updates both in the
  same commit. Keep each `id` once the semester starts, since students' checks are saved by it.
- The Calendar panel shows one project, set by `PROJECT` in `nav.js`; the syllabus shows the whole semester.
- Slope is rise over run: 1:3, or "1 in 3" in a sentence, is 33%. P1 forms are modeled on a 1 in 3 base from 1.1 on, because
  level areas modeled flat tilt with the hill in the 1.3 Grasshopper file.
- Each study develops the same design further, so a brief lets a later drawing differ from an earlier model.
- Keep facts exact when copy editing: deliverables, counts, scales, dates, links, shaded items.
- A handoff day appears only on the study that is due.
- The site model page gives only its due date; the team plans its own build.
- Dates come from the schedule in `index.html`, so a schedule change updates the study page's
  `data-date` entries in the same commit.
- `<mark class="st-ask">` shades an item until the instructors confirm it. Styles: `assets/css/study.css`.

## Where to start
- Lecture decks: `assets/deck/deck-spec.md`; pages and nav in `landscape-courses/design-research` → `lectures/*.html`.
- Week and workshop pages: `landscape-courses/agentic-design-workflows` → `workshops/SPEC.md` and
  `workshops/folders-and-claude.html`; copy the spec in with the first such page.
- On Zihao's machine these sit beside this repo (`../agentic-design-workflows/`, `../../zihao-site/`).
