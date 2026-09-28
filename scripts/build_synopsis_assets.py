from pathlib import Path
import sys,os,html,textwrap,json
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT)); os.environ.setdefault('DJANGO_SETTINGS_MODULE','parking_project.settings')
import django
django.setup()
from django.apps import apps
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder
from playwright.sync_api import sync_playwright
OUT=ROOT/'project_diagrams/synopsis_assets'; OUT.mkdir(exist_ok=True)
def esc(s): return html.escape(str(s))
class Canvas:
 def __init__(self,w=1400,h=850):
  self.w=w; self.h=h; self.items=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="black"/></marker></defs><rect width="100%" height="100%" fill="white"/>']
 def text(self,x,y,t,size=22,anchor='middle',bold=False): self.items.append(f'<text x="{x}" y="{y}" font-family="Calibri,Arial,sans-serif" font-size="{size}" fill="black" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{esc(t)}</text>')
 def box(self,x,y,w,h,title,lines=(),kind='process'):
  self.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{16 if kind=="process" else 0}" fill="white" stroke="black" stroke-width="2"/>')
  if kind=='store': self.items.append(f'<path d="M{x+12} {y}V{y+h}" stroke="black" stroke-width="2"/>')
  ts=textwrap.wrap(title,max(16,int(w/12)))
  for i,t in enumerate(ts): self.text(x+w/2,y+28+i*25,t,22,bold=True)
  for i,t in enumerate(lines): self.text(x+w/2,y+30+len(ts)*25+i*24,t,20)
 def edge(self,pts,label='',x=None,y=None):
  self.items.append('<polyline points="'+' '.join(f'{a},{b}' for a,b in pts)+'" fill="none" stroke="black" stroke-width="2" marker-end="url(#arrow)"/>')
  if label:
   x=(pts[0][0]+pts[-1][0])/2 if x is None else x; y=(pts[0][1]+pts[-1][1])/2-10 if y is None else y
   ls=textwrap.wrap(label,23); width=max(map(len,ls))*10+12
   self.items.append(f'<rect x="{x-width/2}" y="{y-20}" width="{width}" height="{len(ls)*23+2}" fill="white"/>')
   for i,t in enumerate(ls): self.text(x,y+i*23,t,19)
 def save(self,name):
  p=OUT/(name+'.svg'); p.write_text('\n'.join(self.items)+'</svg>',encoding='utf-8'); return p
c=Canvas(1400,800)
c.box(450,260,500,170,'0. Smart Campus Parking',['Management System','Accounts, bookings and gate logs'])
for x,y,t,ls in [(20,40,'Vehicle Owner',['Register, book and view status']),(1030,40,'Administrator',['Manage and review records']),(20,600,'Security Guard',['Customer bookings and gate']),(1030,600,'Email Service',['Password-reset delivery'])]: c.box(x,y,350,120,t,ls,'entity')
c.edge([(370,85),(450,290)],'Account, vehicle and booking requests',420,155)
c.edge([(500,260),(500,190),(195,190),(195,160)],'Availability, slip and status',190,240)
c.edge([(1030,85),(950,290)],'Configuration and report requests',995,155)
c.edge([(900,260),(900,190),(1205,190),(1205,160)],'Records, summaries and PDF',1210,240)
c.edge([(370,640),(450,395)],'Customer, booking and gate requests',245,460)
c.edge([(600,430),(600,730),(370,730),(370,690)],'Booking and gate results',615,550)
c.edge([(950,395),(1150,395),(1150,600)],'Reset email with secure link',1170,470)
c.text(700,785,'External entities exchange data with one system process. Internal data stores appear at Level 1.',19)
c.save('01_DFD_Level_0')
rows=[('1.0 Account Management','Owner / Admin / Guard','Credentials / account data','Session / validation result','D1 Users and Profiles','Accounts and roles','Users and profiles'),('2.0 Vehicle Management','Vehicle Owner / Admin','Vehicle details / approval','Vehicles / validation','D2 Vehicles','Existing vehicles','Vehicle records'),('3.0 Reservations','Owner / Admin / Guard','Date, time, vehicle, slot','Availability / slip / status','D1, D2, D3, D4','Identity / slots / bookings','Bookings; staff vehicles'),('4.0 Gate Management','Admin / Guard','Vehicle entry / exit data','Gate result / validation','D1, D2, D3, D4, D5, D6','Eligibility and active visit','Visit, booking, slot, fine'),('5.0 Administration','Administrator','Zones / slots / notices','Saved data / validation','D3 Parking; D7 Notices','Configuration / notices','Zones, slots, notices'),('6.0 Reports and Dashboards','Owner / Admin / Guard','Dashboard / report query','Role-scoped results / PDF','D1 through D7','Summary / scoped records','')]
def flowrows(name,rows,notes=()):
 extra_email=name in ('02_DFD_Level_1','03_DFD_Level_2_Accounts')
 h=45+len(rows)*145+len(notes)*26+(145 if extra_email else 0); c=Canvas(1400,h)
 for i,(proc,actor,request,result,store,read,write) in enumerate(rows):
  y=20+i*145
  c.box(15,y,275,110,actor,kind='entity'); c.box(545,y,330,110,proc); c.box(1130,y,255,110,store,kind='store')
  c.edge([(290,y+20),(545,y+20)],request,418,y+14)
  c.edge([(545,y+85),(290,y+85)],result,418,y+80)
  c.edge([(1130,y+20),(875,y+20)],'Read: '+read,1003,y+14)
  if write: c.edge([(875,y+85),(1130,y+85)],'Write: '+write,1003,y+80)
 for i,n in enumerate(notes): c.text(20,35+len(rows)*145+i*26,n,19,'start')
 if extra_email:
  ey=h-110; c.box(220,ey,335,85,'1.0 Accounts' if name=='02_DFD_Level_1' else '1.4 Recovery'); c.box(1030,ey,330,85,'Email Service',kind='entity'); c.edge([(555,ey+43),(1030,ey+43)],'Reset email / secure link',790,ey+28)
 c.save(name)
