"""Which characters the bundled fonts have, as code point ranges (pptkit/html_runtime/system/fonts/coverage.json).

pptkit.glyphs reads this at build time to give characters the font lacks (emoji, 한자, ✔ ☐ …) a font that has them,
so PowerPoint does not draw boxes. fontTools is needed only here, when the bundled fonts change.
"""
import json
from pathlib import Path

from fontTools.ttLib import TTFont

FONTS = Path(__file__).resolve().parents[1] / 'pptkit' / 'html_runtime' / 'system' / 'fonts'


def ranges(path):
    points = sorted(TTFont(path).getBestCmap())
    out = []
    for cp in points:
        if out and cp == out[-1][1] + 1:
            out[-1][1] = cp
        else:
            out.append([cp, cp])
    return out


if __name__ == '__main__':
    families = {}
    for f in sorted(FONTS.glob('*.otf')) + sorted(FONTS.glob('*.ttf')):
        family = f.stem.split('-')[0]
        families.setdefault(family, ranges(f))  # weights of one family share their character set
    (FONTS / 'coverage.json').write_text(json.dumps(families, separators=(',', ':')), encoding='utf-8')
    print({k: len(v) for k, v in families.items()})
