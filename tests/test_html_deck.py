"""Browser-to-PPT tests for observable editability and fail-closed export behavior."""
from io import BytesIO
import math
import re
import json
from pathlib import Path
from types import SimpleNamespace
import shutil

import pytest
from PIL import Image
from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE_TYPE

from pptkit import html_deck


@pytest.fixture(scope='module', autouse=True)
def browser_available():
    pw = pytest.importorskip('playwright.sync_api')
    with pw.sync_playwright() as p:
        try:
            b=p.chromium.launch()
        except Exception as exc:
            pytest.skip(f'Chromium missing; run pptkit html setup: {exc}')
        b.close()


def html(tmp_path,body):
    source=tmp_path/'한글 디자인.html'
    source.write_text('''<!doctype html><meta charset="utf-8"><style>
    *{box-sizing:border-box} body{margin:0;font-family:"Malgun Gothic"}
    .slide{width:1280px;height:720px;position:relative;background:#fff}
    p{margin:0;font-size:28px;line-height:1.3}
    </style><section class="slide">'''+body+'</section>',encoding='utf-8')
    return source


def test_starter_roundtrip_preserves_editability(tmp_path):
    data=html_deck._measure(html_deck.HERE/'starter.html')
    out=tmp_path/'starter.pptx'
    report=html_deck._assemble(data,out)
    assert report=={'slides':4,'native_text':35,'native_shapes':13,'native_tables':1,
                   'native_charts':0,'images':0,'text_preservation':'passed','visual_review':'pending'}
    prs=Presentation(out)
    assert all(s.shape_type != MSO_SHAPE_TYPE.PICTURE for sl in prs.slides for s in sl.shapes)
    text=next(s for s in prs.slides[0].shapes if s.has_text_frame and '생각은' in s.text)
    text.text='수정 가능한 한국어 제목'
    table=next(s.table for s in prs.slides[2].shapes if s.has_table)
    table.cell(1,1).text='편집한 셀'
    prs.save(out)
    reread=Presentation(out)
    assert any(s.has_text_frame and s.text=='수정 가능한 한국어 제목' for s in reread.slides[0].shapes)
    assert next(s.table for s in reread.slides[2].shapes if s.has_table).cell(1,1).text=='편집한 셀'


def test_native_chart_data_and_local_image(tmp_path):
    Image.new('RGB',(80,40),'#315ef5').save(tmp_path/'이미지 100%.png')
    source=html(tmp_path,'''<p data-pptx="text">가상 데이터 검증</p>
    <img data-pptx="image" src="이미지 100%.png" style="width:80px;height:40px">
    <div data-pptx="chart" data-source="data" style="position:absolute;left:100px;top:100px;width:800px;height:400px"></div>
    <script type="application/json" id="data">{"type":"column","categories":["가","나"],
    "series":[{"name":"test","values":[12,-34]}],"source":"가상 테스트 데이터"}</script>''')
    out=tmp_path/'data.pptx'
    html_deck._assemble(html_deck._measure(source),out)
    prs=Presentation(out)
    chart=next(s.chart for s in prs.slides[0].shapes if s.has_chart)
    assert list(chart.series[0].values)==[12,-34]
    assert chart.value_axis.minimum_scale <= -34
    assert chart.part.chart_workbook.xlsx_part.blob
    assert chart._chartSpace.chart.find('{http://schemas.openxmlformats.org/drawingml/2006/chart}autoTitleDeleted').get('val') == '1'
    assert sum(s.shape_type==MSO_SHAPE_TYPE.PICTURE for s in prs.slides[0].shapes)==1


def test_letter_spacing_and_cover_keep_editable_objects(tmp_path):
    Image.new('RGB',(200,100),'#e64d2d').save(tmp_path/'wide.png')
    source=html(tmp_path,'''<p data-pptx="text" style="letter-spacing:-1.5px">편집형 자간</p>
    <img data-pptx="image" src="wide.png" style="position:absolute;left:100px;top:100px;width:100px;height:100px;object-fit:cover">''')
    out=tmp_path/'crop.pptx'
    html_deck._assemble(html_deck._measure(source),out)
    slide=Presentation(out).slides[0]
    title=next(s for s in slide.shapes if s.has_text_frame)
    assert title.text=='편집형 자간'
    assert title.text_frame.paragraphs[0].runs[0].font._rPr.get('spc') == '-112'
    picture=next(s for s in slide.shapes if s.shape_type==MSO_SHAPE_TYPE.PICTURE)
    assert picture.crop_left == pytest.approx(.25)
    assert picture.crop_right == pytest.approx(.25)
    # Retain the uncropped source so a recipient can adjust the framing in PPT.
    assert picture.image.size == (200,100)


@pytest.mark.parametrize('kind',['bar','column','line'])
def test_chart_category_reading_order_preserves_source_and_workbook(tmp_path,kind):
    from pptx.enum.chart import XL_AXIS_CROSSES
    spec={'type':kind,'categories':['1주 말','4주 말'],
          'series':[{'name':'계획 목표','values':[18,16]}],'source':'계획 가정'}
    source=html(tmp_path,'<div data-pptx="chart" data-source="goals" style="width:800px;height:400px"></div>'
                +'<script id="goals" type="application/json">'+json.dumps(spec,ensure_ascii=False)+'</script>')
    out=tmp_path/'goals.pptx'
    html_deck._assemble(html_deck._measure(source),out)
    chart=next(s.chart for s in Presentation(out).slides[0].shapes if s.has_chart)
    assert [c.label for c in chart.plots[0].categories]==spec['categories']
    assert list(chart.series[0].values)==[18,16]
    assert chart.part.chart_workbook.xlsx_part.blob
    # Horizontal categories must read first-to-last from top to bottom in PowerPoint.
    # Column and line categories retain their original left-to-right direction.
    assert chart.category_axis.reverse_order is (kind=='bar')
    if kind=='bar':
        assert chart.value_axis._element.crosses.val==XL_AXIS_CROSSES.MAXIMUM
        # The category axis must still cross at zero, not the maximum value.
        assert chart.value_axis.crosses==XL_AXIS_CROSSES.AUTOMATIC


@pytest.mark.parametrize('design',['editorial','product','strategy','report','lecture','pitch'])
def test_portable_studio_init_can_export_without_source_tree(tmp_path,design):
    source=tmp_path/'한글 경로 100%'/(design+' 견본.html')
    args=SimpleNamespace(html_action='init',out=source,design=design)
    html_deck.run(args)
    assets=source.with_name(source.stem+'.assets')
    assert (assets/'layouts.json').is_file()
    assert (assets/'fonts'/'OFL-Pretendard.txt').is_file()
    assert (assets/'LICENSE-ChartJS.md').is_file()
    data=html_deck._measure(source)
    out=source.with_suffix('.pptx')
    report=html_deck._assemble(data,out)
    prs=Presentation(out)
    assert len(prs.slides)==(10 if design=='pitch' else 6)
    assert all(any(s.has_text_frame and s.text for s in sl.shapes) for sl in prs.slides)
    assert design=='lecture' or any(s.has_chart for sl in prs.slides for s in sl.shapes)  # a lesson has a quiz, not a chart
    assert report['text_preservation']=='passed'
    assert report['images'] < report['slides']
    before=source.read_bytes()
    with pytest.raises(ValueError,match='이미 있습니다'):
        html_deck.run(args)
    assert source.read_bytes()==before


def test_portable_working_artifacts_are_native_and_editable(tmp_path):
    source=tmp_path/'새 주제 100%'/'deck.html'
    html_deck.run(SimpleNamespace(html_action='init',out=source,design='product'))
    companion=source.with_name('deck.assets')/'components'/'working-artifacts.html'
    data=html_deck._measure(companion)
    out=tmp_path/'forms.pptx'
    report=html_deck._assemble(data,out)
    assert report['slides']==3
    assert report['images']==0
    assert report['text_preservation']=='passed'
    prs=Presentation(out)
    guide=next(s for s in prs.slides[0].shapes if s.has_text_frame and '오늘 고친 부분' in s.text)
    guide.text='오늘 관찰한 변화'
    table=next(s.table for s in prs.slides[2].shapes if s.has_table)
    table.cell(1,1).text='실제 모집 기준으로 수정'
    prs.save(out)
    reread=Presentation(out)
    assert any(s.has_text_frame and s.text=='오늘 관찰한 변화' for s in reread.slides[0].shapes)
    assert next(s.table for s in reread.slides[2].shapes if s.has_table).cell(1,1).text=='실제 모집 기준으로 수정'
    assert all(s.shape_type!=MSO_SHAPE_TYPE.PICTURE for sl in reread.slides for s in sl.shapes)


@pytest.mark.parametrize('body,match',[
    ('<p>누락되면 안 되는 내용</p>','표시가 없는 텍스트'),
    ('<img src="missing.png" style="width:100px;height:100px">','이미지에 data-pptx'),
    ('<div data-pptx="shape" style="width:100px;height:100px;background:radial-gradient(red,blue)"></div>','backgroundImage'),
    ('<p data-pptx="text" style="position:absolute;left:1300px">영역 밖</p>','영역을 벗어'),
    ('<div style="width:100px;height:100px;background:red"></div>','배경·테두리'),
    ('<p data-pptx="text" style="width:20px;height:20px">긴 한국어 텍스트 넘침</p>','내용이 요소 크기'),
])
def test_unsupported_or_lost_content_fails(tmp_path,body,match):
    with pytest.raises(ValueError,match=match):
        html_deck._measure(html(tmp_path,body))


def test_rebuild_reads_current_html_and_failure_preserves_output(tmp_path):
    source=html(tmp_path,'<p data-pptx="text">첫 버전</p>')
    out=tmp_path/'deck.pptx'
    html_deck._assemble(html_deck._measure(source),out)
    source.write_text(source.read_text(encoding='utf-8').replace('첫 버전','두 번째 버전'),encoding='utf-8')
    data=html_deck._measure(source)
    html_deck._assemble(data,out)
    assert any(s.has_text_frame and s.text=='두 번째 버전' for s in Presentation(out).slides[0].shapes)
    original=out.read_bytes()
    data['slides'][0]['entries'].append({'kind':'chart','data':{'type':'unsupported'}})
    with pytest.raises(ValueError): html_deck._assemble(data,out)
    assert out.read_bytes()==original
    assert json.loads(out.with_suffix('.editable.json').read_text(encoding='utf-8'))['visual_review']=='pending'


A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'


def test_merged_table_cells_and_row_rules_survive(tmp_path):
    source=html(tmp_path,'''<table data-pptx="table" style="position:absolute;left:64px;top:100px;width:900px;border-collapse:collapse">
    <tr><th rowspan="2" style="border-bottom:1px solid #222">구분</th><th colspan="2">2025</th><th colspan="2">2026</th></tr>
    <tr><th>3분기</th><th>누계</th><th>3분기</th><th>누계</th></tr>
    <tr><td style="border-bottom:1px solid #D9DEE6">매출</td><td style="border-bottom:1px solid #D9DEE6">286</td><td>842</td><td>319</td><td>961</td></tr>
    <tr><td rowspan="2">비용</td><td>78</td><td>232</td><td>81</td><td>246</td></tr>
    <tr><td>6</td><td>19</td><td>5</td><td>17</td></tr></table>''')
    out=tmp_path/'merged.pptx'
    html_deck._assemble(html_deck._measure(source),out)
    frame=next(s for s in Presentation(out).slides[0].shapes if s.has_table)
    t=frame.table
    assert (len(t.rows),len(t.columns))==(5,5)
    assert t.cell(0,0).is_merge_origin and t.cell(0,0).span_height==2
    assert t.cell(0,1).is_merge_origin and t.cell(0,1).span_width==2 and t.cell(0,3).span_width==2
    assert t.cell(3,0).is_merge_origin and t.cell(3,0).span_height==2 and t.cell(3,0).text=='비용'
    assert [t.cell(4,c).text for c in range(1,5)]==['6','19','5','17']
    # the row rule under 매출 is written once and never cancelled by a noFill top on the row below
    assert t.cell(2,1)._tc.tcPr.find(A+'lnB') is not None
    assert t.cell(3,1)._tc.tcPr.find(A+'lnT') is None
    assert frame._element.graphic.graphicData.tbl.tblPr.find(A+'tableStyleId').text=='{2D5ABB26-0587-4C30-8999-92F81FD0307C}'


def test_stacked_percent_doughnut_and_point_colours(tmp_path):
    charts={
      'c1':{"type":"stacked-column","categories":["2025","2026"],"series":[{"name":"온라인","values":[800,940]},{"name":"오프라인","values":[376,379]}],"source":"가상"},
      'c2':{"type":"percent-bar","categories":["수도권","영남"],"series":[{"name":"온라인","values":[620,310]},{"name":"오프라인","values":[180,190]}],"source":"가상"},
      'c3':{"type":"doughnut","categories":["솔루션","구독","컨설팅"],"series":[{"name":"매출","values":[636,458,228]}],"colors":["164F46","E85D3F","B8C7BF"],"source":"가상"},
      'c4':{"type":"bar","categories":["부산","대구"],"series":[{"name":"성장률","values":[23.6,17.7],"colors":["E85D3F","B8C7BF"]}],"labelFormat":"0.0","valueSuffix":"%","source":"가상"},
    }
    body=''.join(f'<div data-pptx="chart" data-source="{k}" style="position:absolute;left:{20+i*310}px;top:100px;width:300px;height:300px"></div>'
                 f'<script type="application/json" id="{k}">{json.dumps(v,ensure_ascii=False)}</script>' for i,(k,v) in enumerate(charts.items()))
    out=tmp_path/'charts.pptx'
    report=html_deck._assemble(html_deck._measure(html(tmp_path,body)),out)
    assert report['native_charts']==4
    c1,c2,c3,c4=[s.chart for s in Presentation(out).slides[0].shapes if s.has_chart]
    from pptx.enum.chart import XL_CHART_TYPE
    assert c1.chart_type==XL_CHART_TYPE.COLUMN_STACKED and c2.chart_type==XL_CHART_TYPE.BAR_STACKED_100
    assert c3.chart_type==XL_CHART_TYPE.DOUGHNUT and c4.chart_type==XL_CHART_TYPE.BAR_CLUSTERED
    # percent charts store shares, so labels and later edits read as %
    shares=[list(s.values) for s in c2.series]
    assert [round(a+b,1) for a,b in zip(*shares)]==[100.0,100.0] and shares[0][0]==77.5
    C='{http://schemas.openxmlformats.org/drawingml/2006/chart}'
    first=c3.series[0]._element.findall(f'{C}dLbls/{C}dLbl')[0]
    assert first.find(C+'showPercent').get('val')=='1' and first.find(C+'showVal').get('val')=='0'
    assert str(c4.series[0].points[0].format.fill.fore_color.rgb)=='E85D3F'
    assert c4.plots[0].data_labels.number_format=='0.0"%"'
    with pytest.raises(ValueError,match='doughnut'):
        bad=dict(charts['c3'],series=charts['c1']['series'],categories=["2025","2026"])
        html_deck._assemble({'slides':[{'background':{'hex':'FFFFFF','alpha':1},'notes':'',
            'entries':[{'kind':'chart','box':{'x':0,'y':0,'w':300,'h':300},'name':'x','data':bad}]}]},tmp_path/'bad.pptx')


def test_box_shadow_becomes_native_shadow_and_inset_fails(tmp_path):
    source=html(tmp_path,'<div data-pptx="shape" style="position:absolute;left:100px;top:100px;width:300px;height:200px;'
                'background:#fff;border-radius:16px;box-shadow:0 8px 24px rgba(17,24,39,.12)"></div>')
    out=tmp_path/'shadow.pptx'
    html_deck._assemble(html_deck._measure(source),out)
    shape=next(s for s in Presentation(out).slides[0].shapes if s.shape_type==MSO_SHAPE_TYPE.AUTO_SHAPE)
    shadow=shape._element.spPr.find(f'{A}effectLst/{A}outerShdw')
    assert shadow.get('blurRad')=='228600' and shadow.get('dist')=='76200' and shadow.get('dir')=='5400000'
    assert shadow.find(f'{A}srgbClr').get('val')=='111827' and shadow.find(f'{A}srgbClr/{A}alpha').get('val')=='12000'
    for css in ('inset 0 2px 4px rgba(0,0,0,.2)','0 2px 4px 2px rgba(0,0,0,.2)','0 1px 2px #000, 0 4px 8px #000'):
        with pytest.raises(ValueError,match='그림자'):
            html_deck._measure(html(tmp_path,f'<div data-pptx="shape" style="width:100px;height:100px;background:#fff;box-shadow:{css}"></div>'))
    with pytest.raises(ValueError,match='boxShadow'):  # text and other elements still stop
        html_deck._measure(html(tmp_path,'<p data-pptx="text" style="box-shadow:0 2px 4px #000">그림자 글자</p>'))


def test_layout_notes_flag_repeated_compositions():
    def slide(*entries):
        return {'entries':[{'kind':k,'box':{'x':x,'y':y,'w':w,'h':h},'runs':[{'size':s}]} for k,x,y,w,h,s in entries]}
    table=('table',64,240,1152,330,16)
    chart=('chart',48,235,828,378,16)
    metric=('text',966,256,250,120,96)
    deck={'slides':[slide(chart,metric),slide(chart,metric),slide(table),slide(table),slide(table),slide(('text',60,160,840,300,72))]}
    notes=html_deck.layout_notes(deck)
    assert any(n.startswith('S1·S2') for n in notes)
    assert any(n.startswith('S3~S5: 3장 연속 표') for n in notes)
    varied={'slides':[slide(chart,metric),slide(table),slide(('image',0,0,640,720,0),('text',700,100,500,200,60))]}
    assert html_deck.layout_notes(varied)==[]


def test_shapes_carry_no_theme_shadow_and_table_lines_follow_css(tmp_path):
    source=html(tmp_path,'''<div data-pptx="shape" style="position:absolute;left:10px;top:10px;width:100px;height:60px;background:#eee;border-top:2px solid #111"></div>
    <table data-pptx="table" style="position:absolute;left:10px;top:120px;width:400px;border-collapse:collapse">
    <tr><td style="font-size:18px;line-height:30px">행 높이</td></tr></table>''')
    out=tmp_path/'plain.pptx'
    html_deck._assemble(html_deck._measure(source),out)
    shapes=Presentation(out).slides[0].shapes
    P='{http://schemas.openxmlformats.org/presentationml/2006/main}'
    assert all(s._element.find(P+'style') is None for s in shapes if not s.has_table)  # LibreOffice drew theme shadows
    cell=next(s.table for s in shapes if s.has_table).cell(0,0)
    assert cell.text_frame.paragraphs[0].line_spacing.pt==22.5  # 30px


def test_overlap_notes_use_glyph_extent(tmp_path):
    source=html(tmp_path,'''<p data-pptx="text" style="position:absolute;left:40px;top:40px;width:700px;font-size:40px">짧은 제목</p>
    <img data-pptx="image" src="pic.png" style="position:absolute;left:600px;top:20px;width:300px;height:200px">
    <table data-pptx="table" style="position:absolute;left:40px;top:300px;width:500px"><tr><td style="height:120px">표</td></tr></table>
    <p data-pptx="text" style="position:absolute;left:40px;top:400px;width:500px">표 아래 각주</p>''')
    Image.new('RGB',(30,20),'#999').save(tmp_path/'pic.png')
    notes=html_deck.overlap_notes(html_deck._measure(source))
    assert len(notes)==1 and '표' in notes[0] and '각주' in notes[0]  # the wide title box over the photo is not flagged


def test_render_finds_bundled_fonts_and_names_missing_ones(tmp_path):
    (tmp_path/'deck.assets'/'fonts').mkdir(parents=True)
    source=html(tmp_path,'<p data-pptx="text" style="font-family:\'NoSuchFace\'">글꼴 확인</p>')
    out=tmp_path/'deck.pptx'
    html_deck._assemble(html_deck._measure(source),out)
    assert 'NoSuchFace' in html_deck._deck_fonts(out)
    assert html_deck._font_dirs(out)==[(tmp_path/'deck.assets'/'fonts').resolve()]
    import os
    if shutil.which('fc-list'):
        assert html_deck._missing_fonts(['NoSuchFace'],dict(os.environ))==['NoSuchFace']


def test_company_template_layouts_master_art_and_logo_overlap(tmp_path):
    from pptkit import html_template
    template=Path(__file__).resolve().parents[1]/'evals'/'data'/'corp_template.pptx'
    source=html(tmp_path,'<p data-pptx="text" style="position:absolute;left:60px;top:200px">본문</p>'
                '<p data-pptx="text" style="position:absolute;left:1000px;top:40px;width:260px">로고 위 문구입니다</p>')
    page=source.read_text(encoding='utf-8')
    page=page.replace('<section class="slide">','<section class="slide" data-layout="표지" '
                      'style="background-image:url(layout-01.png)"><p data-pptx="text" '
                      'style="position:absolute;left:520px;top:300px">표지 제목</p></section><section class="slide">')
    source.write_text(page,encoding='utf-8')
    data=html_deck._measure(source)
    assert [s['layout'] for s in data['slides']]==['표지','']
    notes=html_template.template_notes(data,template)
    assert len(notes)==1 and notes[0].startswith("겹침 S2: '로고 위 문구") and 'Logo' in notes[0], notes
    out=tmp_path/'corp.pptx'
    report=html_deck._assemble(data,out,template)
    assert report['slides']==2 and report['template']=='corp_template.pptx'
    prs=Presentation(out)
    assert prs.slide_width==12192000 and len(prs.slides)==2  # sample slide dropped, old 16:9 size widened
    assert [s.slide_layout.name for s in prs.slides]==['표지','빈 화면']
    assert all(len(s.placeholders)==0 for s in prs.slides)
    logo=next(s for s in prs.slides[1].slide_layout.slide_master.shapes if s.name=='Logo')
    assert round(logo.left/9525)==1094  # master art scaled with the slide
    text=html_template.describe(template,render=False)
    assert 'accent1 #1F3A68' in text and '2-11: Brand band' in text and '7 빈 화면(기본)' in text
    narrow=Presentation(template)
    narrow.slide_width,narrow.slide_height=9144000,6858000
    narrow.save(tmp_path/'four-three.pptx')
    with pytest.raises(ValueError,match='16:9'):
        html_template.open_template(tmp_path/'four-three.pptx')
    with pytest.raises(ValueError,match="'없는' 레이아웃"):
        html_template.pick(html_template.open_template(template)[0],'없는')


def test_rebuild_stops_on_powerpoint_edits(tmp_path):
    source=html(tmp_path,'''<p id="title" data-pptx="text" style="position:absolute;left:60px;top:40px;width:900px">2026년 매출은 1,321억 원으로 전년 대비 12.5% 증가했고 수도권 비중은 65%입니다</p>
    <table data-pptx="table" style="position:absolute;left:60px;top:200px;width:400px;border-collapse:collapse">
    <tr><td>지역</td><td>매출</td></tr><tr><td>서울</td><td>120</td></tr></table>
    <div id="trend" data-pptx="chart" data-source="d" style="position:absolute;left:600px;top:200px;width:600px;height:400px"></div>
    <script type="application/json" id="d">{"type":"column","categories":["2025","2026"],
    "series":[{"name":"매출","values":[1174,1321]}],"source":"가상 데이터"}</script>''')
    out=tmp_path/'deck.pptx'
    build=lambda force=False: html_deck.run(SimpleNamespace(html_action='build',input=source,out=out,template=None,force=force))
    changes=lambda: html_deck.run(SimpleNamespace(html_action='changes',input=out))
    build()
    assert changes().startswith('빌드 이후 바뀐 내용이 없습니다')
    build()  # an untouched deck is simply rebuilt
    prs=Presentation(out)
    slide=prs.slides[0]
    title=next(s for s in slide.shapes if s.name=='title')
    title.text_frame.paragraphs[0].runs[0].text='2026년 매출은 1,321억 원으로 전년 대비 12.5% 증가했고 수도권 비중은 63%입니다'
    next(s for s in slide.shapes if s.has_table).table.cell(1,1).text='125'
    chart=next(s for s in slide.shapes if s.name=='trend').chart
    from pptx.chart.data import CategoryChartData
    data=CategoryChartData(); data.categories=['2025','2026']; data.add_series('매출',[1174,1330])
    chart.replace_data(data)
    prs.save(out)
    report=changes()
    assert "비중은 65%입니다' → '…" in report and "'120' → '125'" in report and "'매출': [1174.0, 1321.0] → [1174.0, 1330.0]" in report, report
    with pytest.raises(ValueError,match='3건 고쳐졌고, 그중 3건이 아직 HTML에 없습니다'):
        build()
    assert Presentation(out).slides[0].shapes[0].text_frame.text.endswith('63%입니다')  # nothing overwritten
    page=source.read_text(encoding='utf-8')
    source.write_text(page.replace('65%입니다','63%입니다').replace('<td>120</td>','<td>125</td>'),encoding='utf-8')
    with pytest.raises(ValueError,match='그중 1건이') as stop:  # only the chart value is still missing
        build()
    assert "'매출'" in str(stop.value) and '63%' not in str(stop.value)
    source.write_text(source.read_text(encoding='utf-8').replace('[1174,1321]','[1174,1330]'),encoding='utf-8')
    assert '모두 들어 있어 덮어씁니다' in build()
    assert changes().startswith('빌드 이후 바뀐 내용이 없습니다')
    prs=Presentation(out)
    next(s for s in prs.slides[0].shapes if s.has_table).table.cell(1,1).text='130'
    prs.save(out)
    assert '버리고 덮어씁니다' in build(force=True)
    foreign=tmp_path/'theirs.pptx'
    Presentation().save(foreign)
    with pytest.raises(ValueError,match='pptkit이 만든 기록이 없습니다'):
        html_deck.run(SimpleNamespace(html_action='build',input=source,out=foreign,template=None,force=False))


def test_change_list_aligns_inserted_slides_and_points_at_old_numbers():
    from pptkit import html_guard
    box=[0,0,100,40]
    a=[{'name':'t','box':box,'text':'울산만 3.2% 줄었습니다'},{'name':'tb','box':box,'cells':[['울산','-3.2%']]}]
    b=[{'name':'t','box':box,'text':'다음 단계'},{'name':'n','box':box,'text':'일정 확인'}]
    edited=[a[0],{'name':'tb','box':box,'cells':[['울산','-3.3%']]}]
    inserted=[{'name':'TextBox 1','box':box,'text':'참고 장표'}]
    found=html_guard.compare([a,b],[edited,inserted,b+[{'name':'TextBox 9','box':[96,576,576,38],'text':'메모'}]])
    html_guard._echoes(found,[edited,inserted,b])
    lines=[c['line'] for c in found]
    assert len(lines)==3 and lines[0].startswith("S1 tb 표 (1,2): '-3.2%' → '-3.3%'") and 'S1 t(3.2%)' in lines[0]
    assert lines[1].startswith("S2: 새 장표 '참고 장표'") and lines[2].startswith("S3: 새 도형 TextBox 9 '메모'")


def test_preview_rejects_chart_types_the_pptx_side_cannot_build(tmp_path):
    source=html(tmp_path,'''<div data-pptx="chart" data-source="d" style="position:absolute;left:0;top:0;width:600px;height:300px"></div>
    <script type="application/json" id="d">{"type":"stacked-percent","categories":["a"],"series":[{"name":"x","values":[1]}],"source":"가상"}</script>''')
    with pytest.raises(ValueError,match="차트 type 'stacked-percent'"):
        html_deck._measure(source)


def test_contrast_notes_use_what_is_painted_under_the_text(tmp_path):
    source=html(tmp_path,'''<div data-pptx="shape" style="position:absolute;left:0;top:0;width:600px;height:300px;background:#1F3A68"></div>
    <p data-pptx="text" style="position:absolute;left:20px;top:20px;color:#FFFFFF">진한 카드 위 흰 글자</p>
    <p data-pptx="text" style="position:absolute;left:20px;top:400px;font-size:16px;color:#AAAAAA">흐린 출처 문구</p>
    <p data-pptx="text" style="position:absolute;left:20px;top:500px;font-size:16px;color:#AAAAAA">두 번째 흐린 문구</p>
    <table data-pptx="table" style="position:absolute;left:700px;top:20px;width:400px;font-size:16px">
    <tr><th style="background:#EEF1F6;color:#FFFFFF">지역</th><td style="color:#1B2430">서울</td></tr></table>''')
    notes=html_deck.contrast_notes(html_deck._measure(source))
    assert len(notes)==2, notes  # the white text on the dark card passes; the two grey lines share one pair
    assert any("색 #AAAAAA / 배경 #FFFFFF" in n and "'흐린 출처" in n and "'두 번째" in n for n in notes)
    assert any("#FFFFFF / 배경 #EEF1F6" in n and "표 '지역'" in n for n in notes)


def test_slide_titles_alt_text_and_accessibility_notes(tmp_path):
    Image.new('RGB',(40,40),'#315ef5').save(tmp_path/'a.png')
    source=html(tmp_path,'''<h2 data-pptx="text" style="position:absolute;left:40px;top:20px;margin:0">분기 매출 요약</h2>
    <img data-pptx="image" src="a.png" alt="지역별 매장 사진" style="position:absolute;left:40px;top:200px;width:40px;height:40px">
    <img data-pptx="image" src="a.png" alt="" style="position:absolute;left:100px;top:200px;width:40px;height:40px">
    <img data-pptx="image" src="a.png" style="position:absolute;left:160px;top:200px;width:40px;height:40px">''')
    page=source.read_text(encoding='utf-8').replace('</section>','</section><section class="slide">'
        '<p data-pptx="text" data-title style="position:absolute;left:40px;top:20px">표시한 제목</p></section>'
        '<section class="slide"><p data-pptx="text" style="position:absolute;left:40px;top:20px">제목 없음</p></section>')
    source.write_text(page,encoding='utf-8')
    data=html_deck._measure(source)
    notes=html_deck.access_notes(data)
    assert notes[0].startswith('제목 없는 장표 S3:') and 'S1 image-4' in notes[1] and 'image-3' not in notes[1], notes
    out=tmp_path/'a.pptx'
    html_deck._assemble(data,out)
    prs=Presentation(out)
    assert [s.shapes.title.text if s.shapes.title else None for s in prs.slides]==['분기 매출 요약','표시한 제목',None]
    pics=[s for s in prs.slides[0].shapes if s.shape_type==MSO_SHAPE_TYPE.PICTURE]
    cnv=[p._element.nvPicPr.cNvPr for p in pics]
    assert cnv[0].get('descr')=='지역별 매장 사진' and 'decorative' in etree_str(cnv[1]) and cnv[2].get('descr') is None


def etree_str(el):
    from lxml import etree
    return etree.tostring(el).decode()


def test_change_list_reports_format_and_fill_edits():
    from pptkit import html_guard
    box=[0,0,100,40]
    old=[[{'name':'t','box':box,'text':'영남 17.4% 성장','runs':[['영남 17.4% 성장',40.0,True,'1B2430']]},
          {'name':'card','box':box,'fill':'EEF1F6'}]]
    new=[[{'name':'t','box':box,'text':'영남 17.4% 성장','runs':[['영남 ',40.0,True,'1B2430'],['17.4%',40.0,True,'C00000'],
                                                            [' 성장',40.0,True,'1B2430']]},
          {'name':'card','box':box,'fill':'FFF4E5'}]]
    found=html_guard.compare(old,new)
    assert [c['line'] for c in found]==["S1 t 서식 '17.4%': 색 #1B2430→#C00000","S1 card: 채우기 #EEF1F6 → #FFF4E5"]
    assert all(html_guard._carried(c,new,new) for c in found) and not any(html_guard._carried(c,old,new) for c in found)


def test_icons_become_native_curves_with_checks(tmp_path):
    from pptkit import icons
    source=html(tmp_path,'<div data-pptx="shape" style="position:absolute;left:0;top:0;width:200px;height:200px;background:#1F3A68"></div>'
                '<i data-pptx="icon" data-icon="users" style="position:absolute;left:20px;top:20px;width:64px;height:64px;color:#FFFFFF"></i>'
                '<i data-pptx="icon" data-icon="triangle-alert" aria-label="주의" style="position:absolute;left:300px;top:20px;'
                'width:48px;height:32px;color:#DDDDDD"></i>')
    data=html_deck._measure(source,tmp_path/'pv')
    found=[e for e in data['slides'][0]['entries'] if e['kind']=='icon']
    assert [e['icon'] for e in found]==['users','triangle-alert'] and found[1]['alt']=='주의'
    notes=html_deck.contrast_notes(data)
    assert len(notes)==1 and '아이콘 triangle-alert' in notes[0]  # white on navy passes, pale grey on white does not
    out=tmp_path/'i.pptx'
    report=html_deck._assemble(data,out)
    assert report['native_shapes']==3
    shapes=list(Presentation(out).slides[0].shapes)
    users,alert=shapes[1],shapes[2]
    xml=etree_str(users._element)
    assert 'custGeom' in xml and 'cubicBezTo' in xml and 'decorative' in xml and 'FFFFFF' in xml
    assert round(alert.width/9525)==32 and round(alert.left/9525)==308  # centred square in a 48x32 box
    assert alert._element.xpath('./*[1]/p:cNvPr')[0].get('descr')=='주의'
    assert icons.search('보안')[0]=='shield' and icons.resolve('bar-chart') and len(icons.load())>2000
    bad=html(tmp_path,'<i data-pptx="icon" data-icon="userz" style="position:absolute;width:20px;height:20px"></i>')
    with pytest.raises(ValueError,match="아이콘 'userz'이 없습니다. 비슷한 이름: user"):
        html_deck._measure(bad)