flowrows('02_DFD_Level_1',rows,['D1 Users/Profile; D2 Vehicle; D3 Zone/Slot; D4 Booking; D5 EntryExitLog; D6 Penalty; D7 Notice.', 'Process 1.0 also sends password-reset email and a secure link to the external Email Service.'])
details={
'03_DFD_Level_2_Accounts':[
('1.1 Register Account','Vehicle Owner','Username / password','Account / validation','D1 Users and Profiles','Existing identity','User and profile'),
('1.2 Authenticate','Owner / Admin / Guard','Credentials','Session / rejected login','D1 Users and Profiles','Password hash and role','Last-login metadata'),
('1.3 Manage Accounts','Administrator / Guard','Customer / staff details','Account / validation','D1 Users and Profiles','Eligible accounts','Users / roles'),
('1.4 Recover Password','Account Holder','Email / token / password','Recovery / reset result','D1 Users and Profiles','Identity / reset token','New password hash')],
'04_DFD_Level_2_Vehicles':[
('2.1 List Own Vehicles','Vehicle Owner','Vehicle list request','Owned vehicle records','D2 Vehicles','Owned vehicles',''),
('2.2 Register Vehicle','Vehicle Owner','Number, type and model','Vehicle / validation','D2 Vehicles','Existing number','Owned vehicle'),
('2.3 Review Approval','Administrator','Approval edit (admin)','Updated approval state','D2 Vehicles','Vehicle record','Approval flag')],
'05_DFD_Level_2_Bookings':[
('3.1 Resolve Vehicle','Owner / Admin / Guard','Customer / vehicle data','Eligibility / error','D1 Users; D2 Vehicles','Owner and approval','New staff vehicle'),
('3.2 Query Availability','Owner / Admin / Guard','Date / time window','Available slot list','D3 Parking; D4 Bookings','Slots / live bookings',''),
('3.3 Validate and Book','Owner / Admin / Guard','Vehicle / slot / window','Confirmed booking / error','D1, D2, D3, D4','Eligibility / conflicts','BOOKED reservation'),
('3.4 View and Download','Owner / Admin / Guard','Booking / PDF query','Scoped details / PDF','D1, D2, D3, D4','Accessible bookings',''),
('3.5 Cancel Booking','Owner / Admin / Guard','Cancel request','Cancelled / invalid state','D4 Bookings','Accessible reservation','BOOKED to CANCELLED')],
'06_DFD_Level_2_Gate':[
('4.1 Resolve Visit','Admin / Guard','Vehicle number','Vehicle / current visit','D2 Vehicles; D5 Logs','Vehicle and INSIDE log',''),
('4.2 Validate Entry','Admin / Guard','Vehicle entry request','Entry / validation','D1, D2, D3, D4, D5','Approval / booking / slot','INSIDE / ACTIVE / slot'),
('4.3 Record Exit','Admin / Guard','Vehicle exit request','Checkout / validation','D3, D4, D5','Active visit / booking','EXITED / COMPLETED'),
('4.4 Apply Late Fee','Admin / Guard','Late checkout data','Exit result','D4 Booking; D6 Penalty','Booked end time','PENDING late penalty')],
'07_DFD_Level_2_Admin':[
('5.1 Manage Zones','Administrator','Zone name and category','Saved zone / validation','D3 Parking','Existing zones','Parking zone'),
('5.2 Manage Slots','Administrator','Zone and slot number','Saved slot / validation','D3 Parking','Zones / slots','Parking slot'),
('5.3 Publish Notices','Administrator','Notice content / active','Saved notice (admin)','D7 Notices','Existing notices','Notice / active flag')],
'08_DFD_Level_2_Reports':[
('6.1 Role Dashboard','Owner / Admin / Guard','Dashboard request','Role-scoped statistics','D1 through D7','Scoped records / notices',''),
('6.2 Penalty Listing','Owner / Admin / Guard','Penalty list request','Own / admin penalties','D4 Booking; D6 Penalty','Scoped penalties',''),
('6.3 Admin Reports','Administrator','Report request','Global totals / charts','D1 through D6','Counts / activity / fines',''),
('6.4 Summary PDF','Administrator','Summary PDF request','Downloadable PDF','D3, D4, D6','Slots / bookings / fines','')]
}
for name,items in details.items():
 notes=['Repeated actor/store symbols refer to the same logical entity. Arrows represent data, not control steps.']
 if 'Accounts' in name: notes+=['Staff can create customer accounts; only administrators can create staff accounts.','1.4 -> Email Service: password-reset email and secure link. Console email is used unless SMTP is configured.']
 if 'Gate' in name: notes+=['4.3 and 4.4 execute in one checkout transaction. Late fee: INR 50 per started hour.']
 flowrows(name,items,notes)
