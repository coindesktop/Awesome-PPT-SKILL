"""`pptkit doctor`: is this PC ready to make and check decks, and is the installed Claude skill the one this pptkit ships?

Each line says what was checked; a line that needs work ends with the command that fixes it. Nothing is installed or
changed here: the fixes are separate commands the user (or Claude) runs.
"""
import hashlib
import shutil
import sys
from pathlib import Path

from . import __version__

STAMP = '.pptkit-version'
DEFAULT_DEST = Path.home() / '.claude' / 'skills' / 'ppt'


def skill_source():
    src = Path(__file__).with_name('skill')
    if not src.exists():  # running from a source checkout
        src = Path(__file__).resolve().parents[1] / '.claude' / 'skills' / 'ppt'
    return src


def install_skill(dest):
    """Copy the skill and stamp the copy with this pptkit's version, so doctor can tell an old copy from this one."""
    dest = Path(dest)
    shutil.copytree(skill_source(), dest, dirs_exist_ok=True)
    (dest / STAMP).write_text(__version__ + '\n', encoding='utf-8')
    return f'skill {__version__} -> {dest}'


def _files(root):
    return {p.relative_to(root).as_posix(): hashlib.sha1(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file() and p.name != STAMP and '__pycache__' not in p.parts}


def _skill(dest):
    dest = Path(dest)
    if not (dest / 'SKILL.md').is_file():
        return False, f'Claude 스킬이 설치되지 않았습니다({dest}) → pptkit install-skill'
    stamp = (dest / STAMP).read_text(encoding='utf-8').strip() if (dest / STAMP).is_file() else None
    src, got = _files(skill_source()), _files(dest)
    stale = sorted(k for k, v in src.items() if got.get(k) != v)
    label = f'{stamp}판' if stamp else '버전 표시 없음'
    if not stale:
        return True, f'Claude 스킬: 이 pptkit({__version__})과 같습니다({dest})'
    shown = ', '.join(stale[:3]) + (f' 외 {len(stale) - 3}개' if len(stale) > 3 else '')
    return False, (f'Claude 스킬이 이 pptkit({__version__})과 다릅니다({label}, 다른 파일 {len(stale)}개: {shown})'
                   ' → pptkit install-skill')


def _browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False, ('HTML 변환 의존성이 없습니다 → uv tool install --force '
                       '"pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL" 후 pptkit html setup')
    try:
        with sync_playwright() as p:
            path = Path(p.chromium.executable_path)
    except Exception as exc:  # the driver itself would not start
        return False, f'Playwright를 시작하지 못했습니다({str(exc)[:120]}) → pptkit html setup'
    if not path.exists():
        return False, 'Chromium이 없습니다 → pptkit html setup'
    return True, 'Chromium: 있습니다(HTML 미리보기·측정·변환)'


def _powerpoint():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r'PowerPoint.Application\CurVer'):
            return True
    except OSError:
        return False


def _renderer():
    if sys.platform == 'win32':
        if _powerpoint():
            return True, 'PowerPoint: 있습니다(pptkit html render·qa --com이 실제 PowerPoint로 확인)'
        return False, ('PowerPoint를 찾지 못했습니다 → PPT 시각 검수를 할 수 없습니다. '
                       'Microsoft PowerPoint를 설치하거나 LibreOffice가 있는 PC에서 render를 실행하세요.')
    if shutil.which('soffice'):
        return True, 'LibreOffice: 있습니다(pptkit html render. 줄바꿈은 PowerPoint와 조금 다를 수 있습니다)'
    hint = ('brew install --cask libreoffice' if sys.platform == 'darwin'
            else 'sudo apt install libreoffice-impress')
    return False, f'LibreOffice(soffice)가 없습니다 → PPT 시각 검수를 할 수 없습니다. {hint}'


def _fonts():
    from . import html_fonts
    names = html_fonts.installed()
    families = sorted({p.stem.split('-')[0] for p in html_fonts.bundled()})
    if names is None:
        return None, f'글꼴: {", ".join(families)} 설치 여부를 이 PC에서 확인하지 못했습니다'
    lost = html_fonts.missing(families, names)
    if lost:
        return False, f'글꼴 없음: {", ".join(lost)} → pptkit html fonts --install (동봉된 OFL 글꼴, 관리자 권한 불필요)'
    return True, f'글꼴: {", ".join(families)} 있습니다'


def _profile():
    from .persona import home, load_profile
    from .html_theme import saved
    prof = load_profile()
    keys = [k for k in prof if k != 'theme']
    brand = saved()
    parts = [f'저장된 선호 {len(keys)}개' if keys else '저장된 선호 없음']
    parts.append(f'브랜드 {brand[1]}' if brand else '브랜드 없음(새 덱은 Studio 색)')
    return None, f'프로필: {", ".join(parts)} ({home()}) · 보기: pptkit profile'


def report(dest=None):
    """(text, ok): ok is False when something the skill needs is missing."""
    v = sys.version_info
    checks = [(v >= (3, 10), f'pptkit {__version__} · Python {v.major}.{v.minor}.{v.micro}'
               + ('' if v >= (3, 10) else ' → Python 3.10 이상이 필요합니다'))]
    for fn in (lambda: _skill(dest or DEFAULT_DEST), _browser, _renderer, _fonts, _profile):
        try:
            checks.append(fn())
        except Exception as exc:  # one broken check must not hide the others
            checks.append((False, f'점검 실패: {type(exc).__name__}: {str(exc)[:160]}'))
    mark = {True: '  ✓ ', False: '  ✗ ', None: '  · '}
    lines = ['pptkit doctor'] + [mark[ok] + text for ok, text in checks]
    bad = sum(ok is False for ok, _ in checks)
    lines.append(f'고칠 것 {bad}개: ✗ 줄의 → 뒤 명령을 실행하세요.' if bad else '모두 준비됐습니다.')
    return '\n'.join(lines), bad == 0
