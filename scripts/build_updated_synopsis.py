from pathlib import Path
import sys,json,re
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'.artifacts/compact_report/tools'))
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START,WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from zipfile import ZipFile
from lxml import etree as E
from PIL import Image
ASSET=ROOT/'project_diagrams/synopsis_assets'; OUT=ROOT/'project_diagrams/Synopsis-MCA_Updated.docx'
with ZipFile(ROOT/'project_diagrams/Synopsis-MCA 1.docx') as z:
 body=E.fromstring(z.read('word/document.xml')).find(qn('w:body')); original=[''.join(p.itertext()) for p in []]
 original=[''.join(p.xpath('.//w:t/text()',namespaces={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'})) for p in body]
doc=Document()
def setup(s,landscape=False):
 landscape=False
 s.orientation=WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
 s.page_width=Inches(11.69 if landscape else 8.27); s.page_height=Inches(8.27 if landscape else 11.69)
 s.top_margin=s.bottom_margin=Inches(.6); s.left_margin=s.right_margin=Inches(.65); s.header_distance=s.footer_distance=Inches(.25)
setup(doc.sections[0])
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption','List Bullet','List Number']:
 s=doc.styles[name]; s.font.name='Calibri'; s.font.color.rgb=RGBColor(0,0,0)
 s.font.size=Pt({'Title':26,'Subtitle':14,'Heading 1':20,'Heading 2':14,'Heading 3':12,'Caption':10}.get(name,11))
 s.paragraph_format.space_before=Pt(10 if name.startswith('Heading') else 0); s.paragraph_format.space_after=Pt(5 if name.startswith('Heading') else 4); s.paragraph_format.line_spacing=1.08
 if name.startswith('Heading'): s.font.bold=True; s.paragraph_format.keep_with_next=True
for name in ['TOC 1','TOC 2','TOC 3']:
 if name not in doc.styles: doc.styles.add_style(name,1)
 s=doc.styles[name]; s.font.name='Calibri'; s.font.size=Pt(10); s.font.color.rgb=RGBColor(0,0,0); s.paragraph_format.space_after=Pt(1)
footer=doc.sections[0].footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Page '); field=OxmlElement('w:fldSimple'); field.set(qn('w:instr'),'PAGE'); footer._p.append(field)
for r in footer.runs: r.font.name='Calibri'; r.font.size=Pt(9)
def p(text,style=None):
 text=text.replace('\uf0fc','').replace('\ufffd','-').strip()
 return doc.add_paragraph(text,style)
def head(text,level=1,page=False):
 h=doc.add_heading(text,level); h.paragraph_format.page_break_before=page; return h
for text,style in [('SMART CAMPUS PARKING\nMANAGEMENT SYSTEM','Title'),('MCA PROJECT SYNOPSIS','Subtitle'),('System analysis, diagrams and database design','Subtitle')]:
 x=p(text,style); x.alignment=WD_ALIGN_PARAGRAPH.CENTER; x.paragraph_format.space_before=Pt(36)
p('Updated from the local project implementation','Subtitle').alignment=WD_ALIGN_PARAGRAPH.CENTER
x=p('TABLE OF CONTENTS','Title'); x.paragraph_format.page_break_before=True
p('TOC_PLACEHOLDER')
chapters={13:'1. PROJECT TITLE',84:'2. PROBLEM STATEMENT',99:'3. EXISTING SYSTEM',125:'4. PROPOSED SYSTEM',173:'5. TOOLS AND TECHNOLOGIES',204:'6. HARDWARE AND SOFTWARE REQUIREMENTS',227:'7. SYSTEM ANALYSIS'}
subheads={25:'1.1 Introduction to the Project',30:'1.2 Purpose of the Project',33:'1.3 Objectives of the Project',52:'1.4 Project Category',104:'3.1 Limitations of the Existing System',130:'4.1 Features of the Proposed System',146:'4.2 Advantages of the Proposed System',177:'5.1 Frontend Technologies',183:'5.2 Backend Technologies',188:'5.3 Database',191:'5.4 Development Tools',207:'6.1 Hardware Requirements',214:'6.2 Software Requirements',232:'7.1 Requirement Analysis',246:'7.2 Functional Requirements'}
replacement={
128:'The proposed web application uses Python, Django and SQLite. It manages accounts, vehicles, parking zones, reservations, gate records and reports through role-specific pages.',
139:'Late-exit Penalties: Checkout automatically creates a pending penalty when a vehicle leaves after its booked end time. Other penalty records can be managed through Django administration.',
144:'User Feedback: Booking confirmations, validation errors and status messages appear in the portal. Password-reset email is available through the configured Django email backend.',
181:'JavaScript: Plain browser JavaScript handles validation and interactive booking controls. The Fetch API loads availability asynchronously.',
189:'SQLite: The current project uses the local db.sqlite3 relational database through the Django ORM.',
190:'Database settings use django.db.backends.sqlite3. Schema migrations define the tables and relationships. MySQL or PostgreSQL would require a separate configuration and validation exercise.',
194:'Development and verification tools: Django management commands, browser developer tools, Playwright browser checks and Python source checks.',
198:'django-unfold: Styles the Django administration interface.',
199:'Playwright: Automates browser workflow checks during development.',
200:'ReportLab: Generates booking slips and administrator summary PDFs. Local SVG assets provide interface icons.',
212:'Internet connection: Required to install dependencies and for configured external services; local portal operation uses the locally stored assets.',
216:'Programming language: Python compatible with the installed Django version and project dependencies.',
217:'Framework: Django, constrained by requirements.txt to >=5.2 and <7. Install a mutually compatible Python/Django combination.',
218:'Database: SQLite, included with the Python environment.',
219:'Web server: Django development server for local work. Production hosting requires a separately configured WSGI or ASGI server.',
222:'Database tools: SQLite tooling and Django ORM/management commands.',
224:'Local setup uses the Python virtual environment, Django migrations and db.sqlite3. XAMPP and MySQL are not required for the current implementation.',
251:'Review vehicle approval flags through Django administration.',
260:'Apply automatic late-exit penalties during checkout; review other penalty records through administration.',
270:'Recover a forgotten password through the token-based reset workflow.',
271:'View booking confirmations, PDF slips and portal status messages.',
275:'Password recovery through the configured email backend.',
276:'Role and contact data stored in the user profile; managed through authorized administration.',
}
bullets=set(range(38,43))|set(range(58,64))|set(range(88,96))|set(range(106,116))|set(range(132,146))|set(range(148,159))|set(range(178,183))|set(range(208,213))|set(range(215,223))|set(range(236,244))|set(range(249,256))|set(range(257,263))|set(range(265,272))|set(range(273,278))
minor={37,197,234,248,256,264,272}
for i in range(13,292):
 t=original[i].strip()
 if not t: continue
 if i in chapters:
  head(chapters[i],1,True)
  if i==13: p('Smart Campus Parking Management System','Subtitle')
  continue
 if i in subheads: head(subheads[i],2); continue
 t=replacement.get(i,t)
 t=t.replace('Python Django and MySQL','Python Django and SQLite').replace('dayto-day','day-to-day').replace('rolebased','role-based')
 if i in minor: head(t.rstrip(':'),3)
 else: p(t,'List Bullet' if i in bullets else None)
head('7.3 Non-functional Requirements',2)
for t in ['Usability: Responsive pages for desktop and mobile screens, clear form validation and role-specific navigation.','Integrity: Ownership checks, booking conflict validation, transactional updates and database keys protect records.','Maintainability: Django models, views, forms and services separate data, request handling and business rules.','Operational scope: The current project is a local implementation. Production security, load testing, live SMTP and physical gate integration require separate validation.']: p(t,'List Bullet')
# Portrait explanation followed by landscape figures for legible diagram labels.
head('8. SYSTEM DESIGN',1,True); head('8.1 Data Flow Diagrams',2)
p('The diagrams below cover Level 0, Level 1 and Level 2. Level 2 expands all six Level 1 processes: accounts, vehicles, reservations, gate operations, administration and reporting. The diagrams describe the current implementation.')
p('Notation: rectangles represent external entities; rounded rectangles represent processes; double-line rectangles represent data stores; labelled arrows represent data. Repeated entity/store symbols identify the same logical entity.')
def table(headers,rows,widths=None):
 t=doc.add_table(rows=1, cols=len(headers)); t.style='Table Grid'; t.autofit=False
 for c,h in zip(t.rows[0].cells,headers): c.text=h
 pr=t.rows[0]._tr.get_or_add_trPr(); repeat=OxmlElement('w:tblHeader'); pr.append(repeat)
 for vals in rows:
  cells=t.add_row().cells
  for c,value in zip(cells,vals): c.text=str(value)
 for row in t.rows:
  trpr=row._tr.get_or_add_trPr(); trpr.append(OxmlElement('w:cantSplit'))
  for j,c in enumerate(row.cells):
   if widths: c.width=Inches(widths[j])
   for pp in c.paragraphs:
    pp.paragraph_format.space_after=Pt(3); pp.paragraph_format.space_before=Pt(2); pp.paragraph_format.line_spacing=1.0
    for r in pp.runs: r.font.name='Calibri'; r.font.size=Pt(9); r.font.color.rgb=RGBColor(0,0,0)
 for c in t.rows[0].cells:
  for pp in c.paragraphs: pp.paragraph_format.keep_with_next=True
  for r in c.paragraphs[0].runs: r.bold=True
 return t
table(['Store','Physical tables'],[['D1','auth_user; parking_profile'],['D2','parking_vehicle'],['D3','parking_parkingzone; parking_parkingslot'],['D4','parking_booking'],['D5','parking_entryexitlog'],['D6','parking_penalty'],['D7','parking_notice']],[.7,6.2])
p('Django permission, session, administration and migration tables support the framework. They are documented in Section 9 but do not appear as separate business stores in the DFDs.')
def orient(land): setup(doc.add_section(WD_SECTION_START.NEW_PAGE),land)
orient(True)
def figure(title,stem,caption,level=3,first=False):
 head(title,level,not first)
 path=ASSET/(stem+'.png')
 with Image.open(path) as im: width,height=im.size
 maxw,maxh=6.85,8.8
 scale=min(maxw/width,maxh/height)
 pp=doc.add_paragraph(); pp.alignment=WD_ALIGN_PARAGRAPH.CENTER; pp.paragraph_format.space_after=Pt(2)
 pp.add_run().add_picture(str(path),width=Inches(width*scale),height=Inches(height*scale))
 cp=p(caption,'Caption'); cp.alignment=WD_ALIGN_PARAGRAPH.CENTER
figs=[('8.1.1 DFD Level 0 - Context','01_DFD_Level_0','Figure 8.1. Whole-system boundary and external actors.'),('8.1.2 DFD Level 1 - Main Processes','02_DFD_Level_1','Figure 8.2. Six business processes and their data-store access.'),('8.1.3 DFD Level 2 - Account Management','03_DFD_Level_2_Accounts','Figure 8.3. Decomposition of process 1.0, including password recovery.'),('8.1.4 DFD Level 2 - Vehicle Management','04_DFD_Level_2_Vehicles','Figure 8.4. Decomposition of process 2.0: listing, registration and approval.'),('8.1.5 DFD Level 2 - Reservation Management','05_DFD_Level_2_Bookings','Figure 8.5. Decomposition of process 3.0. Staff vehicle creation and booking are atomic.'),('8.1.6 DFD Level 2 - Gate Management','06_DFD_Level_2_Gate','Figure 8.6. Decomposition of process 4.0. Checkout updates logs, booking and slot state.'),('8.1.7 DFD Level 2 - Campus Administration','07_DFD_Level_2_Admin','Figure 8.7. Decomposition of process 5.0. Notices are managed through Django administration.'),('8.1.8 DFD Level 2 - Reporting','08_DFD_Level_2_Reports','Figure 8.8. Decomposition of process 6.0. Global reports and summary PDFs are admin-only.'),('8.2 ER Diagram','09_ER_Diagram','Figure 8.9. Nine core entities and all eleven application foreign-key relationships.'),('8.3.1 UML Use Case Diagram','10_UML_Use_Case','Figure 8.10. Principal user interactions grouped by role.'),('8.3.2 UML Class Diagram','11_UML_Class','Figure 8.11. Domain classes and selected associations; the ER dictionary lists every relationship.'),('8.3.3 UML Sequence Diagram - Booking','12_UML_Sequence','Figure 8.12. Availability lookup and a validated booking transaction.')]
for i,(title,stem,cap) in enumerate(figs):
 if i==9: head('8.3 UML Diagrams',2,True)
 figure(title,stem,cap,2 if i==8 else 3,first=i in [0,9])
orient(False)
head('9. DATABASE DESIGN',1)
p('The current system uses SQLite through the Django ORM. The following dictionary was generated from model metadata and checked against the local schema. It lists structure only; no user records or passwords are included.')
p('PK = primary key; FK = foreign key; UQ = unique. NULL describes database nullability; blank input is a separate form/model option. Types shown are Django field types. CASCADE, SET_NULL and PROTECT are Django ORM deletion policies.')
schema=json.loads((ASSET/'schema.json').read_text()); byname={t['table']:t for t in schema}
core=['auth_user','parking_profile','parking_vehicle','parking_parkingzone','parking_parkingslot','parking_booking','parking_entryexitlog','parking_penalty','parking_notice']
head('9.1 Application Table Overview',2)
table(['Table','Purpose'],[[n,desc] for n,desc in zip(core,['Authentication and identity','Role and contact extension','Registered vehicles and approval','Campus parking zones','Numbered spaces within zones','Dated parking reservations','Physical vehicle arrivals and departures','Penalty records and settlement state','Active announcements'])],[2.65,4.25])
head('9.2 Core Table Structures',2)
def dict_table(t,number):
 head(f'{number} {t["table"]}',3)
 rows=[]
 for f in t['fields']:
  detail=('References: '+f['reference']+'\n' if f['reference'] else '')+f['notes']
  rows.append([f['column'],f['type'],f['keys'],f['nullable'],detail or '-'])
 table(['Column','Django type','Key','NULL','Reference / constraints'],rows,[1.3,1.25,.5,.6,3.25])
 for group in t['unique']: p('Composite UNIQUE: ('+', '.join(group)+').','Caption')
for i,name in enumerate(core,1): dict_table(byname[name],f'9.2.{i}')
head('9.3 Relationships and Integrity Rules',2)
rows=[]
for name in core:
 for f in byname[name]['fields']:
  if f['reference']:
   multiplicity='0..1 : 1' if 'UQ' in f['keys'] else ('0..N : 0..1' if f['nullable']=='Yes' else '0..N : 1')
   rows.append([name+'.'+f['column'],f['reference'],multiplicity])
table(['Child foreign key','Referenced primary key','Child : parent'],rows,[3.1,2.7,1.1])
for t in ['Profile.user is one-to-one. Database uniqueness allows at most one profile per user; application signals create the profile.','A slot number is unique within its zone. total_slots is a computed property, not a stored database column.','Booking.slot uses PROTECT. Optional booking, guard and penalty links use SET_NULL. Other application relationships use CASCADE.','Vehicle ownership, approval, time-window overlap and customer overlap are enforced by application logic; they are not independent UNIQUE constraints.','Role/status values are application choices. Penalty status records PENDING or PAID; there is no online payment gateway or payment-transaction table.']: p(t,'List Bullet')
head('9.4 Django Framework Tables',2)
p('These supporting tables provide authorization, sessions, administration history and migration tracking.')
for i,t in enumerate([t for t in schema if t['table'] not in core],1): dict_table(t,f'9.4.{i}')
head('10. PROCESS LOGIC',1,True)
logic=[('10.1 Slot Booking',['Require an authenticated customer or authorized staff member. Staff resolve an active, non-superuser customer.','Validate a future start time and a later end time on the same date.','Resolve an approved vehicle owned by that customer. Staff may register a new vehicle as part of the booking transaction.','In one atomic operation, validate the slot and reject overlapping live bookings for the slot, customer or vehicle. ACTIVE occupancy blocks the slot until checkout.','Save a BOOKED reservation and display the booking details. An authorized user can download its PDF slip.']),('10.2 Entry and Exit',['The administrator or guard submits a vehicle number at the gate.','Entry requires an approved vehicle, an active owner, a valid current BOOKED reservation and an unoccupied slot.','Record an INSIDE visit, set the booking ACTIVE and update the stored slot state to OCCUPIED.','At checkout, record the exit time, mark the visit EXITED and linked booking COMPLETED, and release the stored slot state.','An already-inside vehicle can still check out if its approval or owner eligibility changes.']),('10.3 Penalty Calculation',['Late-exit charge = INR 50 x ceiling(late seconds / 3600). Any started hour is charged.','The checkout transaction creates a PENDING penalty linked to the booking and vehicle.','There is no implemented automatic INR 200 no-booking/wrong-zone charge. Entry without an eligible booking is rejected.','Payment status is a stored administrative record; online payment processing is a future enhancement.']),('10.4 Availability and Cancellation',['Availability is derived from bookings for the requested time window. ACTIVE occupancy takes precedence over a reservation.','JavaScript fetches fresh availability when booking inputs change. Incomplete or failed requests clear stale choices.','Only an accessible BOOKED reservation can be cancelled. Cancellation changes its status to CANCELLED.','Availability is recalculated from live bookings, so creating or cancelling a reservation does not require a stored RESERVED flag.'])]
for title,items in logic:
 head(title,2)
 for t in items: p(t,'List Bullet')
head('11. GANTT CHART AND PERT CHART',1,True)
p('The following charts retain the original synopsis planning durations as an indicative schedule. They do not represent measured completion dates. Frontend and backend development run in parallel after database design.')
table(['Activity','Duration','Predecessor'],[['Requirement gathering','7 days','Start'],['SRS and analysis','10 days','Requirements'],['Database design','12 days','SRS'],['Backend development','30 days','Database design'],['Frontend development','20 days','Database design'],['Integration and testing','20 days','Backend and frontend'],['Documentation','15 days','Testing'],['Submission','Milestone','Documentation']],[2.9,1.1,2.9])
p('Critical path: Requirements → SRS → Database → Backend → Testing → Documentation → Submission. Total planned duration: 94 working days. The frontend branch has 10 days of float under these dependencies.')
orient(True); figure('11.1 Gantt Chart','13_Gantt_Chart','Figure 11.1. Indicative working-day schedule; parallel frontend/backend development.',2,True)
figure('11.2 PERT Chart','14_PERT_Chart','Figure 11.2. Dependency network and critical path using the synopsis durations.',2)
orient(False); head('12. SECURITY MECHANISMS',1)
security=['Authentication: Django login sessions protect authenticated routes. Passwords use the configured Django password hashers.','Authorization: login_required and the project role_required decorator enforce role access; booking queries enforce ownership or authorized staff visibility.','Input protection: Django forms validate input. ORM query parameters, template auto-escaping and CSRF tokens protect the corresponding request paths.','Password recovery: Token-based reset links, request throttling and password validators support the recovery flow. SMTP delivery requires configuration.','Record integrity: Atomic booking and gate operations reduce partial updates. Database keys and application checks protect related records.','Deployment and backup: Production secrets, HTTPS, host restrictions, server configuration and database backup remain operational setup tasks. The synopsis does not claim a built-in automated backup service.']
for t in security: p(t,'List Bullet')
head('13. FUTURE SCOPE',1,True)
for i in range(488,496): p(original[i],'List Bullet')
p('These enhancements are proposed future work and are not implemented features of the current project.')
head('14. CONCLUSION',1,True)
p('The Smart Campus Parking Management System provides a web-based workflow for vehicle registration, parking availability, reservations, entry/exit records, late-exit penalties and administrator reports. Separate customer, security and administrator roles support campus operations.')
p('The implementation uses Django, SQLite, server-rendered templates, Bootstrap and JavaScript. The DFDs, ER diagram, UML views and database dictionary describe the current design. Transactional validation and role-scoped access support consistent records and authorized use.')
p('The system provides a foundation for future mobile applications, gate hardware, notifications and online payments. These integrations and production deployment require further development and validation.')
head('15. BIBLIOGRAPHY',1,True)
p('The references below are carried forward from the supplied synopsis. The current schema and behavior descriptions were additionally checked against the local project source.')
for i in range(517,533):
 t=original[i].strip()
 if t: p(t)
head('15.1 Implementation References',2)
for t in ['parking/models.py - entities, fields and database relationships.','parking/services.py - availability, conflict validation and booking transactions.','parking/views.py - gate workflow, penalties, reports and ownership checks.','parking/decorators.py and parking/auth_views.py - role checks and password recovery.','parking_project/settings.py and requirements.txt - database and dependency configuration.']: p(t,'List Bullet')
# Consistent black Calibri text in all story types.
for s in doc.styles:
 if s.type in [1,2]: s.font.color.rgb=RGBColor(0,0,0)
settings=doc.settings.element; update=OxmlElement('w:updateFields'); update.set(qn('w:val'),'true'); settings.append(update)
doc.save(OUT)
print('Created',OUT,'with',len(schema),'database tables and',len(doc.inline_shapes),'diagram images')
