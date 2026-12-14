"""One folder (and a zip) to send before a talk: `pptkit html pack deck.html [-o 폴더] [--minutes 25] [--no-zip]`.

The deck usually runs on someone else's laptop. What has to reach it: the .pptx (built again when the HTML is newer),
a PDF that shows the same thing even without the fonts, the speaker script, the font files the slides use (with their
licence), the video files (a PDF does not play them), and a 읽어보기.txt that says how to open it and what was checked.
The checks: fonts the slides ask for that are not in the folder, a deck over 100MB, links that need the internet,
animations a PDF will not show, slides without notes, and the talk's length against --minutes.
"""
import re
import shutil
import zipfile
from pathlib import Path

LIMIT_MB = 100
SYSTEM = {'segoeuisymbol', 'segoeuiemoji', 'segoeui', 'malgungothic', '맑은고딕', 'arial', 'calibri', 'calibrilight',
          'cambriamath', 'timesnewroman', 'consolas', 'gulim', '굴림', 'batang', '바탕', 'dotum', '돋움', 'wingdings', 'symbol'}  # every Windows PC has these


def _key(name):
    return re.sub(r'[^0-9a-z가-힣]', '', str(name).lower())


def _font_files(families, deck):
    """(files to copy, families with no file here): bundled Pretendard, fonts added to the deck, anything matching."""
    from .html_fonts import bundled
    files = bundled(deck) if deck else bundled()
    picked, missing = [], []
    for fam in families:
        if _key(fam) in SYSTEM:
            continue
        hits = [f for f in files if _key(f.stem.split('-')[0]) == _key(fam) or _key(f.stem).startswith(_key(fam))]
        if hits:
            picked += hits
        else:
            missing.append(fam)
    licences = []
    for f in picked:
        for lic in f.parent.glob('OFL*'):
            if lic not in licences:
                licences.append(lic)
    return sorted(set(picked)) + licences, missing


def _links(pptx):
    with zipfile.ZipFile(pptx) as z:
        found = set()
        for n in z.namelist():
            if n.startswith('ppt/slides/_rels/'):
                found |= set(re.findall(r'Target="(https?://[^"]+)"[^>]*TargetMode="External"', z.read(n).decode('utf-8', 'ignore')))
                found |= set(re.findall(r'TargetMode="External"[^>]*Target="(https?://[^"]+)"', z.read(n).decode('utf-8', 'ignore')))
        motion = sum('<p:timing' in z.read(n).decode('utf-8', 'ignore') for n in z.namelist()
                     if re.match(r'ppt/slides/slide\d+\.xml$', n))
    return sorted(found), motion