# Landscape ER geometry: every application FK, larger labels and matching type.
from xml.etree import ElementTree as E
c=Canvas(1400,820)
relations=[([(340,95),(540,95)],'user_id; 0..1 : 1',440,80), ([(180,290),(180,235),(600,235),(600,180)],'user_id; N : 1',370,220), ([(700,290),(700,180)],'user_id; N : 1',785,230), ([(1220,290),(1220,180)],'zone_id; N : 1',1300,230), ([(540,370),(340,370)],'vehicle_id; N : 1',440,350), ([(860,370),(1060,370)],'slot_id; N : 1',960,350), ([(180,590),(180,450)],'vehicle_id; N : 0..1',165,518), ([(340,655),(440,655),(440,495),(600,495),(600,450)],'booking_id; N : 0..1',470,480), ([(740,590),(740,450)],'booking_id; N : 0..1',775,530), ([(600,590),(600,550),(300,550),(300,450)],'vehicle_id; N : 1',450,571), ([(850,590),(960,590),(960,215),(820,215),(820,180)],'guard_id; N : 0..1',1050,525)]
for pts,label,x,y in relations: c.edge(pts,label,x,y)
entities=[('parking_profile',20,20,['id [PK]','user_id [FK, UQ]','role, phone, department']),('auth_user',540,20,['id [PK]','username [UQ], password','email, is_active, is_superuser']),('parking_parkingzone',1060,20,['id [PK]','name [UQ]','zone_type']),('parking_vehicle',20,290,['id [PK], user_id [FK]','vehicle_no [UQ]','vehicle_type, approved']),('parking_booking',540,290,['id [PK], user_id [FK]','vehicle_id [FK], slot_id [FK]','booking_date, times, status']),('parking_parkingslot',1060,290,['id [PK], zone_id [FK]','slot_no, status','UQ: (zone_id, slot_no)']),('parking_penalty',20,590,['id [PK]','booking_id [FK, nullable]','vehicle_id [FK, nullable]','reason, amount, status']),('parking_entryexitlog',540,590,['id [PK], vehicle_id [FK]','booking_id [FK, nullable]','guard_id [FK, nullable]','entry_time, exit_time, status']),('parking_notice',1060,590,['id [PK]','title, message','active, created_at'])]
for title,x,y,fields in entities: c.box(x,y,320,170,title,fields,'store')
c.text(700,792,'FK arrows point to the parent PK. Labels: child count : parent count; N = zero or many. Attributes are abbreviated.',19)
c.text(700,816,'The database dictionary lists every column, relationship and deletion rule. Notice has no foreign keys.',19)
c.save('09_ER_Diagram')
# UML use cases grouped by role; roles are actors and ovals are use cases.
c=Canvas(1400,850)
c.items.append('<rect x="345" y="20" width="1025" height="810" fill="white" stroke="black" stroke-width="2"/>'); c.text(855,50,'Smart Campus Parking - use cases',24,bold=True)
for i,(actor,cases) in enumerate([('Vehicle Owner',['Register / sign in','Manage vehicles','Book / cancel / download slip','View own bookings / penalties']),('Security Guard',['Create customer booking','Record entry and exit','View booking and gate records']),('Administrator',['Manage users and parking','Review reports / export PDF','Manage notices / records'])]):
 y=100+i*245; c.box(25,y+45,270,75,actor,kind='entity')
 for j,t in enumerate(cases):
  cy=y+20+j*48; c.items.append(f'<ellipse cx="885" cy="{cy}" rx="345" ry="22" fill="white" stroke="black" stroke-width="2"/>'); c.text(885,cy+7,t,20)
  c.items.append(f'<path d="M295 {y+82}L540 {cy}" stroke="black" fill="none"/>')
