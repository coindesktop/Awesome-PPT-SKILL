// table[data-split]: a table longer than its slide continues on the slides after it. Run before measuring, so the
// preview, the checks and the PowerPoint all see the continued slides; the HTML file itself is not changed.
// The rows below data-split (the lowest point in px a row may reach, default 640) move to a copy of the slide that
// keeps only its title (with " (계속)"), the elements marked data-repeat, the slide-number field and the table with
// its head row again. Numbered jumps (#3) are tied to their slides first, so they still land where they were meant.
(() => {
  const notes = [];
  const all = () => [...document.querySelectorAll('section.slide')];
  if (!document.querySelector('section.slide table[data-split]')) return notes;
  all().forEach((s, i) => { if (!s.id) s.id = `pptkit-slide-${i + 1}`; });
  const ids = all().map(s => s.id);
  for (const el of document.querySelectorAll('a[href^="#"], [data-href^="#"]')) {
    const attr = el.hasAttribute('data-href') ? 'data-href' : 'href', m = /^#(\d+)$/.exec(el.getAttribute(attr) || '');
    if (m && ids[+m[1] - 1]) el.setAttribute(attr, '#' + ids[+m[1] - 1]);
  }
  const isHead = (row, rows) => row.parentElement.tagName === 'THEAD'
    || (row === rows[0] && [...row.cells].every(c => c.tagName === 'TH'));
  // a cut before body row k is clean when no rowspan from above reaches into row k
  const clean = (rows, k) => rows.slice(0, k).every((r, i) => [...r.cells].every(c => i + (c.rowSpan || 1) <= k));
  let made = 0;
  for (let n = 0; n < all().length && made < 200; n++) {
    const slide = all()[n], table = slide.querySelector('table[data-split]');
    if (!table) continue;
    const top = slide.getBoundingClientRect().top, limit = parseFloat(table.dataset.split) || 640;
    const rows = [...table.rows], body = rows.filter(r => !isHead(r, rows));
    let cut = body.findIndex(r => r.getBoundingClientRect().bottom - top > limit + 0.5);
    if (cut < 0) continue;
    const rest = body.length - cut;  // no widow: the last continued slide keeps at least three rows
    if (rest > 0 && rest < 3 && cut - (3 - rest) >= 3) cut -= 3 - rest;
    while (cut > 0 && !clean(body, cut)) cut--;
    if (cut === 0) {
      notes.push(`S${n + 1}: 표의 첫 행부터 data-split ${limit}px 아래로 내려갑니다. 표를 위로 올리거나 data-split 값을 키우세요.`);
      continue;
    }
    const copy = slide.cloneNode(true);
    body.slice(cut).forEach(r => r.remove());
    copy.id = slide.id + '-cont';
    copy.removeAttribute('data-section');  // the continuation stays in its section
    const tables = [...copy.querySelectorAll('table[data-split]')], twin = tables[0];
    const twinRows = [...twin.rows], twinBody = twinRows.filter(r => !isHead(r, twinRows));
    twinBody.slice(0, cut).forEach(r => r.remove());
    if (twin.id) twin.id += '-cont';
    const title = copy.querySelector('[data-title]') || copy.querySelector('h1[data-pptx="text"],h2[data-pptx="text"]');
    const keep = el => el === twin || el === title || el.hasAttribute('data-repeat') || el.dataset.field === 'slide-number';
    for (const el of [...copy.querySelectorAll('[data-pptx]')]) {
      if (!copy.contains(el) || el.parentElement.closest('[data-pptx]')) continue;  // the copy is not in the page yet
      if (!keep(el)) el.remove();
    }
    if (title) title.append(' (계속)');
    const aside = copy.querySelector('[data-notes]');
    if (aside) aside.textContent = '앞 장의 표가 이어집니다.';
    slide.after(copy);
    made++;
    notes.push(`S${n + 1}: 표가 data-split ${limit}px을 넘어 ${body.length - cut}행을 다음 장으로 넘겼습니다(머리글 반복, 제목에 (계속)).`);
  }
  // the slide-number text shows where each slide now is (PowerPoint keeps it right by itself)
  all().forEach((s, i) => s.querySelectorAll('[data-field="slide-number"]').forEach(el => {
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let t = walk.nextNode(); t; t = walk.nextNode())
      if (/\d+/.test(t.textContent)) { t.textContent = t.textContent.replace(/\d+/, String(i + 1)); break; }
  }));
  return notes;
})()
