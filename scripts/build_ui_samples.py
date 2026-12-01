"""Sample app screens for device mockups (fictional service, clearly marked as such in the asset manifest).

    python scripts/build_ui_samples.py

Renders two HTML mock screens with the bundled Pretendard into pptkit/html_runtime/system/assets/:
ui-dashboard.png (1440x900, a web dashboard) and ui-mobile.png (390x844 at 2x, a mobile home screen).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT / 'pptkit' / 'html_runtime' / 'system'
FONT = f"""@font-face{{font-family:P;src:url('{(SYSTEM / 'fonts' / 'Pretendard-Regular.otf').as_uri()}')}}
@font-face{{font-family:P;font-weight:700;src:url('{(SYSTEM / 'fonts' / 'Pretendard-Bold.otf').as_uri()}')}}
*{{box-sizing:border-box;margin:0}} body{{font-family:P;color:#17202A;-webkit-font-smoothing:antialiased}}"""

LINE = [42, 45, 44, 49, 53, 51, 58, 61, 60, 66, 70, 74]
BARS = [62, 48, 35, 28, 18]


def spark(values, w, h, color, fill):
    lo, hi = min(values) * 0.9, max(values) * 1.05
    pts = [(i * w / (len(values) - 1), h - (v - lo) / (hi - lo) * h) for i, v in enumerate(values)]
    line = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}"><polygon points="0,{h} {line} {w},{h}" fill="{fill}"/>'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round"/></svg>')


DASHBOARD = f"""<!doctype html><meta charset="utf-8"><style>{FONT}
body{{width:1440px;height:900px;background:#F4F6F9;display:flex}}
nav{{width:232px;background:#14212D;color:#C8D1DA;padding:28px 20px}} nav b{{color:#fff;font-size:21px;display:block;margin-bottom:34px}}
nav div{{padding:12px 14px;border-radius:10px;font-size:16px;margin-bottom:4px}} nav .on{{background:#1F3A68;color:#fff;font-weight:700}}
main{{flex:1;padding:30px 36px}} h1{{font-size:28px}} .sub{{color:#6B7684;font-size:15px;margin-top:6px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-top:26px}}
.card{{background:#fff;border-radius:16px;padding:22px 24px;box-shadow:0 1px 2px rgba(16,24,40,.06)}}
.k{{color:#6B7684;font-size:15px}} .v{{font-size:34px;font-weight:700;margin-top:10px;letter-spacing:-1px}}
.up{{color:#0E9F6E;font-size:15px;font-weight:700;margin-top:6px}} .down{{color:#D64545;font-size:15px;font-weight:700;margin-top:6px}}
.row{{display:grid;grid-template-columns:1.6fr 1fr;gap:18px;margin-top:18px}} h2{{font-size:18px;margin-bottom:16px}}
.bar{{display:flex;align-items:center;gap:12px;margin:14px 0;font-size:15px}} .bar span{{width:64px;color:#4E5968}}
.bar i{{height:14px;border-radius:7px;background:#1F3A68;display:block}} .bar em{{font-style:normal;color:#4E5968}}
table{{width:100%;border-collapse:collapse;font-size:15px}} td,th{{padding:13px 8px;border-bottom:1px solid #EEF1F4;text-align:left}}
th{{color:#6B7684;font-weight:400}} .tag{{padding:4px 10px;border-radius:999px;font-size:13px;font-weight:700}}
</style><nav><b>● 가상 서비스</b><div class="on">대시보드</div><div>고객</div><div>주문</div><div>정산</div><div>보고서</div><div>설정</div></nav>
<main><h1>3분기 운영 현황</h1><div class="sub">2026.07.01 – 2026.09.30 · 견본용 가상 데이터</div>
<div class="kpis"><div class="card"><div class="k">매출</div><div class="v">319억 원</div><div class="up">▲ 11.8%</div></div>
<div class="card"><div class="k">활성 고객</div><div class="v">63.7만</div><div class="up">▲ 4.6%</div></div>
<div class="card"><div class="k">유료 전환율</div><div class="v">4.2%</div><div class="up">▲ 0.2%p</div></div>
<div class="card"><div class="k">이탈률</div><div class="v">4.4%</div><div class="down">▼ 0.2%p</div></div></div>
<div class="row"><div class="card"><h2>월별 매출 추이</h2>{spark(LINE, 690, 250, '#1F3A68', 'rgba(31,58,104,.10)')}</div>
<div class="card"><h2>채널별 비중</h2>""" + ''.join(
    f'<div class="bar"><span>{n}</span><i style="width:{v * 3.2:.0f}px;opacity:{1 - k * 0.14:.2f}"></i><em>{v}%</em></div>'
    for k, (n, v) in enumerate(zip(['온라인', '직영점', '대리점', '제휴', '기타'], [41, 24, 17, 11, 7]))) + """</div></div>
<div class="card" style="margin-top:18px"><h2>최근 주문</h2><table><tr><th>주문 번호</th><th>고객</th><th>상품</th><th>금액</th><th>상태</th></tr>
<tr><td>A-20931</td><td>한빛상사</td><td>구독 연간</td><td>1,200,000원</td><td><span class="tag" style="background:#E7F6EF;color:#0E7A55">완료</span></td></tr>
<tr><td>A-20930</td><td>누리학교</td><td>교육 패키지</td><td>480,000원</td><td><span class="tag" style="background:#FFF4E0;color:#A15C00">진행</span></td></tr>
</table></div></main>"""

MOBILE = f"""<!doctype html><meta charset="utf-8"><style>{FONT}
body{{width:390px;height:844px;background:#F4F6F9;padding:58px 20px 0}}
.top{{display:flex;justify-content:space-between;align-items:center}} .hello{{font-size:15px;color:#6B7684}} h1{{font-size:24px;margin-top:4px}}
.av{{width:40px;height:40px;border-radius:50%;background:#1F3A68;color:#fff;display:grid;place-items:center;font-weight:700}}
.hero{{margin-top:22px;background:#1F3A68;color:#fff;border-radius:22px;padding:22px}} .hero .k{{opacity:.75;font-size:14px}}
.hero .v{{font-size:34px;font-weight:700;margin-top:8px;letter-spacing:-1px}} .hero .up{{color:#9BE3C3;font-weight:700;font-size:14px;margin-top:4px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}}
.card{{background:#fff;border-radius:18px;padding:16px}} .card .k{{color:#6B7684;font-size:13px}} .card .v{{font-size:22px;font-weight:700;margin-top:6px}}
h2{{font-size:17px;margin:22px 0 10px}} .item{{background:#fff;border-radius:16px;padding:14px 16px;display:flex;align-items:center;gap:12px;margin-bottom:10px}}
.dot{{width:36px;height:36px;border-radius:12px;background:#EEF2F8;display:grid;place-items:center;color:#1F3A68;font-weight:700}}
.t{{font-size:15px;font-weight:700}} .s{{font-size:13px;color:#6B7684;margin-top:2px}} .amt{{margin-left:auto;font-weight:700;font-size:15px}}
.tab{{position:fixed;left:0;right:0;bottom:0;height:78px;background:#fff;display:flex;justify-content:space-around;padding-top:14px;
font-size:12px;color:#8B95A1;border-top:1px solid #EEF1F4}} .tab .on{{color:#1F3A68;font-weight:700}}
</style><div class="top"><div><div class="hello">안녕하세요, 김담당님</div><h1>오늘의 현황</h1></div><div class="av">김</div></div>
<div class="hero"><div class="k">이번 달 매출 · 가상 데이터</div><div class="v">106.4억 원</div><div class="up">▲ 지난달보다 3.2%</div>
{spark(LINE, 306, 64, '#FFFFFF', 'rgba(255,255,255,.12)')}</div>
<div class="grid"><div class="card"><div class="k">신규 고객</div><div class="v">1,284</div></div><div class="card"><div class="k">처리 대기</div><div class="v">37건</div></div></div>
<h2>최근 활동</h2>
<div class="item"><div class="dot">결</div><div><div class="t">한빛상사 결제 완료</div><div class="s">구독 연간 · 10분 전</div></div><div class="amt">120만</div></div>
<div class="item"><div class="dot">문</div><div><div class="t">누리학교 문의 접수</div><div class="s">교육 패키지 · 1시간 전</div></div><div class="amt">48만</div></div>
<div class="item"><div class="dot">갱</div><div><div class="t">다온물산 계약 갱신</div><div class="s">솔루션 · 어제</div></div><div class="amt">310만</div></div>
<div class="tab"><div class="on">홈</div><div>고객</div><div>주문</div><div>알림</div><div>내 정보</div></div>"""


def main():
    from playwright.sync_api import sync_playwright
    out = SYSTEM / 'assets'
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, page_html, size, scale in (('ui-dashboard.png', DASHBOARD, (1440, 900), 1), ('ui-mobile.png', MOBILE, (390, 844), 2)):
            page = browser.new_page(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=scale)
            src = out / f'.{name}.html'  # a file page may load the local Pretendard; set_content may not
            src.write_text(page_html, encoding='utf-8')
            page.goto(src.as_uri())
            page.evaluate('async () => { await document.fonts.ready; }')
            src.unlink()
            page.screenshot(path=str(out / name))
            print(name, (out / name).stat().st_size // 1024, 'KB')
        browser.close()


if __name__ == '__main__':
    main()
