"""`pptkit html shot <url>`: a live page as the picture a device frame needs, at phone or desktop size.

The phone shot is 390x844 at 2x (what `pptkit html device phone --screen` expects), the desktop one 1440x900. A
cookie or analytics banner is declined before the shot (the button that keeps only what is needed), so it does not
cover the screen in the slide; --dismiss names another button. Only capture pages you may show: your own work, or
with the owner's leave. Nothing is sent anywhere but the page itself.
"""
import re
from pathlib import Path
from urllib.parse import urlparse

DEVICES = {'phone': ({'width': 390, 'height': 844}, 2), 'desktop': ({'width': 1440, 'height': 900}, 1)}
DECLINE = ('필수만 사용', '필수 항목만', '필수만', '모두 거부', '거부', '거절', '동의 안 함', 'Reject all', 'Reject',
           'Decline', 'Only necessary', 'Necessary only', 'Deny')


def _name(url):
    u = urlparse(url)
    base = re.sub(r'^www\.', '', u.netloc.split(':')[0]).split('.')[0]
    path = re.sub(r'[^0-9A-Za-z가-힣]+', '-', u.path).strip('-')
    return f'{base}-{path}' if path else base


def _decline(page, extra):
    for label in tuple(extra) + DECLINE:
        button = page.get_by_role('button', name=label, exact=False).first
        try:
            if button.count() and button.is_visible():
                button.click(timeout=2000)
                page.wait_for_timeout(500)
                return label
        except Exception:
            continue
    return None


def shot(url, out='shots', device='both', name=None, dismiss=(), full=False, wait=1.2):
    if not re.match(r'https?://', url):
        raise ValueError('주소는 https://로 시작합니다(예: https://example.com).')
    from .html_deck import _playwright
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    stem = name or _name(url)
    kinds = ['phone', 'desktop'] if device == 'both' else [device]
    lines = []
    with _playwright()() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as exc:
            raise RuntimeError('Chromium 실행 실패. pptkit html setup을 실행하세요. ' + str(exc)[:200]) from exc
        try:
            for kind in kinds:
                viewport, scale = DEVICES[kind]
                page = browser.new_page(viewport=viewport, device_scale_factor=scale, locale='ko-KR')
                try:
                    response = page.goto(url, wait_until='networkidle', timeout=45000)
                except Exception as exc:
                    raise RuntimeError(f'{url}을 열지 못했습니다: {str(exc).splitlines()[0][:160]}') from exc
                page.evaluate('async () => { await document.fonts.ready; }')
                page.wait_for_timeout(int(wait * 1000))
                declined = _decline(page, dismiss)
                path = out / f'{stem}-{kind}.png'
                page.screenshot(path=str(path), full_page=full)
                status = response.status if response else '?'
                note = f' · 배너 닫음("{declined}")' if declined else ''
                moved = f' · 주소 바뀜 → {page.url}' if page.url.rstrip('/') != url.rstrip('/') else ''
                lines.append(f'{path.as_posix()}  ({viewport["width"]}x{viewport["height"]}, {scale}배, HTTP {status}{note}{moved})')
                if status != '?' and int(status) >= 400:
                    lines.append(f'  ⚠ HTTP {status}: 오류 화면일 수 있습니다. 이미지를 열어 확인하세요.')
                page.close()
        finally:
            browser.close()
    lines.append('다음: 휴대폰 화면은 pptkit html device phone --left 900 --top 92 --size 560 --screen '
                 f'{(out / (stem + "-phone.png")).as_posix()}, 데스크톱은 device laptop|browser --screen …-desktop.png')
    lines.append('본인 작업이나 허락받은 화면만 씁니다. 개인정보·고객 정보가 보이면 가리거나 다시 찍으세요.')
    return '\n'.join(lines)
