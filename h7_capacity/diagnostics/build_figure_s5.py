"""Build Figure S5 from the country-deletion interval table (Python standard library).

Usage: python build_figure_s5.py country_deletion_menu_intervals.csv output [--native-export]
The optional PDF and PNG exports require LibreOffice Draw and Poppler's pdftoppm.
"""
import argparse
import csv
from fractions import Fraction
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

NS = {key: 'urn:oasis:names:tc:opendocument:xmlns:' + prefix + ':1.0'
      for key, prefix in [('office','office'),('draw','drawing'),('style','style'),
                          ('text','text'),('fo','xsl-fo-compatible'),('svg','svg-compatible'),
                          ('manifest','manifest'),('presentation','presentation')]}
for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)
def tag(key):
    prefix, name = key.split(':')
    return '{' + NS[prefix] + '}' + name
def node(name, attrs=None, parent=None):
    element = ET.Element(tag(name), {tag(k): str(v) for k,v in (attrs or {}).items()})
    if parent is not None:
        parent.append(element)
    return element
def xml(tree):
    return ET.tostring(tree, encoding='utf-8', xml_declaration=True)

PALETTE = {'Full':('#273F68','Full'), 'Band_0.5':('#137A79','Band 50'),
           'Band_0.25':('#66AF9D','Band 25'), 'Band_0.1':('#DF9754','Band 10'),
           'B':('#D6DCE3','B')}
AXIS='#263445'
W,H=182,105
LEFT,RIGHT = 36,179
def scene(path):
    with path.open(newline='', encoding='utf-8-sig') as handle:
        rows = [r for r in csv.DictReader(handle) if
                (r['family'],r['quota'],r['basis'],r['menu']) ==
                ('logistic','0.5','weighted','acquisition6')]
    countries=sorted({r['omitted_country'] for r in rows} - {'NONE'})
    assert len(countries)==11 and len(rows)==72
    items=[]
    def box(label,x,y,w,h,colour):
        items.append(('box',label,x,y,w,h,colour))
    def label(name,x,y,w,h,words,size=7.8,bold=False,align='left'):
        items.append(('text',name,x,y,w,h,words,size,bold,align))
    # All coordinates are millimetres. The first row is the estimate for the full set.
    for i,(policy,(colour,words)) in enumerate(PALETTE.items()):
        start=[36,62,92,122,152][i]
        box('Legend '+words,start,2.5,4.5,2.8,colour)
        label('Legend label '+words,start+6,1.3,22,5,words)
    label('Country label',1,9.6,35,5,'Country omitted',7.4,True)
    box('All-country row background',0.4,15.2,180,5.9,'#F0F3F6')
    for i,country in enumerate(['NONE']+countries):
        y=16.25 + i*5.9
        lab='All 11 countries' if country=='NONE' else country
        label('Row '+lab,1,y-0.6,35,5,lab,7.3,i==0)
        group=[r for r in rows if r['omitted_country']==country]
        assert {r['policy'] for r in group}==set(PALETTE)|{'Selected'}
        intervals=sorted((Fraction(r['lower_percent_exact']),
                          Fraction(16) if r['upper_unbounded']=='True' else Fraction(r['upper_percent_exact']),
                          r['policy']) for r in group if r['interval_exists']=='True')
        assert intervals[0][0]==0 and intervals[-1][1]==16 and intervals[-1][2]=='B'
        assert all(a[1]==b[0] for a,b in zip(intervals,intervals[1:]))
        for lo,hi,p in intervals:
            assert p in PALETTE and 0<=lo<hi<=16
            box(lab+' | '+PALETTE[p][1],LEFT+(RIGHT-LEFT)*float(lo)/16,y,
                (RIGHT-LEFT)*float(hi-lo)/16,3.75,PALETTE[p][0])
    box('Penalty axis',LEFT,87.9,RIGHT-LEFT,0.19,AXIS)
    for tick in range(0,17,2):
        x=LEFT+(RIGHT-LEFT)*tick/16
        box('Tick '+str(tick),x-0.08,87.9,0.16,1.25,AXIS)
        label('Tick label '+str(tick),x-4.5,89.8,9,4,str(tick),7.2,False,'center')
    label('Horizontal axis title',LEFT-3,96,RIGHT-LEFT+6,5,
          'Penalty on the weighted query share (%)',8,True,'center')
    return items

