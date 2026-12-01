"""Solid icons for pptkit: Phosphor Icons (MIT), the fill and duotone weights.

    npm install @phosphor-icons/core@2
    node -e "import('./node_modules/@phosphor-icons/core/dist/index.mjs').then(m=>console.log(JSON.stringify(m.icons)))" > meta.json
    python scripts/build_phosphor.py node_modules/@phosphor-icons/core meta.json

Writes pptkit/phosphor/phosphor.json.gz ({name: {fill: [[d, opacity]], duotone: [[d, opacity]]}}, tags) and its
LICENSE. Lucide stays the line set; `data-weight="fill|duotone"` on an icon picks Phosphor, which PowerPoint gets as
filled freeforms (duotone: a 20 % tint under the outline, grouped).
"""
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pptkit' / 'phosphor'


def main(package, meta):
    package = Path(package)
    icons = {}
    for weight in ('fill', 'duotone'):
        for f in sorted((package / 'assets' / weight).glob('*.svg')):
            svg = f.read_text(encoding='utf-8')
            assert not re.search(r'<(circle|rect|line|polyline|polygon|ellipse)\b', svg), f.name
            name = f.name[:-len(f'-{weight}.svg')]
            icons.setdefault(name, {})[weight] = [[d, float(o) if o else 1.0]
                                                  for d, _, o in re.findall(r'<path d="([^"]+)"( opacity="([\d.]+)")?', svg)]
    tags = {m['name']: ' '.join(t for t in m['tags'] + m['categories'] if not t.startswith('*'))
            for m in json.loads(Path(meta).read_text(encoding='utf-8'))}
    version = json.loads((package / 'package.json').read_text(encoding='utf-8'))['version']
    OUT.mkdir(parents=True, exist_ok=True)
    data = {'version': version, 'icons': icons, 'tags': {k: v for k, v in tags.items() if k in icons}}
    (OUT / 'phosphor.json.gz').write_bytes(gzip.compress(json.dumps(data, separators=(',', ':')).encode('utf-8'), 9))
    (OUT / 'LICENSE').write_text((package / 'LICENSE').read_text(encoding='utf-8')
                                 + f'\n(Phosphor Icons {version}, https://phosphoricons.com: fill and duotone weights.)\n',
                                 encoding='utf-8')
    print(f"{len(icons)} icons, {(OUT / 'phosphor.json.gz').stat().st_size // 1024} KB (phosphor {version})")


if __name__ == '__main__':
    main(*sys.argv[1:3])