def pack(source, out=None, minutes=None, make_zip=True, pdf=True):
    from .html_deck import _deck_fonts
    from .html_script import script, slides_of
    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(source)
    html = source if source.suffix.lower() == '.html' else None
    pptx = source if source.suffix.lower() == '.pptx' else source.with_suffix('.pptx')
    folder = Path(out) if out else source.with_name(source.stem + '_전달')
    if folder.exists() and any(folder.iterdir()):
        raise ValueError(f'{folder}에 이미 파일이 있습니다. 다른 이름을 -o로 주거나 지운 뒤 다시 실행하세요.')
    folder.mkdir(parents=True, exist_ok=True)
    lines, checks = [], []
    if html and (not pptx.is_file() or pptx.stat().st_mtime < html.stat().st_mtime):
        from types import SimpleNamespace
        from .html_deck import run
        run(SimpleNamespace(html_action='build', input=str(html), out=str(pptx), template=None, force=False, no_motion=False))
        lines.append(f'{pptx.name}: HTML이 더 새것이라 다시 만들었습니다')
    shutil.copy2(pptx, folder / pptx.name)
    size = pptx.stat().st_size / 1e6
    if size > LIMIT_MB:
        checks.append(f'PPT가 {size:.0f}MB입니다. 메일·메신저로 안 갈 수 있으니 클라우드 링크로 보내거나 영상을 줄이세요'
                      ' (ffmpeg -i 영상.mp4 -crf 28 작은영상.mp4).')
    if pdf:
        try:
            from .html_deck import render_pptx
            render_pptx(folder / pptx.name, folder / '.preview', None, folder / (pptx.stem + '.pdf'))
            shutil.rmtree(folder / '.preview', ignore_errors=True)
        except Exception as exc:  # no PowerPoint or LibreOffice here
            checks.append(f'PDF를 만들지 못했습니다({str(exc)[:60]}). PowerPoint가 있는 PC에서 pptkit html render {pptx.name} --pdf')
    deck_slides = slides_of(html or pptx)
    script(html or pptx, folder / '발표대본.md', minutes)
    fams = _deck_fonts(pptx)
    files, missing = _font_files(fams, html)
    if files:
        (folder / '글꼴').mkdir(exist_ok=True)
        for f in files:
            shutil.copy2(f, folder / '글꼴' / f.name)
    if missing:
        checks.append(f'장표가 쓰는 글꼴 중 이 묶음에 없는 것: {", ".join(missing)}. 그 PC에 설치돼 있는지 확인하세요(없으면 PDF로 발표).')
    videos = []
    if html:
        for src in re.findall(r'<video\b[^>]*\bsrc="([^"]+)"', html.read_text(encoding='utf-8')):
            f = (html.parent / src).resolve()
            if f.is_file():
                (folder / '영상').mkdir(exist_ok=True)
                shutil.copy2(f, folder / '영상' / f.name)
                videos.append(f.name)
    links, motion = _links(pptx)
    if links:
        checks.append(f'인터넷이 있어야 열리는 링크 {len(links)}개: {", ".join(links[:3])}{" 외" if len(links) > 3 else ""}. 발표장 인터넷을 확인하세요.')
    if motion:
        checks.append(f'애니메이션이 있는 장 {motion}장: PDF에는 나오지 않습니다(마지막 모습만). 멈춘 판이 필요하면 pptkit html still.')
    silent = [n for n, (_, notes, video) in enumerate(deck_slides, 1) if not notes.strip() and not video]
    if silent:
        checks.append(f'노트가 없는 장: {", ".join(f"S{n}" for n in silent[:8])}{" 외" if len(silent) > 8 else ""}.')
    from .html_script import summary, clock
    total, _, _ = summary(deck_slides)
    if minutes and abs(total - float(minutes) * 60) > max(60, float(minutes) * 6):
        checks.append(f'말하는 시간 약 {clock(total)} · 주어진 {minutes}분과 {clock(abs(total - float(minutes) * 60))} 차이.')
    readme = [f'{pptx.stem} 발표 자료', '',
              f'- {pptx.name}: 발표 파일({len(deck_slides)}장, {size:.1f}MB). PowerPoint로 엽니다.']
    if (folder / (pptx.stem + '.pdf')).is_file():
        readme.append(f'- {pptx.stem}.pdf: 글꼴이 없거나 PowerPoint가 없을 때 쓰는 판(모양 고정, 영상·애니메이션 없음).')
    readme.append(f'- 발표대본.md: 장별 발표 노트와 시간(약 {clock(total)}).')
    if files:
        readme.append('- 글꼴: PPT를 열기 전에 .otf/.ttf 파일을 두 번 눌러 [설치]합니다. 설치하지 않으면 줄바꿈이 달라질 수 있습니다.')
    if videos:
        readme.append(f'- 영상: PPT 안에도 들어 있습니다. PDF로 발표하면 이 파일({", ".join(videos)})을 따로 엽니다.')
    readme += ['', '점검 결과:'] + ([f'- {c}' for c in checks] or ['- 따로 확인할 것이 없습니다.'])
    readme += ['', '만든 도구: pptkit html pack']
    (folder / '읽어보기.txt').write_text('\r\n'.join(readme) + '\r\n', encoding='utf-8-sig')  # Notepad on Windows reads it
    zipped = None
    if make_zip:
        zipped = folder.with_suffix('.zip')
        with zipfile.ZipFile(zipped, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in sorted(folder.rglob('*')):
                if f.is_file():
                    z.write(f, Path(folder.name) / f.relative_to(folder))
    lines.append(f'전달 묶음 → {folder}' + (f' (압축 {zipped.name}, {zipped.stat().st_size / 1e6:.1f}MB)' if zipped else ''))
    lines.append('  ' + ' · '.join(sorted(p.name for p in folder.iterdir())))
    lines += [f'점검: {c}' for c in checks] or ['점검: 따로 확인할 것이 없습니다.']
    return '\n'.join(lines)
