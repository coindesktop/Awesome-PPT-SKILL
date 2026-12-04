"""Fonts on the PC that opens the deck.

The browser lays a deck out with the bundled Pretendard, so PowerPoint must have the same font or lines break
differently. `fc-list` only exists on Linux; on Windows the font registry and font folders tell what is installed.
`pptkit html fonts --install` copies the bundled OFL fonts into the user's own font folder (no administrator rights:
Windows 10 1809+ per-user fonts, ~/Library/Fonts, ~/.local/share/fonts).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

BUNDLED = Path(__file__).parent / 'html_runtime' / 'system' / 'fonts'
REG = r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts'
LOCAL_NAMES = {'맑은 고딕': 'malgun gothic', '나눔고딕': 'nanumgothic', '나눔명조': 'nanummyeongjo', '굴림': 'gulim',
               '돋움': 'dotum', '바탕': 'batang', '궁서': 'gungsuh'}  # PowerPoint writes these; the registry has English


def _key(name):
    name = str(name).strip().lower()
    return LOCAL_NAMES.get(name, name).replace(' ', '').replace('-', '')


def _user_dir():
    if sys.platform == 'win32':
        return Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local')) / 'Microsoft' / 'Windows' / 'Fonts'
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Fonts'
    return Path.home() / '.local' / 'share' / 'fonts'


def installed():
    """Normalised names of the fonts on this PC (registry entries, file names, families), or None if unknown."""
    names = set()
    if sys.platform == 'win32':
        try:
            import winreg
            for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                try:
                    with winreg.OpenKey(root, REG) as key:
                        i = 0
                        while True:
                            try:
                                name, value, _ = winreg.EnumValue(key, i)
                            except OSError:
                                break
                            names |= {_key(name.split(' (')[0]), _key(Path(str(value)).stem)}
                            i += 1
                except OSError:
                    pass
        except ImportError:
            pass
        folders = [Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts', _user_dir()]
    elif shutil.which('fc-list'):
        out = subprocess.run(['fc-list', ':', 'family'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
        names |= {_key(f) for line in out.splitlines() for f in line.split(',') if f.strip()}
        folders = [_user_dir()]
    elif sys.platform == 'darwin':
        folders = [Path('/System/Library/Fonts'), Path('/Library/Fonts'), _user_dir()]
    else:
        return None
    for folder in folders:
        if folder.is_dir():
            names |= {_key(p.stem) for p in folder.iterdir() if p.suffix.lower() in ('.ttf', '.otf', '.ttc')}
    return names


def missing(families, names=None):
    """The families PowerPoint would not find here ([] when this PC cannot be checked). The Windows fonts that emoji,
    한자 and symbols are given (pptkit.glyphs) are not counted: every Windows PC has them, and pptkit cannot ship them."""
    from .glyphs import FALLBACKS
    names = installed() if names is None else names
    if names is None:
        return []
    return [f for f in families if f not in FALLBACKS and not any(n.startswith(_key(f)) for n in names)]


def bundled(deck=None):
    """Font files that ship with the deck (<name>.assets/fonts) or with pptkit."""
    dirs = [Path(deck).with_name(Path(deck).stem + '.assets') / 'fonts'] if deck else []
    files = {}
    for d in dirs + [BUNDLED]:
        if d.is_dir():
            for p in sorted(d.iterdir()):
                if p.suffix.lower() in ('.ttf', '.otf'):
                    files.setdefault(p.name, p)
    return list(files.values())


def install(deck=None):
    """Copy the bundled fonts into this user's font folder and, on Windows, register them for this user."""
    target = _user_dir()
    target.mkdir(parents=True, exist_ok=True)
    done = []
    for src in bundled(deck):
        dst = target / src.name
        if not dst.exists():
            shutil.copy2(src, dst)
        if sys.platform == 'win32':
            import winreg
            face = src.stem.replace('-', ' ') + (' (OpenType)' if src.suffix.lower() == '.otf' else ' (TrueType)')
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG) as key:
                winreg.SetValueEx(key, face, 0, winreg.REG_SZ, str(dst))
        done.append(src.name)
    if sys.platform.startswith('linux') and shutil.which('fc-cache'):
        subprocess.run(['fc-cache', '-f', str(target)], capture_output=True)
    return (f'글꼴 {len(done)}개 설치 → {target}\n' + ''.join(f'  {n}\n' for n in done)
            + '열려 있는 PowerPoint는 다시 시작해야 새 글꼴을 씁니다.')


def status(source):
    """One line for a built deck: are the fonts it uses on this PC?"""
    from .html_deck import _deck_fonts
    families = _deck_fonts(source)
    names = installed()
    if names is None:
        return f'글꼴: {", ".join(families)} (이 PC의 설치 여부는 확인하지 못했습니다)'
    lost = missing(families, names)
    if not lost:
        return f'글꼴: {", ".join(families)} 모두 이 PC에 있습니다.'
    return (f'글꼴 없음: {", ".join(lost)} → 이 PC의 PowerPoint는 다른 글꼴로 그려 줄바꿈이 달라집니다. '
            f'pptkit html fonts --install로 설치하세요(동봉된 OFL 글꼴, 관리자 권한 불필요).')


