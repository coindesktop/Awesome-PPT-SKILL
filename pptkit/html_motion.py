"""Animations and slide transitions, written as PowerPoint's own timing XML.

An element can have up to four moves, each on a click (data-…step):
- entrance  data-anim="appear|fade|wipe|rise|fly|zoom|type"   data-step, data-dir, data-dur, data-delay, data-by
- emphasis  data-emph="pulse|grow|spin|teeter|dim"            data-emph-step
- motion    data-path="M0 0 C40 -80 120 -80 160 0" (px from where the element stands)   data-path-step, data-path-dur
- exit      data-exit="fade|fly|zoom|wipe|disappear"          data-exit-step
A step is the click it plays on: the same number plays together, "2+" plays after the previous effect of click 2 ends
(a cascade without more clicks), "0" plays by itself as the slide opens. No step: each entrance its own click, in DOM
order. data-dir is where an entrance comes from (left, right, up, down; an exit goes that way). data-by="word|letter"
brings a text in word by word or letter by letter (type is a typewriter: letter by letter, no fade).

`<section class="slide" data-transition="fade|push|wipe|cover|split|zoom|morph" data-dir="left" data-advance="4">`
sets the slide transition (its direction, and moving on by itself after so many seconds). Morph moves the elements
that carry the same data-morph name on two slides (PowerPoint 2019 and 365; older versions fade instead).

The preset numbers are PowerPoint's (the animation pane shows the right names); LibreOffice reads them as the same
effects (checked by converting to ODP).
"""
import re

from lxml import etree

P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
ANIMS = ('appear', 'fade', 'wipe', 'rise', 'fly', 'zoom', 'type')
EMPHS = ('pulse', 'grow', 'spin', 'teeter', 'dim')
EXITS = ('fade', 'fly', 'zoom', 'wipe', 'disappear')
TRANSITIONS = ('fade', 'push', 'wipe', 'cover', 'split', 'zoom', 'morph')
DIRS = ('left', 'right', 'up', 'down')
# presetSubtype for a direction: PowerPoint's 1 top, 2 right, 4 bottom, 8 left; the wipe filter names the side it starts from
_SUB = {'up': 1, 'right': 2, 'down': 4, 'left': 8}
_WIPE = {'up': 'up', 'right': 'right', 'down': 'down', 'left': 'left'}
DUR = {'appear': 0, 'fade': 500, 'wipe': 500, 'rise': 700, 'fly': 500, 'zoom': 500, 'type': 0,
       'pulse': 500, 'grow': 500, 'spin': 1000, 'teeter': 1000, 'dim': 500, 'disappear': 0, 'path': 2000}
SLIDE_W, SLIDE_H = 1280, 720


def _tgt(spid):
    return f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'


def _visibility(ids, spid, value, at=0):
    return (f'<p:set><p:cBhvr><p:cTn id="{next(ids)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="{at}"/></p:stCondLst>'
            f'</p:cTn>{_tgt(spid)}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
            f'<p:to><p:strVal val="{value}"/></p:to></p:set>')


def _filter(ids, spid, how, kind, dur, extra=''):
    return (f'<p:animEffect transition="{how}" filter="{kind}"><p:cBhvr><p:cTn id="{next(ids)}" dur="{dur}"{extra}/>{_tgt(spid)}'
            f'</p:cBhvr></p:animEffect>')


def _anim(ids, spid, attr, start, end, dur):
    val = lambda v: f'<p:fltVal val="{v}"/>' if isinstance(v, (int, float)) else f'<p:strVal val="{v}"/>'
    return (f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{next(ids)}" dur="{dur}" fill="hold"/>'
            f'{_tgt(spid)}<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>'
            f'<p:tav tm="0"><p:val>{val(start)}</p:val></p:tav><p:tav tm="100000"><p:val>{val(end)}</p:val></p:tav></p:tavLst></p:anim>')


def _rot(ids, spid, by, dur, at=0):
    return (f'<p:animRot by="{by}"><p:cBhvr><p:cTn id="{next(ids)}" dur="{dur}" fill="hold"><p:stCondLst><p:cond delay="{at}"/>'
            f'</p:stCondLst></p:cTn>{_tgt(spid)}<p:attrNameLst><p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot>')


def _offscreen(direction):
    """(ppt_x, ppt_y) of an element just outside the slide on that side."""
    return {'left': ('0-#ppt_w/2', '#ppt_y'), 'right': ('1+#ppt_w/2', '#ppt_y'),
            'up': ('#ppt_x', '0-#ppt_h/2'), 'down': ('#ppt_x', '1+#ppt_h/2')}[direction]


