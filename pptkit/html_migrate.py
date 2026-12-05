"""`pptkit html migrate deck.html`: bring a deck made by an older pptkit up to this one.

`pptkit html init` copies the runtime next to the deck (<deck>.assets: system.css, charts.js, connectors.js, …), so
installing a newer CLI does not change a deck that already exists. This replaces those copies with the CLI's own,
keeps the replaced files in <deck>.assets/.pptkit-backup/<old version>/, leaves the design tokens (the deck's
colours and sizes) and anything the user added (pictures, fonts) alone, and stamps the version it brought the deck to.
"""
import shutil
from pathlib import Path

from . import __version__

SYSTEM = Path(__file__).parent / 'html_runtime' / 'system'
RUNTIME = ['system.css', 'charts.js', 'chart.umd.js', 'connectors.js', 'icons.js', 'maps.js', 'layouts.json',
           'LICENSE-ChartJS.md', 'LICENSE-Lucide.md']
SPECIMENS = ['components', 'showcase']  # pptkit's own example pages, replaced file by file
DESIGN = ['tokens.css', 'tokens.json']  # the deck's look: replaced only with --tokens
ADD_ONLY = ['fonts', 'assets']  # files pptkit ships are added when missing; the user's own stay as they are
STAMP = '.pptkit-version'
WHY = {'system.css': '한글 단어 단위 줄바꿈(word-break: keep-all) 포함'}


def _assets(deck):
    deck = Path(deck)
    return deck, deck.with_name(deck.stem + '.assets')


def _files(names):
    for name in names:
        src = SYSTEM / name
        if src.is_file():
            yield name, src
        elif src.is_dir():
            for f in sorted(src.rglob('*')):
                if f.is_file():
                    yield f.relative_to(SYSTEM).as_posix(), f


def outdated(deck):
    """Runtime files in the deck's copy that differ from this CLI's (empty when up to date or no copy)."""
    _, assets = _assets(deck)
    if not assets.is_dir():
        return []
    return [name for name, src in _files(RUNTIME) if (assets / name).is_file() and (assets / name).read_bytes() != src.read_bytes()
            or not (assets / name).exists()]


def stamp(assets):
    (Path(assets) / STAMP).write_text(__version__ + '\n', encoding='utf-8')


def migrate(deck, dry_run=False, tokens=False):
    deck, assets = _assets(deck)
    if not assets.is_dir():
        raise ValueError(f'{assets.name}이 없습니다. pptkit html init으로 만든 덱만 옮길 수 있습니다'
                         '(런타임 사본이 없는 덱은 CLI만 다시 설치하면 새 기능이 적용됩니다).')
    old = (assets / STAMP).read_text(encoding='utf-8').strip() if (assets / STAMP).exists() else '0.3.0 이전'
    replace, same, kept, added = [], 0, [], []
    for name, src in _files(RUNTIME + SPECIMENS + (DESIGN if tokens else [])):
        dst = assets / name
        if dst.exists() and dst.read_bytes() == src.read_bytes():
            same += 1
        else:
            replace.append((name, src, dst))
    for name, src in _files(DESIGN if not tokens else []):
        if (assets / name).exists() and (assets / name).read_bytes() != src.read_bytes():
            kept.append(name)
    for name, src in _files(ADD_ONLY):
        if not (assets / name).exists():
            added.append((name, src, assets / name))
    lines = [f'{assets.name} 런타임: {old} → {__version__}' + (' (미리 보기, 바꾸지 않음)' if dry_run else '')]
    if not replace and not added:
        lines.append('바꿀 파일이 없습니다. 이미 이 버전입니다.')
    for name, _, dst in replace:
        lines.append(f'  {"바꿈" if dst.exists() else "새로"}: {name}' + (f' ({WHY[name]})' if name in WHY else ''))
    for name, _, _ in added:
        lines.append(f'  추가: {name}')
    if kept:
        lines.append(f'  그대로 둠: {", ".join(kept)} (덱의 색·크기. 새 기본값으로 바꾸려면 --tokens)')
    if same:
        lines.append(f'  같음: {same}개')
    if dry_run:
        return '\n'.join(lines)
    backup = assets / '.pptkit-backup' / (old if (assets / STAMP).exists() else f'before-{__version__}')
    for name, src, dst in replace:
        if dst.exists():
            (backup / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst, backup / name)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    for name, src, dst in added:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    stamp(assets)
    if any(dst.exists() for _, _, dst in replace) and backup.exists():
        lines.append(f'예전 파일 → {backup.relative_to(deck.parent).as_posix()}/')
    lines.append(f'다음: pptkit html preview {deck.name} 로 줄바꿈·배치를 확인하고 pptkit html build {deck.name}')
    return '\n'.join(lines)
