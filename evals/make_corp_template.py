"""Builds evals/data/corp_template.pptx: a company template the way they usually arrive - the older 16:9 size
(10 x 5.625 in), a brand band and logo on the master, a cover layout with its own panel that hides the master art,
Korean layout names, company theme colours and a sample slide left in the file. Used by the template tests/evals."""
from pathlib import Path
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Inches, Pt

NAVY, ORANGE = "1F3A68", "F28C28"
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(10), Inches(5.625)
master = prs.slide_master


def shape(target, kind, x, y, w, h, color, name, text=None):
    s = target.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = RGBColor.from_string(color)
    s.line.fill.background()
    if text:
        s.text_frame.text = text
        run = s.text_frame.paragraphs[0].runs[0]
        run.font.size, run.font.bold = Pt(11), True
        run.font.color.rgb = RGBColor(255, 255, 255)
    return s


# python-pptx has no add_shape on masters/layouts; borrow the slide shape tree API through a slide, then move XML.
scratch = prs.slides.add_slide(prs.slide_layouts[6])
band = shape(scratch, MSO_SHAPE.RECTANGLE, 0, 0, 10, 0.12, NAVY, "Brand band")
logo = shape(scratch, MSO_SHAPE.ROUNDED_RECTANGLE, 8.55, 0.25, 1.2, 0.36, ORANGE, "Logo", "ACME")
foot = scratch.shapes.add_textbox(Inches(0.4), Inches(5.25), Inches(3), Inches(0.25))
foot.name = "Confidential"
foot.text_frame.text = "ACME Corp. Confidential"
foot.text_frame.paragraphs[0].runs[0].font.size = Pt(8)
panel = shape(scratch, MSO_SHAPE.RECTANGLE, 0, 0, 3.4, 5.625, NAVY, "Cover panel")
tree = master.shapes._spTree
for s in (band, logo, foot):
    tree.append(s._element)
names = {"Title Slide": "표지", "Title Only": "제목만", "Blank": "빈 화면", "Section Header": "간지"}
for layout in master.slide_layouts:
    layout.name = names.get(layout.name, layout.name)
cover = master.slide_layouts.get_by_name("표지")
cover._element.set("showMasterSp", "0")
cover.shapes._spTree.insert(2, panel._element)
prs.part.drop_rel(prs.slides._sldIdLst[0].rId)
prs.slides._sldIdLst.remove(prs.slides._sldIdLst[0])

theme = master.part.part_related_by(RT.THEME)
xml = theme.blob.decode("utf-8")
for slot, color in (("accent1", NAVY), ("accent2", ORANGE)):
    xml = re.sub(rf"(<a:{slot}>\s*<a:srgbClr val=\")[0-9A-Fa-f]{{6}}", rf"\g<1>{color}", xml)
xml = re.sub(r'(<a:minorFont>\s*<a:latin typeface=")[^"]*', r"\g<1>Pretendard", xml)
theme._blob = xml.encode("utf-8")

sample = prs.slides.add_slide(master.slide_layouts.get_by_name("제목만"))
sample.shapes.title.text = "예시 슬라이드 (지우고 쓰세요)"
out = Path(__file__).parent / "data" / "corp_template.pptx"
prs.save(out)
print(out)
