"""South Korean public holidays 2024-2035 for calendars and schedules, from the `holidays` package (MIT).

    pip install holidays
    python scripts/build_holidays.py

Writes pptkit/kr_holidays.json: {"YYYY-MM-DD": [name, kind]} where kind is "" for fixed and lunar holidays and
substitutes, "election" for election days (future ones are statutory estimates) and "temporary" for 임시공휴일
(future ones cannot be known). Rebuild when the package learns new temporary holidays.
"""
import json
from pathlib import Path

import holidays

ROOT = Path(__file__).resolve().parents[1]


def main():
    kr = holidays.KR(years=range(2024, 2036), language='ko')
    out = {}
    for day, name in sorted(kr.items()):
        name = name.replace('신정연휴', '신정').replace('; ', '·')
        kind = 'election' if '선거' in name else 'temporary' if '임시' in name else ''
        out[day.isoformat()] = [name, kind]
    (ROOT / 'pptkit' / 'kr_holidays.json').write_text(
        json.dumps({'source': f'holidays {holidays.__version__} (MIT)', 'days': out}, ensure_ascii=False, indent=0),
        encoding='utf-8')
    print(f'{len(out)} holidays 2024-2035 (holidays {holidays.__version__})')


if __name__ == '__main__':
    main()
