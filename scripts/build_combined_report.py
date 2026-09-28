"""Build the combined project report and normalize the UI report to A4 portrait."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
from copy import deepcopy
import re, textwrap
ROOT=Path(__file__).resolve().parents[1]; DOCS=ROOT/'docs'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'; R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'; WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'; A='http://schemas.openxmlformats.org/drawingml/2006/main'
for prefix,uri in [('w',W),('r',R),('wp',WP),('a',A),('pic','http://schemas.openxmlformats.org/drawingml/2006/picture')]: ET.register_namespace(prefix,uri)
def el(tag,attrs=None,text=None):
 e=ET.Element('{'+W+'}'+tag,{('{'+W+'}'+k):str(v) for k,v in (attrs or {}).items()}); e.text=text; return e
def sub(parent,tag,attrs=None,text=None):
 e=el(tag,attrs,text); parent.append(e); return e
def paragraph(text='',style='Normal',page=False,center=False):
 p=el('p'); pp=sub(p,'pPr'); sub(pp,'pStyle',{'val':style})
 if page: sub(pp,'pageBreakBefore')
 if center: sub(pp,'jc',{'val':'center'})
 run=sub(p,'r'); t=sub(run,'t',text=text); t.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); return p
def section():
 s=el('sectPr'); fr=sub(s,'footerReference',{'type':'default'}); fr.set('{'+R+'}id','footer'); sub(s,'pgSz',{'w':11906,'h':16838}); sub(s,'pgMar',{'top':850,'right':850,'bottom':850,'left':850,'header':360,'footer':360}); return s
def serialize(e): return ET.tostring(e,encoding='utf-8',xml_declaration=True)
ui_path=DOCS/'UI_Screenshots_With_Headings.docx'
with ZipFile(ui_path) as z: package={n:z.read(n) for n in z.namelist()}
ui=ET.fromstring(package['word/document.xml']); body=ui.find('{'+W+'}body')
for s in ui.findall('.//{'+W+'}sectPr'):
 size=s.find('{'+W+'}pgSz'); size.attrib.clear(); size.set('{'+W+'}w','11906'); size.set('{'+W+'}h','16838')
 margin=s.find('{'+W+'}pgMar')
 for k in ('top','right','bottom','left'): margin.set('{'+W+'}'+k,'850')
for inline in ui.findall('.//{'+WP+'}inline'):
 ext=inline.find('{'+WP+'}extent'); cx=int(ext.get('cx')); cy=int(ext.get('cy'))
 ratio=min(10206*635/cx,13200*635/cy,1)
 for node in [ext,*inline.findall('.//{'+A+'}ext')]: node.set('cx',str(int(cx*ratio))); node.set('cy',str(int(cy*ratio)))
package['word/document.xml']=serialize(ui)
ui_path=DOCS/'UI_Screenshots_Portrait.docx'
with ZipFile(ui_path,'w',ZIP_DEFLATED) as z:
 for n,data in package.items(): z.writestr(n,data)
# Shared readable styles for prose, headings and wrapped source code.
styles=el('styles')
for sid,size,bold,color in [('Normal',22,False,'25334A'),('Title',40,True,'243C85'),('Subtitle',28,False,'526480'),('Heading1',30,True,'243C85'),('Heading2',25,True,'243C85'),('Heading3',22,True,'334E72'),('Caption',18,False,'64748B'),('Code',16,False,'192C45')]:
 st=sub(styles,'style',{'type':'paragraph','styleId':sid}); sub(st,'name',{'val':sid}); pp=sub(st,'pPr')
 sub(pp,'spacing',{'after':0 if sid=='Code' else 130,'line':210 if sid=='Code' else 270,'lineRule':'auto'})
 if sid.startswith('Heading'): sub(pp,'keepNext'); sub(pp,'outlineLvl',{'val':int(sid[-1])-1})
 if sid=='Code': sub(pp,'shd',{'fill':'F2F5FA'}); sub(pp,'widowControl',{'val':0})
 rp=sub(st,'rPr'); sub(rp,'rFonts',{'ascii':'Consolas' if sid=='Code' else 'Calibri','hAnsi':'Consolas' if sid=='Code' else 'Calibri'}); sub(rp,'sz',{'val':size}); sub(rp,'color',{'val':color})
 if bold: sub(rp,'b')
document=el('document'); out=sub(document,'body')
chapters=['PROJECT SMART CAMPUS PARKING MANAGEMENT SYSTEM','UI DESIGN','FRONTEND CODE','BACKEND CODE DJANGO','SMART CAMPUS PARKING MANAGEMENT SYSTEM - BUG FIX REPORT','CODE GUIDE','COMPLETE TESTING REPORT','COMPLETE PROJECT DOCUMENTATION']
out.append(paragraph('SMART CAMPUS PARKING MANAGEMENT SYSTEM','Title',center=True)); out.append(paragraph('COMPLETE PROJECT REPORT','Subtitle',center=True)); out.append(paragraph('UI Design • Frontend Code • Django Backend • Reports • Documentation',center=True)); out.append(paragraph('All pages: A4 portrait | Prepared: 26 September 2026',center=True))
out.append(paragraph('TABLE OF CONTENTS','Heading1',page=True))
table=sub(out,'tbl'); pr=sub(table,'tblPr'); sub(pr,'tblW',{'w':10206,'type':'dxa'}); borders=sub(pr,'tblBorders')
for side in ['top','left','bottom','right','insideH','insideV']: sub(borders,side,{'val':'single','sz':6,'color':'CBD5E1'})
grid=sub(table,'tblGrid'); sub(grid,'gridCol',{'w':700}); sub(grid,'gridCol',{'w':9506})
for i,title in enumerate(chapters,1):
 row=sub(table,'tr')
 for value,width in [(str(i),700),(title,9506)]:
  cell=sub(row,'tc'); cp=sub(cell,'tcPr'); sub(cp,'tcW',{'w':width,'type':'dxa'}); p=paragraph(''); link=sub(p,'hyperlink',{'anchor':f'chapter{i}'}); r=sub(link,'r'); rp=sub(r,'rPr'); sub(rp,'color',{'val':'243C85'}); sub(r,'t',text=value); cell.append(p)
out.append(paragraph('Click a section title to jump to it. Word Navigation Pane also lists sections and individual screenshots.','Caption'))
def chapter(i):
 p=paragraph(chapters[i-1],'Heading1',page=True); start=el('bookmarkStart',{'id':i,'name':f'chapter{i}'}); end=el('bookmarkEnd',{'id':i}); p.insert(1,start); p.append(end); out.append(p)
chapter(1)
for title,text in [('Project Overview','A Django-based campus parking management system for vehicle owners, security staff and administrators. It supports vehicle registration, parking availability, reservations, booking slips, entry/exit tracking, penalties and reporting.'),('Technology Stack','Frontend: Django templates, HTML, CSS, Bootstrap and JavaScript. Backend: Python and Django. Database: SQLite. PDF booking slips: ReportLab.'),('User Roles','Vehicle owners manage their vehicles and bookings. Security staff assist customers, create reservations and record gate movements. Administrators manage parking spaces, users and reports.'),('Report Organization','The following chapters contain the UI screenshots, application source code, bug fix report, code guide, testing report and complete documentation. Source code is reproduced as text and visually wrapped to fit portrait pages.'),('Scope','Third-party Bootstrap distribution files, virtual-environment libraries, cache files and database contents are not reproduced as source listings. Application templates, CSS, JavaScript, SVG assets, Python modules, migrations and verification scripts are included.')]: out.append(paragraph(title,'Heading2')); out.append(paragraph(text))
chapter(2)
out.append(paragraph('35 screenshots from .artifacts/ui, grouped by screen. Desktop, tablet and mobile images keep their original proportions. Each screenshot starts on a new portrait page.'))
started=False; images=0
for p in body:
 style=p.find('./{'+W+'}pPr/{'+W+'}pStyle')
 text=''.join(p.itertext())
 if style is not None and style.get('{'+W+'}val')=='Heading1' and re.match(r'\d{2}\. ',text):
  started=True; clone=deepcopy(p); props=clone.find('{'+W+'}pPr'); props.find('{'+W+'}pStyle').set('{'+W+'}val','Heading2'); sub(props,'pageBreakBefore'); out.append(clone)
 elif started and p.find('.//{'+W+'}drawing') is not None: out.append(deepcopy(p)); images+=1
 elif started and style is not None and style.get('{'+W+'}val')=='Caption': out.append(deepcopy(p))
assert images==35
frontend=sorted([*ROOT.glob('templates/**/*.html'),*ROOT.glob('templates/**/*.txt'),*ROOT.glob('static/css/*.css'),*ROOT.glob('static/js/*.js'),*ROOT.glob('static/img/*.svg')])
backend=[ROOT/'manage.py',*sorted(ROOT.glob('parking_project/*.py')),*sorted(ROOT.glob('parking/**/*.py')),*[ROOT/'scripts'/n for n in ['run_checks.py','verify_source.py','verify_booking_ui.py','verify_ui.py']],ROOT/'requirements.txt',ROOT/'requirements-dev.txt']
def listings(paths):
 for p in paths:
  out.append(paragraph(p.relative_to(ROOT).as_posix(),'Heading2',page=True))
  code=p.read_text(encoding='utf-8-sig')
  if not code.strip(): out.append(paragraph('(Empty package initialization file.)','Caption')); continue
  for line in code.splitlines():
   parts=textwrap.wrap(line.expandtabs(4),width=96,replace_whitespace=False,drop_whitespace=False,break_long_words=True,break_on_hyphens=False) or ['']
   for part in parts: out.append(paragraph(part,'Code'))
chapter(3); out.append(paragraph(f'{len(frontend)} application frontend files. Long lines are wrapped for the page; this does not change the project files.')); listings(frontend)
chapter(4); out.append(paragraph(f'{len(backend)} backend, migration, verification and dependency files.')); listings(backend)
def report(path):
 lines=path.read_text(encoding='utf-8-sig').splitlines(); buffer=[]
 def flush():
  if buffer: out.append(paragraph(' '.join(buffer))); buffer.clear()
 for idx,line in enumerate(lines):
  value=line.strip()
  if idx==0: continue
  if not value: flush(); continue
  if re.fullmatch(r'[=\-_]{3,}',value): flush(); continue
  if value.startswith('## '): flush(); out.append(paragraph(value[3:],'Heading2')); continue
  if value.startswith('### '): flush(); out.append(paragraph(value[4:],'Heading3')); continue
  if (re.match(r'^\d+\.[ ]+[A-Za-z]',value) and len(value)<100) or (value.endswith(':') and len(value)<95): flush(); out.append(paragraph(value,'Heading2')); continue
  if value.startswith(('- ','* ')): flush(); out.append(paragraph(value)); continue
  buffer.append(value)
 flush()
for i,name in [(5,'BUG_FIX_REPORT.txt'),(6,'CODE_GUIDE.txt'),(7,'TESTING_REPORT.txt'),(8,'PROJECT_DOCUMENTATION.md')]: chapter(i); report(DOCS/name)
out.append(section())
package['word/document.xml']=serialize(document); package['word/styles.xml']=serialize(styles)
# Embedded screenshots and their relationships are retained unchanged.
path=DOCS/'Smart_Campus_Parking_Complete_Project_Report.docx'
with ZipFile(path,'w',ZIP_DEFLATED) as z:
 for n,data in package.items(): z.writestr(n,data)
for target in [ui_path,path]:
 with ZipFile(target) as z:
  assert z.testzip() is None
  for n in z.namelist():
   if n.endswith(('.xml','.rels')): ET.fromstring(z.read(n))
  doc=ET.fromstring(z.read('word/document.xml'))
  for pg in doc.findall('.//{'+W+'}pgSz'): assert pg.get('{'+W+'}w')=='11906' and pg.get('{'+W+'}h')=='16838' and pg.get('{'+W+'}orient') is None
  assert len(doc.findall('.//{'+WP+'}inline'))==35
  assert len([n for n in z.namelist() if n.startswith('word/media/')])==35
print(f'Created: {path}\nUpdated UI-only document to A4 portrait.\nValidated 8 chapters, 35 images, {len(frontend)} frontend files and {len(backend)} backend files.\nCombined size: {path.stat().st_size:,} bytes.')
