"""Check a .pptx's slide and chart XML against the ISO/IEC 29500 transitional schemas (dev tool).

    python scripts/validate_pptx.py deck.pptx [more.pptx ...]

PowerPoint refuses or "repairs" files whose XML breaks the schema (element order, a missing child, a value out of
range); LibreOffice is lenient, so a clean LibreOffice render proves little. The schemas ship with the repo's pptx skill.
Markup-compatibility blocks (mc:AlternateContent) are checked through their Fallback, as PowerPoint 2007 reads them.
"""
import re
import sys
import zipfile
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / '.claude' / 'skills' / 'pptx' / 'ooxml' / 'schemas' / 'ISO-IEC29500-4_2016'
MC = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
_CACHE = {}
# python-pptx's chart templates use negative axis ids (e.g. -2068027336); PowerPoint has always read them
KNOWN = re.compile(r"(axId|crossAx)', attribute 'val': '-\d+' is not a valid value of the atomic type 'xs:unsignedInt'")


def schema(name):
    if name not in _CACHE:
        _CACHE[name] = etree.XMLSchema(etree.parse(str(SCHEMAS / name)))
    return _CACHE[name]


def _fallback(root):
    """Replace each mc:AlternateContent by its Fallback children and drop mc:Ignorable extension attributes."""
    for alt in root.iter(f'{{{MC}}}AlternateContent'):
        parent = alt.getparent()
        fb = alt.find(f'{{{MC}}}Fallback')
        at = parent.index(alt)
        for child in (list(fb) if fb is not None else []):
            parent.insert(at, child)
            at += 1
        parent.remove(alt)
    root.attrib.pop(f'{{{MC}}}Ignorable', None)
    return root


def check(path):
    problems = []
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if re.fullmatch(r'ppt/slides/slide\d+\.xml', name):
                xsd = schema('pml.xsd')
            elif re.fullmatch(r'ppt/charts/chart\d+\.xml', name):
                xsd = schema('dml-chart.xsd')
            else:
                continue
            root = _fallback(etree.fromstring(z.read(name)))
            # extension lists hold other namespaces by design; the schema allows them but cannot load their types
            if not xsd.validate(root):
                for e in xsd.error_log:
                    if KNOWN.search(e.message):
                        continue
                    problems.append(f'{Path(path).name}:{name}:{e.line}: {e.message}')
    return problems


if __name__ == '__main__':
    found = [p for f in sys.argv[1:] for p in check(f)]
    print('\n'.join(found) or 'schema OK')
    sys.exit(1 if found else 0)
