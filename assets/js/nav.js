document.addEventListener('DOMContentLoaded', () => {
  // ── Active link highlight ──
  const current = window.location.pathname;
  document.querySelectorAll('.panel-link, .panel-announce').forEach(link => {
    const href = link.getAttribute('href');
    if (href && current.endsWith(href)) {
      link.classList.add('active');
    }
  });

  // ── Collapsible nav sections ──
  document.querySelectorAll('.panel-section-label').forEach(label => {
    const section = label.parentElement;
    const key = 'nav-collapsed-' + label.textContent.trim();
    if (localStorage.getItem(key) === '1') section.classList.add('collapsed');
    label.addEventListener('click', () => {
      const collapsed = section.classList.toggle('collapsed');
      localStorage.setItem(key, collapsed ? '1' : '0');
    });
  });

  // ── Mobile hamburger ──
  const sidepanel = document.getElementById('sidepanel');
  if (!sidepanel) return;

  const toggle = document.createElement('button');
  toggle.id = 'nav-toggle';
  toggle.setAttribute('aria-label', 'Open navigation');
  toggle.innerHTML = '<span></span><span></span><span></span>'
    + '<svg class="nav-arrow" viewBox="0 0 16 16" aria-hidden="true"><path d="M14 8H3M7.5 3.5 3 8l4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  document.body.appendChild(toggle);

  const overlay = document.createElement('div');
  overlay.id = 'nav-overlay';
  document.body.appendChild(overlay);

  function openNav() {
    sidepanel.classList.add('open');
    overlay.classList.add('open');
    toggle.setAttribute('aria-label', 'Close navigation');
    toggle.classList.add('is-open');
  }

  function closeNav() {
    sidepanel.classList.remove('open');
    overlay.classList.remove('open');
    toggle.setAttribute('aria-label', 'Open navigation');
    toggle.classList.remove('is-open');
  }

  // Desktop: hide/show the panel; shown by default, choice remembered
  const root = document.documentElement;
  const isMobile = () => window.innerWidth <= 768;
  function setDesktopLabel() {
    if (isMobile()) return;
    const hidden = root.classList.contains('nav-hidden');
    toggle.setAttribute('aria-label', hidden ? 'Show navigation' : 'Hide navigation');
    toggle.classList.toggle('is-open', !hidden);
  }
  try { if (localStorage.getItem('nav-hidden') === '1') root.classList.add('nav-hidden'); } catch (e) {}
  setDesktopLabel();
  requestAnimationFrame(() => root.classList.add('nav-ready'));

  toggle.addEventListener('click', () => {
    if (isMobile()) {
      sidepanel.classList.contains('open') ? closeNav() : openNav();
      return;
    }
    const hidden = root.classList.toggle('nav-hidden');
    try { localStorage.setItem('nav-hidden', hidden ? '1' : '0'); } catch (e) {}
    setDesktopLabel();
    // let decks and carousels re-measure once the slide finishes
    setTimeout(() => window.dispatchEvent(new Event('resize')), 260);
  });

  overlay.addEventListener('click', closeNav);

  sidepanel.querySelectorAll('.panel-link, .panel-announce').forEach(link => {
    link.addEventListener('click', () => {
      if (window.innerWidth <= 768) closeNav();
    });
  });
});