def entrance(ids, spid, name, dur, direction):
    """(presetID, presetSubtype, behaviours) of an entrance."""
    show = _visibility(ids, spid, 'visible')
    if name in ('appear', 'type'):
        return 1, 0, [show]
    if name == 'fade':
        return 10, 0, [show, _filter(ids, spid, 'in', 'fade', dur)]
    if name == 'wipe':
        d = direction or 'left'
        return 22, _SUB[d], [show, _filter(ids, spid, 'in', f'wipe({_WIPE[d]})', dur)]
    if name == 'rise':  # PowerPoint's "Float In": up from a little below while fading in
        return 42, 0, [show, _filter(ids, spid, 'in', 'fade', dur), _anim(ids, spid, 'ppt_x', '#ppt_x', '#ppt_x', dur),
                       _anim(ids, spid, 'ppt_y', '#ppt_y+.1', '#ppt_y', dur)]
    if name == 'fly':
        d = direction or 'down'
        x, y = _offscreen(d)
        return 2, _SUB[d], [show, _anim(ids, spid, 'ppt_x', x, '#ppt_x', dur), _anim(ids, spid, 'ppt_y', y, '#ppt_y', dur)]
    if name == 'zoom':
        return 53, 16, [show, _anim(ids, spid, 'ppt_w', 0, '#ppt_w', dur), _anim(ids, spid, 'ppt_h', 0, '#ppt_h', dur),
                        _filter(ids, spid, 'in', 'fade', dur)]
    raise ValueError(name)


