"""Korean OFL fonts pptkit can add to a deck on demand (Google Fonts repository, static TTF only).

    git clone --depth 1 --filter=blob:none --no-checkout --sparse https://github.com/google/fonts gf
    python scripts/build_font_catalog.py <folder with the TTFs listed below> $(git -C gf rev-parse HEAD)

Reads each file's own family name (name ID 1, what PowerPoint matches) and Korean name, and writes
pptkit/fonts_catalog.json with the pinned commit. Variable fonts (Noto Sans/Serif KR, Hahmlet) are left out: PowerPoint
handles their weights unevenly. Only Regular and Bold are taken, the pair PowerPoint's bold button switches between.
"""
import json
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = {  # key: (google/fonts folder, files, role, use)
    'gowun-batang': ('gowunbatang', ['GowunBatang-Regular', 'GowunBatang-Bold'], '명조', '편집형 제목·인용, 차분한 보고서 본문'),
    'nanum-myeongjo': ('nanummyeongjo', ['NanumMyeongjo-Regular', 'NanumMyeongjo-Bold'], '명조', '공공·인문 자료의 제목과 본문'),
    'song-myung': ('songmyung', ['SongMyung-Regular'], '명조 제목', '표지·간지의 큰 제목(본문 금지)'),
    'ibm-plex-sans-kr': ('ibmplexsanskr', ['IBMPlexSansKR-Regular', 'IBMPlexSansKR-Bold'], '고딕', '기술·제품 소개, 숫자와 영문이 많은 장표'),
    'gothic-a1': ('gothica1', ['GothicA1-Regular', 'GothicA1-Bold'], '고딕', '전략·지표 보고서의 본문'),
    'nanum-gothic': ('nanumgothic', ['NanumGothic-Regular', 'NanumGothic-Bold'], '고딕', '받는 쪽 PC에 이미 있을 가능성이 높은 무난한 본문'),
    'gowun-dodum': ('gowundodum', ['GowunDodum-Regular'], '부드러운 고딕', '안내문·교육 자료의 본문'),
    'black-han-sans': ('blackhansans', ['BlackHanSans-Regular'], '굵은 제목', '포스터형 표지, 큰 숫자(본문 금지)'),
    'do-hyeon': ('dohyeon', ['DoHyeon-Regular'], '제목', '행사·캠페인 장표의 제목'),
    'jua': ('jua', ['Jua-Regular'], '둥근 제목', '교육·아동·사내 행사의 친근한 제목'),
    'nanum-pen': ('nanumpenscript', ['NanumPenScript-Regular'], '손글씨', '메모·말풍선·강조 한마디(문장 하나까지)'),
    'gaegu': ('gaegu', ['Gaegu-Regular', 'Gaegu-Bold'], '손글씨', '교육 활동지·후기 인용'),
}


KO = {'gowun-batang': '고운바탕', 'gowun-dodum': '고운돋움', 'do-hyeon': '도현', 'jua': '주아', 'ibm-plex-sans-kr': 'IBM 플렉스 산스'}


def main(folder, commit):
    out = {'commit': commit, 'source': 'https://github.com/google/fonts (SIL Open Font License 1.1)', 'fonts': {}}
    for key, (path, files, role, use) in FONTS.items():
        names, weights = set(), {}
        for stem in files:
            t = TTFont(Path(folder) / f'{stem}.ttf', lazy=True)
            names.add(t['name'].getName(1, 3, 1, 0x409).toUnicode())
            ko = t['name'].getName(1, 3, 1, 0x412)
            weights[str(t['OS/2'].usWeightClass)] = f'ofl/{path}/{stem}.ttf'
        assert len(names) == 1, (key, names)
        out['fonts'][key] = {'family': names.pop(), 'ko': ko.toUnicode() if ko else KO.get(key, ''), 'role': role, 'use': use,
                             'files': weights, 'license': f'ofl/{path}/OFL.txt',
                             'mb': round(sum((Path(folder) / f'{s}.ttf').stat().st_size for s in files) / 1e6, 1)}
    target = ROOT / 'pptkit' / 'fonts_catalog.json'
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f"{len(out['fonts'])} fonts at {commit[:10]} -> {target.name}")


if __name__ == '__main__':
    main(*sys.argv[1:3])