def test_korea_map_from_pivot_values_and_groups(tmp_path):
    from pptkit import html_bind, maps
    assert maps.match('서울특별시')=='KR-11' and maps.match('강원도')=='KR-42' and maps.match('수도권')=='group'
    assert maps.match('기타') is None and len(maps.load()['korea-sido']['regions'])==17
    spec={'map':'korea-sido','values':{'서울':120,'부산':40,'영남권':10,'제주':5},'unit':'억 원','source':'가상'}
    source=html(tmp_path,'<div data-pptx="map" data-source="m" style="position:absolute;left:600px;top:0;width:500px;height:700px"></div>'
                '<script type="application/json" id="m">'+json.dumps(spec,ensure_ascii=False)+'</script>')
    data=html_deck._measure(source,tmp_path/'pv')
    entry=[e for e in data['slides'][0]['entries'] if e['kind']=='map'][0]
    L=entry['layout']
    fills={r['short']:r['fill'] for r in L['regions']}
    assert fills['대구']==fills['울산']!=fills['부산'] and fills['서울']=='#1F3A68'  # 영남권 colours members; 부산's own value wins
    assert fills['세종']=='#D9DCE1' and any(i.get('text')=='자료 없음' for i in L['legend'])
    assert {l['lines'][0]['text'] for l in L['labels']}>={'서울','부산','강원'}
    out=tmp_path/'map.pptx'
    report=html_deck._assemble(data,out)
    assert report['native_maps']==1
    group=Presentation(out).slides[0].shapes[0]
    names=[s.name for s in group.shapes]
    assert sum(n.startswith('map:') for n in names)==17 and 'label:서울' in names
    assert '서울 120' in group._element.nvGrpSpPr.cNvPr.get('descr')
    bad=html(tmp_path,'<div data-pptx="map" data-source="m" style="position:absolute;width:300px;height:400px"></div>'
             '<script type="application/json" id="m">{"map":"korea-sido","values":{"서울":1,"평양":2}}</script>')
    with pytest.raises(ValueError,match='지도에 없는 지역·도시 이름: 평양'):
        html_deck._measure(bad)


def test_rounded_images_and_device_frames(tmp_path):
    from pptkit.html_parts import frame
    Image.new('RGB',(390,844),'#315ef5').save(tmp_path/'s.png')
    body=(frame('phone',800,60,560,'s.png','앱 홈 화면')
          +'<img data-pptx="image" src="s.png" alt="프로필" style="position:absolute;left:60px;top:60px;width:120px;height:120px;border-radius:50%">'
          +frame('browser',60,240,600,'s.png',None,'app.example.com'))
    data=html_deck._measure(html(tmp_path,body))
    imgs=[e for e in data['slides'][0]['entries'] if e['kind']=='image']
    assert [round(e['radius']) for e in imgs]==[35,60,10] and imgs[1]['round']
    out=tmp_path/'d.pptx'
    html_deck._assemble(data,out)
    pics=[s for s in Presentation(out).slides[0].shapes if s.shape_type==MSO_SHAPE_TYPE.PICTURE]
    geoms=[p._element.spPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}prstGeom') for p in pics]
    assert [g.get('prst') for g in geoms]==['roundRect','ellipse','roundRect']
    assert geoms[0][0][0].get('fmla')=='val 13672'  # 35px corner on a 256px-wide screen
    assert any(s.has_text_frame and s.text=='app.example.com' for s in Presentation(out).slides[0].shapes)
    uneven=html(tmp_path,'<img data-pptx="image" src="s.png" style="position:absolute;width:50px;height:50px;border-radius:8px 0 0 0">')
    with pytest.raises(ValueError,match='네 곳 모두 같은 반경'):
        html_deck._measure(uneven)


def test_world_map_names_groups_and_auto_pick(tmp_path):
    from pptkit import maps
    import pandas as pd
    assert maps.match('미국','world')=='USA' and maps.match('US','world')=='USA' and maps.match('호주','world')=='AUS'
    assert maps.match('대만','world')=='TWN' and maps.match('아세안','world')=='group' and maps.match('서울','world') is None
    assert maps.pick(['중국','미국','베트남'])=='world' and maps.pick(['서울','부산'])=='korea-sido'
    spec,unknown=maps.spec_from_pivot(pd.DataFrame({'v':[3,2,1]},index=['중국','미국','기타']),{},'x.csv')
    assert spec['map']=='world' and list(spec['values'])==['중국','미국'] and unknown==['기타']
    spec={'map':'world','values':{'아세안':50,'베트남':120,'미국':300},'source':'가상'}
    source=html(tmp_path,'<div data-pptx="map" data-source="m" style="position:absolute;left:0;top:0;width:1200px;height:640px"></div>'
                '<script type="application/json" id="m">'+json.dumps(spec,ensure_ascii=False)+'</script>')
    L=[e for e in html_deck._measure(source)['slides'][0]['entries'] if e['kind']=='map'][0]['layout']
    fill={r['code']:r['fill'] for r in L['regions']}
    assert fill['THA']==fill['SGP']!=fill['VNM'] and fill['FRA']==fill['BRA']  # 아세안 members share a colour; 베트남 has its own
    assert {l['code'] for l in L['labels']}=={'USA','VNM'} and L['title']=='세계 지도'  # world maps label valued countries only


def test_flags_resolve_copy_and_build(tmp_path):
    from pptkit.html_parts import flag_code, flags
    assert [flag_code(n) for n in ('미국','US','대만','홍콩','EU','잉글랜드','kr','아틀란티스')]==['us','us','tw','hk','eu','gb-eng','kr',None]
    deck=html(tmp_path,'')
    snippet=flags(['일본','대만','없는나라'],deck,left=40,top=40,size=30)+flags(['중국'],deck,left=300,top=40,size=48,round_=True)
    assert (tmp_path/'flags'/'4x3'/'jp.png').is_file() and (tmp_path/'flags'/'1x1'/'cn.png').is_file()
    assert '국기를 찾지 못함: 없는나라' in snippet and 'alt="대만 국기"' in snippet
    deck.write_text(deck.read_text(encoding='utf-8').replace('</section>',snippet+'</section>'),encoding='utf-8')
    data=html_deck._measure(deck)
    out=tmp_path/'f.pptx'
    report=html_deck._assemble(data,out)
    assert report['images']==3 and report['native_shapes']==3  # each flag sits on a hairline frame
    pics=[s for s in Presentation(out).slides[0].shapes if s.shape_type==MSO_SHAPE_TYPE.PICTURE]
    assert pics[-1]._element.spPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}prstGeom').get('prst')=='ellipse'


@pytest.mark.parametrize('page',['devices','schedule-org','working-artifacts','diagrams'])
def test_component_pages_pass_the_contract(page):
    data=html_deck._measure(html_deck.HERE/'system'/'components'/f'{page}.html')
    assert data['slides'] and not html_deck.contrast_notes(data) and not html_deck.overlap_notes(data)


def test_preset_shapes_match_their_css(tmp_path):
    body=''.join(f'<div data-pptx="shape" data-shape="{k}" style="position:absolute;left:{40+i*130}px;top:40px;width:120px;'
                 f'height:80px;background:#1F3A68;--tip:20px"></div>' for i,k in enumerate(['chevron','arrow','arrow-right','diamond','funnel','hexagon']))
    data=html_deck._measure(html(tmp_path,body))  # no system.css on this page: the shape rules are injected
    assert [e['preset'] for e in data['slides'][0]['entries']]==['chevron','arrow','arrow-right','diamond','funnel','hexagon']
    out=tmp_path/'s.pptx'
    html_deck._assemble(data,out)
    shapes=list(Presentation(out).slides[0].shapes)
    geoms=[s._element.spPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}prstGeom').get('prst') for s in shapes]
    assert geoms==['chevron','homePlate','rightArrow','diamond','trapezoid','hexagon']
    assert round(shapes[0].adjustments[0],2)==0.25 and shapes[4]._element.spPr.xfrm.get('flipV')=='1'
    bad=html(tmp_path,'<div data-pptx="shape" data-shape="cloud" style="position:absolute;width:20px;height:20px;background:#000"></div>')
    with pytest.raises(ValueError,match='data-shape는'):
        html_deck._measure(bad)


def test_emoji_search_and_render(tmp_path):
    from pptkit.html_parts import emoji, emoji_search
    assert emoji_search('축하')[0]=='party-popper' and emoji_search('1등')[0]=='1st-place-medal'
    assert emoji_search('🎉')[0]=='party-popper' and emoji_search('rocket')[0]=='rocket' and emoji_search('전구')[0]=='light-bulb'
    assert '축하: party-popper 🎉 파티' in emoji(['축하'])
    deck=tmp_path/'d.html'; deck.write_text('',encoding='utf-8')
    tags=emoji(['축하','성장','없는말없는말'],deck,left=10,top=20,size=40,across=True)
    assert (tmp_path/'emoji'/'party-popper.png').is_file() and 'alt="파티"' in tags and '찾지 못함: 없는말없는말' in tags
    from PIL import Image
    with Image.open(tmp_path/'emoji'/'party-popper.png') as im:
        assert im.size==(120,120) and im.mode=='RGBA' and im.getpixel((0,0))[3]==0  # 3x, transparent corners


def test_people_are_stable_per_name_and_render(tmp_path):
    from pptkit.html_parts import person_svg, people
    a,b=person_svg('김민준'),person_svg('김민준')
    assert a==b and a!=person_svg('이서연') and '#010203' not in a and person_svg('김민준','고민')!=a
    assert '#164F46' in person_svg('김민준',clothing='#164F46') and '#694D3D' in person_svg('김민준',skin='5')
    with pytest.raises(ValueError,match="head 'helmet'"):
        person_svg('x',head='helmet')
    deck=tmp_path/'d.html'; deck.write_text('',encoding='utf-8')
    tags=people(['김민준','이서연'],deck,size=60,across=True,circle=True)
    assert len(list((tmp_path/'people').glob('*.png')))==2 and tags.count('border-radius:50%')==4 and 'alt="이서연 일러스트"' in tags


def test_brand_logos_become_filled_vector_shapes(tmp_path):
    from pptkit.html_parts import brand_find, brands
    assert brand_find('카카오톡')[0]=='kakaotalk' and brand_find('Notion')[0]=='notion' and brand_find('google cloud')[0]=='googlecloud'
    assert brand_find('슬랙')==[]
    snippet=brands(['카카오톡','python','없는회사'],left=40,top=40,size=48)
    assert '상표' in snippet and '로고를 찾지 못함: 없는회사' in snippet and 'data-color="#FFCD00"' in snippet
    data=html_deck._measure(html(tmp_path,snippet))
    found=[e for e in data['slides'][0]['entries'] if e['kind']=='brand']
    assert [e['brand'] for e in found]==['kakaotalk','python'] and not html_deck.contrast_notes(data)  # logos keep their colours
    out=tmp_path/'b.pptx'
    report=html_deck._assemble(data,out)
    assert report['native_shapes']==2 and report['images']==0
    logo=Presentation(out).slides[0].shapes[0]
    xml=etree_str(logo._element)
    assert 'custGeom' in xml and 'FFCD00' in xml and xml.count('<a:path ')==1  # one path keeps the holes in TALK
    assert logo._element.xpath('./*[1]/p:cNvPr')[0].get('descr')=='KakaoTalk'
    assert 'data-color="#1B2430"' in brands(['notion'],mono='#1B2430')


def test_seoul_district_map_and_side_legend(tmp_path):
    from pptkit import maps
    assert maps.match('강남구','seoul-gu')=='Gangnam-gu' and maps.match('강남','seoul-gu')=='Gangnam-gu'
    assert maps.match('강남3구','seoul-gu')=='group' and len(maps.load()['seoul-gu']['regions'])==25
    assert maps.pick(['강남구','마포구','중구'])=='seoul-gu' and maps.pick(['서울','부산'])=='korea-sido'
    spec={'map':'seoul-gu','values':{'강남3구':40,'마포구':30,'은평구':5},'unit':'곳'}
    source=html(tmp_path,'<div data-pptx="map" data-source="m" style="position:absolute;left:0;top:0;width:1000px;height:560px"></div>'
                '<script type="application/json" id="m">'+json.dumps(spec,ensure_ascii=False)+'</script>')
    L=[e for e in html_deck._measure(source)['slides'][0]['entries'] if e['kind']=='map'][0]['layout']
    fill={r['code']:r['fill'] for r in L['regions']}
    assert fill['Gangnam-gu']==fill['Songpa-gu']==fill['Seocho-gu']!=fill['Mapo-gu']
    right_of_map=L['ox']+1000*L['s']
    assert min(i['x'] for i in L['legend'])>=right_of_map  # the legend stands beside the map, not on Gangnam


def test_map_points_from_cities_coordinates_and_regions(tmp_path):
    import pandas as pd
    from pptkit import maps
    assert maps.city('평택시','korea-sido')[0]=='평택' and maps.city('호치민','world')[0]=='호찌민' and maps.city('LA','world')
    spec,_=maps.spec_from_pivot(pd.DataFrame({'v':[420,120]},index=['평택','서울']),{},'x')
    assert spec['points']=={'평택':420.0,'서울':120.0} and 'values' not in spec
    spec={'map':'korea-sido','points':[{'name':'평택','value':420},{'name':'부산','value':110},{'name':'제주','value':15},
                                       {'name':'울릉 지사','lat':37.48,'lon':130.9}]}
    source=html(tmp_path,'<div data-pptx="map" data-source="m" style="position:absolute;left:600px;top:0;width:600px;height:700px"></div>'
                '<script type="application/json" id="m">'+json.dumps(spec,ensure_ascii=False)+'</script>')
    data=html_deck._measure(source)
    L=[e for e in data['slides'][0]['entries'] if e['kind']=='map'][0]['layout']
    pts={p['name']:p for p in L['points']}
    assert pts['평택']['r']>pts['부산']['r']>pts['제주']['r'] and not L['legend'] and not L['unknown']
    box=L['ox'],L['oy'],L['s']
    assert pts['울릉 지사']['x']>box[0]+800*box[2] and pts['울릉 지사']['y']<box[1]+150*box[2]  # inside the 울릉도·독도 box
    assert {r['fill'] for r in L['regions']}=={'#E4E9EF'} and {l['code'] for l in L['labels']}=={'point:'+n for n in pts}
    out=tmp_path/'p.pptx'
    html_deck._assemble(data,out)
    names=[s.name for s in Presentation(out).slides[0].shapes[0].shapes]
    assert sum(n.startswith('point:') for n in names)==4
    bad=html(tmp_path,'<div data-pptx="map" data-source="m" style="position:absolute;width:300px;height:400px"></div>'
             '<script type="application/json" id="m">{"map":"korea-sido","points":{"아틀란티스":1}}</script>')
    with pytest.raises(ValueError,match='지도에 없는 지역·도시 이름: 아틀란티스'):
        html_deck._measure(bad)


def test_infographic_parts_become_native_shapes(tmp_path):
    from pptkit import html_diagrams as hd
    body=(hd.pictogram('7/10',left=20,top=20,size=30)+hd.harvey([0,25,50,75,100],left=20,top=100,size=30)
          +hd.rating(4.5,left=20,top=160,size=30)+hd.progress(72,left=20,top=240,width=400,label='달성률'))
    assert body.count('data-pptx="icon"')==10 and body.count('#8C96A1')==3 and hd.pictogram('72%').count('#8C96A1')==3
    data=html_deck._measure(html(tmp_path,body))
    assert not html_deck.contrast_notes(data)
    out=tmp_path/'i.pptx'
    html_deck._assemble(data,out)
    shapes=list(Presentation(out).slides[0].shapes)
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    pies=[s for s in shapes if s._element.spPr.find(A+'prstGeom') is not None and s._element.spPr.find(A+'prstGeom').get('prst')=='pie']
    assert [round(p.adjustments[1]) for p in pies]==[0,54,108] and all(round(p.adjustments[0])==162 for p in pies)  # 12 o'clock, clockwise
    stars=[s for s in shapes if s._element.spPr.find(A+'prstGeom') is not None and s._element.spPr.find(A+'prstGeom').get('prst')=='star5']
    assert len(stars)==9 and sum('custGeom' in etree_str(s._element) for s in shapes if s.name.startswith('shape'))==1  # 5 pale + 4 full, 1 half


def _drawn(line):
    """Where PowerPoint draws a connector: the preset path in its box, flipped, then turned about the box centre."""
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    sp=line._element.spPr; x=sp.find(A+'xfrm'); geom=sp.find(A+'prstGeom')
    ox,oy=(int(x.find(A+'off').get(k))/9525 for k in ('x','y')); w,h=(int(x.find(A+'ext').get(k))/9525 for k in ('cx','cy'))
    gd=geom.find(A+'avLst').find(A+'gd')
    a=int(gd.get('fmla').split()[1])/100000*w if gd is not None else w/2
    local={'straightConnector1':[(0,0),(w,h)],'bentConnector2':[(0,0),(w,0),(w,h)],
           'bentConnector3':[(0,0),(a,0),(a,h),(w,h)]}[geom.get('prst')]
    r=math.radians(int(x.get('rot','0'))/60000); c,s=math.cos(r),math.sin(r)
    out=[]
    for px,py in local:
        px=w-px if x.get('flipH')=='1' else px; py=h-py if x.get('flipV')=='1' else py
        dx,dy=px-w/2,py-h/2
        out.append((ox+w/2+dx*c-dy*s, oy+h/2+dx*s+dy*c))
    return out


def test_connectors_follow_the_preview_route_and_glue_to_their_boxes(tmp_path):
    box=lambda i,x,y,extra='':(f'<div data-pptx="shape" id="{i}" style="position:absolute;left:{x}px;top:{y}px;width:120px;height:56px;'
                               f'background:#fff;border:2px solid #1F3A68{extra}"></div>')
    body=(box('a',80,80)+'<p data-pptx="text" data-in="a" style="position:absolute;left:84px;top:94px;width:112px;height:28px;'
          'font-size:18px;line-height:28px;text-align:center">시작 단계</p>'+box('b',320,80)+box('c',560,220)
          +'<div data-pptx="shape" data-shape="diamond" id="d" style="position:absolute;left:800px;top:200px;width:140px;height:96px;background:#DCE6F2"></div>'
          +box('f',800,460)+box('g',320,460)+'<div data-pptx="shape" id="o" style="position:absolute;left:1100px;top:500px;width:60px;height:60px;border-radius:50%;background:#333"></div>')
    links=[('ab','a','b',''),('bc','b','c',''),('cd','c','d',''),('df','d','f','data-from-side="bottom" data-to-side="top"'),
           ('fg','f','g','data-from-side="bottom" data-to-side="bottom" data-dash'),('gc','g','c','data-from-side="top" data-to-side="left"'),
           ('fb','f','b','data-from-side="left" data-to-side="bottom" data-arrow="both"'),('ga','g','a','data-from-side="left" data-to-side="left"'),
           ('fo','f','o','')]
    body+=''.join(f'<div data-pptx="connector" id="{n}" data-from="{a}" data-to="{b}" {x}></div>' for n,a,b,x in links)
    data=html_deck._measure(html(tmp_path,body))
    routes={e['name']:e['route'] for e in data['slides'][0]['entries'] if e['kind']=='connector'}
    assert routes['ab']['points']==[[200,108],[320,108]] and len(routes['bc']['points'])==4 and len(routes['gc']['points'])==3
    assert routes['fg']['points'][1][1]==540 and routes['ga']['points'][1][0]==56  # U turns 24px past the lower / outer box
    out=tmp_path/'c.pptx'
    html_deck._assemble(data,out)
    shapes={s.name:s for s in Presentation(out).slides[0].shapes}
    for name,route in routes.items():
        drawn=_drawn(shapes[name])
        assert all(abs(p-q)<1.5 for a,b in zip(drawn,route['points']) for p,q in zip(a,b)), (name,drawn,route['points'])
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    cnv=lambda n:shapes[n]._element.nvCxnSpPr.cNvCxnSpPr
    assert (cnv('df').find(A+'stCxn').get('id'),cnv('df').find(A+'stCxn').get('idx'))==(str(shapes['d'].shape_id),'2')
    assert cnv('df').find(A+'endCxn').get('idx')=='0' and cnv('fo').find(A+'endCxn') is None  # ovals stay unglued
    assert 'tailEnd' in etree_str(shapes['ab']._element) and 'headEnd' in etree_str(shapes['fb']._element)
    assert 'prstDash' in etree_str(shapes['fg']._element) and shapes['a'].text_frame.text=='시작 단계' and '시작 단계' not in [
        s.text_frame.text for s in shapes.values() if s.name!='a' and s.has_text_frame]
    bad=html(tmp_path,'<div data-pptx="connector" data-from="x" data-to="y"></div>')
    with pytest.raises(ValueError,match='data-from'):
        html_deck._measure(bad)


def test_flow_generator_lanes_decisions_and_return_arrows(tmp_path):
    from pptkit.html_diagrams import flow
    rows=[dict(label='요청 시작',lane='신청자',next='',kind='시작'),dict(label='요청서 작성',lane='신청자',next='',kind=''),
          dict(label='검토',lane='팀장',next='',kind=''),
          dict(label='예산 안인가?',lane='팀장',next='예:구매, 아니오：재무 검토',kind=''),
          dict(label='재무 검토',lane='재무팀',next='승인:구매, 반려:요청서 작성',kind='판단'),
          dict(label='구매',lane='구매팀',next='',kind=''),dict(label='완료',lane='구매팀',next='',kind='끝')]
    frag=flow(rows,top=150,height=480)
    assert frag.count('data-shape="diamond"')==2 and frag.count('data-pptx="connector"')==8 and '>재무팀<' in frag
    assert 'data-from-side="top" data-to-side="bottom"' in frag  # 반려 goes back up to 요청서 작성
    assert '>아니오<' in frag and 'data-from-side="bottom" data-to-side="left"' in frag  # the second answer leaves downward
    with pytest.raises(ValueError,match='목록에 없습니다'):
        flow([dict(label='A',lane='',next='B',kind='')])
    data=html_deck._measure(html(tmp_path,frag))
    assert not html_deck.overlap_notes(data) and not html_deck.contrast_notes(data)
    out=tmp_path/'f.pptx'
    html_deck._assemble(data,out)
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    lines=[s for s in Presentation(out).slides[0].shapes if s.shape_type==MSO_SHAPE_TYPE.LINE and s.name.startswith('flow')]
    glued=[l for l in lines if l._element.nvCxnSpPr.cNvCxnSpPr.find(A+'stCxn') is not None]
    assert len(lines)==8 and len(glued)==8


def test_qr_code_is_one_vector_shape_that_matches_the_matrix(tmp_path):
    from pptkit.html_parts import qr, qr_path
    frag=qr('https://example.com/s?id=7',left=900,top=200,size=220,label='설문 참여')
    body=('<div data-pptx="shape" style="position:absolute;left:860px;top:0;width:420px;height:720px;background:#164F46"></div>'
          +frag+'<i data-pptx="qr" data-qr="안녕 pptkit" style="position:absolute;left:100px;top:200px;width:200px;height:200px;display:block;color:#1F3A68"></i>')
    data=html_deck._measure(html(tmp_path,body))  # the hand-written one gets its SVG from the converter
    assert not html_deck.contrast_notes(data) and [e['qr'] for e in data['slides'][0]['entries'] if e['kind']=='qr']==[
        'https://example.com/s?id=7','안녕 pptkit']
    out=tmp_path/'q.pptx'
    html_deck._assemble(data,out)
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    codes=[s for s in Presentation(out).slides[0].shapes if s.name=='qr']
    assert len(codes)==2
    for shape,text in zip(codes,['https://example.com/s?id=7','안녕 pptkit']):
        _,n,rows=qr_path(text)
        path=shape._element.find(f'.//{A}path'); k=int(path.get('w'))/n
        grid=[[False]*n for _ in range(n)]
        pts=[]
        for op in path:
            if op.tag==A+'close':
                xs,ys=[p[0] for p in pts],[p[1] for p in pts]
                for r in range(round(min(ys)/k),round(max(ys)/k)):
                    for c in range(round(min(xs)/k),round(max(xs)/k)): grid[r][c]=True
                pts=[]
            else:
                pt=op.find(A+'pt'); pts.append((int(pt.get('x')),int(pt.get('y'))))
        assert grid==rows and shape._element.xpath('./*[1]/p:cNvPr')[0].get('descr')=='QR 코드: '+text
    assert '설문 참여' in [s.text_frame.text for s in Presentation(out).slides[0].shapes if s.has_text_frame]


def test_hand_drawn_marks_and_svg_paths_become_freeforms(tmp_path):
    from pptkit.sketch import mark
    assert mark('circle',100,100,200,80)==mark('circle',100,100,200,80)!=mark('circle',100,100,200,80,seed=7)
    with pytest.raises(ValueError,match='표시 종류'):
        mark('star',0,0,10,10)
    body=(mark('highlight',60,200,300,40)+'<p data-pptx="text" style="position:absolute;left:64px;top:200px;width:400px">핵심 문장</p>'
          +mark('circle',100,320,200,80)+mark('arrow',420,300,200,100,direction='up-right')+mark('box',700,300,300,100,color='#1F3A68')
          +'<i data-pptx="vector" aria-label="물결" style="position:absolute;left:100px;top:500px;width:400px;height:100px;display:block;color:#164F46">'
          '<svg viewBox="0 0 40 10"><path d="M0 5 Q10 0 20 5 T40 5 L40 10 L0 10 Z" fill="currentColor" fill-opacity="0.5"/></svg></i>')
    data=html_deck._measure(html(tmp_path,body))
    out=tmp_path/'m.pptx'
    html_deck._assemble(data,out)
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    shapes=list(Presentation(out).slides[0].shapes)
    kinds={s.name.split('-')[0]:s for s in shapes if s.name.startswith('vector')}
    groups=[s for s in shapes if s.shape_type==MSO_SHAPE_TYPE.GROUP]
    assert sorted(len(g.shapes) for g in groups)==[3,4]  # arrow: shaft and two head strokes; box: four sides
    free=[s for s in shapes if s.shape_type!=MSO_SHAPE_TYPE.GROUP and s._element.spPr.find(A+'custGeom') is not None]
    hl,loop,wave=free
    assert hl._element.spPr.find(f'{A}solidFill/{A}srgbClr/{A}alpha').get('val')=='45000'
    assert loop._element.find(f'.//{A}path').get('fill')=='none' and loop._element.spPr.find(A+'ln').get('cap')=='rnd'
    assert round(int(loop._element.spPr.find(A+'ln').get('w'))/9525,1)==3.0  # 3 px stroke
    assert abs(wave.width/9525-400)<1 and abs(wave.height/9525-100)<1 and wave._element.xpath('./*[1]/p:cNvPr')[0].get('descr')=='물결'
    assert 'decorative' in etree_str(loop._element)
    bad=html(tmp_path,'<i data-pptx="vector" style="position:absolute;width:20px;height:20px;display:block"><svg viewBox="0 0 2 2"><circle cx="1" cy="1" r="1"/></svg></i>')
    with pytest.raises(ValueError,match='path만'):
        html_deck._measure(bad)


def test_line_art_avatar_styles(tmp_path):
    import re as _re
    from pptkit.html_parts import avatar_svg, avatar_style, people, CALM
    for style,mouth in (('notionists','lips'),('lorelei','mouth')):
        a=avatar_svg(style,'김민준')
        assert a==avatar_svg(style,'김민준')!=avatar_svg(style,'이서연') and '{{' not in a and 'C0FF' not in a
        st=avatar_style(style); parts={}
        for k,v in st['parts'][mouth].items():
            for c in st['colors'].values(): v=v.replace(c['placeholder'],'#'+c['default'][0])
            parts[k]=v
        used={k for k,v in parts.items() for n in ('김민준','이서연','박지훈','최유나','정하늘','강도윤','윤서준','한지민') if v and v in avatar_svg(style,n)}
        assert used and used<=set(CALM[style][mouth])  # no tongues or grimaces by default
    assert avatar_svg('notionists','김민준',glasses='variant01')!=avatar_svg('notionists','김민준',glasses='')
    assert '#164F46' in avatar_svg('lorelei','이서연',hair='#164F46')
    with pytest.raises(ValueError,match='glasses'):
        avatar_svg('lorelei','x',glasses='monocle')
    deck=tmp_path/'d.html'; deck.write_text('',encoding='utf-8')
    with pytest.raises(ValueError,match='스타일'):
        people(['김민준'],deck,style='anime')
    with pytest.raises(ValueError,match='peeps'):
        people(['김민준'],deck,style='notionists',clothing='#000000')
    tags=people(['김민준','이서연'],deck,style='노션',circle=True,size=80)
    assert tags.count('<img')==2 and len(list((tmp_path/'people').glob('*.png')))==2


def test_solid_icons_fill_and_duotone(tmp_path):
    from pptkit import icons
    assert icons.solid_search('원화')[0]=='currency-krw' and icons.solid_resolve('trending-up')=='trend-up'
    assert all(icons.solid_search(k,1) for k in icons.KO)  # every Korean keyword reaches a solid icon too
    i=lambda name,w,x:(f'<i data-pptx="icon" data-icon="{name}" data-weight="{w}" style="position:absolute;left:{x}px;top:100px;'
                       'width:48px;height:48px;display:block;color:#164F46"></i>')
    body=i('calendar','fill',100)+i('currency-krw','duotone',200)+'<i data-pptx="icon" data-icon="calendar" style="position:absolute;left:300px;top:100px;width:48px;height:48px;display:block"></i>'
    data=html_deck._measure(html(tmp_path,body))  # no inline SVG: the converter draws them for the preview
    out=tmp_path/'s.pptx'
    html_deck._assemble(data,out)
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    fill,duo,line=list(Presentation(out).slides[0].shapes)
    assert len(fill._element.findall(f'.//{A}path'))==1 and fill._element.find(f'.//{A}path').get('fill') is None  # holes in one path
    assert duo.shape_type==MSO_SHAPE_TYPE.GROUP and len(duo.shapes)==2
    assert duo.shapes[0]._element.spPr.find(f'{A}solidFill/{A}srgbClr/{A}alpha').get('val')=='20000'
    assert line._element.find(f'.//{A}path').get('fill')=='none'  # the Lucide line icon is unchanged
    for bad,msg in ((i('calendar','bold',100),'fill 또는 duotone'),(i('no-such-icon','fill',100),'Phosphor')):
        with pytest.raises(ValueError,match=msg):
            html_deck._measure(html(tmp_path,bad))


def test_emoji_3d_index_and_download(tmp_path, monkeypatch):
    import io
    from pptkit import html_parts
    data=html_parts.emoji3d_set()
    assert len(data['commit'])==40 and set(data['paths'])==set(html_parts.emoji_set()['emoji'])
    assert data['paths']['party-popper']=='assets/Party popper/3D/party_popper_3d.png'
    seen=[]
    def fake(req,timeout):
        seen.append(req.full_url)
        if 'raw.githubusercontent' in req.full_url: raise OSError('blocked')  # a firewall that only lets the mirror through
        return io.BytesIO(b'\x89PNG\r\n\x1a\n'+b'0'*10)
    monkeypatch.setattr('urllib.request.urlopen',fake)
    deck=tmp_path/'d.html'; deck.write_text('',encoding='utf-8')
    tag=html_parts.emoji(['축하'],deck,style='3d')
    assert (tmp_path/'emoji'/'party-popper-3d.png').read_bytes().startswith(b'\x89PNG') and 'party-popper-3d.png' in tag
    assert 'Party%20popper' in seen[0] and 'cdn.jsdelivr.net' in seen[1]
    monkeypatch.setattr('urllib.request.urlopen',lambda req,timeout:(_ for _ in ()).throw(OSError('offline')))
    with pytest.raises(RuntimeError,match='--style flat'):
        html_parts.emoji(['로켓'],deck,style='3d')


def test_windows_font_check_and_user_install(tmp_path, monkeypatch):
    import sys, types
    from pptkit import html_fonts
    reg={}
    class Key:
        def __init__(s,root,path): s.k=(root,path)
        def __enter__(s): return s
        def __exit__(s,*a): return False
    def open_key(root,path):
        if (root,path) not in reg: raise OSError('no key')
        return Key(root,path)
    def create_key(root,path):
        reg.setdefault((root,path),{}); return Key(root,path)
    def enum_value(key,i):
        items=list(reg[key.k].items())
        if i>=len(items): raise OSError('done')
        return items[i][0],items[i][1],1
    def set_value(key,name,_,kind,value): reg[key.k][name]=value
    fake=types.SimpleNamespace(HKEY_LOCAL_MACHINE='HKLM',HKEY_CURRENT_USER='HKCU',REG_SZ=1,OpenKey=open_key,
                               CreateKey=create_key,EnumValue=enum_value,SetValueEx=set_value)
    monkeypatch.setitem(sys.modules,'winreg',fake)
    monkeypatch.setattr(sys,'platform','win32')
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path/'local')); monkeypatch.setenv('WINDIR',str(tmp_path/'win'))
    reg[('HKLM',html_fonts.REG)]={'Malgun Gothic & Malgun Gothic UI (TrueType)':'malgun.ttc'}
    assert html_fonts.missing(['맑은 고딕','Pretendard'])==['Pretendard']  # no fc-list on Windows: the registry answers
    html_fonts.install()
    fonts=tmp_path/'local'/'Microsoft'/'Windows'/'Fonts'
    assert (fonts/'Pretendard-Bold.otf').is_file() and (fonts/'Pretendard-Regular.otf').is_file()
    assert reg[('HKCU',html_fonts.REG)]['Pretendard Bold (OpenType)']==str(fonts/'Pretendard-Bold.otf')
    assert html_fonts.missing(['맑은 고딕','Pretendard'])==[]


def test_selftest_deck_lists_what_to_check(tmp_path):
    from pptkit.html_selftest import selftest
    msg=selftest(tmp_path/'st',render=False)
    prs=Presentation(tmp_path/'st'/'selftest.pptx')
    assert len(prs.slides)==19 and all(s.notes_slide.notes_text_frame.text.startswith('확인할 것:') for s in prs.slides)
    assert sum(1 for sh in prs.slides[17].shapes if sh.shape_type==MSO_SHAPE_TYPE.PICTURE and 'custGeom' in etree_str(sh._element))==3
    assert sorted(str(sh.chart.chart_type).split()[0] for sh in prs.slides[18].shapes if sh.has_chart)==['BUBBLE','PIE','RADAR_FILLED','XY_SCATTER']
    assert sorted(round(sh.rotation) for sh in prs.slides[16].shapes if sh.rotation)==[348,348,352,352,354,354]  # 17: turned stickers
    assert 'presetClass="path"' in etree_str(prs.slides[15]._element)  # the 16th slide shows the motions
    assert 'videoFile' in prs.slides[14].shapes._spTree.xml  # the 15th slide plays a clip
    assert not _schema_problems(tmp_path/'st'/'selftest.pptx')  # every part, against the ISO schema
    checklist=(tmp_path/'st'/'selftest-checklist.md').read_text(encoding='utf-8')
    assert checklist.count('\n19. ')==1 and '색 막대가 3초' in checklist and '상자를 아래로 끌어' in checklist and 'PDF에서도' in checklist and '띄어쓰기에서' in checklist and '글꼴' in msg


