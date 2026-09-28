from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as E
from copy import deepcopy
import re,json
ROOT=Path(__file__).resolve().parents[1]
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'; WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'; A='http://schemas.openxmlformats.org/drawingml/2006/main'
for pre,uri in [('w',W),('wp',WP),('a',A),('r','http://schemas.openxmlformats.org/officeDocument/2006/relationships')]: E.register_namespace(pre,uri)
def q(n): return '{'+W+'}'+n
def add(p,t,a=None,text=None):
 n=E.SubElement(p,q(t),{q(k):str(v) for k,v in (a or {}).items()}); n.text=text; return n
def para(t='',s='Normal',page=False):
 p=E.Element(q('p')); pp=add(p,'pPr'); add(pp,'pStyle',{'val':s})
 if page: add(pp,'pageBreakBefore')
 r=add(p,'r'); n=add(r,'t',text=t); n.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); return p
def txt(p): return ''.join(n.text or '' for n in p.iter(q('t')))
def xml(n): return E.tostring(n,encoding='utf-8',xml_declaration=True)
with ZipFile(ROOT/'docs/Smart_Campus_Parking_Complete_Project_Report.docx') as z: pkg={n:z.read(n) for n in z.namelist()}
old=E.fromstring(pkg['word/document.xml']).find(q('body')); ps=old.findall(q('p'))
doc=E.Element(q('document')); body=add(doc,'body')
for t,s in [('SMART CAMPUS PARKING MANAGEMENT SYSTEM','Title'),('COMPLETE PROJECT REPORT','Subtitle'),('UI Design | Frontend | Django Backend | Reports | Documentation','Subtitle'),('Compact edition - 26 September 2026','Subtitle')]: body.append(para(t,s))
body.append(para('TABLE OF CONTENTS','TOCTitle',True)); body.append(para('TOC_PLACEHOLDER'))
def chapter(n,t): body.append(para(f'{n}. {t}','Heading1',True))
chapter(1,'PROJECT OVERVIEW')
for i in range(33,43):
 t=txt(ps[i])
 if t.startswith('The following chapters'): t='The report contains UI screenshots, complete first-party frontend and backend source listings, bug fixes, the code guide, testing results and project documentation.'
 if t.startswith('Third-party Bootstrap'): t='Application code is reproduced from local project files. Third-party Bootstrap distributions are referenced by path instead of reproducing library internals. Virtual environments, caches and database contents are excluded.'
 if t.strip(): body.append(para(t,'Heading2' if i%2 else 'Normal'))
def picture(p,h=4):
 p=deepcopy(p); pp=p.find(q('pPr'))
 if pp is not None: p.remove(pp)
 pp=E.Element(q('pPr')); add(pp,'jc',{'val':'center'}); add(pp,'spacing',{'before':0,'after':70}); p.insert(0,pp)
 for dr in p.findall('.//{'+WP+'}inline')+p.findall('.//{'+WP+'}anchor'):
  ex=dr.find('{'+WP+'}extent')
  if ex is None: continue
  x,y=int(ex.get('cx')),int(ex.get('cy')); scale=min(6.9*914400/x,h*914400/y,1)
  for n in [ex,*dr.findall('.//{'+A+'}ext')]: n.set('cx',str(round(x*scale))); n.set('cy',str(round(y*scale)))
 for anchor in p.findall('.//{'+WP+'}anchor'):
  anchor.tag='{'+WP+'}inline'; anchor.attrib.clear()
  for child in list(anchor):
   if child.tag not in ['{'+WP+'}'+n for n in ['extent','effectExtent','docPr','cNvGraphicFramePr']]+['{'+A+'}graphic']: anchor.remove(child)
 return p
chapter(2,'UI DESIGN'); body.append(para('All 35 original desktop, tablet and mobile screenshots are retained.'))
for i in range(84,223):
 p=ps[i]; t=txt(p).strip()
 if re.match(r'^\d{2}\. ',t): body.append(para(t.replace(' ? ',' - '),'Heading2'))
 elif p.find('.//'+q('drawing')) is not None: body.append(picture(p))
front=sorted([*ROOT.glob('templates/**/*.html'),*ROOT.glob('templates/**/*.txt'),*ROOT.glob('static/css/*.css'),*ROOT.glob('static/js/*.js'),*ROOT.glob('static/img/*.svg')])
back=[ROOT/'manage.py',*sorted(ROOT.glob('parking_project/*.py')),*sorted(ROOT.glob('parking/**/*.py')),*[ROOT/'scripts'/n for n in ['run_checks.py','verify_source.py','verify_booking_ui.py','verify_ui.py']],ROOT/'requirements.txt',ROOT/'requirements-dev.txt']
inv=[]
def listings(paths):
 for path in paths:
  name=path.relative_to(ROOT).as_posix(); body.append(para(name,'Heading2')); lines=[l.expandtabs(4) for l in path.read_text(encoding='utf-8-sig').splitlines() if l.strip()]; inv.append({'file':name,'nonblank_lines':len(lines)})
  for line in lines: body.append(para(line,'Code'))
  if not lines: body.append(para('(Empty package initialization file.)','Caption'))