def report(source=None, do_install=False, add_names=None, show=False, deck=None):
    if show:
        return listing()
    if add_names:
        if not deck:
            raise ValueError('--add는 --deck deck.html과 함께 씁니다(글꼴을 덱 옆에 둡니다).')
        return add(add_names, deck)
    if do_install:
        return install(deck or (source if source and str(source).endswith('.html') else None))
    if source and str(source).endswith('.pptx'):
        return status(source)
    names = installed()
    lines = ['동봉 글꼴:']
    for p in bundled(source):
        state = '' if names is None else (' (설치됨)' if not missing([p.stem.split('-')[0]], names) else ' (없음)')
        lines.append(f'  {p.name}{state}')
    if names is None:
        lines.append('이 PC의 설치 여부는 확인하지 못했습니다.')
    lines.append('설치: pptkit html fonts --install / 빌드한 덱 점검: pptkit html fonts deck.pptx')
    return '\n'.join(lines)


# ---------- more Korean fonts, added to a deck on demand (Google Fonts, OFL) ----------

def catalog():
    import json
    return json.loads((Path(__file__).parent / 'fonts_catalog.json').read_text(encoding='utf-8'))


def find(name):
    key = _key(name)
    for k, f in catalog()['fonts'].items():
        if key in (_key(k), _key(f['family']), _key(f['ko'])):
            return k
    return None


def listing():
    lines = ['추가할 수 있는 한글 글꼴(SIL OFL, 쓸 때 내려받음):']
    for k, f in catalog()['fonts'].items():
        weights = '·'.join({'400': '보통', '700': '굵게'}.get(w, w) for w in f['files'])
        lines.append(f"  {f['ko'] or f['family']} ({f['family']}, {k}) · {f['role']} · {weights} · {f['mb']}MB · {f['use']}")
    lines.append('덱에 넣기: pptkit html fonts --add 고운바탕 --deck deck.html (본문은 Pretendard 그대로 두고 제목만 바꾸는 것이 안전)')
    return '\n'.join(lines)


def _download(path, commit):
    from urllib.request import Request, urlopen
    last = None
    for url in (f'https://raw.githubusercontent.com/google/fonts/{commit}/{path}',
                f'https://cdn.jsdelivr.net/gh/google/fonts@{commit}/{path}'):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'pptkit'}), timeout=120) as r:
                return r.read()
        except OSError as exc:
            last = exc
    raise RuntimeError(f'{path}을 내려받지 못했습니다({last}). 인터넷 연결을 확인하세요.')


def add(names, deck):
    """Download the fonts next to the deck (<name>.assets/fonts, else fonts/), with their licences, and write
    fonts.css with one @font-face per weight. `pptkit html fonts --install --deck` then installs them on this PC."""
    data = catalog()
    deck = Path(deck)
    assets = deck.with_name(deck.stem + '.assets')
    folder = (assets if assets.is_dir() else deck.parent) / 'fonts'
    folder.mkdir(parents=True, exist_ok=True)
    css = folder / 'fonts.css'
    rules = css.read_text(encoding='utf-8') if css.exists() else '/* pptkit html fonts --add: Korean OFL fonts */\n'
    added, unknown = [], []
    for name in names:
        key = find(name)
        if not key:
            unknown.append(name)
            continue
        f = data['fonts'][key]
        for weight, path in f['files'].items():
            target = folder / Path(path).name
            if not target.exists():
                body = _download(path, data['commit'])
                if body[:4] not in (b'\x00\x01\x00\x00', b'true', b'OTTO'):
                    raise RuntimeError(f'{target.name}이 글꼴 파일이 아닙니다.')
                target.write_bytes(body)
            rule = (f"@font-face{{font-family:'{f['family']}';src:url('./{target.name}') format('truetype');"
                    f"font-style:normal;font-weight:{weight};font-display:block}}")
            if rule not in rules:
                rules += rule + '\n'
        licence = folder / f'OFL-{key}.txt'
        if not licence.exists():
            licence.write_bytes(_download(f['license'], data['commit']))
        added.append(f)
    css.write_text(rules, encoding='utf-8')
    rel = css.relative_to(deck.parent).as_posix()
    lines = [f"{f['ko'] or f['family']}: font-family:'{f['family']}'" for f in added]
    if added:
        lines += [f'HTML <head>에 추가: <link rel="stylesheet" href="{rel}">',
                  "제목에만 쓰려면 예: h1,h2,.title,.cover{font-family:'" + added[0]['family'] + "',var(--font)}",
                  '이 PC에 설치: pptkit html fonts --install --deck ' + deck.name + ' (PPT를 여는 PC마다 필요)']
    if unknown:
        lines.append(f"찾지 못함: {', '.join(unknown)} (pptkit html fonts --list)")
    return '\n'.join(lines)
