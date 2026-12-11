// pptkit HTML contract v1. DOM measurements are relative to each fixed slide.
() => {
  const errors = [];
  const slides = [...document.querySelectorAll('section.slide')];
  const result = [];
  const norm = s => s.replace(/\s+/g, ' ').trim();
  const cssColor = value => {
    const m = value.match(/^rgba?\(([^)]+)\)$/);
    if (!m) return {hex: '000000', alpha: 1};
    const v = m[1].split(',').map(Number);
    return {hex: v.slice(0, 3).map(n => Math.round(n).toString(16).padStart(2, '0')).join(''), alpha: v[3] ?? 1};
  };
  const textStyle = el => {
    const s = getComputedStyle(el);
    return {
      font: s.fontFamily.split(',')[0].replaceAll('"', '').replaceAll("'", '').trim(),
      size: parseFloat(s.fontSize), bold: Number(s.fontWeight) >= 600,
      italic: s.fontStyle === 'italic', underline: s.textDecorationLine.includes('underline'),
      strike: s.textDecorationLine.includes('line-through'),
      color: cssColor(s.color), align: s.textAlign,
      tracking: s.letterSpacing === 'normal' ? 0 : parseFloat(s.letterSpacing),
      lineHeight: s.lineHeight === 'normal' ? parseFloat(s.fontSize) * 1.2 : parseFloat(s.lineHeight),
      family: s.fontFamily.split(',').map(f => f.replaceAll('"', '').replaceAll("'", '').trim()),
      keepAll: s.wordBreak === 'keep-all',  // Korean wraps at spaces: PowerPoint is told the same (eaLnBrk)
    };
  };
  const runs = root => {
    const out = [];
    function visit(node) {
      if (node.nodeType === Node.TEXT_NODE) {
        const text = node.textContent.replace(/\s+/g, ' ');
        const a = node.parentElement.closest('a[href]');  // a link inside the text: the run opens it
        if (text) out.push({text, ...textStyle(node.parentElement), href: a && root.contains(a) ? href(a.getAttribute('href')) : null});
      } else if (node.nodeType === Node.ELEMENT_NODE) {
        if (node.tagName === 'BR') out.push({text: '\n', ...textStyle(node.parentElement)});
        else [...node.childNodes].forEach(visit);
      }
    }
    [...root.childNodes].forEach(visit);
    if (out.length) {out[0].text = out[0].text.trimStart(); out.at(-1).text = out.at(-1).text.trimEnd();}
    return out;
  };
  const LINK = /^(https?:\/\/\S+|mailto:\S+|tel:[+\d\-() ]+|#[\w\-가-힣]+)$/i;  // #3 / #id: a jump to that slide
  const href = h => { h = (h || '').trim(); return /^tel:/i.test(h) ? h : h.replace(/\s/g, '%20'); };  // a pasted address with spaces still opens
  const SHAPES = ['chevron','arrow','arrow-right','arrow-down','diamond','triangle','trapezoid','funnel','hexagon',
    'pie-25','pie-50','pie-75','star','star-half'];
  const ANIMS = ['appear','fade','wipe','rise','fly','zoom','type'], EMPHS = ['pulse','grow','spin','teeter','dim'],
    EXITS = ['fade','fly','zoom','wipe','disappear'], DIRS = ['left','right','up','down'],
    TRANSITIONS = ['fade','push','wipe','cover','split','zoom','morph'];
  // data-anim · data-emph · data-path · data-exit, each on its click ("2", "2+" after the previous, "0" as the slide opens)
  const readMotion = (el, label, kind, errors) => {
    const d = el.dataset, m = {}, STEP = /^\d+\+?$/, MS = /^\d+$/;
    const one = (key, value, list, what) => {
      if (value === undefined) return;
      if (!list.includes(value)) errors.push(`${label}: ${what}은 ${list.join(', ')} 중 하나입니다.`);
      m[key] = value;
    };
    one('anim', d.anim, ANIMS, 'data-anim'); one('emph', d.emph, EMPHS, 'data-emph'); one('exit', d.exit, EXITS, 'data-exit');
    if (d.path !== undefined) {
      if (!/^\s*M\s*-?[\d.]+[\s,]+-?[\d.]+[MLCZmlcz\d\s.,\-]*$/.test(d.path))
        errors.push(`${label}: data-path는 "M0 0 L200 0"처럼 M0 0에서 시작하는 M·L·C 경로입니다(요소가 서 있는 자리 기준 px).`);
      m.path = d.path;
    }
    if (!Object.keys(m).length) return null;
    for (const [key, attr] of [['step','step'],['emphStep','emphStep'],['exitStep','exitStep'],['pathStep','pathStep']]) {
      if (d[attr] === undefined) continue;
      if (!STEP.test(d[attr])) errors.push(`${label}: data-${attr.replace(/[A-Z]/, c => '-' + c.toLowerCase())}은 1, 2처럼 숫자이고, 뒤에 +를 붙이면 앞 효과가 끝난 뒤 이어집니다(2+).`);
      m[key] = d[attr];
    }
    const longest = el.hasAttribute('data-timer') ? 3600000 : 20000;  // a timer bar may run up to an hour
    if (el.hasAttribute('data-timer')) m.timer = true;
    for (const key of ['dur','delay','pathDur']) {
      if (d[key] === undefined) continue;
      if (!MS.test(d[key]) || +d[key] > longest) errors.push(`${label}: data-${key.replace(/[A-Z]/, c => '-' + c.toLowerCase())}는 밀리초 숫자입니다(예: 600).`);
      m[key] = +d[key];
    }
    if (d.dir !== undefined) { if (!DIRS.includes(d.dir)) errors.push(`${label}: data-dir은 ${DIRS.join(', ')} 중 하나입니다.`); m.dir = d.dir; }
    if (d.by !== undefined) { if (!['word','letter'].includes(d.by)) errors.push(`${label}: data-by는 word 또는 letter입니다.`); m.by = d.by; }
    if ((m.anim === 'type' || m.by) && kind !== 'text') errors.push(`${label}: 한 글자씩·한 단어씩은 글(data-pptx="text")에만 씁니다.`);
    return m;
  };
  // One CSS linear-gradient -> {angle in CSS degrees, stops [{pos 0-1, color}]}; anything else returns null.
  const gradient = value => {
    const m = /^linear-gradient\((.*)\)$/.exec(value || '');
    if (!m) return null;
    const parts = m[1].split(/,(?![^(]*\))/).map(t => t.trim());
    let angle = 180;
    const sides = {top: 0, right: 90, bottom: 180, left: 270, 'top right': 45, 'right top': 45, 'bottom right': 135,
      'right bottom': 135, 'bottom left': 225, 'left bottom': 225, 'top left': 315, 'left top': 315};
    if (/^-?[\d.]+deg$/.test(parts[0])) angle = parseFloat(parts.shift());
    else if (/^to /.test(parts[0])) { const side = sides[parts.shift().slice(3)]; if (side === undefined) return null; angle = side; }
    const stops = [];
    for (const [i, part] of parts.entries()) {
      const c = /^(rgba?\([^)]*\))(?:\s+(-?[\d.]+)%)?$/.exec(part);
      if (!c) return null;
      stops.push({pos: c[2] !== undefined ? parseFloat(c[2]) / 100 : i / Math.max(parts.length - 1, 1), color: cssColor(c[1])});
    }
    return stops.length >= 2 ? {angle: ((angle % 360) + 360) % 360, stops} : null;
  };
  if (!slides.length) errors.push('section.slide가 없습니다. pptkit html init으로 시작하세요.');
  for (const [index, slide] of slides.entries()) {
    const prefix = `S${index + 1}`;
    const base = slide.getBoundingClientRect();
    if (cssColor(getComputedStyle(slide).backgroundColor).alpha !== 1)
      errors.push(`${prefix}: 슬라이드 배경색을 불투명 단색으로 명시하세요.`);
    if (Math.abs(base.width - 1280) > 1 || Math.abs(base.height - 720) > 1)
      errors.push(`${prefix}: 슬라이드 크기는 1280×720px이어야 합니다.`);
    const nodes = [...slide.querySelectorAll('[data-pptx]')];
    const entries = [];
    // Detect unexported content and unsupported painted layers, not just marked elements.
    const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode, parent = node.parentElement;
      if (!norm(node.textContent) || parent.closest('script,style,[data-notes]')) continue;
      const rect = parent.getBoundingClientRect();
      if (!rect.width || !rect.height || getComputedStyle(parent).visibility === 'hidden') continue;
      if (!parent.closest('[data-pptx="text"],[data-pptx="table"],[data-pptx="chart"],[data-pptx="map"]'))
        errors.push(`${prefix}: 내보내기 표시가 없는 텍스트: ${norm(node.textContent).slice(0, 40)}`);
    }
    for (const el of [slide, ...slide.querySelectorAll('*')]) {
      if (el.closest('script,style,[data-notes]')) continue;
      if (el.parentElement?.closest('[data-pptx="chart"],[data-pptx="table"],[data-pptx="icon"],[data-pptx="map"],[data-pptx="brand"],[data-pptx="connector"],[data-pptx="qr"],[data-pptx="vector"]')) continue;
      const s = getComputedStyle(el), rect = el.getBoundingClientRect();
      if (!rect.width || !rect.height || s.display === 'none' || s.visibility === 'hidden') continue;
      const label = `${prefix} ${el.id || el.tagName.toLowerCase()}`;
      for (const [key, value] of Object.entries({transform:el === slide ? s.transform : 'none', filter:s.filter,  // a part's rotate() and a wrapper's transform are checked per part below
        backdropFilter:s.backdropFilter, boxShadow:el.dataset.pptx === 'shape' ? 'none' : s.boxShadow, textShadow:s.textShadow,
        backgroundImage:(el === slide && slide.dataset.layout) || (el.dataset.pptx === 'shape' && gradient(s.backgroundImage)) ? 'none' : s.backgroundImage,  // layout picture: preview only; shapes may hold one linear gradient
        clipPath:SHAPES.includes(el.dataset.shape) || (el.dataset.pptx === 'image' && s.clipPath.startsWith('path(')) ? 'none' : s.clipPath,  // a picture cut to a path: read below
        maskImage:s.maskImage})) {
        if (value && value !== 'none') errors.push(`${label}: ${key}은 편집형 변환 v1에서 지원하지 않습니다.`);
      }
      if (s.opacity !== '1' || s.mixBlendMode !== 'normal' || s.zIndex !== 'auto')
        errors.push(`${label}: opacity/mix-blend-mode/z-index 대신 DOM 순서와 단색을 사용하세요.`);
      for (const pseudo of ['::before', '::after']) {
        const ps = getComputedStyle(el, pseudo);
        if (ps.content !== 'none' && ps.content !== 'normal')
          errors.push(`${label}: ${pseudo} 대신 실제 HTML 요소를 사용하세요.`);
      }
      const owner = el.dataset.pptx;
      const insideData = el.closest('[data-pptx="chart"],[data-pptx="table"],[data-pptx="icon"],[data-pptx="map"],[data-pptx="brand"],[data-pptx="connector"],[data-pptx="qr"],[data-pptx="vector"]');
      const painted = cssColor(s.backgroundColor).alpha > 0 ||
        ['Top','Right','Bottom','Left'].some(side => parseFloat(s[`border${side}Width`]) > 0);
      if (el !== slide && painted && !insideData && owner !== 'shape')
        errors.push(`${label}: 배경·테두리는 data-pptx="shape" 요소에 지정하세요.`);
      if (['SVG','CANVAS','VIDEO','IFRAME'].includes(el.tagName.toUpperCase()) && !insideData && owner !== 'video')
        errors.push(`${label}: 미지원 미디어입니다. 원본 이미지 또는 편집형 도형으로 표현하세요.`);
      if (el.tagName === 'IMG' && owner !== 'image' && !insideData)
        errors.push(`${label}: 이미지에 data-pptx="image" 표시가 필요합니다.`);
      if (['UL','OL'].includes(el.tagName) && !insideData)
        errors.push(`${label}: 목록의 각 항목을 독립된 text 요소로 작성하세요.`);
      if (el.closest('[data-pptx="text"]') && s.textTransform !== 'none')
        errors.push(`${label}: text-transform 대신 변환된 문구를 직접 작성하세요.`);
    }
    for (const el of nodes) {
      if (el.parentElement?.closest('[data-pptx="text"],[data-pptx="table"],[data-pptx="chart"]')) continue;
      const kind = el.dataset.pptx, s = getComputedStyle(el), rect = el.getBoundingClientRect(), before = entries.length;
      if (kind === 'connector' && !el.pptkitRoute) {
        errors.push(`${prefix} ${el.id || 'connector'}: data-from·data-to가 같은 장에 있는 요소의 id를 가리켜야 합니다.`);
        continue;
      }
      if (!rect.width || !rect.height || s.visibility === 'hidden' || s.display === 'none') continue;
      let box = {x:rect.left-base.left, y:rect.top-base.top, w:rect.width, h:rect.height};
      const name = el.id || `${kind}-${entries.length+1}`;
      const label = `${prefix} ${name}`;
      if (kind !== 'text' && s.position === 'static' && (el.style.left || el.style.top)) {
        errors.push(`${label}: left·top이 적용되지 않았습니다. style에 position:absolute를 넣거나 덱의 system.css를 최신으로 바꾸세요(pptkit html migrate).`);
        continue;
      }
      if (box.x < -1 || box.y < -1 || box.x+box.w > base.width+1 || box.y+box.h > base.height+1)
        errors.push(`${label}: 슬라이드 영역을 벗어났습니다.`);
      // Korean glyph ink may extend a few pixels beyond its CSS line box.
      if (el.scrollWidth > el.clientWidth + 2 || el.scrollHeight > el.clientHeight + 4)
        errors.push(`${label}: 내용이 요소 크기를 넘습니다. 글을 줄이거나 영역을 키우세요.`);
      // transform: rotate(...) on the element becomes the shape's rotation; its box is the unturned one, centred
      // where the browser drew it (the middle of a turned box's bounds is its own middle, whatever the origin)
      let rotate = 0;
      for (let p = el.parentElement; p && p !== slide; p = p.parentElement)
        if (getComputedStyle(p).transform !== 'none') {
          errors.push(`${label}: 감싸는 요소의 transform은 PPT로 옮겨지지 않습니다. 회전은 data-pptx 요소마다 지정하세요.`);
          break;
        }
      if (s.transform && s.transform !== 'none') {
        const m = /^matrix\(([^)]+)\)$/.exec(s.transform), v = m ? m[1].split(',').map(Number) : null;
        if (!v || Math.abs(Math.hypot(v[0], v[1]) - 1) > 0.01 || Math.abs(Math.hypot(v[2], v[3]) - 1) > 0.01
            || Math.abs(v[0] * v[2] + v[1] * v[3]) > 0.01) {
          errors.push(`${label}: transform은 회전(rotate)과 이동만 지원합니다. 크기·기울임은 요소 크기에 반영하세요.`);
        } else if (Math.abs(Math.atan2(v[1], v[0])) > 0.001) {
          if (['table','chart','map','connector','video'].includes(kind))
            errors.push(`${label}: ${kind}는 회전할 수 없습니다.`);
          rotate = Math.round(Math.atan2(v[1], v[0]) * 18000 / Math.PI) / 100;
          const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
          box = {x:cx - el.offsetWidth / 2, y:cy - el.offsetHeight / 2, w:el.offsetWidth, h:el.offsetHeight};
        }
      }
      if (kind === 'text') {
        if (!['left','start','center','right','end'].includes(s.textAlign))
          errors.push(`${label}: text-align은 left, center, right를 사용하세요.`);
        if (s.textTransform !== 'none' || s.whiteSpace !== 'normal')
          errors.push(`${label}: text-transform/white-space 대신 본문과 <br>을 사용하세요.`);
        for (const child of el.querySelectorAll('*')) {
          if (!['SPAN','B','STRONG','I','EM','U','S','DEL','BR','A'].includes(child.tagName))
            errors.push(`${label}: 텍스트 안에는 인라인 요소(span·b·strong·i·em·u·s·del·a)와 <br>만 허용됩니다.`);
          if (child.tagName === 'A' && !LINK.test(href(child.getAttribute('href'))))
            errors.push(`${label}: 링크는 https://, http://, mailto:, tel: 주소나 장 이동(#3, #장 id)만 PPT에서 열립니다.`);
        }
        const padding = ['Top','Right','Bottom','Left'].map(side => parseFloat(s[`padding${side}`]));
        // Where the glyphs actually are: a text box is often wider than its lines.
        const range = document.createRange(); range.selectNodeContents(el);
        const lines = [...range.getClientRects()].filter(r => r.width && r.height);
        const ink = lines.length ? {x:Math.min(...lines.map(r=>r.left))-base.left, y:Math.min(...lines.map(r=>r.top))-base.top,
          w:Math.max(...lines.map(r=>r.right))-Math.min(...lines.map(r=>r.left)),
          h:Math.max(...lines.map(r=>r.bottom))-Math.min(...lines.map(r=>r.top))} : box;
        if (el.dataset.field !== undefined && (el.dataset.field !== 'slide-number' || !/\d/.test(el.textContent)))
          errors.push(`${label}: data-field="slide-number"이고 글에 지금 쪽 번호(숫자)가 있어야 합니다(예: - 3 -).`);
        entries.push({kind,name,box,ink,style:textStyle(el),runs:runs(el),padding,field:el.dataset.field || '',
          heading:/^H[12]$/.test(el.tagName), titleMark:el.hasAttribute('data-title'), into:el.dataset.in || null,
          singleLine:!el.querySelector('br') && box.h-padding[0]-padding[2] <= textStyle(el).lineHeight+1});
      } else if (kind === 'shape') {
        const sides = ['Top','Right','Bottom','Left'].map(side => ({width:parseFloat(s[`border${side}Width`]),
          color:cssColor(s[`border${side}Color`]), style:s[`border${side}Style`]}));
        if (sides.some(b=>b.width && b.style !== 'solid')) errors.push(`${label}: 실선 테두리만 지원합니다.`);
        const radii = ['TopLeft','TopRight','BottomRight','BottomLeft'].map(c=>s[`border${c}Radius`]);
        if (new Set(radii).size !== 1 || radii[0].includes(' ')) errors.push(`${label}: 같은 크기의 모서리 반경을 사용하세요.`);
        const radius = parseFloat(radii[0]);
        // One outer box-shadow becomes a native soft shadow; inset, spread and stacked shadows stop the export.
        let shadow = null;
        if (s.boxShadow && s.boxShadow !== 'none') {
          const layers = s.boxShadow.split(/,(?![^(]*\))/);
          const m = layers[0].trim().match(/^(rgba?\([^)]*\))\s+(-?[\d.]+)px\s+(-?[\d.]+)px\s+([\d.]+)px(?:\s+(-?[\d.]+)px)?(\s+inset)?$/);
          if (layers.length > 1 || !m || m[6] || parseFloat(m[5] || 0) !== 0)
            errors.push(`${label}: 그림자는 바깥쪽 box-shadow 하나만 지원합니다(inset·spread·여러 겹 제외).`);
          else shadow = {color: cssColor(m[1]), x: parseFloat(m[2]), y: parseFloat(m[3]), blur: parseFloat(m[4])};
        }
        if (el.dataset.shape && !SHAPES.includes(el.dataset.shape))
          errors.push(`${label}: data-shape는 ${SHAPES.join(', ')} 중 하나입니다.`);
        if (s.backgroundImage !== 'none' && !gradient(s.backgroundImage))
          errors.push(`${label}: 도형 배경 그림은 linear-gradient 하나만 지원합니다(색 지정은 rgba).`);
        entries.push({kind,name,box,fill:cssColor(s.backgroundColor),gradient:gradient(s.backgroundImage),sides,shadow,
          preset:SHAPES.includes(el.dataset.shape) ? el.dataset.shape : null, tip:parseFloat(s.getPropertyValue('--tip')) || 24,
          ellipse:radii[0].includes('%') && radius >= 50,
          radius:radii[0].includes('%') ? Math.min(box.w,box.h)*radius/100 : radius});
      } else if (kind === 'image') {
        if (el.tagName !== 'IMG' || !el.complete || !el.naturalWidth) errors.push(`${label}: 로컬 이미지 로딩에 실패했습니다.`);
        if (!['fill','contain','cover'].includes(s.objectFit)) errors.push(`${label}: object-fit은 fill, contain 또는 cover를 사용하세요.`);
        if (s.objectPosition !== '50% 50%')
          errors.push(`${label}: 이미지 위치 조정은 원본 이미지에 반영하세요.`);
        // one radius for all four corners becomes a picture cropped to a rounded rectangle (or a circle)
        const corners = ['TopLeft','TopRight','BottomRight','BottomLeft'].map(c => s[`border${c}Radius`]);
        if (new Set(corners).size !== 1 || corners[0].includes(' '))
          errors.push(`${label}: 이미지 모서리는 네 곳 모두 같은 반경만 지원합니다.`);
        const rr = parseFloat(corners[0]) || 0;
        const radius = corners[0].includes('%') ? Math.min(box.w, box.h) * rr / 100 : rr;
        // clip-path: path('…') in the image's own px: the picture is cut to that outline (pptkit html frame)
        const cut = /^path\((?:[a-z-]+,\s*)?["']([^"']+)["']\)$/.exec(s.clipPath || '');
        if (cut && rr) errors.push(`${label}: clip-path와 border-radius를 함께 쓰지 마세요(모양은 하나만).`);
        if (cut && s.objectFit === 'contain') errors.push(`${label}: 모양으로 자른 사진은 object-fit:cover 또는 fill이어야 합니다.`);
        entries.push({kind,name,box,src:el.currentSrc,fit:s.objectFit,natural:[el.naturalWidth,el.naturalHeight],
          alt:el.getAttribute('alt'), radius, round:corners[0].includes('%') && rr >= 50, keep:el.hasAttribute('data-keep'),
          ground:el.dataset.ground || '', mask:cut ? cut[1] : ''});
      } else if (kind === 'table') {
        if (el.tagName !== 'TABLE') errors.push(`${label}: table 태그를 사용하세요.`);
        // colspan/rowspan: place every cell on the grid it occupies, then merge natively.
        const taken = [], cells = [], lefts = {}, tr = el.getBoundingClientRect();
        [...el.rows].forEach((row, ri) => {
          taken[ri] = taken[ri] || [];
          let ci = 0;
          for (const cell of row.cells) {
            while (taken[ri][ci]) ci++;
            const rs = Math.max(1, cell.rowSpan), cs = Math.max(1, cell.colSpan);
            for (let a = 0; a < rs; a++) { taken[ri + a] = taken[ri + a] || []; for (let b = 0; b < cs; b++) taken[ri + a][ci + b] = true; }
            const st=getComputedStyle(cell), cr=cell.getBoundingClientRect();
            lefts[ci] = Math.min(lefts[ci] ?? Infinity, cr.left - tr.left);
            cells.push({r:ri,c:ci,rs,cs,text:cell.innerText,style:textStyle(cell),fill:cssColor(st.backgroundColor),
              valign:st.verticalAlign,w:cr.width,h:cr.height,
              padding:['Top','Right','Bottom','Left'].map(side=>parseFloat(st[`padding${side}`])),
              borders:['Top','Right','Bottom','Left'].map(side=>({width:parseFloat(st[`border${side}Width`]),color:cssColor(st[`border${side}Color`])}))});
            ci += cs;
          }
        });
        const nrows = el.rows.length, ncols = Math.max(0, ...taken.slice(0, nrows).map(r => r.length));
        if (taken.length > nrows) errors.push(`${label}: rowspan이 표 아래로 넘칩니다.`);
        if (taken.slice(0, nrows).some(r => r.length !== ncols || [...r].some(v => !v)))
          errors.push(`${label}: 모든 행이 같은 열 개수를 채워야 합니다(병합 포함).`);
        const edges = [...Array(ncols).keys()].map(c => lefts[c]);
        if (edges.some(v => v === undefined || !isFinite(v))) errors.push(`${label}: 열마다 시작하는 셀이 하나 이상 있어야 합니다.`);
        const colW = edges.map((v, c) => (c + 1 < ncols ? edges[c + 1] : tr.width) - v);
        const rowH = [...el.rows].map(row => row.getBoundingClientRect().height);
        entries.push({kind,name,box,cells,colW,rowH,nrows,ncols});
      } else if (kind === 'icon') {
        if (!el.dataset.icon) errors.push(`${label}: data-icon="아이콘 이름"이 필요합니다(pptkit icons 검색어).`);
        entries.push({kind,name,box,icon:el.dataset.icon||'',weight:el.dataset.weight||'',color:cssColor(s.color),
          stroke:parseFloat(el.dataset.stroke || '2'), alt:el.getAttribute('aria-label') || el.getAttribute('title') || ''});
      } else if (kind === 'brand') {
        if (!el.dataset.brand) errors.push(`${label}: data-brand="로고 이름"이 필요합니다(pptkit html brand 이름).`);
        entries.push({kind,name,box,brand:el.dataset.brand||'',color:(el.dataset.color||'').replace('#',''),
          alt:el.getAttribute('aria-label') || el.getAttribute('title') || ''});
      } else if (kind === 'vector') {
        // <i data-pptx="vector"><svg viewBox="..."><path d="..."/></svg></i>: every path becomes a freeform
        const svg = el.querySelector('svg'), vb = svg && svg.viewBox && svg.viewBox.baseVal;
        if (!svg || !vb || !vb.width || !vb.height) errors.push(`${label}: <svg viewBox="...">와 그 안의 path가 필요합니다.`);
        if (svg && svg.querySelector('*:not(path):not(g):not(title)'))
          errors.push(`${label}: vector의 svg 안에는 path만 씁니다(원·사각형도 path로).`);
        if (svg && [...svg.querySelectorAll('path,g')].some(n => n.getAttribute('transform')))
          errors.push(`${label}: path의 transform은 지원하지 않습니다. 좌표에 반영하세요.`);
        const paths = svg ? [...svg.querySelectorAll('path')].map(p => {
          const ps = getComputedStyle(p);
          return {d:p.getAttribute('d') || '', fill:ps.fill === 'none' ? null : cssColor(ps.fill), fillOpacity:parseFloat(ps.fillOpacity),
            stroke:ps.stroke === 'none' ? null : cssColor(ps.stroke), strokeOpacity:parseFloat(ps.strokeOpacity),
            width:parseFloat(ps.strokeWidth) || 0, cap:ps.strokeLinecap, join:ps.strokeLinejoin, dash:ps.strokeDasharray !== 'none'};
        }) : [];
        entries.push({kind,name,box,view:vb ? [vb.x, vb.y, vb.width, vb.height] : null,paths,
          alt:el.getAttribute('aria-label') || '', mark:el.dataset.mark || '', ground:el.dataset.ground || ''});
      } else if (kind === 'qr') {
        if (!el.dataset.qr) errors.push(`${label}: data-qr="주소나 글"이 필요합니다(pptkit html qr).`);
        entries.push({kind,name,box,qr:el.dataset.qr || '',error:el.dataset.error || 'm',color:cssColor(s.color),
          alt:el.getAttribute('aria-label') || ''});
      } else if (kind === 'map') {
        let spec = null;
        try { spec = JSON.parse(document.getElementById(el.dataset.source).textContent); }
        catch { errors.push(`${label}: data-source가 지도 JSON script를 가리켜야 합니다.`); }
        if (spec && !el.pptkitMap) errors.push(`${label}: 지도가 그려지지 않았습니다(maps.js).`);
        if (el.pptkitMap?.unknown?.length) errors.push(`${label}: 지도에 없는 지역·도시 이름: ${el.pptkitMap.unknown.join(', ')} (지점은 {"name":…,"lat":…,"lon":…}로 좌표를 줄 수 있습니다)`);
        entries.push({kind,name,box,data:spec,layout:el.pptkitMap || null});
      } else if (kind === 'connector') {
        entries.push({kind,name,box,route:el.pptkitRoute,color:cssColor(s.color),width:parseFloat(el.dataset.width || '1.5'),
          arrow:el.dataset.arrow || 'end',dash:el.hasAttribute('data-dash')});
      } else if (kind === 'video') {
        // <video data-pptx="video" src="demo.mp4" poster="demo.png">: a movie PowerPoint plays in the show
        const raw = el.getAttribute('src') || el.querySelector('source')?.getAttribute('src') || '';
        if (el.tagName !== 'VIDEO' || !raw) errors.push(`${label}: <video data-pptx="video" src="파일.mp4">로 쓰세요.`);
        const abs = u => u ? new URL(u, document.baseURI).href : '';
        entries.push({kind,name,box,src:abs(raw),poster:abs(el.getAttribute('poster')),
          alt:el.getAttribute('aria-label') || el.getAttribute('title') || ''});
      } else if (kind === 'chart') {
        try {
          const data = JSON.parse(document.getElementById(el.dataset.source).textContent);
          entries.push({kind,name,box,data});
        } catch { errors.push(`${label}: data-source가 올바른 JSON script를 가리켜야 합니다.`); }
      } else errors.push(`${label}: 알 수 없는 data-pptx 종류입니다.`);
      // data-overlap: this element is meant to sit over or under its neighbours (a badge on a photo, a collage)
      if (el.hasAttribute('data-overlap') && entries.length > before) entries[entries.length - 1].overlapOk = true;
      // data-href: the whole element opens a link when clicked in the slide show or the exported PDF (no underline)
      if (el.dataset.href !== undefined && entries.length > before) {
        if (!LINK.test(href(el.dataset.href))) errors.push(`${label}: data-href는 https://, http://, mailto:, tel: 주소나 장 이동(#3, #장 id)입니다.`);
        else entries[entries.length - 1].href = href(el.dataset.href);
      }
      if (entries.length > before && rotate) entries[entries.length - 1].rotate = rotate;
      if (entries.length > before) {
        const motion = readMotion(el, label, kind, errors);
        if (motion) entries[entries.length - 1].motion = motion;
        if (el.dataset.morph !== undefined) entries[entries.length - 1].morph = el.dataset.morph;
      }
    }
    if (slide.dataset.transition && !TRANSITIONS.includes(slide.dataset.transition))
      errors.push(`${prefix}: data-transition은 ${TRANSITIONS.join(', ')} 중 하나입니다.`);
    if (slide.dataset.dir && !DIRS.includes(slide.dataset.dir)) errors.push(`${prefix}: 장의 data-dir은 ${DIRS.join(', ')} 중 하나입니다.`);
    if (slide.dataset.advance !== undefined && !/^\d+(\.\d+)?$/.test(slide.dataset.advance))
      errors.push(`${prefix}: data-advance는 저절로 넘어갈 때까지의 초입니다(예: 4).`);
    // The slide title PowerPoint knows (outline, accessibility checker, PDF bookmarks): data-title, else the first h1/h2.
    const title = entries.find(e => e.titleMark) || entries.find(e => e.heading);
    if (title) title.title = true;
    result.push({id:slide.id || '', section:slide.dataset.section || '', background:cssColor(getComputedStyle(slide).backgroundColor), layout:slide.dataset.layout || '',
      transition:slide.dataset.transition || '', transitionDir:slide.dataset.dir || '', advance:slide.dataset.advance ?? null,
      notes:slide.querySelector('[data-notes]')?.textContent.trim() || '', entries});
  }
  // #3 and #id jumps land on a slide of this deck
  const ids = result.map(r => r.id);
  result.forEach((r, n) => r.entries.forEach(e => [e.href, ...(e.runs || []).map(x => x.href)].forEach(h => {
    if (!h || !h.startsWith('#')) return;
    const key = h.slice(1);
    if (/^\d+$/.test(key) ? !(+key >= 1 && +key <= result.length) : !ids.includes(key))
      errors.push(`S${n + 1} ${e.name}: 장 이동 ${h}의 장이 없습니다(1~${result.length}장, 또는 section의 id).`);
  })));
  return {slides:result, errors:[...new Set(errors)]};
}