def test_combo_and_area_charts(tmp_path):
    spec={'type':'combo','categories':['2024','2025','2026'],'source':'가상',
          'series':[{'name':'성장률','values':[12.5,10.2,11.0],'as':'line','axis':'right','numberFormat':'0.0"%"'},
                    {'name':'매출','values':[1080,1190,1321]}]}
    area={'type':'stacked-area','categories':['1월','2월'],'source':'가상','series':[{'name':'앱','values':[20,24]},{'name':'웹','values':[15,16]}]}
    body=''.join(f'<div data-pptx="chart" data-source="{k}" style="position:absolute;left:{x}px;top:60px;width:500px;height:300px"></div>'
                 f'<script type="application/json" id="{k}">{json.dumps(v,ensure_ascii=False)}</script>'
                 for k,v,x in (('c1',spec,40),('c2',area,640)))
    data=html_deck._measure(html(tmp_path,body))
    out=tmp_path/'c.pptx'
    html_deck._assemble(data,out)
    combo,stack=[s.chart for s in Presentation(out).slides[0].shapes if s.has_chart]
    C='{http://schemas.openxmlformats.org/drawingml/2006/chart}'
    area_el=combo._chartSpace.find(f'.//{C}plotArea')
    assert [p.tag.split('}')[1] for p in area_el if p.tag.endswith('Chart')]==['barChart','lineChart']
    assert [s.name for s in combo.plots[0].series]==['매출'] and [s.name for s in combo.plots[1].series]==['성장률']
    axes=area_el.findall(C+'valAx')
    assert len(axes)==2 and axes[1].find(C+'axPos').get('val')=='r' and axes[1].find(C+'numFmt').get('formatCode')=='0.0"%"'
    assert combo.plots[1].data_labels.number_format=='0.0"%"' and combo.plots[1]._element.find(C+'marker').get('val')=='1'
    assert stack.chart_type==XL_CHART_TYPE.AREA_STACKED and not stack.plots[0].has_data_labels  # areas read by shape
    with pytest.raises(ValueError,match='combo'):
        html_deck._chart(None,{'data':{**spec,'series':spec['series'][:1]},'box':{}})


def _schema_problems(path):
    import importlib.util
    spec=importlib.util.spec_from_file_location('validate_pptx',Path(__file__).resolve().parents[1]/'scripts'/'validate_pptx.py')
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.check(path)


def test_animations_and_transitions(tmp_path):
    body=('<div data-pptx="shape" id="card" data-anim="fade" data-step="1" style="position:absolute;left:40px;top:40px;width:300px;height:80px;background:#E8EEEA"></div>'
          '<p data-pptx="text" data-in="card" data-anim="fade" data-step="1" style="position:absolute;left:50px;top:60px;width:280px">첫째</p>'
          '<p data-pptx="text" data-anim="rise" style="position:absolute;left:40px;top:200px;width:300px">둘째</p>'
          '<p data-pptx="text" data-anim="wipe" style="position:absolute;left:40px;top:300px;width:300px">셋째</p>')
    page=html(tmp_path,body).read_text(encoding='utf-8').replace('<section class="slide">','<section class="slide" data-transition="morph">')
    src=tmp_path/'a.html'; src.write_text(page,encoding='utf-8')
    data=html_deck._measure(src)
    out=tmp_path/'a.pptx'
    report=html_deck._assemble(data,out)
    assert report['animation_clicks']==3 and not _schema_problems(out)
    xml=etree_str(Presentation(out).slides[0]._element)
    assert xml.count('presetClass="entr"')==3 and xml.count('delay="indefinite"')==3  # the card and its text are one effect
    assert 'p159:morph' in xml and '<p:fade/>' in xml and 'ppt_y+.1' in xml and 'wipe(left)' in xml
    for bad,msg in (('data-anim="spin"','data-anim'),('data-anim="fade" data-step="x"','data-step')):
        with pytest.raises(ValueError,match=msg):
            html_deck._measure(html(tmp_path,f'<p data-pptx="text" {bad} style="position:absolute;left:0;top:0;width:100px">가</p>'))


def test_gradient_overlay_and_picture_shrinking(tmp_path):
    big=Image.new('RGB',(3000,2000),(40,90,140))
    for x in range(0,3000,7): big.paste((x%255,120,200-x%200),(x,0,x+3,2000))
    big.save(tmp_path/'photo.jpg',quality=95)
    side=Image.new('RGB',(300,200),(200,40,40)); side.paste((40,40,200),(0,0,150,200))
    e=Image.Exif(); e[0x0112]=6; side.save(tmp_path/'side.jpg',quality=95,exif=e)  # stored sideways, shown upright
    body=('<img data-pptx="image" src="photo.jpg" alt="" style="position:absolute;left:0;top:0;width:640px;height:360px;object-fit:cover">'
          '<img data-pptx="image" src="photo.jpg" data-keep alt="" style="position:absolute;left:700px;top:0;width:200px;height:200px;object-fit:cover">'
          '<img data-pptx="image" src="side.jpg" alt="" style="position:absolute;left:950px;top:0;width:200px;height:300px;object-fit:contain">'
          '<div data-pptx="shape" style="position:absolute;left:0;top:0;width:640px;height:360px;'
          'background:linear-gradient(90deg, rgba(10,20,30,0.9) 0%, rgba(10,20,30,0) 70%)"></div>'
          '<div data-pptx="shape" style="position:absolute;left:0;top:400px;width:200px;height:100px;background-color:#FFFFFF;'
          'background-image:linear-gradient(to bottom, rgba(0,0,0,0.5), rgba(0,0,0,0))"></div>')
    data=html_deck._measure(html(tmp_path,body))
    out=tmp_path/'g.pptx'
    report=html_deck._assemble(data,out)
    assert report['images_shrunk'][0]==2 and report['images_shrunk'][2]<report['images_shrunk'][1]/4  # the data-keep copy stays
    assert not _schema_problems(out)
    shapes=list(Presentation(out).slides[0].shapes)
    from PIL import Image as I
    cover,kept,side_pic=[I.open(BytesIO(s.image.blob)) for s in shapes[:3]]
    assert cover.width==1280 and kept.width==3000 and side_pic.size==(200,300)  # 2x the shown size; the turn applied
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    grad=shapes[3]._element.spPr.find(A+'gradFill')
    assert grad.find(A+'lin').get('ang')=='0' and [g.get('pos') for g in grad.iter(A+'gs')]==['0','70000']
    assert grad.find(f'.//{A}alpha').get('val')=='90000'
    over=shapes[4]._element.spPr.find(A+'gradFill')  # on white: the stops are mixed with the white below
    assert over.find(A+'lin').get('ang')=='5400000' and [c.get('val') for c in over.iter(A+'srgbClr')]==['808080','FFFFFF']
    bad=html(tmp_path,'<div data-pptx="shape" style="position:absolute;width:20px;height:20px;background:radial-gradient(red, blue)"></div>')
    with pytest.raises(ValueError,match='linear-gradient'):
        html_deck._measure(bad)


def test_waterfall_chart(tmp_path):
    spec={'type':'waterfall','categories':['2025','매출','원가','2026'],'source':'가상','negativeSign':'△',
          'series':[{'name':'영업이익','values':[120,45,-30,None]}]}
    data=html_deck._measure(html(tmp_path,'<div data-pptx="chart" data-source="w" style="position:absolute;left:40px;top:40px;width:600px;height:400px"></div>'
                                 f'<script type="application/json" id="w">{json.dumps(spec,ensure_ascii=False)}</script>'))
    out=tmp_path/'w.pptx'
    html_deck._assemble(data,out)
    frame=[s for s in Presentation(out).slides[0].shapes if s.has_chart][0]
    chart=frame.chart
    assert chart.chart_type==XL_CHART_TYPE.COLUMN_STACKED and not chart.has_legend and not _schema_problems(out)
    base,up,down,total=[list(s.values) for s in chart.plots[0].series]
    assert base==[0,120,135,0] and up==[0,45,0,0] and down==[0,0,30,0] and total==[120,0,0,135]
    C='{http://schemas.openxmlformats.org/drawingml/2006/chart}'
    sers=chart._chartSpace.findall(f'.//{C}ser')
    assert sers[0].find(f'{C}dLbls/{C}delete').get('val')=='1'  # the invisible base has no labels
    assert {f.get('formatCode') for f in sers[2].iter(C+'numFmt')}=={'"△"#,##0;;'}
    assert '증감 차트: 2025 120, 매출 45, 원가 -30, 2026 135' in frame._element.xpath('./*[1]/p:cNvPr')[0].get('descr')
    for values,msg in (([10,-30,None],'0 아래'),([10,None,None],'비울 수 없')):
        with pytest.raises(ValueError,match=msg):
            html_deck._waterfall({**spec,'categories':['a','b','c'],'series':[{'values':values}]})


def test_photo_search_pick_and_credit(tmp_path, monkeypatch):
    import io
    from pptkit import html_photos
    assert html_photos.query('서울 야경 drone') == ('seoul city night drone', [])
    assert html_photos.query('뀨뀨 회의')[1] == ['뀨뀨']
    webp=io.BytesIO(); Image.new('RGB',(400,300),(20,40,80)).save(webp,'WEBP')
    rows=[{'id':'a-1','url':'https://img/a.jpg','license':'cc0','title':'Seoul','creator':'kim','source':'rawpixel',
           'width':4000,'height':3000,'foreign_landing_url':'https://land/a'},
          {'id':'b-2','url':'https://img/b.jpg','license':'by','license_version':'4.0','title':'Han river','creator':'lee',
           'source':'flickr','width':3000,'height':2000,'foreign_landing_url':'https://land/b'},
          {'id':'c-3','url':'https://img/c.jpg','license':'by-nc','title':'no','source':'flickr'}]
    asked=[]
    def fake(req,timeout):
        url=req.full_url; asked.append(url)
        if '/v1/images/?' in url: return io.BytesIO(json.dumps({'results':rows}).encode())
        if url.endswith('/thumb/'): return io.BytesIO(webp.getvalue())
        return io.BytesIO(webp.getvalue())
    monkeypatch.setattr(html_photos,'urlopen',fake)
    deck=tmp_path/'d.html'; deck.write_text('',encoding='utf-8')
    listing=html_photos.photos('서울 야경',deck,allow_by=True)
    assert 'license=cc0%2Cpdm%2Cby' in asked[0] and 'by-nc' not in listing and (tmp_path/'photo-candidates.png').is_file()
    assert listing.count('\n')>=3 and '2. 3000x2000 CC BY' in listing
    tag=html_photos.photos('서울 야경',deck,pick=2,allow_by=True,width=800,height=450)
    saved=tmp_path/'photos'/'b-2.jpg'
    assert saved.read_bytes()[:3]==b'\xff\xd8\xff'  # WebP from the host, JPEG for PowerPoint
    assert 'src="photos/b-2.jpg"' in tag and 'alt="서울 야경 사진"' in tag and 'Han river / lee, CC BY 4.0' in tag  # credit on the slide
    assert 'b-2.jpg: Han river / lee, CC BY 4.0 (https://land/b)' in (tmp_path/'photos'/'CREDITS.md').read_text(encoding='utf-8')
    with pytest.raises(ValueError,match='영어'):
        html_photos.photos('뀨뀨',deck)


def test_korean_font_catalog_and_add(tmp_path, monkeypatch):
    from pptkit import html_fonts
    data=html_fonts.catalog()
    assert len(data['commit'])==40 and data['fonts']['nanum-pen']['family']=='Nanum Pen'  # the name PowerPoint matches
    assert html_fonts.find('고운바탕')=='gowun-batang' and html_fonts.find('NanumMyeongjo')=='nanum-myeongjo' and html_fonts.find('주아')=='jua'
    assert all(set(f['files'])<={'400','700'} for f in data['fonts'].values())
    fetched=[]
    def fake(path,commit):
        fetched.append(path)
        return b'Copyright OFL' if path.endswith('.txt') else b'\x00\x01\x00\x00' + b'0'*20
    monkeypatch.setattr(html_fonts,'_download',fake)
    deck=tmp_path/'d.html'; deck.write_text('',encoding='utf-8'); (tmp_path/'d.assets').mkdir()
    msg=html_fonts.add(['고운바탕','jua','뭐지'],deck)
    fonts=tmp_path/'d.assets'/'fonts'
    css=(fonts/'fonts.css').read_text(encoding='utf-8')
    assert css.count('@font-face')==3 and "font-family:'Gowun Batang';src:url('./GowunBatang-Bold.ttf')" in css and 'font-weight:700' in css
    assert (fonts/'OFL-jua.txt').is_file() and 'href="d.assets/fonts/fonts.css"' in msg and '찾지 못함: 뭐지' in msg
    html_fonts.add(['고운바탕'],deck)  # again: nothing downloaded twice, no duplicate rules
    assert (fonts/'fonts.css').read_text(encoding='utf-8').count('@font-face')==3 and len(fetched)==5
    assert {p.name for p in html_fonts.bundled(deck)}>={'GowunBatang-Regular.ttf','Jua-Regular.ttf','Pretendard-Bold.otf'}
    with pytest.raises(ValueError,match='--deck'):
        html_fonts.report(add_names=['주아'])


def test_planning_frameworks(tmp_path):
    from pptkit.html_frameworks import framework
    cases={'swot':['a; b','c','d','e'],'3c':['a','b','c'],'4p':['a','b','c','d'],'pest':['a','b','c','d','e','f'],
           '5forces':['a','b','c','d','e'],'bmc':['가']*9,'lean':['나']*9,
           'journey':['인지|검색|SNS|1|가격 없음|가격 표시','가입|가입|앱|-2|단계 많음|간소화','구매|주문|앱|1.5|없음|추천'],
           'okr':['목표|이유','구독 가구|8200|12000','재구매율|62|70']}
    body=''
    for kind,items in cases.items():
        body=framework(kind,items,top=20,height=660)
        data=html_deck._measure(html(tmp_path,body))  # no overflow, no contrast or overlap notes
        assert not html_deck.contrast_notes(data) and not html_deck.overlap_notes(data), kind
    assert framework('swot',['제목만 바꿈|가','나','다','라']).count('제목만 바꿈')==1
    assert framework('5forces',cases['5forces']).count('data-pptx="connector"')==4
    assert 'data-pptx="vector"' in framework('journey',cases['journey'])
    assert 'free below from top' in framework('4p',cases['4p'])  # short cards leave room for a takeaway
    for kind,items,msg in (('swot',['a'],'4개'),('pest',['a','b','c'],'4개'),('bmc',['a'],'9개'),('journey',['a|b|c|x'],'감정'),
                           ('okr',['목표'],'핵심 결과'),('kpi',[],'중 하나')):
        with pytest.raises(ValueError,match=msg):
            framework(kind,items)


def test_framework_variants(tmp_path):
    from pptkit.html_frameworks import framework
    swot=framework('swot',['[상] 거점; 재구매','[중] 이탈','[+] 1인 가구','[-] 플랫폼; [!] 규제'])
    assert '도움이 되는 요인' in swot and '외부' in swot and 'color:#17734A;font-weight:700">▲' in swot
    assert '도움이 되는 요인' not in framework('swot',['a','b','c','d'],plain=True)
    assert framework('tows',['s','w','o','t','so','wo','st','wt']).count('전략')>=4
    venn=framework('3c',['고객','자사','경쟁사','KSF|산지 신뢰'])
    assert venn.count('border-radius:')>=3 and 'rgba(' in venn and '산지 신뢰' in venn
    assert framework('4p',list('abcdefg')).count('data-icon=')==7
    forces=framework('5forces',['[상] a','[중] b','[하] c','[하] d','[상] e'])
    assert '강도 상' in forces and 'data-width="5"' in forces and 'data-width="1.5"' in forces
    assert framework('bmc',['가; 나']*9,notes=True).count('data-in="note-')==18
    okr=framework('okr',['목표 하나','결과|8|10|팀A','O:목표 둘','불량률|1.2|0.8↓|품질팀','매장|60|180'])
    assert 'OBJECTIVE 2' in okr and '1.2 / ≤0.8 · 주의' in okr and '60 / 180 · 위험' in okr and '8 / 10 · 정상' in okr
    for frag in (swot,venn,forces,okr):
        data=html_deck._measure(html(tmp_path,frag))
        assert not html_deck.contrast_notes(data)
    out=tmp_path/'v.pptx'
    html_deck._assemble(html_deck._measure(html(tmp_path,framework('bmc',['가; 나']*9,notes=True,top=20,height=660))),out)
    assert not _schema_problems(out)


def test_more_frameworks_and_seethrough_fill(tmp_path):
    from pptkit.html_frameworks import framework
    cases={'asis':['절차|전화 주문|앱 주문|-70%','재고|엑셀|실시간'],
           'tree':['원인 > 유입 > 광고','원인 > 유입 > 추천','원인 > 이탈 > 가입*'],
           'kpitree':['매출|100억|+5%|×','매출 > 고객 수|10만|+3%','매출 > 객단가|10만 원|+2%'],
           'risk':['파업|2|5|대체 계약','장애|3|4','유출|1|5'],
           'raci':['업무|기획|개발','정의|A|R','개발|C|A'],
           'bcg':['구독|18|1.8|620','밀키트|24|0.6|180','매장|2|0.4|120'],
           'ansoff':['a','b','c','d'],'valuechain':list('abcdefghi'),
           'fishbone':['이탈 48%','사람|인력 부족','방법|단계 7개','설비|느림']}
    for kind,items in cases.items():
        frag=framework(kind,items,top=40,height=600)
        data=html_deck._measure(html(tmp_path,frag))
        assert not html_deck.contrast_notes(data), kind
    tree=framework('tree',cases['tree'])
    assert tree.count('data-pptx="connector"')==5 and 'data-arrow="none"' in tree and 'border:2px solid' in tree  # * highlights
    assert framework('kpitree',cases['kpitree']).count('>×</p>')==1  # one operator between two children
    assert '<table data-pptx="table"' in framework('raci',cases['raci'])
    for kind,items,msg in (('tree',['a > b','c > d'],'뿌리'),('risk',['a|x|1'],'가능성'),('raci',['a|b','c'],'칸 수'),
                           ('asis',['a|b'],'현재'),('valuechain',['a'],'9개'),('fishbone',['a','b'],'둘 이상')):
        with pytest.raises(ValueError,match=msg):
            framework(kind,items)
    out=tmp_path/'see.pptx'  # an rgba background used to crash the build
    html_deck._assemble(html_deck._measure(html(tmp_path,framework('3c',['a','b','c','KSF|d'],top=40,height=600)+framework('bcg',cases['bcg'],top=40,height=600,left=700,width=500))),out)
    A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    alphas=[a.get('val') for s in Presentation(out).slides[0].shapes for a in s._element.iter(A+'alpha')]
    assert '10000' in alphas and '55000' in alphas and not _schema_problems(out)


def test_framework_depth_options(tmp_path):
    from pptkit.html_frameworks import framework
    tows=framework('tows',['a; b','c','d','e','S1×O1 핵심*','w','s','t'])
    assert 'S1. a' in tows and 'S2. b' in tows and 'O1. d' in tows and '<b>S1×O1 핵심</b>' in tows
    card=framework('4p',['제품*|꾸러미','b','c','d'],fourc=True,takeaway='체험을 늘립니다.',source='설문(가상)')
    assert '→ 고객 가치' in card and 'border:2.5px solid' in card and '시사점' in card and '자료: 설문(가상)' in card
    assert '산업 매력도 보통' in framework('5forces',['[상] a','[중] b','[하] c','[하] d','[상] e'])
    assert '산업 매력도' not in framework('5forces',['a','b','c','d','e'])
    journey=framework('journey',['#하는 일|채널|기분|고충|아이디어','a|b|c|1|d|e','f|g|h|-1|i|j','k|l|m|2|n|o'])
    assert '>하는 일<' in journey and '>아이디어<' in journey
    asis=framework('asis',['주문|전화|앱 개발|앱 주문|-70%'])
    assert '개선 과제' in asis and asis.count('data-shape="arrow-right"')==2
    assert 'CTR 1.2%' in framework('tree',['r > a > b|CTR 1.2%','r > a > c'])
    assert 'risk 3x3' in framework('risk',['a|중|상','b|하|하'])
    raci=framework('raci',['업무|기획|개발','정의|R|R','개발|A|R'])
    assert 'check 정의' in raci and '⚠' in raci
    bcg=framework('bcg',['구독|18|1.8|620|22|1.2','매장|2|0.4|120'])
    assert '구독 이동' in bcg and '이전 위치' in bcg
    for frag in (tows,card,asis,bcg):
        data=html_deck._measure(html(tmp_path,frag))
        assert not html_deck.contrast_notes(data)


def test_people_and_reasoning_frameworks(tmp_path):
    from pptkit.html_frameworks import framework
    cases={'positioning':['싸다|비싸다|범용|전문','우리*|1|1|3,3','A|-3|-2','B|2|-1'],
           'stakeholder':['경영진|9|8','지자체|8|3','협회|4|9'],
           '7s':['가치|신선함','전략|확장','구조|거점','시스템|추적','스타일|현장','인력|큐레이터','기술|예측'],
           'persona':['김지은|34세 · 회사원|시간이 없어요','목표|집밥','불편|비쌈','행동|앱 주문','채널|맘카페'],
           'empathy':['생각','보기','듣기','말','고충','이득','김지은'],
           'gap':['신뢰|3.1|4.5|점','편의|2.8|4.2|점'],
           'minto':['결론 > 근거1 > 세부1','결론 > 근거1 > 세부2','결론 > 근거2 > 세부3*']}
    for kind,items in cases.items():
        data=html_deck._measure(html(tmp_path,framework(kind,items,top=40,height=600)))
        assert not html_deck.contrast_notes(data), kind
    assert '목표 위치' in framework('positioning',cases['positioning']) and '집중 관리' in framework('stakeholder',cases['stakeholder'])
    assert framework('minto',cases['minto']).count('data-from-side="bottom"')==5 and '(+1.4)' in framework('gap',cases['gap'])
    for kind,items,msg in (('positioning',['a|b'],'왼쪽'),('7s',['a'],'7개'),('empathy',['a'],'6개'),('persona',['김'],'칸'),
                           ('gap',['a|x|1'],'gap 항목'),('minto',['a > b > c > d > e'],'4단계')):
        with pytest.raises(ValueError,match=msg):
            framework(kind,items)


def test_framework_reveal_files_and_checks(tmp_path):
    from pptkit.html_frameworks import framework, items_from_file, _num
    swot=framework('swot',['산지 직송','물류비','1인 가구','대형 마트'],takeaway='물류 거점이 관건',reveal=True)
    assert '<!--step' not in swot and sorted(set(re.findall(r'data-step="(\d+)"',swot)))==['1','2','3','4','5']
    assert 'data-anim' not in framework('swot',['a','b','c','d'])
    pptx=tmp_path/'reveal.pptx'
    html_deck._assemble(html_deck._measure(html(tmp_path,framework('okr',['목표|이유','고객|50|100','재구매|60|70'],top=40,height=600,reveal=True))),pptx)
    assert b'<p:timing' in Presentation(str(pptx)).slides[0].part.blob and not _schema_problems(pptx)
    (tmp_path/'risk.csv').write_text('리스크,가능성,영향,대응\n파업,2,5,대체 계약\n가격 급등,4,3,계약 재배\n앱 장애,3,4,이중화\n',encoding='utf-8')
    items=items_from_file(tmp_path/'risk.csv','risk')
    assert items[0]=='파업|2|5|대체 계약' and len(items)==3
    risk=framework('risk',items)
    assert risk.index('가격 급등')<risk.index('앱 장애')<risk.index('파업') and '#8A5300' in risk and '#B3261E' not in risk
    (tmp_path/'raci.csv').write_text('업무,기획,개발\n정의,A,R\n개발,C,A\n',encoding='utf-8')
    raci=framework('raci',items_from_file(tmp_path/'raci.csv','raci'))
    assert '역할별 업무량' in raci and 'R 1 · A 1' in raci
    gap=framework('gap',['가격|3.5|3.6|점','편의|2.8|4.6|점'])
    assert gap.index('편의')<gap.index('가격') and '최대 차이' in gap
    assert '평균 진척 75%' in framework('okr',['목표|이유','a|50|100','b|100|100'])
    assert _num('1,321억')==132100000000 and _num('7.8%')==0.078 and _num('없음') is None
    kpi=lambda total:[f'매출|{total}|+12%|×','매출 > 고객|63.7만|+8%','매출 > 객단가|20.7만 원|+4%']
    assert 'numbers add up' in framework('kpitree',kpi('1,321억')) and '하위 계산과' not in framework('kpitree',kpi('1,321억'))
    assert '하위 계산과 12% 차이' in framework('kpitree',kpi('1,500억'))


def test_decision_bsc_roadmap_pricing_golden_vpc(tmp_path):
    from pptkit.html_frameworks import framework, items_from_file
    bsc=['재무 > 매출*|매출 증가율|+15%','재무 > 원가|물류비|6%','고객 > 재구매|재구매율|70%|매출','고객 > 신뢰|클레임|0.8%|재구매',
         '프로세스 > 직송|직송 비중|60%|신뢰','프로세스 > 예측|오차|±10%|원가','학습 > 데이터|인력|5명|예측','학습 > 농가|협약|120곳|직송']
    cases={'decision':['대안|가격:50|품질:50','A안|5|3','B안|3|4.8'],
           'bsc':bsc,
           'roadmap':['Now|개편: 자유 변경*; [상] 결제 축소','Next|라이브; 기업 구독','Later|지역 확장'],
           'pricing':['라이트|월 9,900원|1인|배송; 반품; -선택','스탠다드*|월 19,900원|3인|배송 2회; 반품; 선택*','프로|월 34,900원|가족|매일; 반품; 선택'],
           'golden':['믿음','방법','제품'],
           'vpc':['저녁 차리기','시간 없음; 상함; 배송비','산지 확인; 소량','구독 박스','P2 2일 신선; P3 픽업','G1 생산자 정보','김지은']}
    for kind,items in cases.items():
        frag=framework(kind,items,top=40,height=600)
        assert not html_deck.contrast_notes(html_deck._measure(html(tmp_path,frag))), kind
    dec=framework('decision',cases['decision'])
    assert dec.index('A안')<dec.index('B안') and '품질 가중치 +10%p면 B안 1위' in dec and '(근소)' in dec
    assert 'robust' in framework('decision',['대안|가격:50|품질:50','A안|5|5','B안|2|2'])
    b=framework('bsc',bsc)
    assert 'all measured' in b and b.count('data-pptx="connector"')==6 and b.count('data-mid=')==1
    assert 'data-from-side="right" data-to-side="right"' in b and '원인에서 결과로' not in b
    flagged=framework('bsc',['재무 > 매출||','고객 > 재구매|재구매율|70%'])
    assert '⚠ 지표 없음' in flagged and '빈 관점 내부 프로세스, 학습과 성장' in flagged and '원인에서 결과로' in flagged
    assert '상자를 지나는 연결' in framework('bsc',bsc[:4]+['프로세스 > 직송|직송 비중|60%|신뢰, 원가']+bsc[5:])
    road=framework('roadmap',cases['roadmap'])
    assert road.count('3건')==0 and '2건' in road and '확정·진행 중' in road and 'linear-gradient' in road
    price=framework('pricing',cases['pricing'])
    assert '모든 요금제: 반품' in price and '>추천<' in price and '✗ 선택' in price
    assert 'G1' in framework('vpc',cases['vpc']) and '고충 3개 중 2개 해소(P1 남음)' in framework('vpc',cases['vpc'])
    (tmp_path/'d.csv').write_text('대안,가격:50,품질:50\nA안,5,3\nB안,3,4.8\n',encoding='utf-8')
    assert items_from_file(tmp_path/'d.csv','decision')[0]=='대안|가격:50|품질:50'
    (tmp_path/'b.csv').write_text('관점,목표,지표,목표값,연결\n재무,매출,증가율,15%,\n고객,재구매,재구매율,70%,매출\n',encoding='utf-8')
    assert items_from_file(tmp_path/'b.csv','bsc')==['재무 > 매출|증가율|15%|','고객 > 재구매|재구매율|70%|매출']
    out=tmp_path/'more.pptx'
    html_deck._assemble(html_deck._measure(html(tmp_path,framework('bsc',bsc,top=40,height=600))),out)
    assert not _schema_problems(out)
    for kind,items,msg in (('decision',['대안|가격','A|1'],'대안 2개'),('decision',['대안|가격|품질','A|1|2','B|2|1'],'이름:가중치'),
                           ('bsc',['매출|a|b'],'관점 > 목표'),('bsc',['재무 > 매출|a|b|없는 목표'],'없는 목표'),
                           ('roadmap',['a'],'2~5열'),('pricing',['a|b'],'이름\\|가격'),('golden',['a'],'3개'),('vpc',['a'],'6개')):
        with pytest.raises(ValueError,match=msg):
            framework(kind,items)


def test_market_funnel_priority_moscow_scenario_and_guide(tmp_path, capsys):
    from pptkit.html_frameworks import framework, guide, GUIDE, KINDS
    from pptkit import cli
    tam=['TAM|12조 원|온라인 신선식품','SAM|1.8조 원|수도권 구독|420만 가구 × 연 43만 원','SOM|540억 원|3년 점유|SAM × 3%']
    cases={'tam':tam,
           'aarrr':['획득|120,000|설치','활성화|48,000|첫 주문','유지|21,600|재구매','추천|3,200|초대','수익|15,000|구독'],
           'priority':['결제|5|2','예약|4|2','확장|5|5','배너|2|1','이전|2|5','검색|3|3'],
           'moscow':['결제; 구독 관리','예약','라이브','해외'],
           'scenario':['규제|완화|강화','수요|정체|성장','확장 (30%)|거점 2배','기준 (40%)*|계획대로','틈새 (20%)|소포장','방어 (10%)|집중']}
    for kind,items in cases.items():
        frag=framework(kind,items,top=40,height=600)
        assert not html_deck.contrast_notes(html_deck._measure(html(tmp_path,frag))), kind
    t=framework('tam',tam)
    assert 'numbers add up' in t and '= 1.8조' in t and '= 540억' in t and 'TAM의 15.0%' in t and 'SAM의 3.0%' in t
    off=framework('tam',[tam[0],'SAM|1.5조 원|수도권|420만 × 43만',tam[2]])
    assert '규모와 20% 차이' in off and 'numbers check: SAM 근거 20%, SOM 근거 17%' in off
    assert 'SOM > SAM' in framework('tam',[tam[0],'SAM|500억|a','SOM|540억|b'])
    assert '점유 가정의 근거 확인' in framework('tam',[tam[0],'SAM|1조|a','SOM|3,000억|b'])
    f=framework('aarrr',cases['aarrr'])
    assert 'worst 유지→추천 14.8%' in f and '최대 이탈' in f and '↑ 4.7배' in f and '전체 전환 12.5%' in f
    assert '>획득<' in framework('aarrr',['1000','400']) and '>활성화<' in framework('aarrr',['1000','400'])  # default stage names
    p=framework('priority',cases['priority'])
    assert 'quick wins 2' in p and p.index('>결제<')<p.index('>예약<')<p.index('>확장<')<p.index('>배너<')<p.index('>이전<')
    m=framework('moscow',['a; b; c; d','e','f','g'])
    assert 'must 57%' in m and '60% 이하 권장' not in m and '이번엔 제외' in m and '#E3E7EB' in m
    assert '60% 이하 권장' in framework('moscow',['a; b; c; d; e','f','g'])
    sc=framework('scenario',cases['scenario'])
    assert 'add up to 100%' in sc and '확률 합' not in sc and '▲ 성장 · 수요' in sc
    assert '⚠ 확률 합 110%' in framework('scenario',cases['scenario'][:2]+['a (40%)|x','b (30%)|y','c (20%)|z','d (20%)|w'])
    assert set(GUIDE)==set(KINDS)
    for kind,(_,_,example) in GUIDE.items():  # every example the guide prints runs as it is
        framework(kind,example)
    g=guide(['우선순위를','정하고'])
    assert g.startswith('priority') and 'pptkit html framework moscow "결제; 구독 관리"' in g
    assert guide(['시장','규모']).startswith('tam') and len(guide([]).splitlines())==len(KINDS)+1
    assert '맞는 프레임워크가 없습니다' in guide(['zzz'])
    cli.main(['html','frameworks','swot'])
    assert capsys.readouterr().out.startswith('swot · SWOT')
    for kind,items,msg in (('tam',['a'],'3개'),('tam',['TAM|많음|a','b|1|c','c|1|d'],'숫자'),('aarrr',['1'],'2~7'),
                           ('priority',['a|x|1'],'효과\\|노력'),('moscow',['a','b','c','d','e'],'2~4열'),('scenario',['a'],'6개'),
                           ('scenario',['규제','수요|a|b','a','b','c','d'],'축 이름')):
        with pytest.raises(ValueError,match=msg):
            framework(kind,items)


