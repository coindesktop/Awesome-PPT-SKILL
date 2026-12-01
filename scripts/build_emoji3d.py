"""Where each Fluent Emoji (Microsoft, MIT) has its 3D picture, so `pptkit html emoji 축하 --style 3d` can download just
the ones a deck uses (256 px PNG each; the whole 3D set is too big to ship).

    git clone --depth 1 --filter=blob:none --no-checkout https://github.com/microsoft/fluentui-emoji fe
    git -C fe -c core.quotePath=false ls-tree -r --name-only HEAD > tree.txt
    python scripts/build_emoji3d.py tree.txt $(git -C fe rev-parse HEAD)

Writes pptkit/emoji/fluent-3d.json.gz: the pinned commit and emoji name -> path in that repository.
"""
import gzip
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pptkit.html_parts import emoji_set  # noqa: E402

SAME = {'pinata': 'piata'}  # the flat set's name lost the ñ


def norm(s):
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()).strip('-')


def main(tree, commit):
    names = {norm(n): n for n in emoji_set()['emoji']}
    paths = {}
    for line in Path(tree).read_text(encoding='utf-8').splitlines():
        m = re.fullmatch(r'assets/([^/]+)/(?:Default/)?3D/([^/]+?)_3d(?:_default)?\.png', line)
        if m:
            key = norm(m[2])
            name = names.get(SAME.get(key, key))
            if name:
                paths.setdefault(name, line)
    missing = sorted(set(names.values()) - set(paths))
    assert not missing, missing
    out = ROOT / 'pptkit' / 'emoji' / 'fluent-3d.json.gz'
    out.write_bytes(gzip.compress(json.dumps({'commit': commit, 'paths': paths}, ensure_ascii=False,
                                             separators=(',', ':')).encode('utf-8'), 9))
    print(f'{len(paths)} emoji with a 3D picture at {commit[:10]}, {out.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main(*sys.argv[1:3])
