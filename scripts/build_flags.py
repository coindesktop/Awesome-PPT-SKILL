"""Country flags for pptkit from the flag-icons npm package (MIT).

    npm pack flag-icons && tar -xzf flag-icons-*.tgz
    python scripts/build_flags.py package/

PowerPoint pictures cannot be SVG here, so every flag is rendered once to PNG: flags/4x3/<code>.png (160x120) and
flags/1x1/<code>.png (128x128, for round badges), palette-quantised to stay small. They live in the package, not
in deck.assets: `pptkit html flag 미국 --deck deck.html` copies only the flags a deck uses.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pptkit' / 'flags'


def main(package):
    from PIL import Image
    from playwright.sync_api import sync_playwright
    package = Path(package)
    countries = json.loads((package / 'country.json').read_text(encoding='utf-8'))
    meta = json.loads((package / 'package.json').read_text(encoding='utf-8'))
    total = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for ratio, size in (('4x3', (640, 480)), ('1x1', (512, 512))):
            page = browser.new_page(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=0.25)
            (OUT / ratio).mkdir(parents=True, exist_ok=True)
            for c in countries:
                svg = package / c[f'flag_{ratio}']
                page.goto(svg.resolve().as_uri())
                target = OUT / ratio / f"{c['code']}.png"
                page.screenshot(path=str(target))
                with Image.open(target) as im:  # a flag has few colours: a palette PNG is a fraction of the size
                    im.convert('RGB').quantize(colors=64, method=Image.Quantize.MEDIANCUT).save(target, optimize=True)
                total += target.stat().st_size
        browser.close()
    shutil.copy(package / 'LICENSE', OUT / 'LICENSE')
    names = {c['code']: c['name'] for c in countries}
    (OUT / 'index.json').write_text(json.dumps({'version': meta['version'], 'names': names}, ensure_ascii=False),
                                    encoding='utf-8')
    print(f"{len(countries)} flags x 2 ratios, {total // 1024} KB (flag-icons {meta['version']}, MIT)")


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'package')