def test_framework_depth_residual_attitude_roots_scq_targets_mustpass_ipa(tmp_path):
    from pptkit.html_frameworks import framework
    risk=['콜드체인|4|5|이중 냉장 계약|물류팀|2,3','유출|2|5|권한 분리|보안팀|1,4','규제|3|4']
    stake=['지자체|9|8|-|개별 면담','경영진|8|6|+|월간 보고','상인회|5|9|0|상생 협약','언론|4|4']
    pos=['저가|프리미엄|소량|대량|원 크기 = 매출','A|7|4|1200','B|7.5|8|800','C*|8|7.4|300|8.5,6','D|3|3|2000']
    fish=['배송 지연','사람|이탈; 교육 부족*','방법|수기 배차*; 재계산','설비|차량 부족']
    minto=['S: 수도권 성장','C: 가입 둔화','Q: 어디로?','확장 > 수요 > 대기 4,200','확장 > 수요 > 검색 35%','확장 > 역량 > 생산자']
    funnel=['획득|120,000|설치','활성화|48,000|첫 주문|50%','유지|21,600|재구매|40','추천|3,200|초대']
    dec=['대안|보안:필수|비용:50|품질:50','A사|O|5|3','B사|X|5|5','C사|통과|3|4.8']
    ipa=['배송|4.6|3.1','신선|4.8|4.5','가격|4.2|3.4','포장|3.1|4.2','앱|3.5|3.0']
    cases={'risk':risk,'stakeholder':stake,'positioning':pos,'fishbone':fish,'minto':minto,'aarrr':funnel,'decision':dec,'ipa':ipa}
    for kind,items in cases.items():
        frag=framework(kind,items,top=40,height=600)
        assert not html_deck.contrast_notes(html_deck._measure(html(tmp_path,frag))), kind
    r=framework('risk',risk)
    assert 'exposure 42 → 22' in r and '20점 → 6점' in r and '대응: 이중 냉장 계약 · 담당: 물류팀' in r and '−48%' in r and '○ 대응 후' in r
    s=framework('stakeholder',stake)
    assert 'check 영향력 큰 반대 지자체' in s and '개별 설득 계획 필요' in s and '#B3261E' in s and '#17734A' in s
    assert s.index('>지자체<')<s.index('>상인회<')<s.index('>언론<')  # 집중 관리 before 정보 공유 before 모니터링
    assert 'check' not in framework('stakeholder',['a|9|8|+','b|2|3']).splitlines()[0]
    p=framework('positioning',pos)
    assert 'scale 0-10' in p and '원 넓이 = 매출' in p and '목표 위치' in p
    assert 'scale' not in framework('positioning',['a|b|c|d','x|1|2','y|-3|4']).splitlines()[0]
    f=framework('fishbone',fish)
    assert 'root 교육 부족, 수기 배차' in f and '사람 (2)' in f and '핵심 원인' in f and 'root' not in framework('fishbone',['문제','사람|이탈','b|c']).splitlines()[0]
    m=framework('minto',minto)
    assert 'check: 근거 하나뿐 역량' in m and '>상황<' in m and 'data-from="mt-scq2"' in m and 'data-step="' not in m
    assert 'check' not in framework('minto',['a > b > c','a > b > d','a > e > f','a > e > g']).splitlines()[0]
    a=framework('aarrr',funnel)
    assert 'below target 활성화' in a and '목표 50% 미달' in a and '목표 40%' in a and '목표 40% 미달' not in a
    d=framework('decision',dec)
    assert d.startswith('<!-- framework decision: A사') and 'knocked out B사' in d and '미충족' in d and '>탈락<' in d
    assert d.index('>A사')<d.index('>C사')<d.index('>B사')  # the knocked-out one ranks last
    one=framework('decision',['대안|보안:필수|비용:100','A|O|3','B|X|5'])
    assert '필수 기준을 충족한 대안은 A 하나' in one
    i=framework('ipa',ipa)
    assert 'focus 배송, 가격' in i and i.index('>배송<')<i.index('>가격<')<i.index('>신선<') and '차이 +1.5' in i
    for kind,items,msg in (('decision',['대안|보안:필수|비용:1','A|X|3','B|X|5'],'필수 기준'),('ipa',['a|1|2','b|2|3'],'3~12'),
                           ('ipa',['a|x|1','b|1|1','c|1|1'],'중요도\\|만족도')):
        with pytest.raises(ValueError,match=msg):
            framework(kind,items)


def test_no_broken_characters_fonts_language_and_wrapping(tmp_path):
    from pptkit import glyphs, textio
    from pptkit.html_fonts import missing
    import zipfile
    # pieces: what Pretendard lacks goes to a Windows font that has it; joiners stay with their emoji
    assert glyphs.split('⚠ 확률 前年 👍🏻 ✔ 🇰🇷', 'Pretendard') == [('⚠ 확률 ', None), ('前年 ', glyphs.HANJA),
        ('👍🏻 ', glyphs.EMOJI), ('✔ ', glyphs.SYMBOL), ('🇰🇷', glyphs.EMOJI)]
    assert glyphs.has('Pretendard', '⚠') and not glyphs.has('Gowun Batang', '前') and glyphs.korean('Gowun Batang')
    assert not glyphs.korean('Inter') and missing(['Pretendard', 'Segoe UI Emoji', 'Malgun Gothic'], set()) == ['Pretendard']
    # a deck saved as cp949 (Notepad "ANSI") still reads as Korean
    (tmp_path / 'ansi.md').write_bytes('# 매출 보고 ※'.encode('cp949'))
    assert textio.read(tmp_path / 'ansi.md') == '# 매출 보고 ※'
    system = html_deck.HERE / 'system'
    assert 'word-break:keep-all' in (system / 'system.css').read_text(encoding='utf-8')
    source = tmp_path / 'glyph.html'
    source.write_text(f'''<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{(system / 'tokens.css').as_uri()}">
    <link rel="stylesheet" href="{(system / 'system.css').as_uri()}"></head><body><section class="slide">
    <p data-pptx="text" style="left:64px;top:60px;width:900px;height:60px;font-family:Inter, Pretendard;font-size:28px">매출 前年 對比 👍 ✔ 완료</p>
    <p data-pptx="text" style="left:64px;top:160px;width:420px;height:140px;font-size:22px;line-height:32px">당일 수확한 제철 식재료를 소량으로 받아보는 정기 구독</p>
    <table data-pptx="table" style="left:640px;top:160px;width:500px;height:60px;border-collapse:collapse"><tr><td style="font-size:18px">구분 ✅</td></tr></table>
    <div data-pptx="chart" data-source="c1" style="left:64px;top:360px;width:600px;height:260px"></div>
    <script type="application/json" id="c1">{{"type":"bar","categories":["서울","부산"],"series":[{{"name":"매출","values":[3,5]}}],"source":"가상"}}</script>
    </section><script src="{(system / 'chart.umd.js').as_uri()}"></script><script src="{(system / 'charts.js').as_uri()}"></script></body></html>''',
                      encoding='utf-8')
    out = tmp_path / 'glyph.pptx'
    report = html_deck._assemble(html_deck._measure(source), out)
    assert report['glyph_fallback'] == {glyphs.HANJA: '前年對比', glyphs.EMOJI: '👍✅', glyphs.SYMBOL: '✔'}
    with zipfile.ZipFile(out) as z:
        slide = z.read('ppt/slides/slide1.xml').decode('utf-8')
        chart = next(z.read(n).decode('utf-8') for n in z.namelist() if n.startswith('ppt/charts/chart'))
        theme = z.read('ppt/theme/theme1.xml').decode('utf-8')
    assert '<a:latin typeface="Inter"/><a:ea typeface="Pretendard"/>' in slide  # Korean from the stack's Korean font
    assert re.search(r'lang="ko-KR"[^>]*><a:solidFill>.*?<a:t>매출 </a:t>', slide)
    assert re.search(r'<a:latin typeface="Malgun Gothic"/><a:ea typeface="Malgun Gothic"/><a:cs typeface="Malgun Gothic"/></a:rPr><a:t>前年 對比 </a:t>', slide)
    assert '<a:cs typeface="Segoe UI Emoji"/></a:rPr><a:t>✅</a:t>' in slide and 'eaLnBrk="0"' in slide
    assert '<c:lang val="ko-KR"/>' in chart and '<a:latin typeface="Pretendard"/><a:ea typeface="Pretendard"/>' in chart
    assert theme.count('<a:ea typeface="Pretendard"/>') == 2
    assert Presentation(out).slides[0].shapes[0].text_frame.text == '매출 前年 對比 👍 ✔ 완료'  # one text, several runs
    assert not _schema_problems(out)


def test_errc_canvas_stp_pdca_5why_pareto_breakeven_logic(tmp_path):
    from pptkit.html_frameworks import framework, GUIDE
    for kind in ('errc', 'canvas', 'stp', 'pdca', '5why', 'pareto', 'breakeven', 'logic'):
        frag = framework(kind, GUIDE[kind][2], top=40, height=600)
        assert not html_deck.contrast_notes(html_deck._measure(html(tmp_path, frag))), kind
    assert 'check 빈 칸 창조' in framework('errc', ['a', 'b', 'c', '창조|'])
    c = framework('canvas', GUIDE['canvas'][2])
    assert 'raise 산지 정보, 소량 구성' in c and '산지 정보 +3.5' in c and '곡선 차별화 부족' not in c
    flat = framework('canvas', ['a|b|c', '우리*|3|3|3', 'A|3|3|4', 'B|3|3|2'])
    assert '곡선 차별화 부족' in flat and '⚠ 경쟁 곡선과 거의 같습니다' in flat
    s = framework('stp', GUIDE['stp'][2])
    assert 'target 1인 가구 42% of total' in s and '“퇴근길 30분' in s and 'check' not in s.splitlines()[0]
    s2 = framework('stp', ['a|100|3', 'b*|50|2', 'c|30|4'])
    assert '표적보다 매력도 높은 a, c' in s2 and '포지셔닝 문장 없음' in s2
    assert '표적 미지정 → 매력도 가장 높은 c' in framework('stp', ['a|100|3', 'c|30|4', 'P: x'])
    p = framework('pdca', GUIDE['pdca'][2])
    assert 'now Check' in p and '지금 여기' in p and '배송 지연 줄이기' in p and p.count('data-pptx="connector"') == 4
    w = framework('5why', GUIDE['5why'][2])
    assert 'root 입고 검수가 수기로 진행된다' in w and '검수 스캐너' in w and 'data-to="why-fix"' in w
    assert '왜 2번뿐' in framework('5why', ['문제', '이유 1', '이유 2']) and '대책 없음' in framework('5why', ['p', 'a', 'b', 'c'])
    r = framework('pareto', ['기타|50', 'a|42', 'b|31', 'c|12', 'd|8'])
    assert 'vital few a, b, 기타' not in r and r.index('>a<') < r.index('>b<') < r.index('>기타<')  # 기타 stays last
    assert 'vital few a, b, c, d (4 of 5 causes, 65%); check: 기타 35%' in r and '원인을 더 나눠야' in r
    assert 'check' not in framework('pareto', GUIDE['pareto'][2]).splitlines()[0]
    b = framework('breakeven', GUIDE['breakeven'][2])
    assert 'bep 1만 개, 2억 원; margin 60%; profit 4,800만 원, margin of safety 29%' in b and '손익분기 미달' not in b
    loss = framework('breakeven', ['고정비|1억', '단가|1만 원', '변동비|5천 원', '판매량|1.5만 명'])
    assert 'check: 손익분기 미달' in loss and '예상 판매량이 손익분기보다 25% 적습니다' in loss and '2만 명' in loss
    l = framework('logic', GUIDE['logic'][2])
    assert 'check' not in l.splitlines()[0] and 'free below from top' in l and '수료율' in l
    assert 'check 지표 없음 성과, 영향' in framework('logic', ['a', 'b', 'c', 'd', 'e', 'f'])
    for kind, items, msg in (('errc', ['a'], '4개'), ('canvas', ['a|b|c', 'x|1|2|3'], '둘 이상'), ('canvas', ['a|b|c', 'x|1|2', 'y|1|2|3'], '칸 수'),
                             ('stp', ['a|1|2'], '둘 이상'), ('pdca', ['a', 'b'], '4개'), ('5why', ['a', 'b'], '2~5'),
                             ('pareto', ['a|1', 'b|x'], '원인\\|건수'), ('breakeven', ['고정비|1', '단가|1'], '모두'),
                             ('breakeven', ['고정비|1', '단가|1', '변동비|2'], '커야'), ('logic', ['a'], '5개')):
        with pytest.raises(ValueError, match=msg):
            framework(kind, items)


def test_framework_depth_baseline_portfolio_allocation_cost_traits_weights_rice_sensitivity_alignment(tmp_path):
    from pptkit.html_frameworks import framework, GUIDE
    for kind in ('okr', 'bcg', 'ansoff', 'valuechain', '7s', 'persona', 'gap', 'priority', 'breakeven'):
        frag = framework(kind, GUIDE[kind][2], top=40, height=600)
        assert not html_deck.contrast_notes(html_deck._measure(html(tmp_path, frag))), kind
    o = framework('okr', ['지역 1위|확장', '구독 가구|8200|12000|6000|성장팀', '재구매율(%)|62|70|55', '불량률(%)|6|4↓|8'])
    assert 'average 44%' in o and '6,000 → 8,200 / 12,000' in o and '>성장팀<' in o and 'check' not in o.splitlines()[0]
    assert '62 / 70' in framework('okr', ['a|b', 'x|62|70', 'y|1|2']) and 'O1 KR 1개' in framework('okr', ['a|b', 'x|1|2'])
    b = framework('bcg', ['구독|18|1.6|420', '픽업|9|0.6|180', '밀키트|14|0.3|60', 'PB|3|0.4|300'])
    assert 'star 44%, cash cow 0%' in b and '캐시카우 없음' in b and '개 매출 50%' in b and '매출 비중: 스타 44%' in b
    a = framework('ansoff', ['시장 침투 (50%)|a', '제품 개발* (20%)|b', '(15%)|c', '다각화 (35%)|d'])
    assert 'allocation 50/20/15/35' in a and '배분 합 120%' in a and '다각화 35%: 위험 큼' in a and '>시장 개발<' in a
    assert 'border:3px solid' in a and 'check' not in framework('ansoff', GUIDE['ansoff'][2]).splitlines()[0]
    v = framework('valuechain', GUIDE['valuechain'][2])
    assert 'cost 92%, margin 8%; largest 출하 물류' in v and '원가 24% · 최대' in v and '>8%<' in v
    assert '원가 합 104%' in framework('valuechain', ['a (50%)|x', 'b (54%)|y'] + ['c|z'] * 7)
    s = framework('7s', GUIDE['7s'][2])
    assert 'check 정렬 안 됨 구조' in s and '구조 ⚠' in s and '#B3261E' in s and '정렬 안 된 연결' in s
    assert 'check' not in framework('7s', ['a', 'b', 'c', 'd', 'e', 'f', 'g']).splitlines()[0]
    p = framework('persona', GUIDE['persona'][2])
    assert '2 traits' in p and '>성향<' in p and '>채널<' in p and '>품질 중시<' in p
    g = framework('gap', GUIDE['gap'][2])
    assert 'priority 산지 신뢰도, 불량률' in g and '우선 개선' in g and '달성 48%' in g and '3.1→1.5↓%' in g
    assert 'largest b' in framework('gap', ['a|3|4', 'b|1|4'])
    r = framework('priority', ['결제|5,000|2|80%|1', '확장|20000|3|50|8', '추천|8000|1|0.4|3'])
    assert 'RICE top 결제, 확장, 추천' in r and '확신 50% 미만 추천' in r and '8,000' in r and '3,750' in r
    e = framework('breakeven', GUIDE['breakeven'][2])
    assert '단가 −10% → 1.2만 개(+20%)' in e and '고정비 +10% → 1.1만 개(+10%)' in e and '변동비 +10% → ' in e
    assert '단가 −10% → 손익분기 없음' in framework('breakeven', ['고정비|1억', '단가|1만', '변동비|9,500'])
    for kind, items, msg in (('priority', ['a|1|1|1|0'], '0보다'), ('gap', ['a|x|1'], '중요도'),
                             ('persona', ['a|b|c'], '하나 이상')):
        with pytest.raises(ValueError, match=msg):
            framework(kind, items)


def test_detail_notes_catch_overlaps_hidden_text_spills_edges_and_bad_pictures(tmp_path):
    Image.new('RGB', (100, 60), '#336699').save(tmp_path / 'small.png')
    Image.new('RGB', (1000, 200), '#996633').save(tmp_path / 'wide.png')
    Image.new('RGB', (800, 600), '#669933').save(tmp_path / 'photo.png')
    body = '''
    <img data-pptx="image" src="photo.png" alt="a" style="position:absolute;left:64px;top:60px;width:400px;height:300px;object-fit:cover">
    <img data-pptx="image" src="photo.png" alt="b" style="position:absolute;left:400px;top:100px;width:300px;height:225px;object-fit:cover">
    <p data-pptx="text" style="position:absolute;left:760px;top:80px;width:300px;font-size:24px">가려지는 글</p>
    <div data-pptx="shape" style="position:absolute;left:740px;top:70px;width:360px;height:60px;background:#164F46"></div>
    <div data-pptx="shape" style="position:absolute;left:740px;top:200px;width:160px;height:50px;background:#EEF1F4"></div>
    <p data-pptx="text" style="position:absolute;left:750px;top:210px;width:400px;font-size:24px">상자보다 훨씬 긴 문장입니다</p>
    <p data-pptx="text" style="position:absolute;left:6px;top:660px;width:300px;font-size:18px">가장자리 글</p>
    <img data-pptx="image" src="small.png" alt="c" style="position:absolute;left:64px;top:400px;width:400px;height:240px;object-fit:cover">
    <img data-pptx="image" src="wide.png" alt="d" style="position:absolute;left:520px;top:400px;width:200px;height:200px;object-fit:cover">
    <img data-pptx="image" src="photo.png" alt="e" style="position:absolute;left:760px;top:400px;width:400px;height:150px;object-fit:fill">
    <img data-pptx="image" data-overlap src="photo.png" alt="f" style="position:absolute;left:1000px;top:380px;width:120px;height:90px;object-fit:cover">
    '''
    data = html_deck._measure(html(tmp_path, body))
    notes = '\n'.join(html_deck.detail_notes(data))
    assert '이미지(photo.png)와 이미지(photo.png)가 가로 64px·세로 225px 겹칩니다' in notes
    assert "글 '가려지는 글'가 뒤에 오는 색 상자에 가려집니다" in notes
    assert "글 '상자보다 훨씬 긴 문장입니'가 놓인 상자 밖으로" in notes
    assert "'가장자리 글'가 슬라이드 왼쪽 끝에서" in notes
    assert '이미지(small.png)가 원본(100×60px)의 4.0배로 늘어나 흐리게 보입니다' in notes
    assert '이미지(wide.png)의 80%가 잘려 보이지 않습니다' in notes
    assert '이미지(photo.png)의 가로세로 비율이 원본과 100% 달라 찌그러집니다' in notes
    assert notes.count('겹칩니다') == 1  # the data-overlap picture on top of the squashed one is meant
    for name in ('frameworks', 'diagrams', 'devices'):  # the specimens stay clean
        assert not html_deck.detail_notes(html_deck._measure(html_deck.HERE / 'system' / 'components' / f'{name}.html')), name
    line = '''<p data-pptx="text" style="position:absolute;left:200px;top:300px;width:300px;font-size:24px">선이 지나가는 이름</p>
    <div data-pptx="shape" style="position:absolute;left:300px;top:250px;width:2px;height:150px;background:#9AA3AD"></div>
    <div data-pptx="shape" style="position:absolute;left:700px;top:250px;width:2px;height:150px;background:#9AA3AD"></div>
    <div data-pptx="shape" style="position:absolute;left:640px;top:300px;width:140px;height:34px;background:#FFFFFF"></div>
    <p data-pptx="text" style="position:absolute;left:650px;top:302px;width:120px;font-size:20px">칩 위 이름</p>'''
    notes = html_deck.detail_notes(html_deck._measure(html(tmp_path, line)))
    assert notes == ["S1: 글 '선이 지나가는 이름' 위로 선이 지나갑니다. 글이나 선을 옮기세요."]  # the chipped name is fine


def test_panels_facts_and_intent_notes(tmp_path, capsys):
    from pptkit.html_panels import panels, facts, fits, muted, PATTERNS
    from pptkit.html_frameworks import framework
    from pptkit import cli
    for pattern in PATTERNS:
        frag = panels(pattern, ['가', '나', '다', '라'], ['매출|1,321억|+12%', '이탈|48%|−5%p 개선', '원가|8%|악화'])
        assert frag.startswith(f'<!-- panel {pattern}: 1 ') and 'secondary accent' in frag and 'fits: facts' in frag
        assert not html_deck.contrast_notes(html_deck._measure(html(tmp_path, frag))), pattern
    lead = panels('lead', ['결론 문장입니다', '근거 머리말'])
    assert '1 lead' in lead and '2 main' in lead and '>결론 문장입니다</p>' in lead and '>근거 머리말</p>' in lead
    kpi = panels('kpi-top', ['a', 'b'], ['매출|1|+12%', '이탈|48%|−5%p 개선', '원가|8%|+2%p 악화'])
    assert kpi.count('#17734A') == 2 and kpi.count('#B3261E') == 1  # the word decides, not the sign
    split = panels('split', ['A', 'B'], relations=['vs'])
    assert '>vs</p>' in split and split.count('height:2px;background:#164F46') == 0  # two equals: no primary rule
    assert panels('flow3', ['a', 'b', 'c'], relations=['왜?', '그래서']).count('data-shape="arrow-right"') == 2
    assert muted('#164F46') != '#164F46' and 'okr' in fits(376, 436) and 'bmc' not in fits(376, 436) and 'bmc' in fits(752, 436)
    f = facts(['48%|첫 주문 전 이탈', '14.8%|추천 전환'], 840, 214, 376, 436, '#164F46')
    assert f.count('color:#164F46') == 1 and '>첫 주문 전 이탈</p>' in f
    with pytest.raises(ValueError, match='2~4개'):
        panels('kpi-top', ['a'], ['x|1'])
    with pytest.raises(ValueError, match='구도는'):
        panels('grid9')
    cli.main(['html', 'panels'])
    assert '한 장에 의도가 둘 이상' in capsys.readouterr().out
    # intent check: three frameworks on one slide, two without panels, many big numbers, many charts
    three = framework('okr', ['a|b', 'x|1|2', 'y|1|2'], 64, 170, 360, 200) * 3
    src = html(tmp_path, three)
    assert '프레임워크 3개' in ''.join(html_deck.intent_notes(html_deck._measure(src), src))
    two = framework('okr', ['a|b', 'x|1|2', 'y|1|2'], 64, 170, 500, 300) + framework('okr', ['a|b', 'x|1|2', 'y|1|2'], 640, 170, 500, 300)
    src = html(tmp_path, two)
    assert 'panels split' in ''.join(html_deck.intent_notes(html_deck._measure(src), src))
    src = html(tmp_path, panels('split', ['a', 'b']) + two)
    assert not html_deck.intent_notes(html_deck._measure(src), src)
    big = ''.join(f'<p data-pptx="text" style="position:absolute;left:{64 + k * 220}px;top:300px;width:200px;font-size:44px">{k}0%</p>' for k in range(5))
    src = html(tmp_path, big)
    assert '큰 숫자·문장 5개' in ''.join(html_deck.intent_notes(html_deck._measure(src), src))
    page = html_deck.HERE / 'system' / 'components' / 'multi-intent.html'
    data = html_deck._measure(page)
    assert len(data['slides']) == 6 and not html_deck.intent_notes(data, page) and not html_deck.detail_notes(data)
    assert not html_deck.contrast_notes(data) and not html_deck.overlap_notes(data)


def test_no_errors_auto_fit_and_whole_frame_scaling(tmp_path):
    from pptkit.html_frameworks import framework, GUIDE, _shrink
    from pptkit import html_diagrams as hd
    # overflowing text: smaller type instead of a stop, reported; a little more: the box grows; far too much: still an error
    slight = '<p data-pptx="text" style="position:absolute;left:64px;top:100px;width:220px;height:30px;font-size:24px;line-height:30px">조금 긴 제목 문장입니다</p>'
    data = html_deck._measure(html(tmp_path, slight))
    assert data['fitted'] and data['fitted'][0]['to'] < 24 and '글자를 24→' in html_deck.fit_notes(data)[0]
    grow = '<p data-pptx="text" style="position:absolute;left:64px;top:100px;width:200px;height:24px;font-size:20px;line-height:24px">한 줄에 다 들어가지 않는 긴 설명 문장입니다</p>'
    data = html_deck._measure(html(tmp_path, grow))
    assert data['fitted'][0].get('grow') and '상자를' in html_deck.fit_notes(data)[0]
    with pytest.raises(ValueError, match='내용이 요소 크기'):
        html_deck._measure(html(tmp_path, '<p data-pptx="text" style="position:absolute;left:64px;top:100px;width:20px;height:20px">긴 한국어 텍스트 넘침</p>'))
    nofit = slight.replace('<p data-pptx="text"', '<p data-pptx="text" data-nofit')
    with pytest.raises(ValueError, match='내용이 요소 크기'):
        html_deck._measure(html(tmp_path, nofit))
    # frames in areas too small for them: drawn where they fit, shrunk whole, never refused or overflowing
    assert _shrink('swot', 752, 436)[2] == 1.0 and _shrink('vpc', 376, 436)[2] < 1
    for kind in ('bmc', 'vpc', '5forces', 'roadmap', 'moscow', 'breakeven'):
        frag = framework(kind, GUIDE[kind][2], 64, 170, 376, 436, '#164F46')
        data = html_deck._measure(html(tmp_path, frag))
        assert not html_deck.detail_notes(data) and not html_deck.overlap_notes(data), kind
    small = framework('vpc', GUIDE['vpc'][2], 64, 170, 376, 436, '#164F46')
    assert 'scaled' in small.splitlines()[0]
    src = html(tmp_path, small)
    assert '줄였습니다' in ''.join(html_deck.intent_notes(html_deck._measure(src), src))
    rows = [dict(zip(('label', 'lane', 'next', 'kind'), r)) for r in
            [('시작', 'A', '', '시작'), ('검토', 'A', '', ''), ('판단?', 'B', '예:승인, 아니오:반려', '판단'), ('승인', 'B', '', ''),
             ('반려', 'C', '', ''), ('보완', 'C', '', ''), ('끝', 'C', '', '끝')]]
    for frag in (hd.flow(rows, 64, 170, 376, 436, '#164F46'), hd.diagram('cycle', ['계획|목표', '실행|시범', '점검|지표', '개선|기준'], 64, 170, 376, 436),
                 hd.diagram('matrix', ['결제 흐름 개선|80|70', '온보딩 개편|65|55', '알림 문구 수정|20|30'], 64, 170, 376, 436)):
        data = html_deck._measure(html(tmp_path, frag))
        assert 'scaled' in frag.splitlines()[0] and not html_deck.detail_notes(data) and not html_deck.overlap_notes(data)


def test_parts_take_the_deck_accent_and_migrate_updates_old_decks(tmp_path, monkeypatch, capsys):
    from pptkit.html_accent import deck_accent, accent
    from pptkit.html_migrate import migrate, outdated, STAMP
    from pptkit import cli, __version__
    monkeypatch.setenv('PPTKIT_HOME', str(tmp_path / 'home'))  # no profile: the fallback is navy
    folder = tmp_path / 'one'
    folder.mkdir()
    cli.main(['html', 'init', str(folder / 'deck.html'), '--design', 'product'])
    capsys.readouterr()
    assert (folder / 'deck.assets' / STAMP).read_text(encoding='utf-8').strip() == __version__ and not outdated(folder / 'deck.html')
    assert deck_accent(folder / 'deck.html') == ('#FF653B', 'product')
    page = (folder / 'deck.html').read_text(encoding='utf-8')
    (folder / 'deck.html').write_text(page.replace('</head>', '<style>.product{--accent:#0055a4}</style></head>', 1), encoding='utf-8')
    assert deck_accent(folder / 'deck.html')[0] == '#0055A4'  # the deck's own override wins over its tokens
    assert accent(None, None) == ('#1F3A68', 'default') and accent('#C00000') == ('#C00000', 'given')
    (tmp_path / 'home').mkdir()
    (tmp_path / 'home' / 'profile.yaml').write_text('brand: "#7A1F5C"\n', encoding='utf-8')
    assert accent(None, None) == ('#7A1F5C', 'profile brand')
    monkeypatch.chdir(folder)  # the one deck in this folder
    cli.main(['html', 'framework', 'swot', 'a', 'b', 'c', 'd'])
    first = capsys.readouterr().out.splitlines()[0]
    assert first.endswith('; accent #0055A4 (deck.html product) -->')
    cli.main(['html', 'facts', '48%|이탈', '--accent', '#123456'])
    assert 'accent #' not in capsys.readouterr().out.splitlines()[0]  # a given colour needs no note
    # an older deck: runtime copy without the Korean wrapping rule, its own colours and a picture
    assets = folder / 'deck.assets'
    css = assets / 'system.css'
    css.write_text(css.read_text(encoding='utf-8').replace(';word-break:keep-all;overflow-wrap:anywhere', ''), encoding='utf-8')
    (assets / STAMP).unlink()
    (assets / 'tokens.css').write_text((assets / 'tokens.css').read_text(encoding='utf-8') + '\n/* mine */', encoding='utf-8')
    (assets / 'photo.png').write_bytes(b'png')
    assert outdated(folder / 'deck.html') == ['system.css']
    assert '갱신 deck.assets의 런타임 파일 1개(system.css)' in ''.join(html_deck._runtime_notes(folder / 'deck.html'))
    dry = migrate(folder / 'deck.html', dry_run=True)
    assert '바꿈: system.css' in dry and '그대로 둠: tokens.css' in dry and 'keep-all' not in css.read_text(encoding='utf-8')
    done = migrate(folder / 'deck.html')
    assert 'keep-all' in css.read_text(encoding='utf-8') and (assets / '.pptkit-backup' / f'before-{__version__}' / 'system.css').is_file()
    assert (assets / 'tokens.css').read_text(encoding='utf-8').endswith('/* mine */') and (assets / 'photo.png').read_bytes() == b'png'
    assert (assets / STAMP).read_text(encoding='utf-8').strip() == __version__ and '다음: pptkit html preview' in done
    assert '이미 이 버전' in migrate(folder / 'deck.html')
    migrate(folder / 'deck.html', tokens=True)
    assert not (assets / 'tokens.css').read_text(encoding='utf-8').endswith('/* mine */')
    with pytest.raises(ValueError, match='init으로 만든 덱만'):
        migrate(tmp_path / 'nothing.html')


PORTFOLIO = {
    'profile': ['김하늘|프로덕트 디자이너|데이터로 사용 흐름을 고치는 디자이너', '연락처|haneul@example.com; github.com/haneul; 010-1234-5678',
                '강점|사용성 테스트 40회 진행; 디자인 시스템 구축·운영; SQL로 직접 지표 확인', '학력|OO대학교 시각디자인 (2019 졸업)',
                '도구|Figma; Notion; Jira; SQL; Python; Miro'],
    'career': ['2023.03–현재|핀테크 A사|프로덕트 디자이너|가입 흐름 개편으로 전환율 +18%; 디자인 시스템 컴포넌트 120개 정리',
               '2021.01–2023.02|커머스 B사|UX 디자이너|장바구니 이탈 -12%p; A/B 테스트 30건 설계', '2019.07–2020.12|에이전시 C|주니어 디자이너|공공기관 웹 리뉴얼 6건'],
    'skills': ['디자인|Figma|5|디자인 시스템 2개 구축', '디자인|프로토타이핑|4|ProtoPie 실무 3년', '디자인|사용성 테스트|4|40회 진행',
               '데이터|SQL|3|대시보드 쿼리 직접 작성', '데이터|Google Analytics|3|퍼널 분석', '협업|Jira|4|스프린트 운영', '협업|Notion|5|팀 위키 설계'],
    'case': ['가입 흐름 개편|7단계 가입을 3단계로 줄여 첫 송금까지 걸리는 시간을 단축', '기간|2023.04–2023.09 (6개월)', '역할|리드 디자이너',
             '팀|디자이너 2명, 개발자 4명, PM 1명', '기여도|60%', '도구|Figma; Amplitude; Jira', '링크|example.com/case',
             '문제|가입 완료율 41%; 본인 인증 단계 이탈이 전체 이탈의 절반', '접근|이탈 구간 퍼널 분석; 인증 순서를 송금 직전으로 이동; 사용성 테스트 12회',
             '결과|가입 완료율 +18%p; 첫 송금까지 시간 -42%; 고객 문의 월 320건 감소', '배운 점|정량 지표로 우선순위를 정하고 정성 테스트로 해법을 검증'],
    'stats': ['40회|사용성 테스트|직접 설계·진행', '+18%p|가입 완료율 개선|핀테크 A사', '120개|디자인 시스템 컴포넌트|3개 제품에 적용', '30건|A/B 테스트 설계'],
    'compare': ['이전 · 7단계|모든 정보를 가입 때 한 번에||본인 인증에서 이탈의 절반; 입력 칸 6개', '이후 · 3단계|번호 하나로 시작||첫 화면 입력 칸 1개; 인증은 첫 송금 때',
                '가입 완료율|41%|59%', '첫 화면 입력 칸|6개|1개', '첫 송금까지|4분 10초|2분 25초'],
    'quote': ['사용자 데이터를 직접 뽑아 와서 회의의 방향을 바꾸는 디자이너입니다. 함께 일하면 결정이 빨라집니다.|박서준|핀테크 A사 PM',
              '개발 제약을 먼저 묻고 대안을 두 개씩 들고 옵니다.|이도윤|핀테크 A사 프론트엔드 개발자'],
    'projects': ['가입 흐름 개편|2023 · 리드 디자이너|가입 완료율 +18%p||example.com/signup', '디자인 시스템|2022 · 공동 리드|컴포넌트 120개 정리',
                 '장바구니 개선|2022 · UX 디자이너|이탈 -12%p', '공공 웹 리뉴얼|2020 · 주니어|접근성 인증 획득',
                 '사내 대시보드|2021 · 디자이너|조회 시간 -30%', '브랜드 앱 아이콘|2020 · 디자이너|스토어 평점 4.6'],
}


@pytest.mark.parametrize('size', [(1152, 480), (900, 420), (700, 400)])
def test_portfolio_parts_fit_without_notes(tmp_path, size):
    from pptkit.html_portfolio import portfolio
    for accent in ('#1F3A68', '#E64D2D', '#C9F46A'):  # navy, the editorial orange, a lime made for dark slides
        for kind, items in PORTFOLIO.items():
            data = html_deck._measure(html(tmp_path, portfolio(kind, items, 64, 170, *size, accent)))
            if kind == 'compare':  # the same with real screenshots in phone frames
                shots = Path(html_deck.__file__).parent / 'html_runtime' / 'system' / 'assets'
                framed = [items[0].replace('||', f'|{(shots / "ui-signup-before.png").as_posix()}|', 1),
                          items[1].replace('||', f'|{(shots / "ui-signup-after.png").as_posix()}|', 1)] + items[2:]
                more = html_deck._measure(html(tmp_path, portfolio(kind, framed, 64, 170, *size, accent, 'phone')))
                assert not (html_deck.overlap_notes(more) + html_deck.detail_notes(more) + html_deck.fit_notes(more)), (size, accent)
            notes = (html_deck.contrast_notes(data) + html_deck.overlap_notes(data) + html_deck.detail_notes(data)
                     + html_deck.fit_notes(data))
            assert not notes, (kind, accent, size, notes)