c.save('10_UML_Use_Case')
# The domain class structure is represented with UML class compartments and associations.
c=Canvas(1400,960)
classes=[('User',20,20,['id, username, email','is_active, is_superuser'],['check_password()']),('Vehicle',530,20,['user_id, vehicle_no','approved, vehicle_type'],['__str__()']),('ParkingSlot',1040,20,['zone_id, slot_no, status'],['__str__()']),('Profile',20,355,['user_id, role','phone, department'],['__str__()']),('Booking',530,355,['user_id, vehicle_id, slot_id','date, from_time, to_time, status'],['__str__()']),('ParkingZone',1040,355,['name, zone_type'],['total_slots (property)']),('EntryExitLog',20,720,['vehicle_id, booking_id, guard_id','entry_time, exit_time, status'],['__str__()']),('Penalty',530,720,['booking_id, vehicle_id','reason, amount, status'],[]),('Notice',1040,720,['title, message','active, created_at'],[])]
for title,x,y,fields,methods in classes:
 c.box(x,y,330,190,title,kind='entity'); c.items.append(f'<path d="M{x} {y+44}H{x+330} M{x} {y+126}H{x+330}" stroke="black"/>')
 for j,t in enumerate(fields): c.text(x+15,y+75+j*25,t,18,'start')
 for j,t in enumerate(methods): c.text(x+15,y+157+j*23,t,18,'start')
for pts,t,x,y in [([(350,110),(530,110)],'1 : 0..N',440,96), ([(185,210),(185,355)],'1 : 0..1',265,286), ([(695,355),(695,210)],'0..N : 1',790,285), ([(1205,210),(1205,355)],'0..N : 1',1290,285), ([(860,450),(945,450),(945,250),(1205,250),(1205,210)],'slot_id',960,315), ([(185,720),(185,620),(585,620),(585,545)],'booking_id (optional)',375,606), ([(695,720),(695,545)],'booking_id (optional)',830,645)]: c.edge(pts,t,x,y)
c.text(700,946,'Selected associations shown for readability; the ER diagram and relationship table specify all foreign keys.',19)
c.save('11_UML_Class')
# Booking sequence, with actual transactional validation.
c=Canvas(1400,850); xs=[130,420,720,1010,1280]; titles=['User / Staff','Browser','Django View','Booking Service','Database']
for x,t in zip(xs,titles):
 c.box(x-105,20,210,70,t,kind='entity'); c.items.append(f'<path d="M{x} 90V810" stroke="black" stroke-dasharray="8 6"/>')
messages=[(0,1,'Select date, time, vehicle and slot'),(1,2,'GET /api/slots/'),(2,4,'Read live bookings and slots'),(4,2,'Slot and booking records'),(2,1,'Available slots (JSON)'),(0,1,'Confirm booking'),(1,2,'POST /book/ with CSRF token'),(2,3,'Validated form and customer'),(3,4,'Atomic: resolve vehicle; recheck conflicts'),(3,4,'Create BOOKED reservation if valid'),(4,3,'Saved booking / rollback'),(3,2,'Booking / validation error'),(2,1,'Redirect to details or show error')]
for i,(a,b,t) in enumerate(messages):
 y=135+i*48; c.edge([(xs[a],y),(xs[b],y)]); c.text((xs[a]+xs[b])/2,y-10,t,18)
c.text(700,825,'Alternative: any invalid ownership, approval, time window or overlap returns an error without a partial booking.',18)
c.save('12_UML_Sequence')
# Schedule reproduced as an indicative plan, not a claim of measured project dates.
c=Canvas(1400,760); tasks=[('Requirements',0,7),('SRS and analysis',7,10),('Database design',17,12),('Backend development',29,30),('Frontend development',29,20),('Integration and testing',59,20),('Documentation',79,15)]
for d in range(0,101,10):
 x=310+d*10; c.text(x,55,str(d),20); c.items.append(f'<path d="M{x} 75V690" stroke="#aaaaaa"/>')
