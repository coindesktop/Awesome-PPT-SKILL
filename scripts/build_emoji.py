"""Colour emoji for pptkit: Fluent Emoji Flat (Microsoft, MIT) with Korean keywords from Unicode CLDR.

    npm pack @iconify-json/fluent-emoji-flat cldr-annotations-full
    tar -xzf iconify-json-fluent-emoji-flat-*.tgz -C fluent && tar -xzf cldr-annotations-full-*.tgz -C cldr
    python scripts/build_emoji.py fluent/package cldr/package

Writes pptkit/emoji/fluent-flat.json.gz (1,586 emoji without skin-tone variants: SVG body, character, Korean name and
keywords) and pptkit/emoji/LICENSE. The SVG is rendered to PNG only when a deck uses an emoji
(`pptkit html emoji 축하 --deck deck.html`), so the package stays small.
"""
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pptkit' / 'emoji'
TONE = re.compile(r'-(light|medium-light|medium|medium-dark|dark)(-|$)')


def main(fluent, cldr):
    fluent, cldr = Path(fluent), Path(cldr)
    icons = json.loads((fluent / 'icons.json').read_text(encoding='utf-8'))
    chars = json.loads((fluent / 'chars.json').read_text(encoding='utf-8'))
    info = json.loads((fluent / 'info.json').read_text(encoding='utf-8'))
    ko = json.loads((cldr / 'annotations' / 'ko' / 'annotations.json').read_text(encoding='utf-8'))
    ko = {k.replace('️', ''): v for k, v in ko['annotations']['annotations'].items()}
    first_hex = {}
    for h, name in chars.items():
        first_hex.setdefault(name, h)
    out = {}
    for name, icon in sorted(icons['icons'].items()):
        if TONE.search(name):
            continue
        char = ''.join(chr(int(x, 16)) for x in first_hex[name].split('-')) if name in first_hex else ''
        note = ko.get(char.replace('️', ''), {})
        out[name] = {'svg': icon['body'], 'char': char, 'ko': (note.get('tts') or [''])[0],
                     'words': ' '.join(note.get('default', []))}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fluent-flat.json.gz').write_bytes(gzip.compress(
        json.dumps({'version': json.loads((fluent / 'package.json').read_text())['version'], 'size': icons.get('width', 32),
                    'emoji': out}, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), 9))
    (OUT / 'LICENSE').write_text(
        f"Fluent Emoji Flat ({info['author']['url']}): {info['license']['title']} License, Copyright (c) Microsoft Corporation.\n"
        "Korean names and keywords: Unicode CLDR annotations, Unicode License v3 (https://www.unicode.org/license.txt).\n",
        encoding='utf-8')
    named = sum(1 for e in out.values() if e['ko'])
    print(f"{len(out)} emoji ({named} with Korean names), {(OUT / 'fluent-flat.json.gz').stat().st_size // 1024} KB")


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
