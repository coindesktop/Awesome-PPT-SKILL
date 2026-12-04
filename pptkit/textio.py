"""Reading text people saved on Windows: UTF-8 (with or without BOM) first, then the Korean code page (cp949, what
Notepad and older Excel write as "ANSI"), so a deck.md or brief.yaml never turns into broken characters."""
from pathlib import Path


def read(path):
    raw = Path(path).read_bytes()
    for enc in ('utf-8-sig', 'cp949'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='replace')