def test_portfolio_checks_counts_and_refusals():
    from pptkit.html_portfolio import GUIDE, KINDS, _delta, _href, guide, portfolio
    career = portfolio('career', ['2024.01–현재|A|r', '2020.01–2022.06|B|r', '2021.12-2023.01|C|r'])
    assert 'C→A 사이 11개월 공백' in career and 'B·C 7개월 겹침' in career and '학업·창업·휴식' in career
    assert '⚠' not in career and '⚠' not in portfolio('skills', ['a|Figma|5', 'a|SQL|5', 'b|X|5'])  # checks stay in the comment, never on the slide
    assert portfolio('career', ['2020.01–2020.12|A|r']).startswith('<!-- portfolio career: 1 role, 1년')
    skills = portfolio('skills', ['a|Figma|5', 'a|SQL|상', 'b|Excel|100%'])
    assert '최고 수준이 3개 중 3개' in skills and '근거 없는 수준 3개' in skills
    assert 'check' not in portfolio('skills', ['a|Figma|5|2년', 'a|SQL|3|쿼리', 'b|Excel|하|매크로']).split('\n')[0]
    case = portfolio('case', ['P|s', '팀|4명', '결과|만족도 향상; 협업 개선'])
    assert '결과에 숫자 없음' in case and '기여도 없음' in case
    assert 'check: 결과 없음' in portfolio('case', ['P|s', '문제|x'])
    full = portfolio('case', PORTFOLIO['case'])
    assert 'check' not in full.split('\n')[0] and '>+18%p<' in full and 'data-title' in full
    assert 'data-href="https://example.com/case"' in full
    cards = portfolio('projects', PORTFOLIO['projects'])
    assert cards.count('data-href="https://example.com/signup"') == 3  # the number tile, the title and the arrow
    assert '화면·사진 자리' not in cards and '>+18%p<' in cards and '>04<' in cards  # no figure in "접근성 인증 획득": its number
    badge = portfolio('projects', ['A|2023|조회 시간 -30%|shot.png'])
    assert 'data-overlap' in badge and '>-30%<' in badge and '조회 시간 -30%' in badge
    career_full = portfolio('career', PORTFOLIO['career'])
    assert '>+18%<' in career_full and career_full.count('가입 흐름 개편으로 전환율') == 1  # the headline leaves the bullets
    for a, b, d in (('41%', '59%', '+18%p'), ('7단계', '3단계', '-57%'), ('1,284명', '1,520명', '+18%'), ('4분', '2분 20초', None),
                    ('a', 'b', None), ('0건', '3건', None), ('12.5%', '10%', '-2.5%p')):
        assert _delta(a, b) == d, (a, b)
    cmp_ = portfolio('compare', PORTFOLIO['compare'])
    assert '+18%p' in cmp_ and '-83%' in cmp_ and 'check' not in cmp_.split('\n')[0]
    assert '변화를 보여 줄 지표 없음' in portfolio('compare', PORTFOLIO['compare'][:2])
    assert 'data-pptx="shape"' in portfolio('compare', ['이전|a|x.png|b', '이후|c|y.png|d'], frame='phone')  # device frame shapes
    assert '출처 없는 추천사 1개' in portfolio('quote', ['좋았습니다'])
    assert 'check: 숫자 없는 값 많음' in portfolio('stats', ['많음|팀워크', '5년|경력'])
    profile = portfolio('profile', PORTFOLIO['profile'])
    assert 'data-brand="github"' in profile and 'data-brand="figma"' in profile and 'data-brand="sqlite"' not in profile
    for line, href in (('haneul@example.com', 'mailto:haneul@example.com'), ('github.com/haneul', 'https://github.com/haneul'),
                       ('010-1234-5678', 'tel:01012345678'), ('https://a.io/x', 'https://a.io/x'), ('v1.2 출시', None), ('서울', None)):
        assert _href(line) == href, line
        if href:
            assert f'data-href="{href}"' in portfolio('profile', ['이름|직무', f'연락처|{line}'])
    assert set(GUIDE) == set(KINDS)
    for kind, (_, example) in GUIDE.items():  # every example the guide prints runs
        assert portfolio(kind, example).startswith(f'<!-- portfolio {kind}')
    for kind, items, msg in (('stats', ['1|a'], '2~5개'), ('stats', ['1|a'] * 6, '2~5개'), ('quote', ['a|b'] * 4, '3개까지'),
                             ('compare', ['이전|a'], '두 줄'),
                             ('career', ['작년|A|r'], '2023.03–현재'), ('skills', ['a|b|최고'], '수준'),
                             ('projects', ['p'] * 9, '8개까지'), ('cv', ['x'], '중 하나'), ('case', [], '하나 이상')):
        with pytest.raises(ValueError, match=msg):
            portfolio(kind, items)
    assert 'pptkit html portfolio case' in guide() and 'references/portfolio.md' in guide()


def test_links_open_from_text_runs_and_shapes(tmp_path):
    from pptkit.html_parts import brands, qr
    body = ('<p data-pptx="text" style="position:absolute;left:64px;top:60px;width:600px;height:40px;font-size:20px;color:#1B2430">'
            '포트폴리오: <a href="https://example.com/work" style="color:#B9361A">example.com/work</a></p>'
            '<p data-pptx="text" data-href="mailto:me@example.com" style="position:absolute;left:64px;top:120px;width:400px;height:30px;font-size:16px">me@example.com</p>'
            '<div data-pptx="shape" data-href="https://example.com/case" style="position:absolute;left:64px;top:200px;width:200px;height:100px;background:#EEE"></div>'
            + brands(['github'], 64, 330, 40).replace('data-pptx="brand"', 'data-pptx="brand" data-href="https://github.com/x"')
            + qr('https://example.com', 300, 330, 120).replace('data-pptx="qr"', 'data-pptx="qr" data-href="tel:+821012345678"'))
    data = html_deck._measure(html(tmp_path, body))
    out = tmp_path / 'links.pptx'
    html_deck._assemble(data, out)
    shapes = list(Presentation(out).slides[0].shapes)
    runs = [r for p in shapes[0].text_frame.paragraphs for r in p.runs]
    assert [r.hyperlink.address for r in runs] == [None, 'https://example.com/work']
    assert runs[1]._r.find('.//{http://schemas.microsoft.com/office/drawing/2018/hyperlinkcolor}hlinkClr').get('val') == 'tx'
    assert [s.click_action.hyperlink.address for s in shapes] == [None, 'mailto:me@example.com',
                                                                 'https://example.com/case', 'https://github.com/x', None,
                                                                 'tel:+821012345678']
    for bad in ('<p data-pptx="text" style="position:absolute;left:0;top:0;width:300px;height:30px"><a href="javascript:alert(1)">x</a></p>',
                '<div data-pptx="shape" data-href="file:///C:/a.pdf" style="position:absolute;left:0;top:0;width:30px;height:30px;background:#000"></div>'):
        with pytest.raises(ValueError, match='mailto'):
            html_deck._measure(html(tmp_path, bad))


def test_portfolio_starter_builds_with_links_and_pdf_report(tmp_path, capsys):
    from pptkit import cli
    source = tmp_path / '포트폴리오' / 'my.html'
    html_deck.run(SimpleNamespace(html_action='init', out=source, design='portfolio'))
    data = html_deck._measure(source)
    assert len(data['slides']) == 12
    assert not (html_deck.contrast_notes(data) + html_deck.overlap_notes(data) + html_deck.detail_notes(data))
    out = source.with_suffix('.pptx')
    report = html_deck._assemble(data, out)
    assert report['text_preservation'] == 'passed' and report['native_charts'] == 1
    prs = Presentation(out)
    linked = {s.click_action.hyperlink.address for sl in prs.slides for s in sl.shapes if s.click_action.hyperlink.address}
    assert {'mailto:haneul@example.com', 'https://github.com/haneul', 'https://example.com/haneul'} <= linked
    assert all(sl.shapes.title is not None for sl in prs.slides)  # the case slide's title is the project name (data-title)
    from pptkit.html_accent import deck_accent
    assert deck_accent(source) == ('#E64D2D', 'editorial')  # parts made in this folder take the portfolio's orange
    pdf = tmp_path / 'p.pdf'
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_link({'kind': pymupdf.LINK_URI, 'from': pymupdf.Rect(0, 0, 50, 20), 'uri': 'https://example.com'})
    doc.save(pdf)
    assert html_deck.pdf_notes(pdf) == ['PDF 크기 0.0MB, 누르면 열리는 링크 1개']
    pdf.write_bytes(pdf.read_bytes() + b'\0' * 21_000_000)
    assert '첨부 한도' in html_deck.pdf_notes(pdf)[0]
    file = tmp_path / '경력.txt'
    file.write_text('# 경력\n- 2023.03-현재|A사|디자이너|전환율 +18%\n\n- 2021.01-2023.02|B사|디자이너\n', encoding='cp949')
    cli.main(['html', 'portfolio', 'career', str(file), '--accent', '#123456'])  # a Windows-made list, one line per item
    printed = capsys.readouterr().out
    assert printed.startswith('<!-- portfolio career: 2 roles') and 'A사' in printed and '#' not in printed.split('\n')[0][4:20]
    cli.main(['html', 'portfolio'])
    assert 'profile' in capsys.readouterr().out


def test_portfolio_on_a_dark_slide(tmp_path):
    """The product design and inverse dividers are dark: words on the slide turn light, cards stay light with dark words."""
    from pptkit.html_portfolio import portfolio
    def dark(body):
        src = tmp_path / 'dark.html'
        src.write_text('<!doctype html><meta charset="utf-8"><style>*{box-sizing:border-box} body{margin:0}'
                       '.slide{width:1280px;height:720px;position:relative;background:#161817} p{margin:0}</style>'
                       f'<section class="slide">{body}</section>', encoding='utf-8')
        return src
    for accent in ('#FF653B', '#1F3A68', '#C9F46A'):  # the product orange, a navy that vanishes on black, a lime
        for kind, items in PORTFOLIO.items():
            frag = portfolio(kind, items, 64, 170, 1152, 480, accent, background='dark')
            assert 'on a dark slide' in frag.split('\n')[0]
            data = html_deck._measure(dark(frag))
            notes = html_deck.contrast_notes(data) + html_deck.overlap_notes(data) + html_deck.detail_notes(data)
            assert not notes, (kind, accent, notes)
    assert portfolio('stats', ['1|a', '2|b']).count('#F5F5F2') == 0  # the light theme is restored after a dark call


def test_portfolio_edge_inputs():
    from pptkit.html_portfolio import _months, _number, _span, portfolio
    for text, span in (('2023-03 – 2024-01', ((2023, 3), (2024, 1), 11)), ('2020–2022', ((2020, 1), (2022, 12), 36)),
                       ('2023년 3월 ~ 2023년 12월', ((2023, 3), (2023, 12), 10)), ('2023.03-2024.01', ((2023, 3), (2024, 1), 11)),
                       ('2023/3 ~ 2023/12', ((2023, 3), (2023, 12), 10)), ('2024', ((2024, 1), (2024, 12), 12)), ('작년', None)):
        assert _months(text) == span, text
    assert [_span(m) for m in (72, 5, 0, 14)] == ['6년', '5개월', '1개월', '1년 2개월']
    with pytest.raises(ValueError, match='끝이 시작보다'):
        _months('2024.05–2023.01')
    assert 'check' not in portfolio('career', ['2020–2022|A|r', '2018~2019|B|r']).split('\n')[0]  # 2019 ends in December: no gap
    packed = portfolio('career', [f'{2025 - i}.01–{2025 - i}.12|회사{i}|역할|성과 {i + 1}0%; 다른 일; 또 다른 일' for i in range(8)])
    assert '성과 16줄 생략' in packed.split('\n')[0]
    with pytest.raises(ValueError, match='8개까지'):
        portfolio('career', [f'{2025 - i}.01–{2025 - i}.12|회사{i}|역할' for i in range(10)])
    dots = lambda level: 5 - portfolio('skills', [f'a|x|{level}']).count('#DDE2E7')
    assert [dots(v) for v in ('4.5', '6', '8', '85%', '100', '중상', '전문가', 'Expert')] == [5, 3, 4, 4, 5, 4, 5, 5]
    crowded = portfolio('case', ['P|s', '기간|2023.04–2023.09 (6개월)', '역할|리드', '팀|8명', '기여도|40%',
                                 '도구|Figma; Jira; Notion; Miro; SQL', '소속|A사', '고객|B은행', '규모|MAU 300만', '링크|example.com/c',
                                 '결과|+10%'])
    assert '메타 2개 생략(규모, 링크)' in crowded.split('\n')[0]
    with pytest.raises(ValueError, match='이름이 비어'):
        portfolio('profile', ['|디자이너'])
    assert '연락처 4개까지(생략: e.com/5)' in portfolio('profile', ['김|d', '연락처|a@b.com; b.com; 010-1111-2222; d.com; e.com/5'])
    assert _number('+10%') == ('+10%', '') and portfolio('case', ['P|s', '결과|+10%']).count('>+10%<') == 1


def test_pasted_links_with_spaces_and_queries_open(tmp_path):
    body = ('<p data-pptx="text" style="position:absolute;left:64px;top:60px;width:900px;height:40px;font-size:20px">'
            '<b>데모: <a href="https://example.com/my work?x=1&amp;y=%ED%95%9C">example.com</a></b></p>'
            '<div data-pptx="shape" id="box" style="position:absolute;left:64px;top:160px;width:300px;height:80px;background:#EEE"></div>'
            '<p data-pptx="text" data-in="box" data-href=" https://example.com/in shape " style="position:absolute;left:84px;'
            'top:185px;width:260px;height:30px;font-size:18px">도형 안 글</p>')
    data = html_deck._measure(html(tmp_path, body))
    out = tmp_path / 'q.pptx'
    html_deck._assemble(data, out)
    shapes = list(Presentation(out).slides[0].shapes)
    run = [r for p in shapes[0].text_frame.paragraphs for r in p.runs if r.hyperlink.address][0]
    assert run.hyperlink.address == 'https://example.com/my%20work?x=1&y=%ED%95%9C' and run.font.bold
    assert shapes[1].click_action.hyperlink.address == 'https://example.com/in%20shape'  # text inside a shape: the shape opens it


def test_portfolio_numbers_and_card_pictures_from_a_real_deck(tmp_path, monkeypatch):
    """Found making a real portfolio: units the figure lost (10차, 2.8초, 46종), a particle left behind (12개를), and
    phone screenshots cut by more than half in a wide card."""
    from pptkit.html_portfolio import _number, portfolio
    for line, want in (('손님 화면 10차 운영 배포', ('10차', '손님 화면 운영 배포')), ('장당 2.8초', ('2.8초', '장당')),
                       ('기획 프레임워크 46종', ('46종', '기획 프레임워크')),
                       ('마이그레이션 12개를 기존 데이터 보존', ('12개', '마이그레이션 기존 데이터 보존')),
                       ('5년 7개월', ('5년 7개월', '')), ('3개월 만에 출시', ('3개월', '출시')), ('응답 250ms 단축', ('250ms', '응답 단축')),
                       ('비용 $0.30', ('$0.30', '비용')), ('가입 완료율 +18%p', ('+18%p', '가입 완료율')), ('프롬프트 v2로 개선', None)):
        assert _number(line) == want, line
    (tmp_path / 'shots').mkdir()
    Image.new('RGB', (390, 844), '#336699').save(tmp_path / 'shots' / 'phone.png')
    Image.new('RGB', (1440, 900), '#996633').save(tmp_path / 'shots' / 'desk.png')
    monkeypatch.chdir(tmp_path)  # the deck folder, where pptkit html portfolio runs
    cards = portfolio('projects', ['A|2026|+10%|shots/phone.png', 'B|2026|+20%|shots/desk.png', 'C|2026|3건', 'D|2026|4건'])
    crop = re.search(r'src="(shots/phone\.card-\d+x\d+\.png)"', cards).group(1)
    with Image.open(crop) as im:
        assert im.size[0] == 390 and im.size[1] < 844  # the top of the screen, at the card's shape
    assert 'src="shots/desk.png"' in cards  # close enough to the card: left as it is
    data = html_deck._measure(html(tmp_path, cards.replace('src="shots/', f'src="{(tmp_path / "shots").as_posix()}/')))
    assert not html_deck.detail_notes(data)  # no "cut by more than half"


def test_repo_facts_for_a_portfolio(tmp_path):
    """pptkit repo: period, share of commits, stack by its logo names, the deployed address only, and result
    candidates from verification notes before research links and dates."""
    import subprocess
    from pptkit.repo_facts import facts
    repo = tmp_path / 'my-app'
    (repo / 'docs').mkdir(parents=True)
    (repo / 'tests').mkdir()
    (repo / 'README.md').write_text('# My App\n\n메뉴판 사진 한 장으로 단체주문을 모으는 웹앱입니다. 두 번째 문장.\n\n'
                                     '운영: https://my-app.vercel.app 와 미리보기 https://my-app-ab12cd34e-kim-projects.vercel.app\n'
                                     '참고 기사 https://www.threads.com/@x/post/1\n', encoding='utf-8')
    (repo / 'package.json').write_text(json.dumps({'dependencies': {'next': '15', 'react': '19', '@supabase/supabase-js': '2',
                                                                    'left-pad': '1'}, 'devDependencies': {'typescript': '5'}}))
    (repo / 'vercel.json').write_text('{}')
    (repo / 'app.ts').write_text('export const a = 1\n\nexport const b = 2\n')
    (repo / 'tests' / 'a.test.ts').write_text('test()\n')
    (repo / 'docs' / 'PARSING_VERIFICATION.md').write_text('# 검증\n\n- 실제 사진 17장에서 메뉴명 재현율 95%, 가격 일치 100%(123/123).\n',
                                                           encoding='utf-8')
    (repo / 'docs' / 'RESEARCH.md').write_text('- 기사 https://news.example.org/%EB%B0%94%EC%97%90 2023/02/27\n'
                                               '- 2026년 10월 3일 오후 3시 36분 운영 배포\n', encoding='utf-8')
    git = lambda *a, **env: subprocess.run(['git', '-C', str(repo), *a], check=True, capture_output=True,
                                           env={**__import__('os').environ, **env})
    git('init', '-q')
    git('add', '.')
    git('-c', 'user.name=Kim', '-c', 'user.email=kim@example.com', 'commit', '-qm', 'one',
        GIT_AUTHOR_DATE='2026-09-07T10:00:00', GIT_COMMITTER_DATE='2026-09-07T10:00:00')
    (repo / 'app.ts').write_text('export const a = 3\n')
    git('-c', 'user.name=Lee', '-c', 'user.email=lee@example.com', 'commit', '-qam', 'two',
        GIT_AUTHOR_DATE='2026-11-30T10:00:00', GIT_COMMITTER_DATE='2026-11-30T10:00:00')
    sheet = facts(repo, author='kim')
    assert '메뉴판 사진 한 장으로 단체주문을 모으는 웹앱입니다' in sheet
    assert '기간 2026-09-07–2026-11-30 · 커밋 2개 · 활동일 2일 · 내 커밋 1개(50%)' in sheet
    assert '기술 Next.js · React · Supabase · TypeScript · Vercel' in sheet and 'left-pad' not in sheet
    assert '주소 my-app.vercel.app(1회 언급)' in sheet and 'projects.vercel.app' not in sheet and 'threads' not in sheet
    assert '테스트 파일 1개' in sheet
    claims = [line for line in sheet.splitlines() if line.startswith('  - ')]
    assert claims[0].startswith('  - docs/PARSING_VERIFICATION.md:3') and '123/123' in claims[0]
    assert not any('RESEARCH' in c for c in claims)  # an encoded link and a date are not results
    assert '"my-app|메뉴판 사진 한 장으로 단체주문을 모으는 웹앱입니다" "기간|2026.09.07–2026.11.30"' in sheet
    with pytest.raises(ValueError, match='git 저장소가 아닙니다'):
        facts(tmp_path)