def odg(items,out):
    mime='application/vnd.oasis.opendocument.graphics'
    doc=node('office:document-content',{'office:version':'1.3'})
    auto=node('office:automatic-styles',parent=doc)
    def style(name,family):
        return node('style:style',{'style:name':name,'style:family':family},auto)
    colours=sorted({i[6] for i in items if i[0]=='box'})
    fills={colour:'fill'+str(k) for k,colour in enumerate(colours)}
    for c,s in fills.items():
        node('style:graphic-properties',{'draw:stroke':'none','draw:fill':'solid','draw:fill-color':c},style(s,'graphic'))
    node('style:graphic-properties',{'draw:stroke':'none','draw:fill':'none','fo:padding':'0mm','fo:padding-left':'0mm','fo:padding-right':'0mm','fo:padding-top':'0mm','fo:padding-bottom':'0mm','fo:wrap-option':'no-wrap',
         'draw:textarea-vertical-align':'middle','draw:auto-grow-height':'false','draw:auto-grow-width':'false'},style('frame','graphic'))
    paragraphs={}
    for i in items:
        if i[0]=='text':
            sz,bd,al=i[7:]
            if (sz,bd,al) in paragraphs: continue
            name='p'+str(len(paragraphs)); paragraphs[sz,bd,al]=name
            p=style(name,'paragraph')
            node('style:paragraph-properties',{'fo:text-align':'center' if al=='center' else 'start','fo:margin':'0mm'},p)
            node('style:text-properties',{'fo:font-family':'DejaVu Sans','fo:font-size':f'{sz}pt','fo:font-weight':'bold' if bd else 'normal','fo:color':AXIS},p)
    node('style:drawing-page-properties',{'draw:fill':'none'},style('dp1','drawing-page'))
    page=node('draw:page',{'draw:name':'Figure S5','draw:style-name':'dp1','draw:master-page-name':'Default'},
              node('office:drawing',parent=node('office:body',parent=doc)))
    for i in items:
        kind,name,x,y,w,h=i[:6]
        geo={k:f'{v:.7f}mm' for k,v in zip(['svg:x','svg:y','svg:width','svg:height'],[x,y,w,h])}
        geo['draw:name']=name
        if kind=='box':
            geo['draw:style-name']=fills[i[6]]; node('draw:rect',geo,page)
        else:
            geo['draw:style-name']='frame'
            box=node('draw:text-box',parent=node('draw:frame',geo,page))
            node('text:p',{'text:style-name':paragraphs[i[7:]]},box).text=i[6]
    styles=node('office:document-styles',{'office:version':'1.3'})
    node('office:styles',parent=styles)
    sa=node('office:automatic-styles',parent=styles)
    layout=node('style:page-layout',{'style:name':'PM0'},sa)
    node('style:page-layout-properties',{'fo:page-width':f'{W}mm','fo:page-height':f'{H}mm','fo:margin-top':'0mm','fo:margin-bottom':'0mm','fo:margin-left':'0mm','fo:margin-right':'0mm',
        'style:print-orientation':'landscape'},layout)
    mp=node('style:style',{'style:name':'Mdp1','style:family':'drawing-page'},sa)
    node('style:drawing-page-properties',{'draw:fill':'none'},mp)
    node('style:master-page',{'style:name':'Default','style:page-layout-name':'PM0','draw:style-name':'Mdp1'},node('office:master-styles',parent=styles))
    man=node('manifest:manifest',{'manifest:version':'1.3'})
    for name,typ in [('/',mime),('content.xml','text/xml'),('styles.xml','text/xml')]:
        node('manifest:file-entry',{'manifest:full-path':name,'manifest:media-type':typ},man)
    with ZipFile(out,'w') as z:
        z.writestr('mimetype',mime,compress_type=ZIP_STORED)
        for name,tree in [('content.xml',doc),('styles.xml',styles),('META-INF/manifest.xml',man)]:
            z.writestr(name,xml(tree),compress_type=ZIP_DEFLATED)
def svg(items,out):
    root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':f'0 0 {W} {H}',
                            'width':f'{W}mm','height':f'{H}mm'})
    for i in items:
        kind,name,x,y,w,h=i[:6]
        if kind=='box':
            e=ET.SubElement(root,'rect',{'x':str(x),'y':str(y),'width':str(w),'height':str(h),'fill':i[6]})
        else:
            val,sz,bd,al=i[6:]; fs=sz*25.4/72
            e=ET.SubElement(root,'text',{'x':str(x+w/2 if al=='center' else x),'y':str(y+h/2+fs*.34),
                        'font-family':'DejaVu Sans','font-size':str(fs),'font-weight':'bold' if bd else 'normal',
                        'text-anchor':'middle' if al=='center' else 'start','fill':AXIS})
            e.text=val
        ET.SubElement(e,'title').text=name
    out.write_bytes(xml(root))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input_csv',type=Path); ap.add_argument('output_dir',type=Path)
    ap.add_argument('--native-export',action='store_true')
    args=ap.parse_args(); args.output_dir.mkdir(parents=True,exist_ok=True)
    items=scene(args.input_csv); base=args.output_dir/'Figure_S5'
    odg(items,base.with_suffix('.odg')); svg(items,base.with_suffix('.svg'))
    if args.native_export:
        with TemporaryDirectory() as profile:
            subprocess.run(['soffice','-env:UserInstallation='+Path(profile).as_uri(),'--headless',
                 '--convert-to','pdf:draw_pdf_Export','--outdir',str(args.output_dir),str(base.with_suffix('.odg'))],check=True)
        subprocess.run(['pdftoppm','-r','300','-singlefile','-png',str(base.with_suffix('.pdf')),str(base)],check=True)
if __name__=='__main__':
    main()
