"""Line-art avatar styles for pptkit: Notionists by Zoish and Lorelei by Lisa Wischofsky (both CC0 1.0), via DiceBear.

    npm install @dicebear/core@9 @dicebear/notionists@9 @dicebear/lorelei@9
    node scripts/export_dicebear.mjs node_modules notionists > notionists.json
    node scripts/export_dicebear.mjs node_modules lorelei > lorelei.json
    python scripts/build_avatars.py notionists.json lorelei.json

Writes pptkit/people/<style>.json.gz (template with {{slot}}s, parts, default choices, probabilities, colour
placeholders) and adds the styles to pptkit/people/LICENSE. `pptkit html person 김민준 --style notionists`.
"""
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pptkit' / 'people'
CREDITS = {'notionists': 'Notionists by Zoish (https://heyzoish.gumroad.com/l/notionists), CC0 1.0',
           'lorelei': 'Lorelei by Lisa Wischofsky (https://www.figma.com/community/file/1198749693280469639), CC0 1.0'}


def main(*sources):
    licence = (OUT / 'LICENSE').read_text(encoding='utf-8').split('\n\n')[0].rstrip('\n')
    for src in sources:
        data = json.loads(Path(src).read_text(encoding='utf-8'))
        style = Path(src).stem
        assert data['meta']['license']['name'] == 'CC0 1.0', data['meta']['license']
        slots = set(re.findall(r'\{\{(\w+)\}\}', data['template']))
        for group in data['parts'].values():
            for svg in group.values():
                slots |= set(re.findall(r'\{\{(\w+)\}\}', svg))
        assert slots <= set(data['parts']), slots - set(data['parts'])
        keep = {k: data[k] for k in ('viewBox', 'template', 'parts', 'defaults', 'probability', 'colors')}
        (OUT / f'{style}.json.gz').write_bytes(gzip.compress(json.dumps(keep, separators=(',', ':')).encode('utf-8'), 9))
        print(f"{style}: {sum(len(v) for v in data['parts'].values())} parts in {len(data['parts'])} groups, "
              f"{(OUT / f'{style}.json.gz').stat().st_size // 1024} KB")
    (OUT / 'LICENSE').write_text(licence + '\n\n' + '\n'.join(
        f'{CREDITS[Path(s).stem]}. Parts exported from @dicebear/{Path(s).stem} (code MIT, Copyright (c) 2024 Florian Körner).'
        for s in sources) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main(*sys.argv[1:])