def test_shot_declines_the_consent_banner(tmp_path):
    import http.server
    import threading
    from functools import partial
    from pptkit.html_shot import shot
    site = tmp_path / 'site'
    site.mkdir()
    (site / 'index.html').write_text('<!doctype html><meta charset="utf-8"><body style="margin:0;background:#fff">'
                                     '<h1>오늘의 현황</h1><div id="b" style="position:fixed;left:0;right:0;bottom:0;height:200px;'
                                     'background:#ff0000"><button onclick="document.getElementById(\'b\').remove()">필수만 사용</button>'
                                     '</div></body>', encoding='utf-8')
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), partial(http.server.SimpleHTTPRequestHandler, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        report = shot(f'http://127.0.0.1:{server.server_address[1]}/', tmp_path / 'shots', 'phone', 'home', wait=0.2)
    finally:
        server.shutdown()
    assert '배너 닫음("필수만 사용")' in report and 'HTTP 200' in report
    with Image.open(tmp_path / 'shots' / 'home-phone.png') as im:
        assert im.size == (780, 1688) and im.convert('RGB').getpixel((390, 1600)) != (255, 0, 0)  # the banner is gone
    with pytest.raises(ValueError, match='https://'):
        shot('example.com')


# ---------- existing material: one sample of every kind pptkit intake reads ----------
import io as _io
import random as _random
import zipfile as _zipfile
from PIL import ImageDraw as _ImageDraw


def _src_photo(w, h, seed=1):
    _random.seed(seed)
    im = Image.new('RGB', (w, h))
    d = _ImageDraw.Draw(im)
    for _ in range(400):
        x, y = _random.randrange(w), _random.randrange(h)
        d.ellipse((x, y, x + _random.randrange(20, 160), y + _random.randrange(20, 160)),
                  fill=(_random.randrange(256), _random.randrange(256), _random.randrange(256)))
    return im


def _src_phone_screen():
    im = Image.new('RGB', (780, 1688), '#F4F6F9')
    d = _ImageDraw.Draw(im)
    d.rectangle((40, 200, 740, 520), fill='#1F3A68')
    for k in range(5):
        d.rectangle((40, 600 + k * 180, 740, 740 + k * 180), fill='#FFFFFF')
    return im


def _src_logo():
    im = Image.new('RGBA', (400, 200), (0, 0, 0, 0))
    _ImageDraw.Draw(im).ellipse((20, 20, 180, 180), fill=(230, 77, 45, 255))
    return im


def _src_text_scan():
    im = Image.new('RGB', (1200, 1600), '#FFFFFF')
    d = _ImageDraw.Draw(im)
    for k in range(40):
        d.rectangle((100, 100 + k * 36, 100 + (k * 97) % 900 + 150, 116 + k * 36), fill='#222222')
    return im


def _src_png(im):
    b = _io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()


def _src_docx(path, image):
    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    body = (f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>1. 사업 개요</w:t></w:r></w:p>'
            f'<w:p><w:r><w:t>지역 상권의 1인 가구 고객이 첫 주문 전에 48% 이탈했다.</w:t></w:r></w:p>'
            f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>2. 추진 결과</w:t></w:r></w:p>'
            f'<w:p><w:r><w:t>시범 운영 결과 재구매율이 62%에서 70%로 개선되었다.</w:t></w:r></w:p>'
            f'<w:tbl>' + ''.join(f'<w:tr>' + ''.join(f'<w:tc><w:p><w:r><w:t>{c}</w:t></w:r></w:p></w:tc>' for c in row) + '</w:tr>'
                                 for row in [['구분', '목표', '실적'], ['재구매율', '65%', '70%'], ['신규 가입', '1,000명', '1,320명']]) +
            '</w:tbl>')
    styles = (f'<w:styles xmlns:w="{W}"><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style></w:styles>')
    with _zipfile.ZipFile(path, 'w') as z:
        z.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr('word/document.xml', f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
        z.writestr('word/styles.xml', styles)
        z.writestr('word/media/image1.png', image)


def _src_hwpx(path, image):
    HP = 'http://www.hancom.co.kr/hwpml/2011/paragraph'
    HH = 'http://www.hancom.co.kr/hwpml/2011/head'
    sec = (f'<hs:sec xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" xmlns:hp="{HP}">'
           f'<hp:p styleIDRef="2"><hp:run><hp:t>Ⅰ. 추진 배경</hp:t></hp:run></hp:p>'
           f'<hp:p styleIDRef="0"><hp:run><hp:t>민원 처리 기간이 평균 14일에서 9일로 단축되었다.</hp:t></hp:run></hp:p>'
           f'<hp:p styleIDRef="0"><hp:run><hp:tbl><hp:tr><hp:tc><hp:subList><hp:p><hp:run><hp:t>연도</hp:t></hp:run></hp:p></hp:subList></hp:tc>'
           f'<hp:tc><hp:subList><hp:p><hp:run><hp:t>건수</hp:t></hp:run></hp:p></hp:subList></hp:tc></hp:tr>'
           f'<hp:tr><hp:tc><hp:subList><hp:p><hp:run><hp:t>2025</hp:t></hp:run></hp:p></hp:subList></hp:tc>'
           f'<hp:tc><hp:subList><hp:p><hp:run><hp:t>1,204</hp:t></hp:run></hp:p></hp:subList></hp:tc></hp:tr></hp:tbl></hp:run></hp:p>'
           f'<hp:p styleIDRef="0"><hp:run><hp:t>Ⅱ. 향후 계획</hp:t></hp:run></hp:p></hs:sec>')
    head = f'<hh:head xmlns:hh="{HH}"><hh:refList><hh:styles><hh:style id="0" name="바탕글"/><hh:style id="2" name="개요 1"/></hh:styles></hh:refList></hh:head>'
    with _zipfile.ZipFile(path, 'w') as z:
        z.writestr('mimetype', 'application/hwp+zip')
        z.writestr('Contents/section0.xml', sec)
        z.writestr('Contents/header.xml', head)
        z.writestr('BinData/image1.png', image)


def _src_pdf(path, image):
    import pymupdf
    doc = pymupdf.open()
    p = doc.new_page()
    p.insert_text((72, 80), '2026 운영 보고서', fontsize=22, fontname='korea')
    p.insert_text((72, 120), '요약', fontsize=16, fontname='korea')
    p.insert_text((72, 150), '고객 문의가 월 320건 감소했고 응답 시간은 42% 단축되었다.', fontsize=10, fontname='korea')
    p.insert_text((72, 168), '본문 내용이 이어진다. 본문 내용이 이어진다. 본문 내용이 이어진다.', fontsize=10, fontname='korea')
    p.insert_image(pymupdf.Rect(72, 200, 372, 400), stream=image)
    p2 = doc.new_page()
    p2.insert_text((72, 80), '세부 결과', fontsize=16, fontname='korea')
    p2.insert_text((72, 110), '참여 기관은 12곳이며 만족도는 4.6점이었다.', fontsize=10, fontname='korea')
    doc.save(path)


def _src_pptx(path, image):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = '3분기 실적'
    s.placeholders[1].text = '매출이 전년 대비 18% 증가했다\n신규 고객 1,320명'
    s.notes_slide.notes_text_frame.text = '매출 수치는 재무팀 확정치'
    s2 = prs.slides.add_slide(prs.slide_layouts[5])
    s2.shapes.title.text = '채널별 매출'
    cd = CategoryChartData(); cd.categories = ['온라인', '매장', '제휴']; cd.add_series('매출', (120, 80, 40))
    s2.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(2), Inches(6), Inches(4), cd)
    s3 = prs.slides.add_slide(prs.slide_layouts[5])
    s3.shapes.title.text = '현장 사진'
    s3.shapes.add_picture(_io.BytesIO(image), Inches(1), Inches(2), Inches(5))
    t = s3.shapes.add_table(3, 2, Inches(6), Inches(2), Inches(3), Inches(1)).table
    for r, row in enumerate([['지역', '매장'], ['서울', '12'], ['부산', '5']]):
        for c, v in enumerate(row):
            t.cell(r, c).text = v
    prs.save(path)


def _src_build(d):
    d = Path(d); d.mkdir(parents=True, exist_ok=True)
    _src_photo(2400, 1350, 1).save(d / '현장_전경.jpg', quality=85)
    _src_photo(900, 1200, 2).save(d / '인터뷰.jpg', quality=85)
    _src_phone_screen().save(d / '앱_화면.png')
    _src_logo().save(d / '로고.png')
    _src_photo(320, 240, 3).save(d / '작은_사진.jpg')
    _src_text_scan().save(d / '스캔_공문.png')
    _src_docx(d / '사업_보고서.docx', _src_png(_src_photo(1600, 900, 4)))
    _src_hwpx(d / '추진_계획.hwpx', _src_png(_src_photo(1000, 800, 5)))
    _src_pdf(d / '운영_보고서.pdf', _src_png(_src_photo(1200, 800, 6)))
    _src_pptx(d / '지난_발표.pptx', _src_png(_src_photo(1400, 900, 7)))
    (d / '회의_메모.md').write_text('# 회의 메모\n## 결정\n- 다음 분기 예산 3억 원 확보\n- 오픈 일정은 3월\n', encoding='utf-8')
    (d / '실적.csv').write_text('월,매출\n1월,100\n2월,120\n3월,150\n', encoding='utf-8')
    (d / '옛_문서.hwp').write_bytes(b'HWP Document File')



def test_intake_unpacks_every_kind_of_material(tmp_path):
    from pptkit.intake import intake
    src = tmp_path / 'in'
    _src_build(src)
    (src / '현장_사본.jpg').write_bytes((src / '현장_전경.jpg').read_bytes())  # the same picture twice
    out = tmp_path / 'materials'
    report = intake(sorted(src.iterdir()), out)
    made = {p.name for p in out.iterdir()}
    assert {'사업_보고서.md', '사업_보고서-t1.csv', '사업_보고서-img1.png', '추진_계획.md', '추진_계획-t1.csv', '운영_보고서.md',
            '지난_발표.md', '지난_발표-t1.csv', '지난_발표-chart1.csv', '지난_발표-img1.png', '회의_메모.md', 'intake.json'} <= made
    assert ('현장_사본-img1.jpg' in made) != ('현장_전경-img1.jpg' in made)  # the same picture twice: kept once, and said
    assert '같은 그림이 이미 있음: materials/현장_사본-img1.jpg' in report
    assert (out / '지난_발표-chart1.csv').read_text(encoding='utf-8-sig').splitlines() == ['항목,매출', '온라인,120', '매장,80', '제휴,40']
    deck = (out / '지난_발표.md').read_text(encoding='utf-8')
    assert '## 3분기 실적  <!-- s.1 -->' in deck and '(s.1) 매출 수치는 재무팀 확정치' in deck
    hwpx = (out / '추진_계획.md').read_text(encoding='utf-8')
    assert '## Ⅰ. 추진 배경' in hwpx and '## Ⅱ. 향후 계획' in hwpx and '1,204' in (out / '추진_계획-t1.csv').read_text(encoding='utf-8-sig')
    roles = {i['file']: i['role'] for m in json.loads((out / 'intake.json').read_text(encoding='utf-8')) for i in m.get('images', [])}
    assert roles['현장_사본-img1.jpg'] == '전면 사진' and roles['앱_화면-img1.png'] == '휴대폰 화면'
    assert roles['로고-img1.png'] == '로고·누끼' and roles['스캔_공문-img1.png'] == '글·도표 그림' and roles['인터뷰-img1.jpg'] == '세로 사진'
    assert '작은_사진-img1.jpg (사진) 사진: 320x240: 카드·갤러리 · 작게만(해상도 낮음)' in report
    assert '(¶4) 시범 운영 결과 재구매율이 62%에서 70%로 개선되었다.' in report
    assert '(p.1) 고객 문의가 월 320건 감소했고 응답 시간은 42% 단축되었다.' in report
    assert '큰 제목: 요약(p.1) / 세부 결과(p.2)' in report  # a PDF's chapters, not its one title
    assert 'pptkit pivot materials/지난_발표-chart1.csv --rows 항목 --val 매출 --emit chart' in report
    assert '.hwp(한글 97~2018 형식)는 직접 읽지 않습니다' in report and '실적.csv (표 자료)' in report
    plan = report.split('## 구성안 초안')[1]
    assert '분량: 본문' in plan and 'pptkit html gallery' in plan and 'device phone' in plan and '결론 한 문장' in plan
    from pptkit import cli
    cli.main(['intake', str(src / '회의_메모.md'), '-o', str(tmp_path / 'm2')])
    assert (tmp_path / 'm2' / '회의_메모.md').is_file()


def test_gallery_lays_out_two_to_six_photos(tmp_path, monkeypatch):
    from pptkit.html_gallery import gallery
    monkeypatch.chdir(tmp_path)
    Path('g').mkdir()
    for k, (w, h) in enumerate([(1800, 1200), (1200, 1600), (1600, 1000), (1000, 1000), (2000, 1100), (800, 1200), (300, 200)], 1):
        _src_photo(w, h, k).save(f'g/p{k}.jpg', quality=80)
    photos = [f'g/p{k}.jpg' for k in range(1, 7)]
    heads = [gallery(photos[:n]).split('\n')[0] for n in range(1, 7)]
    assert [re.search(r'photos, ([^;]+?)( -->|;)', h).group(1) for h in heads] == ['one', 'pair', 'hero+2', '2x2', 'hero+4', '3x2']
    assert '4x1' in gallery(photos[:4], 64, 300, 1152, 300).split('\n')[0] and 'stack' in gallery(photos[:2], 700, 120, 516, 520)
    three = gallery(photos[:3], captions=['첫째', '둘째', '셋째'])
    assert three.count('data-pptx="image"') == 3 and '>셋째<' in three and 'alt="첫째"' in three
    assert re.search(r'src="g/p2\.card-\d+x\d+\.jpg"', three)  # a tall photo in a wide cell: a cropped copy
    assert '흐릿할 수 있음 p7.jpg' in gallery(['g/p7.jpg', 'g/p1.jpg']).split('\n')[0]
    for frag in (three, gallery(photos)):
        data = html_deck._measure(html(tmp_path, frag.replace('src="g/', f'src="{(tmp_path / "g").as_posix()}/')))
        assert not (html_deck.overlap_notes(data) + html_deck.detail_notes(data) + html_deck.fit_notes(data))
    with pytest.raises(ValueError, match='6장까지'):
        gallery(photos + ['g/p7.jpg'])


def test_pivot_chart_takes_the_deck_accent(tmp_path, monkeypatch, capsys):
    """A chart redrawn from extracted data matches the deck like every other part; with no deck it stays as it was."""
    from pptkit import cli
    monkeypatch.setenv('PPTKIT_HOME', str(tmp_path / 'home'))  # no profile brand
    (tmp_path / 'sales.csv').write_text('항목,매출\n온라인,120\n매장,80\n', encoding='utf-8')
    monkeypatch.chdir(tmp_path)
    cli.main(['pivot', 'sales.csv', '--rows', '항목', '--val', '매출', '--emit', 'chart'])
    assert '"colors"' not in capsys.readouterr().out
    cli.main(['html', 'init', 'deck.html', '--design', 'strategy'])
    capsys.readouterr()
    cli.main(['pivot', 'sales.csv', '--rows', '항목', '--val', '매출', '--emit', 'chart'])
    out = capsys.readouterr().out
    assert '"colors": ["164F46"' in out and 'chart colours from deck.html strategy' in out



STRUCTURE_REPORT = '# 2026 동네 장보기 서비스 결과 보고\n\n## 1. 추진 배경\n1인 가구는 2025년 기준 전체 가구의 36%를 차지하며 매년 늘고 있다.\n지역 상권의 소량 장보기 수요가 커지고 있지만 기존 배달 앱의 최소 주문 금액은 1만 5천 원이다.\n\n## 2. 현황 및 문제점\n신규 고객의 48%가 첫 주문 전에 이탈했다.\n이탈의 주된 원인은 복잡한 가입 절차와 배송비 부담 때문이다.\n배송 지연 문의가 월 410건에 달했다.\n\n## 3. 개선 방안\n가입 단계를 7단계에서 3단계로 줄이고 첫 주문 배송비를 면제했다.\n동네 거점 3곳을 도입해 당일 배송을 추진했다.\n\n## 4. 추진 결과\n재구매율이 62%에서 70%로 개선되었다.\n배송 지연 문의가 월 320건 감소했다.\n평균 배송 시간은 42% 단축되었다.\n참여 매장은 24곳이며 고객 만족도는 4.6점이었다.\n\n## 5. 향후 계획\n2027년 3월까지 거점을 10곳으로 확대할 예정이다.\n2026년 4분기에 기업 구독 서비스를 시범 운영한다.\n다만 거점 임대료 상승이 위험 요인으로 우려된다.\n\n## 6. 요청 사항\n거점 확대를 위해 예산 3억 원의 승인이 필요하다.\n'
STRUCTURE_MEETING = '# 12월 운영 회의\n\n## 결정\n- 거점 확대는 1차 5곳부터 시작한다.\n\n## 할 일\n- 김민수 팀장: 거점 후보지 조사, 12월 20일까지\n- 마케팅팀: 기업 구독 소개서 작성 (다음 주 금요일)\n- 이서연 님이 예산안 초안을 1월 5일까지 공유\n\n## 메모\n- 재구매율은 68%로 집계됨 (재무팀 기준)\n'


def test_structure_reads_roles_facts_conflicts_schedule_and_todos(tmp_path):
    from pptkit.structure import structure
    (tmp_path / '결과보고.md').write_text(STRUCTURE_REPORT, encoding='utf-8')
    (tmp_path / '운영회의.md').write_text(STRUCTURE_MEETING, encoding='utf-8')
    out = tmp_path / 'materials'
    report = structure([tmp_path / '결과보고.md', tmp_path / '운영회의.md'], out)
    data = json.loads((out / 'structure.json').read_text(encoding='utf-8'))
    role = {r['text']: r['label'] for r in data['sentences']}
    assert role['이탈의 주된 원인은 복잡한 가입 절차와 배송비 부담 때문이다.'] == '원인'
    assert role['다만 거점 임대료 상승이 위험 요인으로 우려된다.'] == '위험'
    assert role['거점 확대를 위해 예산 3억 원의 승인이 필요하다.'] == '요청·결정'
    assert role['2027년 3월까지 거점을 10곳으로 확대할 예정이다.'] == '계획·일정'
    assert role['재구매율이 62%에서 70%로 개선되었다.'] == '결과·성과'
    assert role['1인 가구는 2025년 기준 전체 가구의 36%를 차지하며 매년 늘고 있다.'] == '배경·현황'
    facts = {f['subject']: f for f in data['facts']}
    assert facts['1인 가구 비중']['to'] == '36%' and facts['최소 주문 금액']['to'] == '1만 5천 원'
    assert facts['신규 고객 이탈']['to'] == '48%' and facts['고객 만족도']['to'] == '4.6점'
    moved = [f for f in data['facts'] if f['subject'] == '재구매율' and f['from']][0]
    assert (moved['from'], moved['to'], moved['change'], moved['way']) == ('62%', '70%', '+8%p', '개선')
    assert facts['가입 단계']['change'] == '-57%'
    late = [f for f in data['facts'] if f['subject'] == '배송 지연 문의' and f['change']][0]
    assert (late['per'], late['change'], late['way']) == ('월', '-320건', '감소')
    assert not any(re.fullmatch(r'(19|20)\d\d년?', f['to'] or '') for f in data['facts'])  # a year is not a measure
    assert '재구매율: 68%(운영회의.md l.12) / 70%(결과보고.md l.17)' in report
    when = {t['when']: t['what'] for t in data['timeline']}
    assert when['2027년 3월 까지'].startswith('거점을 10곳으로') and when['2026년 4분기'].startswith('기업 구독')
    todo = {(a['who'], a['when']) for a in data['actions']}
    assert todo == {('김민수 팀장', '12월 20일까지'), ('마케팅팀', '다음 주 금요일'), ('이서연 님', '1월 5일까지')}
    assert '핵심 메시지 후보: 재구매율이 62%에서 70%로 개선되었다.' in report
    assert '- 1 표지: 2026 동네 장보기 서비스 결과 보고' in report
    assert '결과: 재구매율이 62%에서 70%로 개선되었다.' in report and '"재구매율|62%|70%"' in report
    assert '거점: 6번 · 결과보고.md, 운영회의.md' in report
    assert (out / 'facts.csv').read_text(encoding='utf-8-sig').splitlines()[0] == '지표,이전,이후·값,변화,기간,방향,출처,문장'
    assert (out / 'actions.csv').read_text(encoding='utf-8-sig').count('\n') == 4


def test_structure_markdown_tables_and_sections(tmp_path):
    """Tables are read as tables, a cell of words is not a figure, two tables of two test sets are not a conflict,
    markup and code are left out."""
    from pptkit.structure import _value, structure
    doc = ("# 검증 보고\n\n## 결론\n\n- **기본 모델**은 A이며 정확도 95%, 장당 2.8초로 가장 낫다.\n\n"
           "## 실제 사진 8장\n\n| 모델 | 정확도 | 비고 |\n|---|---|---|\n| A | 98% | 3개 메뉴 + 손글씨 수량 |\n| B | 96% | - |\n\n"
           "## 합성 사진 5장\n\n| 모델 | 정확도 | 비고 |\n|---|---|---|\n| A | 100% | 양호 |\n\n"
           "```bash\nnpm run test 100%\n```\n> 메모: `코드` 표기와 [링크](https://example.com)\n")
    (tmp_path / 'v.md').write_text(doc, encoding='utf-8')
    report = structure([tmp_path / 'v.md'], tmp_path / 'm')
    data = json.loads((tmp_path / 'm' / 'structure.json').read_text(encoding='utf-8'))
    subjects = [f['subject'] for f in data['facts']]
    assert subjects.count('A · 정확도') == 2 and 'A · 비고' not in subjects  # words in a cell: not a figure
    assert '숫자가 다른 곳' not in report  # 98% (8 photos) and 100% (5 photos): two test sets
    texts = [r['text'] for r in data['sentences']]
    assert '기본 모델은 A이며 정확도 95%, 장당 2.8초로 가장 낫다.' in texts and not any('npm' in t or '**' in t or '`' in t for t in texts)
    assert '메모: 코드 표기와 링크' in texts
    assert '핵심 메시지 후보: 기본 모델은 A이며 정확도 95%' in report
    assert _value('1만 5천 원') == 15000 and _value('3억 원') == 3e8 and _value('-12%p') == -12


INTERVIEW = """# 인터뷰

## ChatGPT · 1

프로그램에 참여하기 전에는 어떤 사람이었나요?

## 나 · 1

대학을 졸업하고 진로를 고민했음. 강연은 약 20분\\~30분 진행함.
MVP는 70-80% 수준으로 먼저 만들었다.
현재 월 40-60건의 주문을 처리한다.

## ChatGPT · 2

정리하면 팀원은 4명이었습니다. 다음 멘토링은 12월 24일입니다.
상담 응답 시간이 12분 → 4분으로 줄었습니다.

---

PART 03 · 기업 과제

## 나 · 2

김민수 팀장이 물류 협력사를 2곳 늘릴 예정입니다.
"""


def test_structure_ranges_questions_and_speakers(tmp_path):
    """A range is one value (never a negative figure), a question or a label is not evidence, and in a conversation the
    person's own words come first while the AI's are marked."""
    from pptkit.structure import structure
    (tmp_path / '인터뷰.md').write_text(INTERVIEW, encoding='utf-8')
    out = tmp_path / 'm'
    report = structure([tmp_path / '인터뷰.md'], out)
    data = json.loads((out / 'structure.json').read_text(encoding='utf-8'))
    values = {f['to'] for f in data['facts']}
    assert {'20~30분', '70~80%', '40~60건'} <= values
    assert not any(v.startswith(('-', '−')) for v in values) and '24일' not in values
    month = [f for f in data['facts'] if f['to'] == '40~60건'][0]
    assert month['per'] == '월' and month['speaker'] == 'person'
    row = {r['text']: r for r in data['sentences']}
    asked = row['프로그램에 참여하기 전에는 어떤 사람이었나요?']
    assert not asked['claim'] and asked['label'] == '기타' and asked['speaker'] == 'ai'
    assert not row['PART 03 · 기업 과제']['claim']
    assert row['대학을 졸업하고 진로를 고민했음.']['speaker'] == 'person'
    assert row['정리하면 팀원은 4명이었습니다.']['speaker'] == 'ai'
    assert '대화 자료: 사람 2차례 · AI·질문자 2차례' in report
    assert '(AI) 상담 응답 시간: 12분 → 4분 (-67%) · 감소' in report
    assert '- 물류 협력사: +2곳 · 증가' in report
    assert '어떤 사람이었나요' not in report.split('### 수치 사실')[0]  # a question is never a storyline's evidence


def _serve(pages):
    """A local web server answering each path with its HTML: (base url, stop)."""
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = pages.get(self.path.split('?')[0], '<html><body>없음</body></html>').encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{server.server_address[1]}', server.shutdown


WEB_PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>2026 운영 결과 보고</title></head><body>
<header><nav><a href="/">홈</a> 메뉴 소개</nav></header>
<main><article><h1>2026 운영 결과 보고</h1>
<p>올해 재구매율은 62%에서 70%로 올랐습니다. 배송 지연 문의는 월 410건에서 180건으로 줄었습니다.</p>
<h2>추진 결과</h2><ul><li><p>신규 고객 3,200명 확보</p></li><li>상담 응답 시간 12분 → 4분</li></ul>
<table><tr><th>분기</th><th>매출(억 원)</th></tr><tr><td>1분기</td><td>12</td></tr><tr><td>2분기</td><td>15</td></tr></table>
<p style="display:none">숨은 글</p></article></main><aside>광고 배너</aside><footer>Copyright 회사</footer></body></html>"""


def _chat_page():
    rows = [{'frame': {'role': 'user', 'text': '강연 준비 인터뷰를 해 줘. 강연은 20\\~30분이야.',
                       'fileAttachments': [{'kind': 'image'}, {'kind': 'image'}]}},
            {'frame': {'role': 'assistant'}, 'source': {'markdown': '', 'dil': {'fallbackMarkdown': '# 정리\n\n좋습니다\\: 시작하겠습니다.\n\n:::writing{id="1"}\n마무리 대본\n:::'},
                                                         'references': [{'data': {'data': {'content': '마무리 대본'}}}]}},
            {'frame': {'role': 'user', 'text': '팀원은 4명이었음.'}}]
    blob = json.dumps({'label': '대화', 'rows': rows}, ensure_ascii=False)
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>이 채팅을 확인해 보세요</title></head><body>'
            f'<div id="root">대화</div><script type="application/json">{blob}</script></body></html>')


def test_intake_reads_a_web_page_and_a_chatgpt_share_link(tmp_path, monkeypatch):
    from pptkit import web_source
    from pptkit.intake import intake
    base, stop = _serve({'/report': WEB_PAGE, '/share/6b166430-fed8-83ee': _chat_page(), '/login': '<html><body>로그인</body></html>'})
    try:
        monkeypatch.setattr(web_source, 'CHATGPT', re.compile(r'^http://127\.0\.0\.1:\d+/share/(?P<id>[0-9a-f-]{8,})'))
        out = tmp_path / 'm'
        report = intake([f'{base}/report', f'{base}/share/6b166430-fed8-83ee', f'{base}/login'], out)
    finally:
        stop()
    page = (out / 'sources' / 'web-127-report.md').read_text(encoding='utf-8')
    assert page.startswith('# 2026 운영 결과 보고') and '| 분기 | 매출(억 원) |' in page and '- 신규 고객 3,200명 확보' in page
    assert not any(w in page for w in ('메뉴', '광고', '숨은 글', 'Copyright'))
    chat = (out / 'sources' / 'chatgpt-6b166430.md').read_text(encoding='utf-8')
    assert chat.startswith('# 강연 준비 인터뷰를 해 줘. 강연은 20\\~30분이야.')  # a share page's generic title is replaced
    assert chat.index('## 나 · 1') < chat.index('## ChatGPT · 1') < chat.index('## 나 · 2')
    assert '### 정리' in chat and ':::' not in chat and chat.count('마무리 대본') == 1  # the writing block is not repeated
    assert '(올린 그림 2장: 공유 링크에는 보이지 않습니다' in chat
    assert '(ChatGPT 공유 대화: 사람 2차례 · ChatGPT 1차례 · 올린 그림 2장은 링크에 없음)' in report
    assert '읽지 못함: ' + f'{base}/login' in report and '로그인이 필요하거나' in report
    assert '- 대화: 사람 2차례 · AI·질문자 1차례' in report and 'pptkit plan talk' in report
    assert '| 분기 | 매출(억 원) |' not in report and 'web-127-report-t1.csv' in report  # the page's table is unpacked as a table


def _talk_deck(tmp_path, slides):
    """A Studio deck whose slides are given as HTML (the starter's head, runtime and assets)."""
    source = tmp_path / 'talk.html'
    html_deck.run(SimpleNamespace(html_action='init', out=source, design='editorial'))
    text = source.read_text(encoding='utf-8')
    start, end = text.index('<section'), text.rindex('</section>') + len('</section>')
    source.write_text(text[:start] + ''.join(slides) + text[end:], encoding='utf-8')
    return source


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='ffmpeg makes the test clip')
def test_video_becomes_a_movie_with_a_poster_and_counts_in_the_script(tmp_path):
    import subprocess
    from pptkit.html_script import script
    subprocess.run(['ffmpeg', '-v', 'quiet', '-y', '-f', 'lavfi', '-i', 'testsrc=duration=6:size=320x180:rate=10',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(tmp_path / 'demo.mp4')], check=True)
    source = _talk_deck(tmp_path, [
        '<section class="slide editorial"><h2 data-pptx="text" style="left:64px;top:80px;width:900px;font-size:48px">시연</h2>'
        '<video data-pptx="video" src="demo.mp4" aria-label="서비스 시연" style="left:64px;top:180px;width:640px;height:360px"></video>'
        '<aside data-notes>[여기서 시연 영상 재생] 시연을 보여 드리겠습니다.</aside></section>',
        '<section class="slide editorial"><h2 data-pptx="text" style="left:64px;top:80px;width:900px;font-size:48px">마무리</h2>'
        '<aside data-notes>(약 1분) 감사합니다.</aside></section>'])
    out = tmp_path / 'talk.pptx'
    report = html_deck.run(SimpleNamespace(html_action='build', input=source, out=out, template=None, force=False))
    assert '동영상 1' in report and '발표 노트 2/2장' in report
    prs = Presentation(out)
    movie = [s for s in prs.slides[0].shapes if s.name == 'video-2'][0]
    assert (round(movie.left / 9525), round(movie.top / 9525), round(movie.width / 9525)) == (64, 180, 640)  # placed, not at 0,0
    xml = prs.slides[0].shapes._spTree.xml
    assert 'videoFile' in xml and 'descr="서비스 시연"' in xml
    media = [n for n in zipfile_names(out) if n.startswith('ppt/media/')]
    assert any(n.endswith('.mp4') for n in media) and any(n.endswith('.png') for n in media)  # the clip and its poster
    summary = script(source, tmp_path / '대본.md', minutes=2)
    text = (tmp_path / '대본.md').read_text(encoding='utf-8')
    assert '| 1 | 시연 |' in text and '(영상 6초 포함)' in text and '| 2 | 마무리 | 1분 |' in text
    assert '목표 2분' in summary and '영상·시연이 있는 장' not in summary  # the clip's length is known


def zipfile_names(path):
    import zipfile
    return zipfile.ZipFile(path).namelist()


def test_script_times_the_notes_and_flags_gaps(tmp_path):
    from pptkit.html_script import script, seconds, syllables
    assert syllables('Google Apps Script 3개') == pytest.approx(16 / 2.5 + 1 + 1)
    assert seconds('(약 1분 30초) 안녕하세요')[0] == 90 and seconds('')[1] == '없음'
    assert seconds('가' * 300)[0] == pytest.approx(60)  # 300 syllables a minute
    long = '저는 ' * 400
    source = _talk_deck(tmp_path, [
        '<section class="slide editorial"><h1 data-pptx="text" style="left:64px;top:80px;width:900px;font-size:60px">진로를 찾기<br>전의 나</h1>'
        '<aside data-notes>(약 2분) 짧은 인사입니다.</aside></section>',
        '<section class="slide editorial"><h2 data-pptx="text" style="left:64px;top:80px;width:900px;font-size:48px">노트 없음</h2></section>',
        f'<section class="slide editorial"><h2 data-pptx="text" style="left:64px;top:80px;width:900px;font-size:48px">긴 장</h2>'
        f'<aside data-notes>{long}[여기서 시연 영상 재생]</aside></section>'])
    summary = script(source, minutes=30)
    text = (tmp_path / '발표대본.md').read_text(encoding='utf-8')
    assert '## 01. 진로를 찾기 전의 나 · 2분' in text  # a <br> in the title is a space
    assert '노트 없는 장: 2' in summary and '목표 30분보다' in summary and '짧습니다' in summary
    assert '적은 시간보다 대본이 짧은 장(대본/적은 시간): 1(' in summary
    assert '대본이 2분 30초를 넘는 장: 3(' in summary and '영상·시연이 있는 장 3' in summary


def test_a_part_without_position_gets_a_clear_error(tmp_path):
    source = _talk_deck(tmp_path, [
        '<section class="slide editorial"><h2 data-pptx="text" style="left:64px;top:80px;width:900px;font-size:48px">곡선</h2>'
        '<i data-pptx="vector" style="left:600px;top:200px;width:300px;height:200px"><svg viewBox="0 0 300 200" width="100%" '
        'height="100%"><path d="M0 200 C100 0 200 0 300 200" fill="none" stroke="#E64D2D" stroke-width="4"/></svg></i></section>'])
    data = html_deck._measure(source)  # the deck's system.css places vector parts: no position needed in the style
    vec = [e for e in data['slides'][0]['entries'] if e['kind'] == 'vector'][0]
    assert (round(vec['box']['x']), round(vec['box']['y'])) == (600, 200)
    css = source.with_name('talk.assets') / 'system.css'
    css.write_text(css.read_text(encoding='utf-8').replace('[data-pptx=vector],', ''), encoding='utf-8')  # an older deck
    with pytest.raises(Exception, match='left·top이 적용되지 않았습니다'):
        html_deck._measure(source)


def test_plan_talk_interviews_in_rounds():
    from pptkit.plan import report, skeleton
    assert 'talk ' in report() and 'talk/experience' in report('talk') and 'talk/case' in report('talk')
    out = report('talk/experience')
    assert 'INTERVIEW THE USER over several rounds' in out and 'references/talks.md' in out
    assert '4. [계기]' in out and '15. [마무리]' in out and 'at most 5' not in out
    assert skeleton('talk/case').count('\n# ') >= 9


def _motion_deck(tmp_path):
    card = lambda i, x, y, attrs: (f'<div data-pptx="shape" id="{i}" {attrs} style="left:{x}px;top:{y}px;width:200px;height:90px;'
                                   f'background:#E64D2D;border-radius:14px"></div>'
                                   f'<p data-pptx="text" data-in="{i}" {attrs} style="left:{x}px;top:{y + 30}px;width:200px;font-size:20px;'
                                   f'color:#fff;text-align:center">{i}</p>')
    h = lambda s: f'<h2 data-pptx="text" style="left:64px;top:60px;width:900px;font-size:44px">{s}</h2>'
    s1 = (h('등장') + card('fly', 64, 180, 'data-anim="fly" data-dir="left" data-step="1"')
          + card('zoom', 320, 180, 'data-anim="zoom" data-step="1"')
          + card('after', 576, 180, 'data-anim="fade" data-step="1+" data-delay="200" data-dur="400"')
          + '<p data-pptx="text" data-anim="type" data-step="2" style="left:64px;top:400px;width:900px;font-size:28px">한 글자씩</p>'
          + '<p data-pptx="text" data-anim="fade" data-by="word" data-step="3" style="left:64px;top:480px;width:900px;font-size:24px">한 단어씩 나오는 문장</p>')
    s2 = (h('강조·퇴장·경로') + card('pulse', 64, 180, 'data-emph="pulse" data-emph-step="1"')
          + card('grow', 320, 180, 'data-emph="grow" data-emph-step="1+"')
          + card('dim', 576, 180, 'data-emph="dim" data-emph-step="2"') + card('teeter', 832, 180, 'data-emph="teeter" data-emph-step="2"')
          + card('gone', 64, 360, 'data-exit="fly" data-dir="down" data-exit-step="3"')
          + card('ball', 64, 540, 'data-anim="zoom" data-step="0" data-path="M0 0 C200 -120 600 -120 800 0" data-path-step="4"'))
    s3 = h('모프') + '<div data-pptx="shape" data-morph="dot" style="left:100px;top:300px;width:100px;height:100px;background:#164F46;border-radius:50px"></div>'
    s4 = h('모프 끝') + '<div data-pptx="shape" data-morph="dot" style="left:900px;top:200px;width:200px;height:200px;background:#E64D2D;border-radius:100px"></div>'
    return _talk_deck(tmp_path, [f'<section class="slide editorial" data-transition="push" data-dir="left">{s1}</section>',
                                 f'<section class="slide editorial" data-transition="cover" data-dir="up" data-advance="3">{s2}</section>',
                                 f'<section class="slide editorial" data-transition="zoom">{s3}</section>',
                                 f'<section class="slide editorial" data-transition="morph">{s4}</section>'])


def test_motion_effects_timing_and_transitions(tmp_path):
    source = _motion_deck(tmp_path)
    data = html_deck._measure(source)
    out = tmp_path / 'm.pptx'
    report = html_deck._assemble(data, out)
    assert not _schema_problems(out)
    assert report['animation_clicks'] == 3 + 4  # slide 2's zoom plays as the slide opens: no click
    prs = Presentation(out)
    x1, x2, x3, x4 = (etree_str(s._element) for s in prs.slides)
    # entrances: fly from the left (preset 2, subtype 8, off the left edge, smooth end), zoom (53), the cascade after them
    assert 'presetID="2" presetClass="entr" presetSubtype="8" decel="100000"' in x1 and '0-#ppt_w/2' in x1
    assert 'presetID="53" presetClass="entr" presetSubtype="16"' in x1
    assert x1.count('nodeType="clickEffect"') == 3 and 'nodeType="afterEffect"' in x1
    assert '<p:cond delay="500"/>' in x1 and '<p:cond delay="200"/>' in x1 and 'dur="400"' in x1  # starts after 0.5 s, its own delay
    assert '<p:iterate type="lt"><p:tmAbs val="50"/></p:iterate>' in x1 and '<p:iterate type="wd">' in x1
    assert x1.count('presetClass="entr"') == 5  # a text in its box takes the box's effect, not a second one
    # emphasis, exit, path, the opening group
    for preset in ('presetID="26" presetClass="emph"', 'presetID="6" presetClass="emph"', 'presetID="9" presetClass="emph"',
                   'presetID="32" presetClass="emph"', 'presetID="2" presetClass="exit" presetSubtype="4"', 'presetClass="path"'):
        assert preset in x2, preset
    assert 'evt="onBegin"' in x2 and 'nodeType="withEffect"' in x2
    assert 'path="M 0.0000 0.0000 C 0.1562 -0.1667 0.4688 -0.1667 0.6250 0.0000 E"' in x2
    assert '<p:strVal val="hidden"/>' in x2 and 'prLst="opacity: 0.4"' in x2
    # transitions: direction, moving on by itself, zoom, morph by name
    assert '<p:push dir="l"/>' in x1 and '<p:cover dir="u"/>' in x2 and 'advTm="3000"' in x2 and '<p:zoom dir="in"/>' in x3
    assert 'p159:morph' in x4 and 'name="!!dot"' in x3 and 'name="!!dot"' in x4


@pytest.mark.skipif(not shutil.which('soffice'), reason='LibreOffice reads the presets back')
def test_motion_presets_read_back_as_the_same_effects(tmp_path):
    """LibreOffice's PowerPoint import names each preset: they must be the effects we meant."""
    import subprocess, zipfile
    source = _motion_deck(tmp_path)
    out = tmp_path / 'm.pptx'
    html_deck._assemble(html_deck._measure(source), out)
    subprocess.run(['soffice', '--headless', '--convert-to', 'odp', '--outdir', str(tmp_path), str(out)],
                   capture_output=True, timeout=180)
    xml = zipfile.ZipFile(tmp_path / 'm.odp').read('content.xml').decode()
    for name in ('ooo-entrance-fly-in', 'ooo-entrance-fade-in-and-zoom', 'ooo-entrance-fade-in', 'ooo-emphasis-flash-bulb',
                 'ooo-emphasis-grow-and-shrink', 'ooo-emphasis-transparency', 'ooo-emphasis-teeter', 'ooo-exit-fly-out'):
        assert f'preset-id="{name}"' in xml, name
    assert 'animateMotion' in xml and 'node-type="after-previous"' in xml and 'node-type="with-previous"' in xml


def test_motion_preview_plays_the_clicks_and_checks_them(tmp_path):
    from PIL import ImageSequence
    from pptkit.html_motion_preview import motion_preview
    source = _motion_deck(tmp_path)
    report = motion_preview(source, tmp_path / 'mv')
    assert 'S1: 클릭 3번' in report and 'S2: 클릭 4번 · 열리자마자 1묶음' in report and 'path' in report
    gif = Image.open(tmp_path / 'mv' / 'slide-02.gif')
    frames = [f.convert('RGB') for f in ImageSequence.Iterator(gif)]
    assert len(frames) > 8 and frames[0].size == (640, 360) and (tmp_path / 'mv' / 'storyboard.png').is_file()
    assert frames[0].tobytes() != frames[-1].tobytes()  # the ball moved, the card flew away
    # what hurts a talk: many clicks, many kinds, a path off the slide, an emphasis before the entrance
    many = ''.join(f'<p data-pptx="text" data-anim="{a}" style="left:64px;top:{60 + k * 70}px;width:300px;font-size:20px">{k}</p>'
                   for k, a in enumerate(['fade', 'fly', 'zoom', 'wipe', 'rise', 'appear', 'fade', 'fade']))
    odd = ('<div data-pptx="shape" data-anim="fade" data-step="3" data-emph="pulse" data-emph-step="1" '
           'data-path="M0 0 L2000 0" data-path-step="4" style="left:600px;top:100px;width:100px;height:100px;background:#164F46"></div>')
    bad = _talk_deck(tmp_path / 'b', [f'<section class="slide editorial">{many}{odd}</section>'])
    report = motion_preview(bad, tmp_path / 'mv2')
    assert '클릭이 11번' in report and '등장 효과가 5가지' in report and '경로가 슬라이드 밖' in report and '나오기 전에 강조' in report
    data = html_deck._measure(bad)
    assert any('클릭이 11번' in n for n in html_deck._motion_notes(data))  # preview and build say it too


def test_motion_attributes_are_checked(tmp_path):
    for bad, msg in (('data-emph="bounce"', 'data-emph'), ('data-anim="fade" data-step="2++"', 'data-step'),
                     ('data-path="L0 0 L10 10"', 'data-path'), ('data-anim="fly" data-dir="north"', 'data-dir'),
                     ('data-anim="fade" data-dur="fast"', 'data-dur')):
        with pytest.raises(ValueError, match=msg):
            html_deck._measure(html(tmp_path, f'<p data-pptx="text" {bad} style="position:absolute;left:0;top:0;width:100px">가</p>'))
    with pytest.raises(ValueError, match='글\\(data-pptx="text"\\)에만'):
        html_deck._measure(html(tmp_path, '<div data-pptx="shape" data-anim="type" style="position:absolute;left:0;top:0;width:50px;'
                                          'height:50px;background:#000"></div>'))


# ---------- 0.12.0: decorations, stickers, app screens, backdrops, rotation ----------

def _part_deck(tmp_path, *slides):
    """A deck with the bundled Pretendard (init), its slides replaced by `slides`."""
    n = len(list(tmp_path.glob('parts*.html')))
    source = tmp_path / (f'parts{n}.html' if n else 'parts.html')
    html_deck.run(SimpleNamespace(html_action='init', out=source, design='strategy'))
    text = source.read_text(encoding='utf-8')
    source.write_text(text[:text.index('<section')] + ''.join(f'<section class="slide strategy">{s}</section>' for s in slides)
                      + '</body></html>', encoding='utf-8')
    return source


def _points(markup):
    """Every point (end and control) of every path in a vector part, from the converter's own parser."""
    from pptkit import icons
    pts = []
    for d in re.findall(r' d="([^"]+)"', markup):
        for op in icons._path(d):
            pts += list(zip(op[1::2], op[2::2]))
    return pts


def test_deco_shapes_stay_inside_their_box_and_become_freeforms(tmp_path):
    from pptkit.html_deco import DECO, deco
    for kind in DECO:
        a = deco(kind, 100, 100, 300, 200, '#3D5AFE')
        assert a == deco(kind, 100, 100, 300, 200, '#3D5AFE')  # a rebuild draws the same shape
        pts = _points(a)
        assert pts, kind
        stroke = max([float(v) for v in re.findall(r'stroke-width="([\d.]+)"', a)] or [0])
        pad = 0.6 if kind in ('stripes', 'corner', 'arc') else 0.6 - stroke / 2  # lines that meet the box's edges; others stay half a weight in
        assert all(-pad - 0.01 <= x <= 300 + pad + 0.01 and -pad - 0.01 <= y <= 200 + pad + 0.01 for x, y in pts), kind
    assert deco('blob', 0, 0, 200, 200) != deco('blob', 0, 0, 200, 200, seed=3)
    assert deco('wave', 0, 0, 400, 120, flip=True) != deco('wave', 0, 0, 400, 120)
    assert len(re.findall(r'<path', deco('confetti', 0, 0, 400, 200, '#3D5AFE'))) >= 4  # one path per colour (fills, curls)
    with pytest.raises(ValueError, match='장식 종류'):
        deco('heart', 0, 0, 100, 100)
    with pytest.raises(ValueError, match='너무 많습니다'):
        deco('dots', 0, 0, 1280, 720, gap=6)
    body = deco('blob', 700, 120, 400, 400, '#3D5AFE', layers=2) + deco('dots', 64, 500, 300, 120) + deco('rings', 400, 400, 200, 200)
    data = html_deck._measure(_part_deck(tmp_path, body))
    out = tmp_path / 'd.pptx'
    html_deck._assemble(data, out)
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    shapes = list(Presentation(out).slides[0].shapes)
    blob = next(s for s in shapes if s.shape_type == MSO_SHAPE_TYPE.GROUP)  # two layers: a group of two freeforms
    alphas = sorted(int(a.get('val')) for a in blob._element.iter(A + 'alpha'))
    assert len(blob.shapes) == 2 and alphas == [10000, 18000]  # the back layer paler
    assert abs(blob.width / 9525 - 400) < 1.5 and abs(blob.left / 9525 - 700) < 1.5


def test_stickers_turn_with_their_text_and_pass_the_contrast_check(tmp_path):
    from pptkit.html_deco import deco, sticker
    stamp = sticker('stamp', '승인', 200, 200, color='#D92D20')
    assert stamp.count('transform:rotate(-12deg)') == 2  # ring and word turn together
    for kind in ('burst', 'bubble', 'ribbon', 'note', 'pill'):
        assert 'data-pptx="text"' in sticker(kind, '새 기능', 0, 0)
    with pytest.raises(ValueError, match='스티커 종류'):
        sticker('heart', '가')
    body = (stamp + sticker('burst', 'NEW', 500, 160, color='#1F3A68') + sticker('note', '질문은 마지막에 받습니다', 760, 200, tilt=4)
            + sticker('bubble', '이거 다음 주에 되나요?', 120, 480, tail='tr')
            + deco('blob', 600, 420, 300, 240, '#FFFFFF', opacity=1)
            + '<p data-pptx="text" style="left:640px;top:520px;width:220px;font-size:24px;color:#F2F4F6">흰 바탕 위 흰 글</p>')
    data = html_deck._measure(_part_deck(tmp_path, body))
    entries = data['slides'][0]['entries']
    turned = [e for e in entries if e.get('rotate')]
    assert {round(e['rotate']) for e in turned} == {-12, -8, 4}
    word = next(e for e in turned if e['kind'] == 'text' and e['runs'][0]['text'] == '승인')
    assert abs(word['box']['w'] - float(re.search(r'<p[^>]*width:(\d+)px', stamp).group(1))) < 1  # the unturned box
    notes = html_deck.contrast_notes(data)
    assert len(notes) == 1 and '흰 바탕 위 흰 글' in notes[0]  # NEW on its burst and the stamp read; white on the white blob does not
    out = tmp_path / 's.pptx'
    html_deck._assemble(data, out)
    rotations = sorted(round(s.rotation) for s in Presentation(out).slides[0].shapes if s.rotation)
    assert rotations == [4, 4, 348, 348, 352, 352]
    with pytest.raises(ValueError, match='회전\\(rotate\\)과 이동만'):
        html_deck._measure(_part_deck(tmp_path, '<div data-pptx="shape" style="left:0;top:0;width:50px;height:50px;background:#000;'
                                                 'transform:scale(1.5)"></div>'))
    with pytest.raises(ValueError, match='감싸는 요소의 transform'):
        html_deck._measure(_part_deck(tmp_path, '<div style="position:absolute;left:200px;top:200px;transform:rotate(5deg)">'
                                                 '<p data-pptx="text" style="left:0;top:0;width:100px">가</p></div>'))


def test_ui_screens_fit_their_words_and_stay_editable(tmp_path):
    from pptkit.html_ui import KINDS, text_width, ui, wrap
    lines, widest = wrap('가나다 라마바 사아자', 20, text_width('가나다 라마바', 20) + 1)
    assert lines == ['가나다 라마바', '사아자'] and widest <= text_width('가나다 라마바', 20) + 1  # breaks at spaces (keep-all)
    assert wrap('가' * 30, 20, 100)[0][0] == '가' * len(wrap('가' * 30, 20, 100)[0][0]) and len(wrap('가' * 30, 20, 100)[0]) > 3
    screens = {
        'chat': (['-- 오늘 --', '상담사: 안녕하세요! 접수가 완료됐어요. @오전 9:41', '상담사: 확인까지 하루 정도 걸립니다.',
                  '나: 마감이 언제인가요? @오전 9:42', '상담사: 이번 주 금요일 오후 6시까지예요.'], {}),
        'notify': (['예약|내일 오전 10시 상담|준비물: 신분증, 신청서 사본. 늦으면 대기 순서가 바뀔 수 있어요. 꼭 확인해 주세요.|지금|calendar'], {}),
        'mail': (['안녕하세요, 신청해 주셔서 감사합니다.', '[참석 여부 알리기]'], {'subject': '첫 모임 안내', 'sender': '운영팀', 'date': '3월 2일'}),
        'form': (['이름|홍길동', '이메일|~example@mail.com', '휴대폰|010-12|!번호를 끝까지 입력해 주세요', '[x] 개인정보 수집에 동의합니다', '[ ] 소식 받기', '[신청하기]'],
                 {'title': '참가 신청'}),
        'post': (['오늘 첫 시범 운영을 마쳤습니다.'], {'author': '스튜디오', 'handle': '@studio', 'likes': '1,204', 'comments': '88'}),
        'search': (['돌봄 기록 앱 비교|example.com/review|기록 시간을 줄이는 앱 다섯 가지를 실제로 써 보고 비교했습니다.'], {'query': '돌봄 기록 앱'}),
        'dialog': (['정말 삭제할까요?', '삭제한 기록은 되돌릴 수 없어요.', '[취소]', '[삭제]'], {'icon': 'triangle-alert'}),
    }
    assert set(screens) | {'survey', 'ticket', 'receipt', 'event', 'kanban', 'checklist'} == set(KINDS)  # the rest: test_working_artifact_screens
    slides = []
    for kind, (items, opts) in screens.items():
        part = ui(kind, items, 64, 40, accent='#3D5AFE', **opts)
        assert part.startswith(f'<!-- ui {kind}') and '<img' not in part
        slides.append(part)
    data = html_deck._measure(_part_deck(tmp_path, *slides))  # no text box overflows its measured size
    assert html_deck.contrast_notes(data) == []
    chat = data['slides'][0]['entries']
    said = [''.join(r['text'] for r in e['runs']) for e in chat if e['kind'] == 'text']
    assert '마감이 언제인가요?' in said and said.count('상담사') == 3  # the header, then the name over each run of theirs
    form = data['slides'][3]['entries']
    assert any(e['kind'] == 'shape' and any(sd['width'] >= 2 and sd['color']['hex'] == 'e5484d' for sd in e['sides']) for e in form)
    out = tmp_path / 'u.pptx'
    report = html_deck._assemble(data, out)
    assert report['native_text'] > 40 and report['images'] == 0
    with pytest.raises(ValueError, match='화면을 넘습니다'):
        ui('chat', [f'나: {i}번째 메시지입니다' for i in range(30)])
    with pytest.raises(ValueError, match='--height'):
        ui('dialog', ['제목', '내용', '[확인]'], height=80)


def test_backdrop_is_a_png_in_the_deck_colours_with_a_ground_for_text(tmp_path):
    from pptkit.html_backdrop import backdrop
    source = _part_deck(tmp_path, '')
    tag = backdrop('spotlight', source, '#3D5AFE', dark=True)
    src = re.search(r'src="([^"]+)"', tag).group(1)
    png = source.parent / src
    assert src.startswith('parts.assets/backdrops/') and png.is_file()
    with Image.open(png) as im:
        assert im.size == (1280, 720)
        edge, centre = im.getpixel((5, 5)), im.getpixel((640, 324))
    assert sum(centre) > sum(edge) + 60  # a lit middle
    assert backdrop('spotlight', source, '#3D5AFE', dark=True) == tag  # the same file again
    body = tag + ('<h1 data-pptx="text" style="left:96px;top:260px;width:900px;font-size:60px;color:#FFFFFF">밝은 글</h1>'
                  '<p data-pptx="text" style="left:96px;top:380px;width:900px;font-size:20px;color:#1B2430">어두운 글</p>')
    data = html_deck._measure(_part_deck(tmp_path, body))
    notes = html_deck.contrast_notes(data)
    assert len(notes) == 1 and '어두운 글' in notes[0] and '밝은 글' not in notes[0]
    with pytest.raises(ValueError, match='배경 종류'):
        backdrop('plasma', source)


def test_render_removes_libreoffice_space_between_korean_and_latin(tmp_path):
    import zipfile
    src, dst = tmp_path / 'a.odp', tmp_path / 'b.odp'
    with zipfile.ZipFile(src, 'w') as z:
        z.writestr('mimetype', 'application/vnd.oasis.opendocument.presentation')
        z.writestr('content.xml', '<x><style:paragraph-properties style:text-autospace="ideograph-alpha" fo:a="1"/>'
                                  '<style:paragraph-properties fo:b="2"/></x>')
        z.writestr('styles.xml', '<x><style:paragraph-properties/></x>')
    html_deck._no_autospace(src, dst)
    with zipfile.ZipFile(dst) as z:
        assert z.infolist()[0].filename == 'mimetype' and z.infolist()[0].compress_type == zipfile.ZIP_STORED
        content, styles = z.read('content.xml').decode(), z.read('styles.xml').decode()
    assert 'ideograph-alpha' not in content and content.count('text-autospace="none"') == 2
    assert styles.count('text-autospace="none"') == 1


# ---------- 0.13.0: photo frames, toned photos, more working artifacts, strike-through ----------

def test_frame_cuts_the_picture_to_the_same_outline_in_powerpoint(tmp_path):
    from pptkit.html_frame import SHAPES, frame, outline
    for shape in SHAPES:
        d = outline(shape, 300, 200, seed=1)
        pts = _points(f' d="{d}"')
        assert all(-0.01 <= x <= 300.01 and -0.01 <= y <= 200.01 for x, y in pts), shape
    source = _part_deck(tmp_path, '')
    photo = source.with_name(source.stem + '.assets') / 'assets' / 'editorial-architecture.png'
    outside = tmp_path.parent / f'{tmp_path.name}-elsewhere' / 'p.png'  # not under the deck's folder: copied in
    outside.parent.mkdir(exist_ok=True)
    shutil.copy(photo, outside)
    tag = frame('arch', outside, source, 100, 120, 300, 400, alt='계단', back=16, color='#2F6F9F')
    assert 'parts.assets/photos/p.png' in tag and (source.with_name('parts.assets') / 'photos' / 'p.png').is_file()  # copied in
    assert tag.count('data-pptx="vector"') == 1 and "clip-path:path('M" in tag
    body = tag + frame('blob', 'parts.assets/assets/editorial-architecture.png', source, 520, 120, 300, 300, seed=2).split('\n', 1)[1]
    data = html_deck._measure(_part_deck(tmp_path, body))
    pics = [e for e in data['slides'][0]['entries'] if e['kind'] == 'image']
    assert len(pics) == 2 and all(p['mask'].startswith('M') for p in pics)
    out = tmp_path / 'f.pptx'
    html_deck._assemble(data, out)
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    shapes = [s for s in Presentation(out).slides[0].shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE]
    assert len(shapes) == 2
    for pic in shapes:
        geom = pic._element.spPr.find(A + 'custGeom')
        assert geom is not None and pic._element.spPr.find(A + 'prstGeom') is None
        assert geom.find(f'{A}pathLst/{A}path/{A}cubicBezTo') is not None  # the curve itself, not a polygon
    assert shapes[0]._element.nvPicPr.cNvPr.get('descr') == '계단'
    for bad, msg in (('border-radius:12px', 'border-radius'), ('object-fit:contain', 'cover 또는 fill')):
        markup = frame('circle', 'parts.assets/assets/editorial-architecture.png', source, 0, 0, 200).split('\n', 1)[1]
        markup = markup.replace('object-fit:cover', bad if 'contain' in bad else f'object-fit:cover;{bad}')
        with pytest.raises(ValueError, match=msg):
            html_deck._measure(_part_deck(tmp_path, markup))
    with pytest.raises(ValueError, match='사진 모양'):
        frame('heart', outside)


def test_tone_writes_a_copy_in_the_deck_colours(tmp_path):
    from pptkit.html_frame import tone, toned
    src = tmp_path / 'p.png'
    Image.new('RGB', (40, 20), (200, 120, 40)).save(src)
    grad = Image.linear_gradient('L').resize((64, 32)).convert('RGB')
    grad.save(tmp_path / 'g.png')
    out = toned(tmp_path / 'g.png', tmp_path / 'out', 'duotone', '#2F6F9F')
    with Image.open(out) as im:
        dark, light = im.getpixel((2, 1)), im.getpixel((2, 30))
    assert dark[2] > dark[0] and light[2] >= light[0] and sum(light) > sum(dark) + 300  # the accent's blue, dark to light
    mono = toned(src, tmp_path / 'out', 'mono', '#2F6F9F')
    with Image.open(mono) as im:
        r, g, b = im.getpixel((5, 5))
    assert r == g == b
    assert toned(src, tmp_path / 'out', 'tint', '#2F6F9F') != toned(src, tmp_path / 'out', 'tint', '#E64D2D')
    deck = tmp_path / 'd.html'
    deck.write_text('', encoding='utf-8')
    tag = tone(src, deck, 'duotone', '#2F6F9F', width=400)
    assert 'd.assets/photos/p-duotone-' in tag and 'height:200px' in tag and src.read_bytes() == (tmp_path / 'p.png').read_bytes()
    with pytest.raises(ValueError, match='--mode'):
        toned(src, tmp_path / 'out', 'sepia')


def test_working_artifact_screens_and_strike_through(tmp_path):
    from pptkit.html_ui import _date, ui
    assert _date('2026-03-04') == ('3월', '4', '수') and _date('3월 4일(화)') == ('3월', '4', '화') and _date('3/4')[2] == ''
    parts = [
        ui('survey', ['안내 문장', 'Q. 이해하기 쉬웠나요?', '1-5|전혀 아니다|매우 그렇다|4', 'Q. 도움이 된 활동', '(o) 실습', '( ) 발표',
                      '[x] 자료', '~적어 주세요', '[제출]'], 64, 40, 520, accent='#2F6F9F', title='만족도 조사'),
        ui('ticket', ['일시|3월 4일(수) 19:00', '장소|본관 302호', '좌석|자유석'], 64, 40, 560, accent='#2F6F9F', title='오픈 세미나', code='T-0042')
        + ui('receipt', ['수강료|2|120,000원', '-조기 할인|-20,000원', '=합계|100,000원', '~감사합니다'], 700, 40, 340, accent='#2F6F9F', title='신청 내역'),
        ui('event', ['오픈 세미나', '노트북을 가져오세요', '[참석]', '[불참]'], 64, 40, 520, accent='#2F6F9F', date='2026-03-04',
           time='오후 7:00', place='302호', people='김민준,이서연,박지훈'),
        ui('kanban', ['할 일|문구 정리 #기획; 문자 초안 @이서연', '진행 중|설문 확정 #교육 @김민준', '완료|대관 계약'], 64, 40, 1152, 400, accent='#2F6F9F'),
        ui('checklist', ['## 행사 전', '[x] 장소 확정 @운영팀', '[ ] 문자 보내기 ~3/3'], 64, 40, 420, accent='#2F6F9F', title='준비'),
    ]
    data = html_deck._measure(_part_deck(tmp_path, *parts))
    assert html_deck.contrast_notes(data) == []
    survey = data['slides'][0]['entries']
    said = [''.join(r['text'] for r in e['runs']) for e in survey if e['kind'] == 'text']
    assert '1. 이해하기 쉬웠나요?' in said and '2. 도움이 된 활동' in said and '전혀 아니다' in said
    receipt = [''.join(r['text'] for r in e['runs']) for e in data['slides'][1]['entries'] if e['kind'] == 'text']
    assert '×2' in receipt and '조기 할인' in receipt and '-20,000원' in receipt
    assert any(e['kind'] == 'qr' for e in data['slides'][1]['entries'])
    struck = [r for e in data['slides'][4]['entries'] if e['kind'] == 'text' for r in e['runs'] if r.get('strike')]
    assert [r['text'] for r in struck] == ['장소 확정']
    out = tmp_path / 'w.pptx'
    html_deck._assemble(data, out)
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    runs = [r for sh in Presentation(out).slides[4].shapes if sh.has_text_frame for p in sh.text_frame.paragraphs for r in p.runs]
    assert [r.text for r in runs if r._r.find(A + 'rPr').get('strike') == 'sngStrike'] == ['장소 확정']
    with pytest.raises(ValueError, match='높이'):
        ui('kanban', ['할 일|' + '; '.join(f'카드 {i}' for i in range(12))], height=300)
    with pytest.raises(ValueError, match='--date'):
        ui('event', ['제목'])
    with pytest.raises(ValueError, match='checklist 항목'):
        ui('checklist', ['그냥 글'])


# ---------- 0.14.0: scatter, bubble, radar, pie ----------

def test_scatter_bubble_radar_and_pie_are_native_charts(tmp_path):
    from pptx.enum.chart import XL_TICK_LABEL_POSITION
    def chart(cid, x, spec):
        return (f'<div data-pptx="chart" data-source="{cid}" style="left:{x}px;top:80px;width:380px;height:300px"></div>'
                f'<script type="application/json" id="{cid}">{json.dumps(spec, ensure_ascii=False)}</script>')
    sc = {'type': 'scatter', 'source': '가상', 'xLabel': '성장률(%)', 'yLabel': '점유율', 'cross': [10, 1.0],
          'series': [{'name': '사업부', 'points': [[4, 1.6], [14, 1.4], [16, 0.5]], 'labels': ['가전', '모바일', '클라우드']}]}
    bb = {'type': 'bubble', 'source': '가상', 'series': [{'name': '자사', 'points': [[12, 4.2, 320], [30, 2.1, 540]]},
                                                       {'name': '경쟁사', 'points': [[22, 3.4, 410]]}]}
    rd = {'type': 'radar', 'source': '가상', 'categories': ['품질', '가격', '속도', '지원'], 'maxValue': 5, 'fill': True,
          'series': [{'name': '자사', 'values': [4.5, 3.2, 4.0, 3.8]}, {'name': '경쟁사', 'values': [3.6, 4.4, 3.1, 3.0]}]}
    pie = {'type': 'pie', 'source': '가상', 'categories': ['국내', '해외'], 'series': [{'name': '매출', 'values': [70, 30]}]}
    body = chart('a', 0, sc) + chart('b', 420, bb) + chart('c', 840, rd) + chart('d', 0, pie).replace('top:80px', 'top:400px')
    data = html_deck._measure(html_deck_chart_page(tmp_path, body))
    out = tmp_path / 'c.pptx'
    html_deck._assemble(data, out)
    charts = [s for s in Presentation(out).slides[0].shapes if s.has_chart]
    assert [c.chart.chart_type for c in charts] == [XL_CHART_TYPE.XY_SCATTER, XL_CHART_TYPE.BUBBLE, XL_CHART_TYPE.RADAR_FILLED, XL_CHART_TYPE.PIE]
    scatter = charts[0].chart
    x, y = scatter.category_axis, scatter.value_axis
    assert (x.minimum_scale, x.maximum_scale, x.major_unit) == (0, 20, 5) and (y.minimum_scale, y.maximum_scale) == (0, 2)
    assert y.crosses_at == 1.0 and x.crosses_at == 10  # the axes meet at the cross: four quadrants
    assert x.tick_label_position == XL_TICK_LABEL_POSITION.LOW and not y.has_major_gridlines
    labels = [p.data_label.text_frame.text for p in scatter.series[0].points]
    assert labels == ['가전', '모바일', '클라우드'] and x.axis_title.text_frame.text == '성장률(%)'
    xml = charts[1].chart._chartSpace.xml
    assert 'bubbleScale val="100"' in xml and '<a:alpha val="75000"/>' in xml and len(charts[1].chart.series) == 2
    assert '<a:alpha val="22000"/>' in charts[2].chart._chartSpace.xml and charts[2].chart.value_axis.maximum_scale == 5
    assert charts[3].chart.has_legend and charts[3].chart.plots[0].data_labels.show_percentage
    assert html_deck._nice(8, 30, True) == (0, 35, 5) and html_deck._nice(2.1, 5.0, True) == (1.5, 5.5, 0.5)
    for bad, msg in (({**sc, 'series': [{'name': 'x', 'points': [[1]]}]}, r'\[x, y\]'),
                     ({**rd, 'categories': ['a', 'b'], 'series': [{'name': 'x', 'values': [1, 2]}]}, '3개 이상'),
                     ({**sc, 'cross': [1]}, 'cross')):
        with pytest.raises(ValueError, match=msg):
            html_deck._assemble(html_deck._measure(html_deck_chart_page(tmp_path, chart('e', 0, bad))), tmp_path / 'x.pptx')


def html_deck_chart_page(tmp_path, body):
    """A page with the bundled chart scripts, for chart tests."""
    assets = tmp_path / 'charts.assets'
    if not assets.exists():
        shutil.copytree(html_deck.HERE / 'system', assets, ignore=shutil.ignore_patterns('examples', 'showcase', 'components', 'assets'))
    source = tmp_path / 'charts.html'
    source.write_text('<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="charts.assets/tokens.css">'
                      '<link rel="stylesheet" href="charts.assets/system.css"><section class="slide strategy">' + body + '</section>'
                      '<script src="charts.assets/chart.umd.js"></script><script src="charts.assets/charts.js"></script>', encoding='utf-8')
    return source


def test_report_bullets_hang_under_their_text_and_keep_their_lines(tmp_path):
    from pptkit.html_bullets import bullets, parse
    assert parse(['□ 배경', '  ○ 근거', '    - 세부', '※ 주석', '판단', '  * 근거', '    * 세부', '      * 더']) == [
        (1, '□', '배경'), (2, '○', '근거'), (3, '-', '세부'), (0, '※', '주석'), (1, '□', '판단'), (2, '○', '근거'), (3, '-', '세부'), (4, '·', '더')]
    long = '전화·메일·채팅이 따로 접수되어 같은 고객을 평균 1.6회 중복 응대하고 있어 처리 기간이 길어지고 재문의가 늘어나는 악순환이 생김'
    part = bullets(['□ 문의량은 늘었지만 인력은 그대로임', '  ○ 월 문의 **12,400건**(전년 대비 +21%)', f'    - {long}', '※ 가상 수치'],
                   64, 200, 700, 400, 20, '#1F4E9C')
    assert part.startswith('<!-- bullets 4문단') and '<b style="color:#1F4E9C">12,400건</b>' in part
    data = html_deck._measure(_part_deck(tmp_path, part))  # every line fits its box: no overflow
    texts = [e for e in data['slides'][0]['entries'] if e['kind'] == 'text']
    marks, bodies = texts[0::2], texts[1::2]
    assert [''.join(r['text'] for r in m['runs']) for m in marks] == ['□', '○', '-', '※']
    assert all(b['box']['x'] > m['box']['x'] for m, b in zip(marks, bodies))  # the text hangs right of its mark
    third = bodies[2]
    assert ''.join(r['text'] for r in third['runs']).count('\n') >= 1 and third['box']['h'] >= 2 * 28  # wrapped at our breaks
    assert bodies[3]['box']['y'] >= third['box']['y'] + third['box']['h']  # the note starts under the long line
    assert next(r for r in bodies[1]['runs'] if '12,400' in r['text'])['bold']
    with pytest.raises(ValueError, match='--height'):
        bullets(['□ ' + long] * 12, 64, 200, 500, 200)
    with pytest.raises(ValueError, match='넣을 줄'):
        bullets(['   '])


# ---------- 0.15.0: slide-number field, jumps, sections, goal lines, pivot scatter, title consistency ----------

def test_slide_numbers_jumps_and_sections_finish_a_deck(tmp_path):
    num = lambda n: (f'<p data-pptx="text" data-field="slide-number" style="left:1104px;top:676px;width:112px;'
                     f'font-size:14px;text-align:right">- {n} -</p>')
    title = lambda t: f'<h2 data-pptx="text" style="left:64px;top:56px;width:900px;font-size:30px">{t}</h2>'
    s1 = (title('목차') + '<p data-pptx="text" style="left:64px;top:200px;width:800px;font-size:24px">'
          '<a href="#2" style="color:inherit;text-decoration:none">Ⅰ. 배경</a><br><a href="#plan">Ⅱ. 방안</a></p>' + num(1))
    s2 = title('배경') + '<div data-pptx="shape" data-href="#1" style="left:64px;top:300px;width:200px;height:50px;background:#1F4E9C"></div>' + num(2)
    s3 = title('방안') + num(3)
    source = _part_deck(tmp_path, s1, s2, s3)
    text = source.read_text(encoding='utf-8')
    text = text.replace('<section class="slide strategy">' + s2, '<section class="slide strategy" data-section="Ⅰ. 배경">' + s2)
    text = text.replace('<section class="slide strategy">' + s3, '<section class="slide strategy" id="plan" data-section="Ⅱ. 방안">' + s3)
    source.write_text(text, encoding='utf-8')
    data = html_deck._measure(source)
    assert [s['section'] for s in data['slides']] == ['', 'Ⅰ. 배경', 'Ⅱ. 방안'] and data['slides'][2]['id'] == 'plan'
    out = tmp_path / 'j.pptx'
    report = html_deck._assemble(data, out)
    assert report['text_preservation'] == 'passed'  # "- 1 -" still reads the same with the field inside
    import zipfile
    z = zipfile.ZipFile(out)
    pres = z.read('ppt/presentation.xml').decode()
    assert re.findall(r'<p14:section name="([^"]+)"', pres) == ['기본 구역', 'Ⅰ. 배경', 'Ⅱ. 방안']
    slides = [z.read(f'ppt/slides/slide{n}.xml').decode() for n in (1, 2, 3)]
    assert all(re.search(r'<a:fld [^>]*type="slidenum".*?<a:t>%d</a:t></a:fld>' % n, x) for n, x in zip((1, 2, 3), slides))
    assert '<a:t>- </a:t>' in slides[0] and '<a:t> -</a:t>' in slides[0]  # the dashes stay around the field
    assert slides[0].count('ppaction://hlinksldjump') == 2 and slides[1].count('ppaction://hlinksldjump') == 1
    rels = z.read('ppt/slides/_rels/slide1.xml.rels').decode()
    assert 'slide2.xml' in rels and 'slide3.xml' in rels
    assert not _schema_problems(out)
    for bad, msg in (('<a href="#9">없는 장</a>', '장 이동 #9'), ('<a href="#nowhere">x</a>', '장 이동 #nowhere')):
        with pytest.raises(ValueError, match=msg):
            html_deck._measure(_part_deck(tmp_path, title('x') + f'<p data-pptx="text" style="left:0;top:200px;width:400px">{bad}</p>'))
    with pytest.raises(ValueError, match='slide-number'):
        html_deck._measure(_part_deck(tmp_path, '<p data-pptx="text" data-field="slide-number" style="left:0;top:0;width:100px">쪽</p>'))


def test_goal_line_is_a_dashed_series_named_where_it_has_room(tmp_path):
    from pptx.enum.dml import MSO_LINE_DASH_STYLE
    col = {'type': 'column', 'source': '가상', 'categories': ['1월', '2월', '3월'], 'series': [{'name': '문의', 'values': [9, 11, 12]}],
           'target': {'value': 10, 'label': '처리 가능 10'}}
    line = {'type': 'line', 'source': '가상', 'categories': ['1분기', '2분기', '3분기'],
            'series': [{'name': '자사', 'values': [62, 71, 77]}, {'name': '경쟁', 'values': [58, 66, 69]}], 'target': 75}
    def chart(cid, x, spec):
        return (f'<div data-pptx="chart" data-source="{cid}" style="left:{x}px;top:80px;width:500px;height:360px"></div>'
                f'<script type="application/json" id="{cid}">{json.dumps(spec, ensure_ascii=False)}</script>')
    data = html_deck._measure(html_deck_chart_page(tmp_path, chart('a', 0, col) + chart('b', 600, line)))
    out = tmp_path / 'g.pptx'
    html_deck._assemble(data, out)
    a, b = [s.chart for s in Presentation(out).slides[0].shapes if s.has_chart]
    assert [p.__class__.__name__ for p in a.plots] == ['BarPlot', 'LinePlot'] and not a.has_legend  # one real series: no legend
    goal = a.plots[1].series[0]
    assert goal.name == '처리 가능 10' and list(goal.values) == [10, 10, 10] and goal.format.line.dash_style == MSO_LINE_DASH_STYLE.DASH
    xml = goal._element.xml
    assert '<c:idx val="0"/>' in xml.split('<c:dLbl>')[1] and '<c:dLblPos val="t"/>' in xml and '처리 가능 10' in xml  # over 1월 (9 < 10)
    goal_b = b.series[2]
    assert goal_b.name == '목표 75' and '<c:dLblPos val="t"/>' in goal_b._element.xml  # 1분기 peaks 62 < 75
    assert b.has_legend and re.search(r'<c:legendEntry>\s*<c:idx val="2"/>\s*<c:delete val="1"/>\s*</c:legendEntry>', b._chartSpace.xml)
    assert html_deck._target_spot([{'values': [80, 90]}, {'role': 'target', 'values': [70, 70]}], 2) == (0, 'b')
    assert not _schema_problems(out)
    with pytest.raises(ValueError, match='target'):
        html_deck._assemble(html_deck._measure(html_deck_chart_page(tmp_path, chart('c', 0, {**col, 'type': 'bar'}))), tmp_path / 'x.pptx')


def test_pivot_emits_and_refreshes_a_scatter_of_two_measures(tmp_path, monkeypatch, capsys):
    from pptkit import cli
    monkeypatch.setenv('PPTKIT_HOME', str(tmp_path / 'home'))
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'biz.csv').write_text('사업부,성장률,점유율,매출\n가전,4,1.6,320\n모바일,14,1.4,540\n클라우드,16,0.5,150\n', encoding='utf-8')
    cli.main(['pivot', 'biz.csv', '--rows', '사업부', '--val', '성장률,점유율,매출', '--agg', 'mean', '--emit', 'chart', '--type', 'bubble'])
    out = capsys.readouterr().out
    spec = json.loads(re.search(r'>(\{.*\})</script>', out).group(1))
    assert spec['type'] == 'bubble' and spec['xLabel'] == '성장률' and spec['yLabel'] == '점유율'
    pts = dict(zip(spec['series'][0]['labels'], spec['series'][0]['points']))
    assert pts == {'가전': [4.0, 1.6, 320.0], '모바일': [14.0, 1.4, 540.0], '클라우드': [16.0, 0.5, 150.0]}
    with pytest.raises(SystemExit, match='--val 열이 3개'):
        cli.main(['pivot', 'biz.csv', '--rows', '사업부', '--val', '성장률,점유율', '--emit', 'chart', '--type', 'bubble'])
    frag = re.search(r'<script.*?</script>', out, re.S).group(0)
    (tmp_path / 'd.html').write_text(f'<section class="slide">{frag}</section>', encoding='utf-8')
    (tmp_path / 'biz2.csv').write_text('사업부,성장률,점유율,매출\n가전,5,1.7,330\n모바일,14,1.4,540\n클라우드,16,0.5,150\n', encoding='utf-8')
    from pptkit.html_bind import refresh
    msg = refresh(tmp_path / 'd.html', [('biz.csv', 'biz2.csv')])
    assert '값 갱신 (3개 점)' in msg
    fresh = json.loads(re.search(r'>(\{.*\})</script>', (tmp_path / 'd.html').read_text(encoding='utf-8')).group(1))
    assert dict(zip(fresh['series'][0]['labels'], fresh['series'][0]['points']))['가전'] == [5.0, 1.7, 330.0]