for i,(t,start,dur) in enumerate(tasks):
 y=100+i*80; c.text(20,y+30,t,22,'start'); c.items.append(f'<rect x="{310+start*10}" y="{y}" width="{dur*10}" height="46" fill="#dddddd" stroke="black"/>'); c.text(310+(start+dur/2)*10,y+30,f'{dur}d',20)
c.text(700,735,'Indicative schedule: 94 working days. Backend and frontend follow database design and run in parallel.',21)
c.save('13_Gantt_Chart')
c=Canvas(1400,760)
for x,y,w,t,ls in [(20,300,180,'Start',[]),(240,300,200,'Requirements',['7 days']),(485,300,200,'SRS / Analysis',['10 days']),(730,300,200,'Database Design',['12 days']),(980,120,250,'Backend',['30 days']),(980,480,250,'Frontend',['20 days'])]: c.box(x,y,w,100,t,ls)
for a,b in [(200,240),(440,485),(685,730)]: c.edge([(a,350),(b,350)])
c.edge([(930,340),(950,340),(950,170),(980,170)]); c.edge([(930,360),(950,360),(950,530),(980,530)])
c.edge([(1230,170),(1340,170),(1340,655),(910,655)]); c.edge([(1230,530),(1300,530),(1300,655),(910,655)])
c.box(650,605,260,100,'Integration / Testing',['20 days']); c.box(330,605,260,100,'Documentation',['15 days']); c.box(20,605,230,100,'Submission',['0-day milestone'])
c.edge([(650,655),(590,655)]); c.edge([(330,655),(250,655)])
c.text(700,55,'PERT dependency network - indicative durations',28,bold=True)
c.text(700,745,'Critical path: Requirements -> SRS -> Database -> Backend -> Testing -> Documentation -> Submission = 94 days.',18)
c.save('14_PERT_Chart')
# Schema metadata only: no application records are read or exported.
records=[]
with connection.cursor() as cur:
 actual=set(connection.introspection.table_names(cur))
 for m in sorted([*apps.get_models(include_auto_created=True),MigrationRecorder.Migration],key=lambda m:m._meta.db_table):
  if m._meta.db_table not in actual: continue
  actual_cols={d.name for d in connection.introspection.get_table_description(cur,m._meta.db_table)}
  assert actual_cols=={f.column for f in m._meta.local_fields}
  fields=[]
  for f in m._meta.local_fields:
   typ=f.get_internal_type()
   if getattr(f,'max_length',None): typ+=f'({f.max_length})'
   if getattr(f,'max_digits',None): typ+=f'({f.max_digits},{f.decimal_places})'
   keys=['PK'] if f.primary_key else (['UQ'] if f.unique else [])
   ref=''; notes=[]
   if f.is_relation: keys+=['FK']; ref=f'{f.related_model._meta.db_table}.{f.target_field.column}'; notes+=['on_delete: '+f.remote_field.on_delete.__name__]
   if f.choices: notes+=['Choices: '+', '.join(str(v) for v,_ in f.choices)]
   if f.has_default() and not callable(f.default): notes+=['Default: '+str(f.default)]
   if getattr(f,'auto_now_add',False): notes+=['Set on creation']
   if f.blank: notes+=['Blank allowed']
   if f.name=='amount': notes+=['Minimum 0 (application validation)']
   fields.append(dict(column=f.column,type=typ,keys=', '.join(keys) or '-',nullable='Yes' if f.null else 'No',reference=ref,notes='; '.join(notes)))
  records.append(dict(table=m._meta.db_table,fields=fields,unique=[[m._meta.get_field(n).column for n in group] for group in m._meta.unique_together]))
(OUT/'schema.json').write_text(json.dumps(records,indent=2))
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True); page=browser.new_page(device_scale_factor=2)
 for source in sorted(OUT.glob('*.svg')):
  data=source.read_text(encoding='utf-8'); root=E.fromstring(data); width,height=int(root.get('width')),int(root.get('height'))
  page.set_viewport_size({'width':width,'height':height}); page.set_content('<html><body style="margin:0">'+data+'</body></html>'); page.screenshot(path=str(source.with_suffix('.png')),full_page=True)
  print(source.stem,flush=True)
 browser.close()
print('Schema tables verified:',len(records))
