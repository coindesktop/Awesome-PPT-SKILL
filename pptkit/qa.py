"""Geometry + text-fit checks that print failures only. No rendering, no images.
On Windows with PowerPoint, check_com() replaces the text-fit estimate with PowerPoint's own measurement."""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

from .render import bulleted, extent, text_height, text_width

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


_FONTS = {}


def _font_file(family, bold):
    """A font file for exact widths: the bundled Studio fonts first, then whatever fontconfig resolves."""
    key = (family, bold)
    if key not in _FONTS:
        here = Path(__file__).parent / "html_runtime" / "system" / "fonts"
        bundled = here / f"{family}-{'Bold' if bold else 'Regular'}.otf"
        path = bundled if bundled.is_file() else None
        if path is None and shutil.which("fc-match"):
            out = subprocess.run(["fc-match", "-f", "%{family}\n%{file}", f"{family}:weight={200 if bold else 80}"],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.split("\n")
            if len(out) == 2 and family.lower() in out[0].lower():  # only the font asked for, not a substitute
                path = Path(out[1])
        _FONTS[key] = path
    return _FONTS[key]


def _width(text, pt, family, bold):
    path = _font_file(family, bold) if family else None
    if path:
        try:
            from PIL import ImageFont
            return ImageFont.truetype(str(path), 200).getlength(text) * pt / 200 / 72
        except Exception:
            pass
    return text_width(text, pt)


def _measured(s, w):
    """Height (in) for text whose runs differ in size, whose lines have a fixed point spacing, or that does not
    wrap (HTML-built decks). Each run is measured at its own size; explicit <a:br/> breaks are honoured."""
    tf = s.text_frame
    wrap = tf.word_wrap is not False
    # no extra slack: these boxes were laid out by a browser already, so the estimate only has to catch real growth
    usable = max(w - _in((tf.margin_left or 0) + (tf.margin_right or 0)) - (0.22 if bulleted(s) else 0), 0.1)
    total = 0.0
    for p in tf.paragraphs:
        if not p.text.strip():
            continue
        sizes = [r.font.size.pt for r in p.runs if r.font.size] or [18]
        ls = p.line_spacing
        line_h = ls.pt / 72 if hasattr(ls, "pt") else max(sizes) * (ls or 1.2) / 72
        widths, cur = [], 0.0
        for el in p._p:
            if el.tag == A + "br":
                widths.append(cur)
                cur = 0.0
            elif el.tag == A + "r":
                rpr = el.find(A + "rPr")
                pt = int(rpr.get("sz")) / 100 if rpr is not None and rpr.get("sz") else max(sizes)
                face = rpr.find(A + "ea") if rpr is not None else None
                face = face if face is not None else (rpr.find(A + "latin") if rpr is not None else None)
                cur += _width(el.findtext(A + "t") or "", pt, face.get("typeface") if face is not None else None,
                              rpr is not None and rpr.get("b") == "1")
        widths.append(cur)
        lines = sum(max(1, -(-wd // usable)) if wrap else 1 for wd in widths)
        sa = p.space_after
        total += lines * line_h + (sa.pt / 72 if sa is not None else 0)
    return total + _in((tf.margin_top or 0) + (tf.margin_bottom or 0))

PLACEHOLDER = re.compile(r"lorem|ipsum|\bTODO\b|\[insert|x{3,}|클릭하여", re.I)


def _in(v):
    return Emu(v).inches


def check(path, slides=None) -> list[str]:
    prs = Presentation(path)
    sw, sh = _in(prs.slide_width), _in(prs.slide_height)
    issues = []
    for n, slide in enumerate(prs.slides, start=1):
        if slides and n not in slides:
            continue
        boxes = []
        for s in slide.shapes:
            if s.width is None:
                continue
            x, y, w, h = _in(s.left), _in(s.top), _in(s.width), _in(s.height)
            label = (s.text_frame.text.strip()[:14] if s.has_text_frame else s.shape_type and str(s.name))
            if s.rotation == 0 and (x < -0.01 or y < -0.01 or x + w > sw + 0.01 or y + h > sh + 0.01):
                issues.append(f"S{n} off-slide '{label}'")
            if not s.has_text_frame:
                continue
            txt = s.text_frame.text
            if s.is_placeholder and not txt.strip():
                issues.append(f"S{n} empty placeholder '{s.name}'")
            if PLACEHOLDER.search(txt):
                issues.append(f"S{n} placeholder text '{label}'")
            paras = [p.text for p in s.text_frame.paragraphs if p.text.strip()]
            sizes = [r.font.size.pt for p in s.text_frame.paragraphs for r in p.runs if r.font.size]
            if paras and s.rotation == 0:
                boxes.append((x, y, w, h, label))
                if not sizes:  # inherited size is unknown here; guessing produces false alarms
                    continue
                tf = s.text_frame
                sa = tf.paragraphs[0].space_after
                exact = (len(set(sizes)) > 1 or tf.word_wrap is False
                         or any(hasattr(p.line_spacing, "pt") for p in tf.paragraphs))
                need = _measured(s, w) if exact else text_height(
                    paras, w - (0.22 if bulleted(s) else 0), max(sizes), gap_pt=sa.pt if sa is not None else 4,
                    pad=_in((tf.margin_top or 0) + (tf.margin_bottom or 0)))
                if need > h + 0.05:
                    issues.append(f"S{n} overflow '{label}' needs {need:.2f}in > {h:.2f}in")
        sparse = _sparse(slide, sh)
        if sparse:
            issues.append(f"S{n} sparse: lower {sparse}% of the body is empty (add content, enlarge, or merge slides)")
        for i, a in enumerate(boxes):  # partial overlap between text boxes; containment is intended layering
            for b in boxes[i + 1:]:
                ix = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
                iy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
                if ix > 0.02 and iy > 0.02 and not (_contains(a, b) or _contains(b, a)):
                    issues.append(f"S{n} overlap '{a[4]}' x '{b[4]}' {ix * iy:.2f}in2")
    return issues


def _sparse(slide, sh):
    """Percent of the body (below the title, above the footer band) left empty, if it is more than 40%."""
    title = slide.shapes.title
    if title is None or title.top is None or _in(title.top) > 1.6 or _in(title.height) > 1.6:
        return 0  # cover, section and closing slides are meant to be airy
    top, foot = _in(title.top + title.height), sh - 0.6
    body = [extent(s) for s in slide.shapes if s.shape_id != title.shape_id and s.top is not None
            and top - 0.05 <= _in(s.top) < foot]
    if not body:
        return 0
    empty = (foot - max(b for _, b in body)) / (foot - top)
    return round(empty * 100) if empty > 0.4 else 0


def _contains(a, b):
    return a[0] <= b[0] + 0.01 and a[1] <= b[1] + 0.01 and a[0] + a[2] >= b[0] + b[2] - 0.01 and a[1] + a[3] >= b[1] + b[3] - 0.01


# PowerPoint measures the real text height (installed fonts, real line breaking). Read-only, no window.
_PS = r"""
param([string]$path)
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$app = New-Object -ComObject PowerPoint.Application
$p = $app.Presentations.Open($path, -1, 0, 0)
foreach ($s in $p.Slides) {
  foreach ($sh in $s.Shapes) {
    if ($sh.HasTextFrame -and $sh.TextFrame2.HasText) {
      $tf = $sh.TextFrame2
      $need = $tf.TextRange.BoundHeight + $tf.MarginTop + $tf.MarginBottom
      if ($need -gt ($sh.Height + 2)) {
        $t = $tf.TextRange.Text
        $t = $t.Substring(0, [Math]::Min(14, $t.Length))
        "S{0} overflow '{1}' needs {2:N2}in > {3:N2}in (PowerPoint)" -f $s.SlideIndex, $t, ($need / 72), ($sh.Height / 72)
      }
    }
  }
}
$p.Close()
if ($app.Presentations.Count -eq 0) { $app.Quit() }
"""


def check_com(path, slides=None) -> list[str]:
    """Geometry checks from check() plus PowerPoint-measured overflow (Windows + PowerPoint only)."""
    if sys.platform != "win32":
        raise SystemExit("qa --com needs Windows with PowerPoint installed; plain `pptkit qa` works everywhere")
    with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False, encoding="utf-8-sig") as f:
        f.write(_PS)
    from pathlib import Path
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f.name,
                        str(Path(path).resolve())], capture_output=True, text=True, encoding="utf-8", timeout=300)
    if r.returncode != 0:
        raise SystemExit("PowerPoint COM failed: " + r.stderr.strip()[-300:])
    com = [l for l in r.stdout.splitlines() if l.strip() and (not slides or int(l.split()[0][1:]) in slides)]
    return [i for i in check(path, slides) if " overflow " not in i] + com