def test_titles_that_slip_a_few_pixels_are_flagged(tmp_path):
    t = lambda y, size=30: f'<h2 data-pptx="text" style="left:64px;top:{y}px;width:900px;font-size:{size}px">제목</h2>'
    slides = [t(56, 60), t(56), t(56), t(74), t(56), t(56, 32), t(300)]  # a cover, a slip, a bigger one, a divider
    notes = html_deck.consistency_notes(html_deck._measure(_part_deck(tmp_path, *slides)))
    assert len(notes) == 2 and notes[0].startswith('제목 위치 S4 18px 아래') and 'S7' not in notes[0]
    assert notes[1].startswith('제목 크기 S6 32px') and '30px' in notes[1]


# ---------- 0.16.0: long tables continue, delivery coaching ----------

def test_long_table_continues_on_new_slides_with_its_head(tmp_path):
    rows = ''.join(f'<tr><td>지점 {i}</td><td style="text-align:right">{1000 + i}</td></tr>' for i in range(1, 29))
    table = (f'<table data-pptx="table" data-split="630" style="left:64px;top:150px;width:800px;font-size:18px">'
             f'<tr><th>지점</th><th>문의</th></tr>{rows}</table>')
    num = lambda n: f'<p data-pptx="text" data-field="slide-number" style="left:1104px;top:676px;width:112px;font-size:14px">- {n} -</p>'
    s1 = ('<h2 data-pptx="text" style="left:64px;top:56px;width:900px;font-size:30px">목차</h2>'
          '<p data-pptx="text" style="left:64px;top:200px;width:600px;font-size:24px"><a href="#3">붙임 2</a></p>' + num(1))
    s2 = ('<h2 data-pptx="text" style="left:64px;top:56px;width:900px;font-size:30px">지점 현황</h2>'
          '<p data-pptx="text" style="left:900px;top:150px;width:300px;font-size:18px">옆 설명</p>'
          '<p data-pptx="text" data-repeat style="left:64px;top:650px;width:600px;font-size:14px">※ 가상 자료</p>' + table + num(2))
    s3 = '<h2 data-pptx="text" style="left:64px;top:56px;width:900px;font-size:30px">붙임 2</h2>' + num(3)
    data = html_deck._measure(_part_deck(tmp_path, s1, s2, s3))
    assert len(data['slides']) >= 5 and any('다음 장으로 넘겼습니다' in n for n in data['split'])
    tables = [e for s in data['slides'] for e in s['entries'] if e['kind'] == 'table']
    heads = [c['text'] for t in tables for c in t['cells'] if c['r'] == 0 and c['c'] == 0]
    assert heads == ['지점'] * len(tables)  # the head row on every part
    bodies = [[c['text'] for c in t['cells'] if c['c'] == 0 and c['r']] for t in tables]
    assert sum(bodies, []) == [f'지점 {i}' for i in range(1, 29)] and min(map(len, bodies)) >= 3  # all rows once, no widow
    cont = data['slides'][2]['entries']
    texts = [''.join(r['text'] for r in e['runs']) for e in cont if e['kind'] == 'text']
    assert '지점 현황 (계속)' in texts and '※ 가상 자료' in texts and '옆 설명' not in texts and '- 3 -' in texts
    last = len(data['slides'])
    toc = next(e for e in data['slides'][0]['entries'] if e['kind'] == 'text' and e['runs'][0].get('href'))
    assert toc['runs'][0]['href'] == '#pptkit-slide-3' and data['slides'][last - 1]['id'] == 'pptkit-slide-3'  # #3 still lands on 붙임 2


def _notes_deck(tmp_path, slides, design='report'):
    """A deck whose slides are (title, body, notes)."""
    def one(title, body, notes):
        return (f'<h2 data-pptx="text" style="left:64px;top:56px;width:1100px;font-size:30px">{title}</h2>'
                f'<p data-pptx="text" style="left:64px;top:200px;width:1100px;font-size:22px">{body}</p><aside data-notes>{notes}</aside>')
    source = _part_deck(tmp_path, *[one(*s) for s in slides])
    if design != 'strategy':
        source.write_text(source.read_text(encoding='utf-8').replace('class="slide strategy"', f'class="slide {design}"'), encoding='utf-8')
    return source


BAD_NOTES = [('문의 처리 개선 계획', '상담 흐름 개편', '안녕하십니까. 고객경험팀입니다. 오늘은 문의 처리 개선 계획에 대해 발표하도록 하겠습니다.'),
             ('문의는 늘었습니다', '월 문의 12,400건, 전년 대비 21% 증가. 처리 기간 평균 3.2일, 재문의 18%.',
              '월 문의 12,400건, 전년 대비 21% 증가.\n처리 기간 평균 3.2일, 재문의 18%.\n상담 인력은 18명으로 동일함.\nMAU 대비 문의율도 4.1%로 올라간 것 같습니다.'),
             ('창구를 묶습니다', '통합 접수', '일단 전화와 메일과 채팅이 지금은 각각 따로 접수되고 있어서 같은 고객을 여러 번 응대하는 일이 생기기 때문에 하나로 바꾸려고 합니다.'),
             ('일정', '10월~1월', '10월부터 1월까지 시범 운영해요. 결과는 12월에 보고해요.'),
             ('감사합니다', '', '감사합니다.')]


def test_delivery_check_names_what_to_change_for_the_room(tmp_path):
    from pptkit.html_delivery import TONES, check, delivery, load, spoken_sentences
    source = _notes_deck(tmp_path, BAD_NOTES)
    slides = load(source)
    assert [s['design'] for s in slides][:1] == ['report'] and '월 문의 12,400건' in slides[1]['text']
    kinds = lambda found: {(n, k) for n, k, _ in found}
    report, _ = check(slides, 'report', minutes=3)
    got = kinds(report)
    for want in [(1, '오프닝'), (1, '표현'), (2, '화면 읽기'), (2, '문어체'), (2, '숫자'), (2, '약어'), (3, '긴 문장'),
                 (4, '톤'), (5, '클로징'), (1, '핵심 없음'), (3, '전환 없음'), (0, '시간')]:
        assert want in got, want
    assert (5, '핵심 없음') not in got and (5, '전환 없음') not in got  # the closing slide has its own rule
    talk, _ = check(slides, 'talk')
    got = kinds(talk)
    assert (1, '오프닝') in got and (4, '톤') not in got and (1, '핵심 없음') not in got  # 해요체 is fine in a talk
    assert next(m for n, k, m in talk if k == '클로징').startswith('감사 인사로만')
    good = _notes_deck(tmp_path, [
        ('계획', '승인 요청', '(약 40초)\n[핵심] 결론부터 말씀드리면, 시범 운영 예산 1.2억 원 승인을 요청드립니다.\n'
                              '창구를 하나로 묶으면 처리 기간을 절반으로 줄일 수 있습니다.\n[전환] 먼저 무엇이 막혀 있는지 보겠습니다.'),
        ('현황', '월 문의 12,400건', '[핵심] 문의는 늘었는데, 받는 방식은 그대로입니다.\n같은 고객이 전화하고, 또 채팅합니다.\n[쉼]\n'
                                  '[Q] 인력을 늘리면 되지 않나요?\n[A] 늘려도 중복 응대가 남습니다.\n이번 달 안에 예산 승인을 부탁드립니다.')])
    assert check(load(good), 'report')[0] == []
    assert spoken_sentences('(약 1분)\n[핵심] 말합니다.\n[Q] 묻습니다?\n[A] 답합니다.\n[메모] 혼자 봅니다.') == ['말합니다.']
    text = delivery(source, minutes=3)
    assert text.startswith('딜리버리 점검 · 톤 report') and 'S1·S2·S3·S4 핵심 없음' in text and '- 결론과 요청을' in text
    assert delivery(source, 'pitch', guide_only=True).startswith('톤 pitch · 피칭')
    assert set(TONES) == {'report', 'talk', 'lecture', 'pitch', 'review', 'meeting'}
    from pptkit.html_script import spoken
    assert spoken('[핵심] 하나.\n[Q] 둘?\n[A] 셋.') == '하나.'  # the script's timing leaves the Q/A out too


