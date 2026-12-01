"""Bundle Lucide icons for pptkit from the lucide-static npm package (ISC).

    npm pack lucide-static && tar -xzf lucide-static-*.tgz
    python scripts/build_icons.py package/

Writes
- pptkit/html_runtime/system/icons.js: `window.PPTKIT_ICONS` (name -> SVG child nodes) plus a filler that draws
  `[data-icon]` elements in the browser. Python reads the same JSON line, so there is one copy of the shapes.
- pptkit/icon_index.json: aliases (old names -> current) and search tags (trimmed) for `pptkit icons`.
- pptkit/icons.LICENSE and html_runtime/system/LICENSE-Lucide.md: the Lucide licence (the latter ships in deck.assets).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILLER = r"""
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  function draw(el) {
    const nodes = window.PPTKIT_ICONS[el.dataset.icon] || window.PPTKIT_ICONS[(window.PPTKIT_ICON_ALIASES || {})[el.dataset.icon]];
    if (!nodes || el.querySelector('svg')) return;
    const svg = document.createElementNS(NS, 'svg');
    const width = el.dataset.stroke || '2';
    for (const [k, v] of Object.entries({viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': width,
      'stroke-linecap': 'round', 'stroke-linejoin': 'round', width: '100%', height: '100%'})) svg.setAttribute(k, v);
    for (const [tag, attrs] of nodes) {
      const child = document.createElementNS(NS, tag);
      for (const [k, v] of Object.entries(attrs)) child.setAttribute(k, v);
      svg.appendChild(child);
    }
    svg.style.display = 'block';
    el.appendChild(svg);
  }
  const run = () => document.querySelectorAll('[data-icon]:not([data-weight])').forEach(draw);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
"""


def main(package):
    package = Path(package)
    meta = json.loads((package / 'package.json').read_text(encoding='utf-8'))
    nodes = json.loads((package / 'icon-nodes.json').read_text(encoding='utf-8'))
    tags = json.loads((package / 'tags.json').read_text(encoding='utf-8'))
    icons = {name: [[tag, {k: v for k, v in attrs.items() if k != 'key'}] for tag, attrs in items]
             for name, items in sorted(nodes.items())}
    # alias files (renamed icons) draw the same nodes as their current name
    body = lambda path: re.sub(r'<!--.*?-->|class="[^"]*"', '', path.read_text(encoding='utf-8'), flags=re.S)
    canonical = {body(package / 'icons' / f'{name}.svg'): name for name in icons if (package / 'icons' / f'{name}.svg').exists()}
    aliases = {}
    for svg in sorted((package / 'icons').glob('*.svg')):
        if svg.stem not in icons and body(svg) in canonical:
            aliases[svg.stem] = canonical[body(svg)]
    system = ROOT / 'pptkit' / 'html_runtime' / 'system'
    (system / 'icons.js').write_text(
        f"/* Lucide icons v{meta['version']} (ISC License, Copyright (c) Lucide Icons and Contributors). "
        "Built by scripts/build_icons.py. */\n"
        'window.PPTKIT_ICONS=' + json.dumps(icons, ensure_ascii=False, separators=(',', ':')) + ';\n'
        'window.PPTKIT_ICON_ALIASES=' + json.dumps(aliases, separators=(',', ':')) + ';\n' + FILLER.lstrip(),
        encoding='utf-8')
    index = {'version': meta['version'], 'aliases': aliases,
             'tags': {name: ' '.join(tags.get(name, [])[:10]) for name in icons}}
    (ROOT / 'pptkit' / 'icon_index.json').write_text(json.dumps(index, ensure_ascii=False, separators=(',', ':')),
                                                       encoding='utf-8')
    licence = (package / 'LICENSE').read_text(encoding='utf-8')
    (ROOT / 'pptkit' / 'icons.LICENSE').write_text(licence, encoding='utf-8')
    (system / 'LICENSE-Lucide.md').write_text(f"# Lucide icons {meta['version']}\n\n" + licence, encoding='utf-8')
    print(f'{len(icons)} icons, {len(aliases)} aliases (Lucide {meta["version"]})')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'package')