// ── Calendar panel: shows the syllabus's weekly schedule on every page.
// index.html holds the only copy; it is loaded the first time the panel opens.
// The panel shows one project at a time. The probes of each day come from
// assets/data/pN-probes.json, the only copy of them. ──
document.addEventListener('DOMContentLoaded', () => {
  const SYLLABUS = '/foundation-studio-2/index.html';
  const PROJECT = '1';   // the project the panel shows; set to '2' when Project 2 starts
  const PROBES = '/foundation-studio-2/assets/data/p' + PROJECT + '-probes.json';
  const root = document.documentElement;
  const isWide = () => window.innerWidth >= 1280;   // same width as the CSS that shifts the page

  const toggle = document.createElement('button');
  toggle.id = 'cal-toggle';
  toggle.type = 'button';
  toggle.setAttribute('aria-expanded', 'false');
  toggle.setAttribute('aria-controls', 'cal-panel');
  toggle.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 3.5h12v10.5H2zM2 6.5h12M5 1.5v3M11 1.5v3" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>Calendar';

  const panel = document.createElement('aside');
  panel.id = 'cal-panel';
  panel.setAttribute('aria-label', 'Course calendar');
  panel.innerHTML = '<div class="cal-bar">Calendar<span class="cal-count" aria-live="polite"></span><button type="button" aria-label="Close calendar">&times;</button></div><div class="cal-body"></div>';
  document.body.append(toggle, panel);
  const body = panel.querySelector('.cal-body');
  const close = panel.querySelector('button');

  const pad = n => String(n).padStart(2, '0');
  const now = new Date();
  const today = now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());

  // During the semester, mark the first class from today on
  function markNext(table) {
    const days = [...table.querySelectorAll('tr[data-date]:not(.no-class-row)')];
    if (!days.length || today < days[0].dataset.date) return;
    const next = days.find(r => r.dataset.date >= today);
    if (!next) return;
    next.classList.add('next-class');
    const tag = document.createElement('span');
    tag.className = 'next-tag';
    tag.textContent = next.dataset.date === today ? 'Today' : 'Next class';
    next.cells[0].append(tag);
  }

  const local = document.querySelector('.day-schedule');
  if (local) markNext(local);

  const getDoc = async url => {
    const res = await fetch(url, { cache: 'no-cache' });
    if (!res.ok) throw new Error(res.status);
    return new DOMParser().parseFromString(await res.text(), 'text/html');
  };

  // Put each probe under its day, with a checkbox kept in this browser
  const KEY = 'probes-done';
  let done = {};
  try { done = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
  async function addProbes(table) {
    const res = await fetch(PROBES, { cache: 'no-cache' });
    if (!res.ok) throw new Error(res.status);
    const boxes = [];
    (await res.json()).forEach(probe => {
      const rows = [...table.querySelectorAll('tr[data-date="' + probe.date + '"]')];
      // A handoff day has two rows: take the one under the probe's own study
      const row = rows.find(r => r.closest('tbody').querySelector('.study-head a')?.getAttribute('href').endsWith('/' + probe.study + '.html')) || rows[0];
      if (!row) return;
      const cell = row.cells[1];
      let ul = cell.querySelector('.pr-list');
      if (!ul) { ul = document.createElement('ul'); ul.className = 'pr-list'; cell.append(ul); }
      const li = document.createElement('li'), label = document.createElement('label');
      const box = document.createElement('input'), text = document.createElement('span');
      box.type = 'checkbox';
      box.checked = !!done[probe.id];
      box.addEventListener('change', () => {
        if (box.checked) done[probe.id] = 1; else delete done[probe.id];
        try { localStorage.setItem(KEY, JSON.stringify(done)); } catch (e) {}
        count();
      });
      const name = document.createElement(probe.due ? 'strong' : 'span'), question = document.createElement('span');
      name.className = 'pr-name'; name.textContent = probe.name;
      question.className = 'pr-q'; question.textContent = probe.question;
      text.append(name, question);
      label.append(box, text); li.append(label); ul.append(li); boxes.push(box);
    });
    const count = () => { panel.querySelector('.cal-count').textContent = boxes.filter(b => b.checked).length + ' of ' + boxes.length + ' probes'; };
    count();
    const intro = document.createElement('p');
    intro.className = 'cal-intro';
    intro.innerHTML = 'Each item to check off is a probe: something you make in order to think. <a href="' + SYLLABUS + '#how-to-learn">How to learn in this studio</a>';
    return intro;
  }

  // Keep the current project's part of the schedule
  function keepProject(table) {
    let part = '';
    [...table.tBodies].forEach(tb => {
      const head = tb.querySelector('.part-header');
      if (head) part = (head.textContent.match(/Project (\d)/) || [])[1];
      if (part !== PROJECT) tb.remove();
    });
  }

  let loaded = false;
  async function load() {
    if (loaded) return;
    loaded = true;
    try {
      let table;
      if (local) {
        table = local.cloneNode(true);
      } else {
        table = document.importNode((await getDoc(SYLLABUS)).querySelector('.day-schedule'), true);
        markNext(table);
      }
      const here = [...table.querySelectorAll('.study-head a')]
        .find(a => a.getAttribute('href') === location.pathname);
      if (here) {
        here.setAttribute('aria-current', 'page');
        here.closest('tbody').classList.add('current-study');
      }
      keepProject(table);
      let intro = '';
      try { intro = await addProbes(table); } catch (e) {}   // the calendar still works without them
      const full = document.createElement('p');
      full.className = 'cal-intro';
      full.innerHTML = '<a href="' + SYLLABUS + '#weekly-schedule">Full semester schedule</a>';
      body.replaceChildren(intro, table, full);
      // Open at the next class, or before the semester at this page's study
      const target = table.querySelector('.next-class') || table.querySelector('.current-study');
      if (target) panel.scrollTop += target.getBoundingClientRect().top - panel.getBoundingClientRect().top - 110;
    } catch (e) {
      loaded = false;
      body.innerHTML = '<p class="cal-msg">The calendar did not load. <a href="' + SYLLABUS + '#weekly-schedule">See it in the syllabus</a>.</p>';
    }
  }

  function setOpen(open) {
    root.classList.toggle('cal-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    if (open) load();
  }
  // Wide screens start open and remember the choice from page to page
  function choose(open) {
    setOpen(open);
    if (isWide()) try { localStorage.setItem('cal-open', open ? '1' : '0'); } catch (e) {}
    (open ? close : toggle).focus({ preventScroll: true });
    setTimeout(() => window.dispatchEvent(new Event('resize')), 260);
  }
  toggle.addEventListener('click', () => choose(true));
  close.addEventListener('click', () => choose(false));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && root.classList.contains('cal-open')) choose(false);
  });
  try { if (isWide() && localStorage.getItem('cal-open') !== '0') setOpen(true); } catch (e) {}
});