chapter(3,'FRONTEND CODE'); body.append(para('Complete first-party source. Blank source lines are omitted for print; indentation and nonblank lines are retained. Long lines wrap visually.'))
body.append(para('Frontend folder structure','Heading2')); body.append(picture(ps[268],3))
body.append(para('Third-party library reference','Heading2'))
for p in sorted(ROOT.glob('static/**/bootstrap*')):
 if p.is_file(): body.append(para(p.relative_to(ROOT).as_posix(),'Caption'))
body.append(para('Bootstrap library internals are omitted from this printed report. Original library files remain in the project.')); listings(front)
chapter(4,'DJANGO BACKEND CODE'); body.append(para('Complete application modules, migrations, verification scripts and dependency files. Blank source lines are omitted for print.'))
body.append(para('Backend folder structure','Heading2')); body.append(picture(ps[25069],3)); listings(back)
doc_headings={line.lstrip('#').strip() for line in (ROOT/'docs/PROJECT_DOCUMENTATION.md').read_text(encoding='utf-8-sig').splitlines() if line.startswith('## ')}
markers={27057:(5,'BUG FIX REPORT'),27167:(6,'CODE GUIDE'),27341:(7,'COMPLETE TESTING REPORT'),27524:(8,'COMPLETE PROJECT DOCUMENTATION')}
for i in range(27057,len(ps)):
 if i in markers: chapter(*markers[i]); continue
 p=ps[i]; t=txt(p).strip().replace('\ufffd','-')
 if not t or re.fullmatch(r'[=\-_]{3,}',t): continue
 st=p.find('./'+q('pPr')+'/'+q('pStyle')); st=st.get(q('val')) if st is not None else ''
 heading=st.startswith('Heading') or (len(t)<110 and re.match(r'^(\d+\.\s+[A-Za-z]|B\d{2}\s+-)',t)) or (len(t)<90 and t.isupper() and re.search('[A-Z]{3}',t))
 if i>27524: heading=t in doc_headings
 body.append(para(t,('Heading3' if st=='Heading3' else 'Heading2') if heading else ('Code' if st=='HTMLPreformatted' else 'Normal')))
 if i==27335: body.append(deepcopy(old.findall(q('tbl'))[1]))
sect=E.Element(q('sectPr')); add(sect,'pgSz',{'w':11906,'h':16838}); add(sect,'pgMar',{'top':720,'right':720,'bottom':720,'left':720,'header':300,'footer':300}); body.append(sect)
styles=E.Element(q('styles'))
for sid,size,bold in [('Normal',21,False),('Title',40,True),('Subtitle',24,False),('TOCTitle',30,True),('Heading1',30,True),('Heading2',23,True),('Heading3',22,True),('Code',16,False),('Caption',18,False)]:
 s=add(styles,'style',{'type':'paragraph','styleId':sid}); add(s,'name',{'val':sid})
 if sid=='Normal': s.set(q('default'),'1')
 pp=add(s,'pPr'); add(pp,'spacing',{'before':400 if sid in ['Title','Subtitle'] else (100 if sid=='Heading2' else 0),'after':250 if sid in ['Title','Subtitle'] else (0 if sid=='Code' else 60),'line':180 if sid=='Code' else 240,'lineRule':'exact' if sid=='Code' else 'auto'})
 if sid.startswith('Heading'): add(pp,'keepNext'); add(pp,'keepLines'); add(pp,'outlineLvl',{'val':int(sid[-1])-1})
 if sid=='Code': add(pp,'widowControl',{'val':0})
 if sid in ['Title','Subtitle']: add(pp,'jc',{'val':'center'})
 rp=add(s,'rPr'); add(rp,'rFonts',{'ascii':'Consolas' if sid=='Code' else 'Calibri','hAnsi':'Consolas' if sid=='Code' else 'Calibri'}); add(rp,'sz',{'val':size}); add(rp,'szCs',{'val':size}); add(rp,'color',{'val':'000000'})
 if bold: add(rp,'b')
pkg['word/document.xml']=xml(doc); pkg['word/styles.xml']=xml(styles)
for name,data in list(pkg.items()):
 if name.startswith('word/') and name.endswith('.xml'):
  root=E.fromstring(data)
  for node in root.iter():
   for key in list(node.attrib):
    if key.startswith('{http://schemas.openxmlformats.org/markup-compatibility/2006}'): del node.attrib[key]
  for n in root.findall('.//'+q('color')): n.attrib.clear(); n.set(q('val'),'000000')
  pkg[name]=xml(root)
out=ROOT/'docs/Smart_Campus_Parking_Compact_Report.docx'
with ZipFile(out,'w',ZIP_DEFLATED) as z:
 for name,data in pkg.items(): z.writestr(name,data)
audit=ROOT/'.artifacts/compact_report'; audit.mkdir(parents=True,exist_ok=True); (audit/'source_inventory.json').write_text(json.dumps(inv,indent=2))
print(f'Created {out}; {len(front)} frontend files; {len(back)} backend files; {len(doc.findall(".//"+q("drawing")))} images')
