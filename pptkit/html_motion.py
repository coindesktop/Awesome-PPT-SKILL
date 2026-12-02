"""Entrance animations and slide transitions, written as PowerPoint's own timing XML.

HTML: `data-anim="fade|appear|wipe|rise"` on any exported element, `data-step="2"` to put several elements on the same
click (they start together); without data-step every animated element is its own click, in DOM order.
`<section class="slide" data-transition="fade|push|wipe|morph">` sets the slide transition. Morph moves elements that
share an id between two slides (PowerPoint 2019 and 365; older versions fade instead).
"""
from lxml import etree

P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
ANIMS = ('appear', 'fade', 'wipe', 'rise')
TRANSITIONS = ('fade', 'push', 'wipe', 'morph')
_PRESET = {'appear': (1, 0), 'fade': (10, 0), 'wipe': (22, 8), 'rise': (42, 0)}  # presetID, presetSubtype


def _effect(ids, spid, kind, node):
    """One entrance effect on shape `spid` as a p:par (click or with-previous)."""
    preset, sub = _PRESET[kind]
    tgt = f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
    parts = [f'<p:set><p:cBhvr><p:cTn id="{next(ids)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
             f'</p:cTn>{tgt}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
             f'<p:to><p:strVal val="visible"/></p:to></p:set>']
    if kind in ('fade', 'rise'):
        parts.append(f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{next(ids)}" dur="{500 if kind == "fade" else 700}"/>'
                     f'{tgt}</p:cBhvr></p:animEffect>')
    if kind == 'wipe':
        parts.append(f'<p:animEffect transition="in" filter="wipe(left)"><p:cBhvr><p:cTn id="{next(ids)}" dur="500"/>'
                     f'{tgt}</p:cBhvr></p:animEffect>')
    if kind == 'rise':  # PowerPoint's "Float In": up from a little below while fading in
        for attr, start in (('ppt_x', '#ppt_x'), ('ppt_y', '#ppt_y+.1')):
            parts.append(f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{next(ids)}" dur="700" '
                         f'fill="hold"/>{tgt}<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr>'
                         f'<p:tavLst><p:tav tm="0"><p:val><p:strVal val="{start}"/></p:val></p:tav>'
                         f'<p:tav tm="100000"><p:val><p:strVal val="#{attr}"/></p:val></p:tav></p:tavLst></p:anim>')
    return (f'<p:par><p:cTn id="{next(ids)}" presetID="{preset}" presetClass="entr" presetSubtype="{sub}" fill="hold" '
            f'grpId="0" nodeType="{node}"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{"".join(parts)}'
            f'</p:childTnLst></p:cTn></p:par>')


def timing(slide, items):
    """items: [(shape, kind, step)] in DOM order. Same step = same click; no step = a click of its own."""
    if not items:
        return 0
    clicks, order = {}, []
    for n, (shape, kind, step) in enumerate(items):
        key = ('s', int(step)) if step not in (None, '') else ('n', n)
        if key not in clicks:
            clicks[key] = []
            order.append(key)
        clicks[key].append((shape, kind))
    order.sort(key=lambda k: (k[1] if k[0] == 's' else 10 ** 6 + k[1]))
    counter = iter(range(3, 10 ** 6))
    groups = []
    for key in order:
        outer, inner = next(counter), next(counter)
        effects = ''.join(_effect(counter, shape.shape_id, kind, 'clickEffect' if i == 0 else 'withEffect')
                          for i, (shape, kind) in enumerate(clicks[key]))
        groups.append(f'<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>'
                      f'<p:childTnLst><p:par><p:cTn id="{inner}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                      f'<p:childTnLst>{effects}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
    builds = []
    for shape, _, _ in items:
        tag = etree.QName(shape._element).localname
        if tag == 'sp':
            builds.append(f'<p:bldP spid="{shape.shape_id}" grpId="0"' + (' animBg="1"' if shape.has_text_frame else '') + '/>')
        elif tag == 'graphicFrame' and shape.has_chart:  # charts build as one object; tables have no build entry
            builds.append(f'<p:bldGraphic spid="{shape.shape_id}" grpId="0"><p:bldAsOne/></p:bldGraphic>')
    xml = (f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
           f'<p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
           f'<p:childTnLst>{"".join(groups)}</p:childTnLst></p:cTn>'
           f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
           f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
           f'</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
           + (f'<p:bldLst>{"".join(dict.fromkeys(builds))}</p:bldLst>' if builds else '') + '</p:timing>')
    _place(slide, etree.fromstring(xml), 'timing')
    return len(order)


def transition(slide, kind):
    if not kind:
        return
    simple = {'fade': '<p:fade/>', 'push': '<p:push dir="u"/>', 'wipe': '<p:wipe dir="r"/>'}
    if kind == 'morph':  # PowerPoint 2019/365 read the Choice; older ones the Fallback fade
        xml = (f'<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
               f'<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
               f'<p:transition xmlns:p="{P}" spd="slow"><p159:morph option="byObject"/></p:transition></mc:Choice>'
               f'<mc:Fallback><p:transition xmlns:p="{P}" spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    else:
        xml = f'<p:transition xmlns:p="{P}" spd="med">{simple[kind]}</p:transition>'
    _place(slide, etree.fromstring(xml), 'transition')


def _place(slide, el, what):
    """p:sld children run cSld, clrMapOvr, transition, timing, extLst."""
    sld = slide._element
    for old in sld.findall(f'{{{P}}}{what}'):
        sld.remove(old)
    after = sld.find(f'{{{P}}}clrMapOvr')
    if what == 'timing':
        trans = sld.find(f'{{{P}}}transition')
        alt = sld.find('{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent')
        after = trans if trans is not None else alt if alt is not None else after
    if after is None:
        after = sld.find(f'{{{P}}}cSld')
    after.addnext(el)