def emphasis(ids, spid, name, dur):
    if name == 'pulse':  # a short glow and a 5% swell that comes back
        half = max(1, dur // 2)
        return 26, 0, [_filter(ids, spid, 'out', 'fade', dur, ' tmFilter="0,0; .2,.5; .8,.5; 1,0"'),
                       f'<p:animScale><p:cBhvr><p:cTn id="{next(ids)}" dur="{half}" autoRev="1" fill="hold"/>{_tgt(spid)}'
                       f'</p:cBhvr><p:by x="105000" y="105000"/></p:animScale>']
    if name == 'grow':  # stays 15% bigger
        return 6, 0, [f'<p:animScale><p:cBhvr><p:cTn id="{next(ids)}" dur="{dur}" fill="hold"/>{_tgt(spid)}</p:cBhvr>'
                      f'<p:by x="115000" y="115000"/></p:animScale>']
    if name == 'spin':
        return 8, 0, [_rot(ids, spid, 21600000, dur)]
    if name == 'teeter':  # 2° one way, 4° back and forth, 2° home
        step = max(1, dur // 5)
        return 32, 0, [_rot(ids, spid, 120000, step // 2), _rot(ids, spid, -240000, step, step), _rot(ids, spid, 240000, step, step * 2),
                       _rot(ids, spid, -240000, step, step * 3), _rot(ids, spid, 120000, step, step * 4)]
    if name == 'dim':  # PowerPoint's Transparency: 60% see-through and stays so (what was said steps back)
        return 9, 0, [f'<p:set><p:cBhvr><p:cTn id="{next(ids)}" dur="{dur}" fill="hold"/>{_tgt(spid)}<p:attrNameLst>'
                      f'<p:attrName>style.opacity</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="0.4"/></p:to></p:set>',
                      f'<p:animEffect filter="image" prLst="opacity: 0.4"><p:cBhvr rctx="IE"><p:cTn id="{next(ids)}" dur="{dur}" '
                      f'fill="hold"/>{_tgt(spid)}</p:cBhvr></p:animEffect>']
    raise ValueError(name)


def exit_(ids, spid, name, dur, direction):
    hide = lambda: _visibility(ids, spid, 'hidden', max(0, dur - 1))
    if name == 'disappear':
        return 1, 0, [_visibility(ids, spid, 'hidden')]
    if name == 'fade':
        return 10, 0, [_filter(ids, spid, 'out', 'fade', dur), hide()]
    if name == 'wipe':
        d = direction or 'left'
        return 22, _SUB[d], [_filter(ids, spid, 'out', f'wipe({_WIPE[d]})', dur), hide()]
    if name == 'fly':
        d = direction or 'down'
        x, y = _offscreen(d)
        return 2, _SUB[d], [_anim(ids, spid, 'ppt_x', '#ppt_x', x, dur), _anim(ids, spid, 'ppt_y', '#ppt_y', y, dur), hide()]
    if name == 'zoom':
        return 53, 16, [_anim(ids, spid, 'ppt_w', '#ppt_w', 0, dur), _anim(ids, spid, 'ppt_h', '#ppt_h', 0, dur),
                        _filter(ids, spid, 'out', 'fade', dur), hide()]
    raise ValueError(name)


PATH = re.compile(r'([MLC])([^MLCZ]*)|Z', re.I)


def path_points(d):
    """A path in px from the element's own position: [(command, [(x, y), …])]. M, L, C only, absolute numbers."""
    out = []
    for m in PATH.finditer(d.strip()):
        if m.group(0).upper() == 'Z':
            continue
        nums = [float(v) for v in re.findall(r'-?\d+(?:\.\d+)?', m.group(2))]
        need = 6 if m.group(1).upper() == 'C' else 2
        if not nums or len(nums) % need:
            raise ValueError(f'data-path의 {m.group(1)} 뒤 숫자 개수가 맞지 않습니다: {m.group(0).strip()}')
        pts = list(zip(nums[0::2], nums[1::2]))
        out.append((m.group(1).upper(), pts))
    if not out or out[0][0] != 'M':
        raise ValueError('data-path는 M0 0으로 시작합니다(요소가 지금 있는 자리에서 출발).')
    return out


def path_end(d):
    return path_points(d)[-1][1][-1]


def motion(ids, spid, d, dur):
    """A custom motion path: PowerPoint wants it as fractions of the slide, from where the element stands."""
    parts = []
    for cmd, pts in path_points(d):
        parts.append(cmd + ' ' + ' '.join(f'{x / SLIDE_W:.4f} {y / SLIDE_H:.4f}' for x, y in pts))
    return 0, 0, [f'<p:animMotion origin="layout" path="{" ".join(parts)} E" pathEditMode="relative"><p:cBhvr>'
                  f'<p:cTn id="{next(ids)}" dur="{dur}" fill="hold"/>{_tgt(spid)}<p:attrNameLst><p:attrName>ppt_x</p:attrName>'
                  f'<p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr></p:animMotion>']


def length(move):
    """How long a move plays, its delay included (ms)."""
    if move['effect'] == 'type':
        return move.get('delay', 0) + move.get('letters', 0) * 50
    return move.get('delay', 0) + move['dur']


def _effect(ids, move, node):
    spid, cls, name = move['shape'].shape_id, move['cls'], move['effect']
    dur, direction = move['dur'], move.get('dir')
    if cls == 'entr':
        preset, sub, kids = entrance(ids, spid, name, dur, direction)
    elif cls == 'emph':
        preset, sub, kids = emphasis(ids, spid, name, dur)
    elif cls == 'exit':
        preset, sub, kids = exit_(ids, spid, name, dur, direction)
    else:
        preset, sub, kids = motion(ids, spid, move['path'], dur)
    by = 'lt' if name == 'type' else {'letter': 'lt', 'word': 'wd'}.get(move.get('by') or '')
    iterate = ''
    if by and cls == 'entr':
        iterate = f'<p:iterate type="{by}"><p:tmAbs val="50"/></p:iterate>' if name == 'type' else \
            f'<p:iterate type="{by}"><p:tmPct val="10000"/></p:iterate>'
    accel = ' decel="100000"' if (cls, name) in (('entr', 'fly'), ('path', 'path')) else ''
    return (f'<p:par><p:cTn id="{next(ids)}" presetID="{preset}" presetClass="{cls}" presetSubtype="{sub}"{accel} fill="hold" '
            f'grpId="0" nodeType="{node}"><p:stCondLst><p:cond delay="{move.get("delay", 0)}"/></p:stCondLst>{iterate}'
            f'<p:childTnLst>{"".join(kids)}</p:childTnLst></p:cTn></p:par>')


def moves_of(entry, shape):
    """An extracted element's moves (entrance, emphasis, motion path, exit) as timing() takes them."""
    m = entry.get('motion') or {}
    out = []

    def step(v):
        if v in (None, ''):
            return None, False
        v = str(v)
        return int(v.rstrip('+')), v.endswith('+')

    letters = len(''.join(r['text'] for r in entry.get('runs', [])).replace(' ', ''))
    for cls, effect, key in (('entr', m.get('anim'), 'step'), ('emph', m.get('emph'), 'emphStep'),
                             ('path', 'path' if m.get('path') else None, 'pathStep'), ('exit', m.get('exit'), 'exitStep')):
        if not effect:
            continue
        s, after = step(m.get(key))
        dur = m.get('pathDur') if cls == 'path' else m.get('dur')
        out.append({'shape': shape, 'cls': cls, 'effect': effect, 'step': s, 'after': after,
                    'dur': dur if dur is not None else DUR[effect], 'delay': m.get('delay', 0) if cls == 'entr' else 0,
                    'dir': m.get('dir'), 'by': m.get('by') if cls == 'entr' else None, 'path': m.get('path'), 'letters': letters})
    return out


def clicks(moves):
    """The moves grouped by click in play order: [(key, [move…])]. key 0 plays as the slide opens."""
    groups, order = {}, []
    for n, m in enumerate(moves):
        key = m['step'] if m['step'] is not None else 10 ** 6 + n
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(m)
    return [(k, groups[k]) for k in sorted(order)]


def timing(slide, moves):
    """moves: dicts {shape, cls: entr|emph|exit|path, effect, step: int|None, after: bool, dur, delay, dir, by, path,
    letters}, in DOM order. Returns how many clicks the slide takes (an opening group needs none)."""
    if not moves:
        return 0
    counter = iter(range(3, 10 ** 7))
    pars, n_clicks = [], 0
    for key, group in clicks(moves):
        segments = []  # effects that start together; an "after" effect opens a new segment
        for m in group:
            if not segments or m.get('after'):
                segments.append([])
            segments[-1].append(m)
        outer, inner_pars, start = next(counter), [], 0
        for s, seg in enumerate(segments):
            effects = ''.join(_effect(counter, m, ('withEffect' if key == 0 else 'clickEffect') if s == 0 and i == 0
                                      else 'afterEffect' if i == 0 else 'withEffect')
                              for i, m in enumerate(seg))
            inner_pars.append(f'<p:par><p:cTn id="{next(counter)}" fill="hold"><p:stCondLst><p:cond delay="{start}"/>'
                              f'</p:stCondLst><p:childTnLst>{effects}</p:childTnLst></p:cTn></p:par>')
            start += max(length(m) for m in seg)
        begin = ('<p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>' if key == 0
                 else '<p:cond delay="indefinite"/>')
        n_clicks += key != 0
        pars.append(f'<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst>{begin}</p:stCondLst>'
                    f'<p:childTnLst>{"".join(inner_pars)}</p:childTnLst></p:cTn></p:par>')
    builds = []
    for m in moves:
        shape = m['shape']
        tag = etree.QName(shape._element).localname
        if tag == 'sp':
            builds.append(f'<p:bldP spid="{shape.shape_id}" grpId="0"' + (' animBg="1"' if shape.has_text_frame else '') + '/>')
        elif tag == 'graphicFrame' and shape.has_chart:  # charts build as one object; tables have no build entry
            builds.append(f'<p:bldGraphic spid="{shape.shape_id}" grpId="0"><p:bldAsOne/></p:bldGraphic>')
    xml = (f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
           f'<p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
           f'<p:childTnLst>{"".join(pars)}</p:childTnLst></p:cTn>'
           f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
           f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
           f'</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
           + (f'<p:bldLst>{"".join(dict.fromkeys(builds))}</p:bldLst>' if builds else '') + '</p:timing>')
    _place(slide, etree.fromstring(xml), 'timing')
    return n_clicks


def transition(slide, kind, direction='', advance=None):
    if not kind and advance is None:
        return
    adv = f' advTm="{int(float(advance) * 1000)}"' if advance not in (None, '') else ''
    side = {'left': 'l', 'right': 'r', 'up': 'u', 'down': 'd'}
    d = side.get(direction or '', '')
    simple = {'fade': '<p:fade/>', 'push': f'<p:push dir="{d or "u"}"/>', 'wipe': f'<p:wipe dir="{d or "r"}"/>',
              'cover': f'<p:cover dir="{d or "l"}"/>', 'split': f'<p:split orient="{"vert" if d in ("l", "r") else "horz"}" dir="out"/>',
              'zoom': '<p:zoom dir="in"/>', '': ''}
    if kind == 'morph':  # PowerPoint 2019/365 read the Choice; older ones the Fallback fade
        xml = (f'<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
               f'<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
               f'<p:transition xmlns:p="{P}" spd="slow"{adv}><p159:morph option="byObject"/></p:transition></mc:Choice>'
               f'<mc:Fallback><p:transition xmlns:p="{P}" spd="slow"{adv}><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    else:
        xml = f'<p:transition xmlns:p="{P}" spd="med"{adv}>{simple[kind or ""]}</p:transition>'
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