def test_presenter_notes_are_formatted_and_the_prompter_is_written(tmp_path):
    from pptkit.html_delivery import prompter
    notes = '(약 1분)\n[핵심] 받는 방식은 그대로입니다.\n같은 고객이 세 번 묻습니다.\n[쉼]\n[Q] 인력을 늘리면요?\n[A] 중복이 남습니다.\n[전환] 그럼 어떻게 묶을까요?'
    source = _notes_deck(tmp_path, [('현황', '월 문의', notes), ('방안', '창구 통합', '[핵심] 하나로 묶습니다.')])
    out = tmp_path / 'n.pptx'
    html_deck._assemble(html_deck._measure(source), out)
    paras = Presentation(out).slides[0].notes_slide.notes_text_frame.paragraphs
    assert [p.text for p in paras] == notes.splitlines()
    style = {p.text.split(']')[0] + ']': p.runs[0].font for p in paras if p.text.startswith('[')}
    assert style['[핵심]'].bold and style['[Q]'].size.pt == 11 and str(style['[전환]'].color.rgb) == '1F4E9C'
    assert paras[2].runs[0].font.size.pt == 14
    msg = prompter(source)
    page = (tmp_path / 'parts.prompter.html').read_text(encoding='utf-8')
    assert '프롬프터 → ' in msg and '2장' in msg
    assert '<p class="key">받는 방식은 그대로입니다.</p>' in page and '<p class="bridge">→ 그럼 어떻게 묶을까요?</p>' in page
    assert '<p class="qa"><b>Q</b>' in page and '⏸' in page and '(약 1분)' not in page and '누적 1분' in page
    assert 'slide-01.png' in page and (tmp_path / 'parts.html-preview' / 'slide-02.png').is_file()



# ---------- 0.17.0: lecture design, activity timer, chart highlight and callouts ----------

def test_activity_timer_runs_for_minutes_in_the_show(tmp_path):
    from pptkit.html_deco import timer
    from pptkit.html_motion_preview import deck_notes
    part = timer(10, 64, 600, 1152, 14, '#0F7B6C', '활동 10분')
    assert 'data-timer' in part and 'data-dur="600000"' in part and 'data-exit="wipe"' in part and 'data-step="1+"' in part
    data = html_deck._measure(_part_deck(tmp_path, part))
    bar = next(e for e in data['slides'][0]['entries'] if e.get('motion', {}).get('timer'))
    assert bar['motion']['dur'] == 600000 and bar['motion']['exit'] == 'wipe'
    assert not any('초입니다' in n for n in deck_notes(data))  # a ten-minute bar is not a slow effect
    out = tmp_path / 't.pptx'
    html_deck._assemble(data, out)
    xml = Presentation(out).slides[0]._element.xml
    assert 'dur="600000"' in xml and 'presetClass="exit"' in xml and 'presetClass="entr"' in xml
    with pytest.raises(ValueError, match='밀리초'):  # without data-timer, twenty seconds is the most
        html_deck._measure(_part_deck(tmp_path, part.replace('data-timer ', '')))
    with pytest.raises(ValueError, match='60분'):
        timer(90)


def test_chart_highlight_and_callouts_keep_the_other_values(tmp_path):
    col = {'type': 'column', 'source': '가상', 'categories': ['1월', '2월', '3월'], 'series': [{'name': '문의', 'values': [9, 11, 12], 'color': '315EF5'}],
           'highlight': '3월', 'callouts': {'3월': '최고 12'}}
    line = {'type': 'line', 'source': '가상', 'categories': ['1분기', '2분기', '3분기'], 'series': [{'name': '만족', 'values': [3.9, 3.6, 4.1]}],
            'callouts': {'2분기': '바닥'}, 'showValues': False}
    def chart(cid, x, spec):
        return (f'<div data-pptx="chart" data-source="{cid}" style="left:{x}px;top:80px;width:500px;height:360px"></div>'
                f'<script type="application/json" id="{cid}">{json.dumps(spec, ensure_ascii=False)}</script>')
    data = html_deck._measure(html_deck_chart_page(tmp_path, chart('a', 0, col) + chart('b', 600, line)))
    out = tmp_path / 'h.pptx'
    html_deck._assemble(data, out)
    a, b = [s.chart for s in Presentation(out).slides[0].shapes if s.has_chart]
    fills = [str(p.format.fill.fore_color.rgb) for p in a.series[0].points]
    assert fills[2] == '315EF5' and fills[0] == fills[1] != '315EF5'  # the rest a pale tint
    labels = a.series[0]._element.find('{http://schemas.openxmlformats.org/drawingml/2006/chart}dLbls')
    xml = a.series[0]._element.xml
    assert '최고 12' in xml and re.search(r'<c:showVal val="1"/>', xml.split('</c:dLbl>')[-1])  # the other bars keep their values
    assert labels is not None and '바닥' in b.series[0]._element.xml
    assert not _schema_problems(out)
    with pytest.raises(ValueError, match='highlight의 항목'):
        html_deck._assemble(html_deck._measure(html_deck_chart_page(tmp_path, chart('c', 0, {**col, 'highlight': '9월'}))), tmp_path / 'x.pptx')
    with pytest.raises(ValueError, match='column·bar·combo'):
        html_deck._assemble(html_deck._measure(html_deck_chart_page(tmp_path, chart('d', 0, {**line, 'highlight': '1분기'}))), tmp_path / 'y.pptx')


def test_lecture_starter_notes_pass_the_lecture_delivery_check(tmp_path):
    from pptkit.html_delivery import check, load
    source = tmp_path / '수업.html'
    html_deck.run(SimpleNamespace(html_action='init', out=source, design='lecture'))
    slides = load(source)
    assert slides[0]['design'] == 'lecture' and all('[핵심]' in s['notes'] for s in slides)
    found, total = check(slides, 'lecture')
    assert found == [] and 300 < total < 600
    data = html_deck._measure(source)
    quiz = [e for e in data['slides'][4]['entries'] if e.get('motion')]
    assert len(quiz) == 2 and all(e['motion']['anim'] == 'fade' and e['motion']['step'] == '1' for e in quiz)  # the answer on a click


def test_kpi_names_the_roles_and_computes_the_first_numbers(tmp_path, monkeypatch):
    from pptkit.kpi import kpi
    rows = ['월,채널,매출,주문수']
    for m, (a, b) in enumerate([(100, 50), (110, 48), (125, 45), (150, 44)], 1):  # 가상 자료
        rows += [f'2026-0{m},온라인,{a},{a // 10}', f'2026-0{m},매장,{b},{b // 10}']
    (tmp_path / 'sales.csv').write_text('\n'.join(rows) + '\n', encoding='utf-8')
    monkeypatch.chdir(tmp_path)
    out = kpi('sales.csv')
    assert '기간 월' in out and '범주 채널' in out and '중심 측정값 매출' in out
    assert '194' in out and '+14.1%' in out and '+29.3%' in out  # 4월 150+44, 3월 170·1월 150 대비
    assert '온라인 비중 67% → 77%' in out and '⇒ pptkit pivot sales.csv' in out and '주문수당 매출' in out
    assert '단위' in out  # 매출의 단위(원·천 원·백만 원)는 표가 답하지 못한다
    with pytest.raises(ValueError):
        kpi('sales.csv', val='채널')


def test_theme_from_tokens_restyles_the_deck_and_keeps_variant_slides(tmp_path):
    from pptkit.html_accent import deck_var
    from pptkit.html_theme import ratio, theme
    tokens = tmp_path / 'tokens.json'
    tokens.write_text(json.dumps({'color': {'brand': {'primary': {'$value': '#00A86B'}, 'primary-hover': {'$value': '#008F5B'}},
                                            'text': {'default': {'$value': '#222222'}, 'secondary': {'$value': '#9AA0A6'}},
                                            'background': {'default': {'$value': '#FAFAF7'}}}}), encoding='utf-8')
    deck = tmp_path / 'deck.html'
    html_deck.run(SimpleNamespace(html_action='init', out=deck, design='editorial'))
    report = theme(str(tokens), str(deck))
    assert 'accent   #00A86B' in report and '#9AA0A6' in report and '차트 1개' in report
    css = (tmp_path / 'deck.assets' / 'brand.css').read_text(encoding='utf-8')
    assert 'section.slide{--surface:#FAFAF7;--ink:#222222;' in css and 'section.slide.inverse' in css
    assert 'section.slide .accent{color:var(--accent-ink)}' in css  # 2.9:1 is too pale even for big numbers
    html = deck.read_text(encoding='utf-8')
    assert html.count('brand.css') == 1 and '#E64D2D' not in html.upper()
    assert deck_var(deck, '--accent')[0] == '#00A86B'
    theme(str(tokens), str(deck))
    assert deck.read_text(encoding='utf-8').count('brand.css') == 1
    data = html_deck._measure(deck)
    grounds = [s['background']['hex'].upper() for s in data['slides']]
    assert grounds[0] == 'FAFAF7' and grounds[5] != 'FAFAF7'  # the closing bright slide stays a coloured slide
    for s in data['slides']:
        for e in s['entries']:
            if e['kind'] == 'text' and e['style']['size'] < 24 and e['style']['color']['alpha'] == 1:
                r = ratio('#' + e['style']['color']['hex'], '#' + s['background']['hex'])
                assert r >= 4.5 or r < 1.2, e['runs'][0]['text']  # (under 1.2: a caption on a photo)


def test_theme_reads_a_powerpoint_theme_and_handles_a_yellow_brand(tmp_path):
    from pptkit.html_theme import ratio, theme, tokens
    corp = tmp_path / 'corp.pptx'
    Presentation().save(corp)
    report = theme(str(corp), dry_run=True)
    assert 'PowerPoint 테마' in report and '#4F81BD' in report and 'Calibri에는 한글이 없어' in report
    toks, notes = tokens({'accent': '#FFC800', 'surface': '#FFFFFF', 'ink': '#111111'})
    assert toks['bright'] == '#FFC800' and ratio(toks['accent-ink'], '#FFFFFF') >= 4.5
    assert any('본문 색 글자' in n for n in notes)
    css = theme(None, colors='#FFC800', dry_run=True)
    assert 'section.slide.bright,section.slide .bright{--surface:#FFC800;--ink:#1B2430' in css
    with pytest.raises(ValueError):
        theme(str(tmp_path / 'notes.txt'))


def test_pitch_starter_covers_the_investor_story_and_passes_the_pitch_tone(tmp_path):
    from pptkit.html_delivery import check, load
    source = tmp_path / '피칭.html'
    html_deck.run(SimpleNamespace(html_action='init', out=source, design='pitch'))
    html = source.read_text(encoding='utf-8')
    for part in ('PROBLEM', 'SOLUTION', 'MARKET', 'BUSINESS MODEL', 'TRACTION', 'COMPETITION', 'TEAM', 'ROADMAP', 'THE ASK'):
        assert part in html
    assert 'TAM' in html and 'SAM의 3.0%' in html and '"cross": [10000, 30]' in html and '"highlight": "6월"' in html
    slides = load(source)
    found, total = check(slides, 'pitch')
    assert found == [] and 150 < total < 300  # about three minutes and a half
    assert sum('[Q]' in s['notes'] for s in slides) >= 3
    data = html_deck._measure(source)
    out = source.with_suffix('.pptx')
    html_deck._assemble(data, out)
    charts = [sh.chart.chart_type for sl in Presentation(out).slides for sh in sl.shapes if sh.has_chart]
    assert XL_CHART_TYPE.XY_SCATTER in charts and XL_CHART_TYPE.DOUGHNUT in charts and len(charts) == 3


def _story_data(path, bump=1.0, months=6):
    rows = ['월,채널,매출,주문수']
    for m in range(1, months + 1):  # 가상 자료: 온라인은 늘고 매장은 줄어든다
        online, store = 100 + 12 * m, 90 - 4 * m
        if m == months:
            online, store = online * bump, store * bump
        rows += [f'2026-{m:02},온라인,{online:g},{int(online) // 10}', f'2026-{m:02},매장,{store:g},{int(store) // 10}']
    path.write_text('\n'.join(rows) + '\n', encoding='utf-8')


def test_story_turns_key_metrics_into_bound_slides_that_refresh(tmp_path, monkeypatch):
    from pptkit.html_bind import refresh
    from pptkit.html_delivery import check, load
    from pptkit.html_story import story
    from pptkit.kpi import analyse
    monkeypatch.chdir(tmp_path)
    _story_data(tmp_path / 'sales.csv')
    cands = analyse('sales.csv')['cands']
    assert cands[0]['kind'] == 'trend' and cands[0]['claim'].startswith('매출은 2026-06에 ')
    assert all(c['score'] >= 0 or c['kind'] == 'swing' for c in cands)
    report = story('sales.csv')
    deck = tmp_path / 'sales-story.html'
    page = deck.read_text(encoding='utf-8')
    assert page.count('<section') == 5 and page.count('data-pivot=') == 4 and 'data-href="#story-1"' in page
    assert '온라인은' in report and '단위' in report  # the claims, then the question the table cannot answer
    found, _ = check(load(deck), 'report')
    assert found == []
    data = html_deck._measure(deck)
    html_deck._assemble(data, tmp_path / 's.pptx')
    prs = Presentation(tmp_path / 's.pptx')
    assert sum(sh.has_chart for sl in prs.slides for sh in sl.shapes) == 4
    first = json.loads(re.search(r'id="story-1-chart"[^>]*>(.*?)</script>', page, re.S).group(1))
    assert first['highlight'] == '2026-06' and first['callouts'] == {'2026-06': '238'}
    _story_data(tmp_path / 'sales2.csv', bump=1.5)
    out = refresh(deck, [('sales.csv', 'sales2.csv')])
    spec = json.loads(re.search(r'id="story-1-chart"[^>]*>(.*?)</script>', deck.read_text(encoding='utf-8'), re.S).group(1))
    assert spec['callouts'] == {'2026-06': '357'} and '이전 자료 값(238)' in out  # the title still quotes the old number
    story('sales.csv', deck=str(deck), pick='1')
    assert 'id="story-5"' in deck.read_text(encoding='utf-8')
    with pytest.raises(ValueError):
        story('sales.csv', deck=str(deck), pick='99')


def test_sparklines_and_kpi_cards_become_editable_shapes(tmp_path):
    from pptkit.html_spark import BAD, GOOD, spark, stat, stat_cards
    line = spark('3,5,4,8', 0, 0, 160, 40, '#164F46', dot='max', band=(4, 6))
    assert 'data-spark="line"' in line and line.count('<path') == 3  # band, line, the dot on the highest point
    assert spark([1, -1, 0, 2], kind='winloss').count('<path') == 3  # no bar for a zero
    with pytest.raises(ValueError):
        spark('5')
    cards = stat_cards([('반품', '308', '+3.4%', [1, 2, 3]), ('매출', '871', '+0.7%', [1, 2, 3]), ('해지율', '3.1%', '-0.4%p', None)])
    reds = re.findall(r'color:(#[0-9A-F]{6});font-weight:700;text-align:left">\+3\.4%', cards)
    assert reds and reds[0] != GOOD  # returns going up is bad news
    assert cards.count('data-spark="line"') == 2 and cards.count('data-spark="down"') == 1
    _story_data(tmp_path / 'sales.csv')
    html = stat(data_path=str(tmp_path / 'sales.csv'))
    assert html.count('border-radius:12px') == 2 and '매출 · 2026-06 (직전 대비)' in html
    deck = _part_deck(tmp_path, html + spark('1,3,2,5', 900, 600, 200, 48, '#164F46', kind='bar'))
    html_deck._assemble(html_deck._measure(deck), deck.with_suffix('.pptx'))
    prs = Presentation(deck.with_suffix('.pptx'))
    vectors = [sh for sh in prs.slides[0].shapes if sh.name.startswith('vector')]
    assert len(vectors) == 4 and all(sh.shape_type in (MSO_SHAPE_TYPE.FREEFORM, MSO_SHAPE_TYPE.GROUP) for sh in vectors)


def test_a_logo_theme_saved_once_starts_every_new_deck(tmp_path, monkeypatch):
    from PIL import ImageDraw
    from pptkit.html_accent import deck_var
    from pptkit.html_theme import forget, saved, theme
    monkeypatch.setenv('PPTKIT_HOME', str(tmp_path / 'home'))
    monkeypatch.chdir(tmp_path)
    logo = Image.new('RGBA', (400, 160), (0, 0, 0, 0))
    draw = ImageDraw.Draw(logo)
    draw.ellipse((10, 10, 150, 150), fill=(232, 72, 41, 255))  # 가상 로고: 주황 원과 남색 글자 막대
    draw.rectangle((170, 50, 390, 110), fill=(24, 40, 72, 255))
    logo.save(tmp_path / 'logo.png')
    report = theme('logo.png', save=True)
    assert '로고·이미지' in report and 'accent   #E84829' in report and 'ink      #182848' in report and '저장:' in report
    assert saved()[0]['accent'] == '#E84829'
    out = html_deck.run(SimpleNamespace(html_action='init', out=tmp_path / 'a.html', design='strategy'))
    assert '저장된 브랜드 적용' in out and deck_var(tmp_path / 'a.html', '--accent')[0] == '#E84829'
    html_deck.run(SimpleNamespace(html_action='init', out=tmp_path / 'b.html', design='strategy', no_brand=True))
    assert 'brand.css' not in (tmp_path / 'b.html').read_text(encoding='utf-8')
    _story_data(tmp_path / 'sales.csv')
    from pptkit.html_story import story
    story('sales.csv')
    assert 'brand.css' in (tmp_path / 'sales-story.html').read_text(encoding='utf-8')
    assert '지웠습니다' in forget() and saved() is None


def _typeform_csv(path):
    """A Typeform-style export (가상 응답 10명): a name, a single choice with Other, a multi-select spread over columns,
    a 1-5 scale, free text and the UTC submit time."""
    import csv
    head = ['#', '이름을 입력해주세요.', '*어디서 알게 되었나요?*', 'Other', '경험 기회 얻기', '포트폴리오 만들기', '직무 찾기', 'Other.1',
            '만족도', '*하고 싶은 말*', 'Submit Date (UTC)']
    rows = []
    for k in range(10):
        rows.append([f'id{k}', f'가상{k}', ['광고', '광고', '지인', '지인', '홈페이지', '광고', '', '지인', '광고', '홈페이지'][k],
                     '블로그' if k == 6 else '', '경험 기회 얻기' if k < 7 else '', '포트폴리오 만들기' if k % 2 else '',
                     '직무 찾기' if k % 2 else '', '', str([5, 4, 5, 3, 4, 5, 2, 4, 5, 4][k]),
                     ['떨리지만 설렙니다', '프로젝트 경험이 기대됩니다', '설렙니다', '', '팀 프로젝트가 기대됩니다', '', '', '', '', ''][k],
                     f'2026-12-0{8 + k // 5} 0{k}:00:00'])
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def test_survey_reads_each_question_as_what_it_is_and_leaves_people_out(tmp_path):
    from pptkit.survey import emit, read_survey, survey
    _typeform_csv(tmp_path / 'r.csv')
    qs, info = read_survey(tmp_path / 'r.csv')
    assert info['pii'] == ['이름을 입력해주세요.'] and info['n'] == 10
    kinds = [q['kind'] for q in qs]
    assert kinds == ['single', 'multi', 'scale', 'text']
    single, multi, scale, text = qs
    assert single['title'] == '어디서 알게 되었나요?' and single['counts']['기타(직접 입력)'] == 1
    assert multi['counts'] == {'경험 기회 얻기': 7, '포트폴리오 만들기': 5, '직무 찾기': 5} and multi['n'] == 9
    assert scale['mean'] == 4.1 and scale['top2'] == 80.0
    out = survey(tmp_path / 'r.csv', names='경로,어려움')
    assert '공동 2위 포트폴리오 만들기 5 (56%)' in out and '가상' not in out and 'Q2 어려움 (복수 선택 · 9명' in out
    assert '프로젝트 2' in out and '설렙니' not in out  # free text: topics (no verbs), never quotes
    early = survey(tmp_path / 'r.csv', until='2026-12-08')
    assert '응답 5명 (2026-12-08 09:00 ~ 2026-12-08 13:00 KST)' in early  # UTC에 9시간을 더한 한국 시간으로 자름
    late = survey(tmp_path / 'r.csv', since='2026-12-09')
    assert 'Q1 어디서 알게 되었나요? (하나 선택 · 5명)' in late  # still a choice on five answers
    assert '전체 응답(9명)에서는 순서가 다릅니다: 경험 기회 얻기 > 포트폴리오 만들기 > 직무 찾기' in late
    bars = emit(tmp_path / 'r.csv', 2, labels='경험 기회,포트폴리오', color='#1F4E9C')
    assert '>경험 기회<' in bars and '>포트폴리오<' in bars and '78%' in bars and '공동' not in bars
    chart = json.loads(re.search(r'>(\{.*\})</script>', emit(tmp_path / 'r.csv', 2, 'chart', color='#1F4E9C')).group(1))
    assert chart['series'][0]['values'] == [78.0, 56.0, 56.0] and chart['highlight'] == ['경험 기회 얻기']


def test_survey_splits_google_forms_multi_select_cells(tmp_path):
    from pptkit.survey import read_survey
    rows = ['타임스탬프,이메일 주소,관심 분야(복수 선택),한 줄 소감']
    picks = ['디자인, 개발', '개발', '기획, 개발', '디자인', '기획, 디자인, 개발', '개발']
    rows += [f'2026/12/0{1 + i} 10:00:00,가상{i}@example.com,"{p}",좋아요 {i}' for i, p in enumerate(picks)]
    (tmp_path / 'g.csv').write_text('\n'.join(rows) + '\n', encoding='utf-8')
    qs, info = read_survey(tmp_path / 'g.csv')
    assert info['pii'] == ['이메일 주소']
    assert qs[0]['kind'] == 'multi' and qs[0]['counts'] == {'디자인': 3, '개발': 5, '기획': 2}


def test_plain_finds_words_above_the_audience_and_applies_plain_ones(tmp_path):
    from pptkit.html_plain import apply, find, report
    deck = _part_deck(tmp_path, '<h2 data-pptx="text" class="title" style="left:64px;top:70px;width:1152px">MVP를 만들고 구현을 마쳤습니다</h2>'
                      '<p data-pptx="text" style="left:64px;top:200px;width:900px">파싱이 핵심이었고, 첫 버전(PoC)도 했습니다</p>'
                      '<aside data-notes>구현은 [클릭] 2주 걸렸습니다. LTV도 봤습니다.</aside>')
    terms = {x['term'] for x in find(deck, 0)[0]}
    assert {'MVP', '구현', '파싱', 'LTV'} <= terms and 'PoC' not in terms  # PoC is explained where it first appears
    assert {x['term'] for x in find(deck, 1)[0]} >= {'MVP', '파싱'} and '구현' not in {x['term'] for x in find(deck, 1)[0]}
    out = report(deck, 0)
    tsv = deck.with_name(deck.stem + '.plain.tsv')
    assert 'MVP' in out and tsv.is_file()
    tsv.write_text('MVP\t첫 버전\tall\n구현\t만들기\tall\nLTV\t\tall\n', encoding='utf-8')
    before = deck.read_text(encoding='utf-8')
    done = apply(deck, tsv)
    after = deck.read_text(encoding='utf-8')
    assert '첫 버전을 만들고 만들기를 마쳤습니다' in after and '만들기는 [클릭] 2주' in after  # particles follow the new words
    assert re.findall(r'<[^>]+>', before) == re.findall(r'<[^>]+>', after) and 'LTV도' in after
    assert '3곳 바꿈' in done and deck.with_suffix('.html.bak').is_file()


def test_still_takes_every_motion_out(tmp_path):
    from pptkit.html_still import still
    deck = _part_deck(tmp_path, '<p data-pptx="text" data-anim="rise" data-step="1" style="left:64px;top:100px;width:600px">하나</p>'
                      '<p data-pptx="text" data-anim="fade" data-step="2" data-delay="300" data-emph="pulse" data-emph-step="3" '
                      'style="left:64px;top:200px;width:600px">둘</p><aside data-notes>[클릭] 하나를 보고 [클릭] 둘을 봅니다.</aside>')
    page = deck.read_text(encoding='utf-8').replace('<section class="slide strategy">', '<section class="slide strategy" data-transition="push" data-dir="left">', 1)
    deck.write_text(page, encoding='utf-8')
    html_deck.run(SimpleNamespace(html_action='build', input=str(deck), out=str(tmp_path / 'm.pptx'), template=None, force=False, no_motion=True))
    import zipfile
    xml = zipfile.ZipFile(tmp_path / 'm.pptx').read('ppt/slides/slide1.xml').decode('utf-8')
    assert '<p:timing' not in xml and '<p:transition' not in xml
    assert 'data-anim' in deck.read_text(encoding='utf-8')  # --no-motion leaves the HTML as it is
    out = still(deck)
    page = deck.read_text(encoding='utf-8')
    assert not re.search(r'data-(anim|step|delay|emph|transition|dir)=', page) and '[클릭]' not in page
    assert '하나를 보고 둘을 봅니다.' in page and '움직임 설정 9개' in out and '[클릭] 2개' in out


def test_diff_lines_up_versions_and_lists_what_changed(tmp_path):
    from pptkit.html_diff import diff
    def deck(name, slides):  # parts.html, then parts1.html
        return _part_deck(tmp_path, *slides)
    title = lambda t: f'<h2 data-pptx="text" class="title" style="left:64px;top:70px;width:1152px">{t}</h2>'
    text = lambda t, y=200: f'<p data-pptx="text" style="left:64px;top:{y}px;width:900px">{t}</p>'
    old = deck('v1.html', [title('가상 서비스 소개') + text('첫 버전을 만들었습니다') + '<aside data-notes>소개합니다.</aside>',
                           title('문제') + text('기록이 흩어져 있습니다') + text('3', 600),
                           title('뺄 장') + text('곧 사라집니다'),
                           title('마무리') + text('감사합니다')])
    new = deck('v2.html', [title('가상 서비스 소개') + text('첫 버전을 빠르게 만들었습니다') + '<aside data-notes>소개합니다.</aside>',
                           title('문제가 무엇인가') + text('기록이 여러 곳에 흩어져 있습니다') + text('2', 600),
                           title('새 장: 협업') + text('역할을 먼저 나눕니다'),
                           title('마무리') + text('감사합니다') + '<aside data-notes>질문 받겠습니다.</aside>'])
    md = diff(old, new)
    assert '4장 → 4장 · 바뀐 장 2 · 노트만 바뀐 장 1 · 새 장 1 · 뺀 장 1' in md
    assert '- S3 "새 장: 협업"' in md and '(이전 S3) "뺄 장"' in md
    assert '바꿈: "첫 버전을 만들었습니다" → "첫 버전을 빠르게 만들었습니다"' in md
    assert '제목: "문제" → "문제가 무엇인가"' in md and '"3"' not in md  # a page-number-like change is not a line
    assert '- S4 "마무리": 새로 씀' in md
    assert md.startswith('# 판 비교 · parts.html → parts1.html')
    out = diff(old, new, tmp_path / '수정내역.md')
    assert '수정내역.md' in out and (tmp_path / '수정내역.md').read_text(encoding='utf-8').startswith('# 판 비교')


def _with_comments(src, dst):
    """A copy of a deck with a classic comment on slide 1 and a Microsoft 365 thread (with a reply) on slide 2."""
    import zipfile
    P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
    A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
    M = 'http://schemas.microsoft.com/office/powerpoint/2018/8/main'
    R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    parts = {
        'ppt/commentAuthors.xml': f'<p:cmAuthorLst xmlns:p="{P}"><p:cmAuthor id="0" name="가상 검토자" initials="검" lastIdx="1" clrIdx="0"/></p:cmAuthorLst>',
        'ppt/comments/comment1.xml': f'<p:cmLst xmlns:p="{P}"><p:cm authorId="0" dt="2026-12-14T10:00:00.000" idx="1"><p:pos x="10" y="10"/><p:text>이 단어가 어려워요</p:text></p:cm></p:cmLst>',
        'ppt/authors.xml': f'<p188:authorLst xmlns:p188="{M}"><p188:author id="{{A1}}" name="가상 담당자" initials="담" userId="x" providerId="None"/></p188:authorLst>',
        'ppt/comments/modernComment_101_0.xml': (f'<p188:cmLst xmlns:p188="{M}" xmlns:a="{A}"><p188:cm id="{{C1}}" authorId="{{A1}}" created="2026-12-14T11:00:00.000">'
                                                 '<p188:replyLst><p188:reply id="{R1}" authorId="{A1}" created="2026-12-14T12:00:00.000"><p188:txBody><a:bodyPr/><a:p><a:r><a:t>반영했습니다</a:t></a:r></a:p></p188:txBody></p188:reply></p188:replyLst>'
                                                 '<p188:txBody><a:bodyPr/><a:p><a:r><a:t>숫자 출처를 적어 주세요</a:t></a:r></a:p></p188:txBody></p188:cm></p188:cmLst>'),
    }
    rels = {'ppt/_rels/presentation.xml.rels': [('http://schemas.openxmlformats.org/officeDocument/2006/relationships/commentAuthors', 'commentAuthors.xml'),
                                                 ('http://schemas.microsoft.com/office/2018/10/relationships/authors', 'authors.xml')],
            'ppt/slides/_rels/slide1.xml.rels': [('http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments', '../comments/comment1.xml')],
            'ppt/slides/_rels/slide2.xml.rels': [('http://schemas.microsoft.com/office/2018/10/relationships/comments', '../comments/modernComment_101_0.xml')]}
    types = {'/ppt/commentAuthors.xml': 'application/vnd.openxmlformats-officedocument.presentationml.commentAuthors+xml',
             '/ppt/comments/comment1.xml': 'application/vnd.openxmlformats-officedocument.presentationml.comments+xml',
             '/ppt/authors.xml': 'application/vnd.ms-powerpoint.authors+xml',
             '/ppt/comments/modernComment_101_0.xml': 'application/vnd.ms-powerpoint.comments+xml'}
    with zipfile.ZipFile(src) as z, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as w:
        for item in z.infolist():
            data = z.read(item.filename).decode('utf-8') if item.filename.endswith(('.xml', '.rels')) else z.read(item.filename)
            if item.filename in rels:
                for k, (kind, target) in enumerate(rels[item.filename]):
                    data = data.replace('</Relationships>', f'<Relationship Id="rIdC{k}" Type="{kind}" Target="{target}"/></Relationships>')
            if item.filename == '[Content_Types].xml':
                data = data.replace('</Types>', ''.join(f'<Override PartName="{n}" ContentType="{t}"/>' for n, t in types.items()) + '</Types>')
            w.writestr(item, data)
        for name, xml in parts.items():
            w.writestr(name, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + xml)


def test_comments_from_powerpoint_are_listed_and_stripped(tmp_path):
    from pptkit.pptx_comments import read, report, strip
    deck = _part_deck(tmp_path, '<h2 data-pptx="text" class="title" style="left:64px;top:70px;width:1152px">가상 표지</h2>',
                      '<h2 data-pptx="text" class="title" style="left:64px;top:70px;width:1152px">가상 숫자</h2>')
    html_deck._assemble(html_deck._measure(deck), tmp_path / 'a.pptx')
    _with_comments(tmp_path / 'a.pptx', tmp_path / '검토본.pptx')
    items = read(tmp_path / '검토본.pptx')
    assert [(c['slide'], c['title'], c['author'], c['text']) for c in items] == [
        (1, '가상 표지', '가상 검토자', '이 단어가 어려워요'), (2, '가상 숫자', '가상 담당자', '숫자 출처를 적어 주세요')]
    assert items[1]['replies'] == [('가상 담당자', '반영했습니다')]
    md = report(tmp_path / '검토본.pptx')
    assert '- [ ] S1 "가상 표지" (가상 검토자, 2026-12-14 10:00): 이 단어가 어려워요' in md and '답글 가상 담당자: 반영했습니다' in md
    out = strip(tmp_path / '검토본.pptx')
    clean = tmp_path / '검토본.메모없음.pptx'
    assert '메모 2개' in out and read(clean) == [] and len(Presentation(clean).slides) == 2
    import zipfile
    names = zipfile.ZipFile(clean).namelist()
    assert not any('comment' in n.lower() or n.endswith('authors.xml') for n in names)
    assert _schema_problems(clean) == []


def test_pack_gathers_what_goes_to_the_venue(tmp_path):
    from pptkit.html_pack import pack
    deck = _part_deck(tmp_path, '<h2 data-pptx="text" class="title" style="left:64px;top:70px;width:1152px">가상 강연</h2>'
                      '<p data-pptx="text" data-href="https://example.com" style="left:64px;top:200px;width:600px">링크</p>'
                      '<aside data-notes>(약 1분) 반갑습니다.</aside>',
                      '<h2 data-pptx="text" class="title" style="left:64px;top:70px;width:1152px">두 번째</h2>')
    out = pack(deck, tmp_path / '보낼것', minutes=10, pdf=False)
    folder = tmp_path / '보낼것'
    names = {p.name for p in folder.iterdir()}
    assert {'parts.pptx', '발표대본.md', '읽어보기.txt', '글꼴'} <= names and (tmp_path / '보낼것.zip').is_file()
    assert {'Pretendard-Regular.otf', 'OFL-Pretendard.txt'} <= {p.name for p in (folder / '글꼴').iterdir()}
    readme = (folder / '읽어보기.txt').read_text(encoding='utf-8-sig')
    assert '인터넷이 있어야 열리는 링크 1개' in readme and '노트가 없는 장: S2' in readme and '주어진 10분' in readme
    assert '\r\n' in (folder / '읽어보기.txt').read_bytes().decode('utf-8-sig')  # Notepad on Windows
    with pytest.raises(ValueError):
        pack(deck, tmp_path / '보낼것', pdf=False)
