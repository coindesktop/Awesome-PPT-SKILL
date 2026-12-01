"""People illustrations for pptkit: Open Peeps by Pablo Stanley (CC0 1.0), via @dicebear/open-peeps.

    npm install @dicebear/core@9 @dicebear/open-peeps@9
    node scripts/export_open_peeps.mjs node_modules > open-peeps.json
    python scripts/build_people.py open-peeps.json

Writes pptkit/people/open-peeps.json.gz (body template, 48 heads, 30 faces, facial hair, glasses, colour
placeholders) and pptkit/people/LICENSE. pptkit composes a person from a name (the same name, the same person) and
renders only the people a deck uses: `pptkit html person 김민준 --deck deck.html`.
"""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pptkit' / 'people'


def main(src):
    data = json.loads(Path(src).read_text(encoding='utf-8'))
    assert data['template'].count('{{') == 5, 'template slots changed upstream'
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'open-peeps.json.gz').write_bytes(gzip.compress(
        json.dumps({'viewBox': data['viewBox'], 'template': data['template'], 'parts': data['parts']},
                   separators=(',', ':')).encode('utf-8'), 9))
    (OUT / 'LICENSE').write_text(
        'Open Peeps illustrations by Pablo Stanley (https://www.openpeeps.com/), CC0 1.0 '
        '(https://creativecommons.org/publicdomain/zero/1.0/). Parts exported from @dicebear/open-peeps '
        '(code MIT, Copyright (c) 2024 Florian Körner).\n', encoding='utf-8')
    sizes = {g: len(v) for g, v in data['parts'].items()}
    print(f"open peeps parts {sizes}, {(OUT / 'open-peeps.json.gz').stat().st_size // 1024} KB")


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'open-peeps.json')
