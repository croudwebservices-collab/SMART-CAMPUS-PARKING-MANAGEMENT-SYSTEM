"""Record role tutorials against an isolated database; no production data is changed."""
from pathlib import Path
import os,sys,tempfile,threading,time as clock,json,re,subprocess,html
from datetime import timedelta,time,datetime
from wsgiref.simple_server import make_server,WSGIRequestHandler
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT)); os.environ.setdefault('DJANGO_SETTINGS_MODULE','parking_project.settings')
OUT=ROOT/'tutorials'; RAW=ROOT/'.artifacts/tutorial_recordings'; OUT.mkdir(exist_ok=True); RAW.mkdir(exist_ok=True)
DRY_RUN='--dry-run' in sys.argv
PASSWORD='Tutorial-Only-Parking-6284'
OVERLAY=r'''(() => {
 function paint() {
  if (!document.body) return;
  let style=document.getElementById('tutorial-style');
  if(!style){style=document.createElement('style');style.id='tutorial-style';style.textContent=`html{scroll-padding-top:70px;scroll-padding-bottom:155px}body{padding-bottom:145px!important}#tutorial-top,#tutorial-caption{position:fixed;z-index:2147483646;pointer-events:none;font-family:Calibri,Arial,sans-serif;box-sizing:border-box}#tutorial-top{top:0;left:0;right:0;background:#111827;color:white;padding:9px 24px;font-size:18px;display:flex;justify-content:space-between}#tutorial-caption{bottom:0;left:0;right:0;background:#111827;color:white;padding:16px 28px 19px;border-top:4px solid #a7f3d0;min-height:113px}#tutorial-caption strong{display:block;font-size:25px;color:#a7f3d0;margin-bottom:5px}#tutorial-caption span{font-size:22px;line-height:1.28;display:block;max-width:1350px}.tutorial-target{outline:4px solid #f59e0b!important;outline-offset:5px!important}`;document.head.append(style)}
  const state=JSON.parse(sessionStorage.getItem('tutorial-state')||'null'); if(!state)return;
  let top=document.getElementById('tutorial-top');if(!top){top=document.createElement('div');top.id='tutorial-top';document.body.append(top)}
  top.replaceChildren();const a=document.createElement('span');a.textContent='SMART CAMPUS PARKING  |  '+state.role+' TUTORIAL';const b=document.createElement('span');b.textContent='Hinglish captions | Demo data';top.append(a,b);
  let cap=document.getElementById('tutorial-caption');if(!cap){cap=document.createElement('div');cap.id='tutorial-caption';document.body.append(cap)}
  cap.replaceChildren();const title=document.createElement('strong');title.textContent=state.title;const text=document.createElement('span');text.textContent=state.text;cap.append(title,text);
 }
 window.tutorialPaint=paint;document.addEventListener('DOMContentLoaded',paint); if(document.readyState!=='loading')paint();
})();'''
class Quiet(WSGIRequestHandler):
 def log_message(self,*args): pass

with tempfile.TemporaryDirectory(prefix='parking-tutorial-') as temp:
 from django.conf import settings
 settings.DATABASES['default']['NAME']=str(Path(temp)/'tutorial.sqlite3'); settings.EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'; settings.ALLOWED_HOSTS=['127.0.0.1','localhost']
 import django
 django.setup()
 from django.core.management import call_command
 from django.contrib.auth.models import User
 from django.contrib.staticfiles.handlers import StaticFilesHandler
 from django.core.wsgi import get_wsgi_application
 from django.utils import timezone
 from django.db import connections
 from django.core import mail
 from parking.models import ParkingZone,ParkingSlot,Vehicle,Booking,EntryExitLog,Penalty,Notice
 call_command('migrate',verbosity=0)
 admin=User.objects.create_superuser('demo_admin',email='admin@example.com',password=PASSWORD,first_name='Mohit')
 staff=User.objects.create_user('demo_staff',password=PASSWORD,first_name='Riya'); staff.profile.role='GUARD';staff.profile.save()
 customer=User.objects.create_user('demo_customer',email='customer@example.com',password=PASSWORD,first_name='Aarav',last_name='Sharma')
 other=User.objects.create_user('demo_visitor',password=PASSWORD,first_name='Neha')
 slots=[]
 for zname in ['North Wing','South Wing']:
  zone=ParkingZone.objects.create(name=zname,zone_type='Covered parking')
  slots.extend(ParkingSlot.objects.create(zone=zone,slot_no=f'{zname[0]}-{i:02}') for i in range(1,9))
 vehicle=Vehicle.objects.create(user=customer,vehicle_no='DL01AB1234',model='Honda City')
 entrycar=Vehicle.objects.create(user=other,vehicle_no='DL01ST0001',model='Gate entry demo')
 latecar=Vehicle.objects.create(user=other,vehicle_no='DL01LT0001',model='Late checkout demo')
 now=timezone.localtime(); tomorrow=now.date()+timedelta(days=1)
 upcoming=Booking.objects.create(user=customer,vehicle=vehicle,slot=slots[0],booking_date=tomorrow,from_time=time(10),to_time=time(11))
 Booking.objects.create(user=other,vehicle=entrycar,slot=slots[1],booking_date=now.date(),from_time=time(0),to_time=time(23,59))
 lateend=now-timedelta(minutes=70); latestart=lateend-timedelta(hours=1)
 late=Booking.objects.create(user=other,vehicle=latecar,slot=slots[2],booking_date=lateend.date(),from_time=latestart.time().replace(microsecond=0),to_time=lateend.time().replace(microsecond=0),status='ACTIVE')
 EntryExitLog.objects.create(vehicle=latecar,booking=late,guard=staff,entry_time=latestart,status='INSIDE')
 for i in range(1,6): Booking.objects.create(user=customer,vehicle=vehicle,slot=slots[i],booking_date=now.date()-timedelta(days=i),from_time=time(9),to_time=time(11),status='COMPLETED')
 Notice.objects.create(title='Campus parking reminder',message='Park in your assigned slot and check out on time.')
 server=make_server('127.0.0.1',0,StaticFilesHandler(get_wsgi_application()),handler_class=Quiet);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
 from playwright.sync_api import sync_playwright,expect
 results=[]
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(channel='chrome',headless=True)
   class Recorder:
    def __init__(self,role,stem):
     self.role=role;self.stem=stem;self.chapters=[];self.errors=[]
     self.ctx=browser.new_context(viewport={'width':1440,'height':900},record_video_dir=str(RAW),record_video_size={'width':1440,'height':900},accept_downloads=True)
     self.ctx.add_init_script(OVERLAY);self.page=self.ctx.new_page();self.page.on('pageerror',lambda error:self.errors.append(str(error)));self.started=clock.monotonic();self.page.set_default_timeout(20000)
    def visit(self,path):
     response=self.page.goto(base+path,wait_until='networkidle');assert response.status==200,(path,response.status)
    def note(self,title,text,focus=None,seconds=5.5):
     self.page.locator('.tutorial-target').evaluate_all("els=>els.forEach(e=>e.classList.remove('tutorial-target'))")
     self.page.evaluate("state=>{sessionStorage.setItem('tutorial-state',JSON.stringify(state));window.tutorialPaint();}",{'role':self.role,'title':title,'text':text})
     if not focus and '/penalties/' in self.page.url: focus='table'
     if focus:
      target=self.page.locator(focus).first;target.evaluate("e=>{e.scrollIntoView({block:'center',behavior:'instant'});e.classList.add('tutorial-target')}")
     self.chapters.append({'start':round(clock.monotonic()-self.started,2),'title':title,'text':text})
     print(self.role+' | '+title,flush=True);self.page.screenshot(path=str(RAW/(self.stem+'_preview.png')))
     self.page.wait_for_timeout(80 if DRY_RUN else seconds*1000)
    def click(self,loc):
     target=self.page.locator(loc) if isinstance(loc,str) else loc
     target.scroll_into_view_if_needed();box=target.bounding_box()
     if box:self.page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2,steps=12)
     target.click();self.page.wait_for_timeout(100 if DRY_RUN else 1000)
    def fill(self,selector,value):
     target=self.page.locator(selector);target.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})");target.fill(str(value));self.page.wait_for_timeout(20 if DRY_RUN else 250)
    def nav(self,name):self.click(self.page.locator('.sidebar-nav').get_by_role('link',name=name,exact=False))
    def login(self,username,password=PASSWORD,admin=False):
     self.visit('/admin-login/' if admin else '/login/');self.note('Login portal','Admin ke liye Admin Login; staff aur customer ke liye normal Sign in. Apna username aur password bharein.','#username')
     self.fill('#username',username);self.fill('#password',password);self.note('Sign in karein','Ye demo account hai. Apne project mein apne account ka username aur password use karein.','#password',4)
     self.click(self.page.get_by_role('button',name='Sign in as administrator' if admin else 'Sign in',exact=True));expect(self.page).to_have_url(base+'/dashboard/')
    def logout(self):self.click(self.page.get_by_role('button',name='Log out',exact=True))
    def register_fields(self,username,email):
     for key,value in [('username',username),('first_name','Demo'),('last_name','User'),('email',email),('password1',PASSWORD),('password2',PASSWORD)]: self.fill('#id_'+key,value)
    def book_fields(self,day,start,end,staff=False,number='DL01AB1234'):
     if staff:self.fill('#id_customer','demo_customer');self.fill('#id_vehicle_no',number)
     else:self.page.locator('#id_vehicle').select_option(str(vehicle.pk))
     self.fill('#id_booking_date',day.isoformat());self.fill('#id_from_time',start);self.fill('#id_to_time',end);self.page.locator('#id_to_time').press('Tab');expect(self.page.locator('#id_slot')).to_be_enabled()
     self.note('Available slot select karein','Date aur time ke baad Slot dropdown khulta hai. Available space choose karein; reserved ya occupied space select nahi hoga.','#id_slot')
     self.page.locator('#id_slot').select_option(index=1);self.page.wait_for_timeout(1200)
     self.click(self.page.get_by_role('button',name='Confirm booking'));expect(self.page.get_by_role('heading',name='Your space is reserved.')).to_be_visible()
    def download(self,label,name):
     with self.page.expect_download() as d:self.click(self.page.get_by_role('link',name=label,exact=True))
     d.value.save_as(str(OUT/name))
    def issue(self,reason,amount):
     self.fill('#id_vehicle_no',vehicle.vehicle_no);self.fill('#id_reason',reason);self.fill('#id_amount',amount)
     self.note('Penalty ki details','Registered vehicle number, violation ka reason aur amount bharein. Booking reference optional hai.','#penalty-form')
     self.click(self.page.get_by_role('button',name='Add penalty',exact=True));expect(self.page.locator('tr').filter(has_text=reason)).to_contain_text('Pending')
    def finish(self):
     self.note('Tutorial complete','Ab aap is role ka workflow use kar sakte hain. Zarurat par video pause ya replay karke steps follow karein.',seconds=5)
     duration=round(clock.monotonic()-self.started,2);video=self.page.video;self.ctx.close();source=Path(video.path());target=RAW/(self.stem+'.webm');source.replace(target)
     assert not self.errors,self.errors
     item={'role':self.role,'stem':self.stem,'duration':duration,'chapters':self.chapters,'source':str(target)};results.append(item);(OUT/'tutorial_chapters.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
   # ADMIN
   r=Recorder('ADMIN','01_Admin_Tutorial');r.login('demo_admin',admin=True)
   r.note('Admin dashboard overview','Cards mein bookings, occupied slots, users aur penalties ka summary milta hai. Sidebar se management pages kholte hain.','.dash-heading')
   r.page.mouse.wheel(0,540);r.note('Charts aur activity','Booking activity, zone occupancy aur recent bookings se campus parking ka overview dekhein.')
   r.nav('Customers & staff');r.note('Customer aur staff accounts','Admin yahan Customer ya Staff account bana sakta hai. Customer self-registration bhi kar sakta hai.','#account-role')
   r.register_fields('created_customer','created.customer@example.com');r.page.locator('#account-role').select_option('USER');r.click(r.page.get_by_role('button',name='Create account',exact=True));expect(r.page.get_by_text('created_customer',exact=True)).to_be_visible()
   r.note('Customer account ready','Naya customer directory mein aa gaya. Account details customer ko apne approved communication channel se dein.')
   r.register_fields('created_staff','created.staff@example.com');r.page.locator('#account-role').select_option('GUARD');r.note('Staff role select karein','Account type mein Staff choose karke Create account dabayein. Staff customer booking aur gate operations kar sakta hai.','#account-role');r.click(r.page.get_by_role('button',name='Create account',exact=True))
   r.nav('Zones & spaces');r.note('Parking zone banayein','Pehle zone ka naam aur type set karein. Uske baad us zone mein numbered slots add karein.','#id_name')
   r.fill('#id_name','Visitor Zone');r.fill('#id_zone_type','Visitor parking');r.click(r.page.get_by_role('button',name='Create zone',exact=True))
   r.page.locator('#id_zone').select_option(label='Visitor Zone');r.fill('#id_slot_no','V-01');r.note('Zone mein slot add karein','Zone select karein aur unique slot number dein. Create slot ke baad space booking mein available hoga.','#id_slot_no');r.click(r.page.get_by_role('button',name='Create slot',exact=True))
   r.nav('Parking spaces');r.note('Live parking map','Available, Reserved aur Occupied status dekhein. Future reservation ke liye booking form par date/time check karein.')
   r.nav('New booking');r.note('Customer ke liye booking','Admin customer ka username aur vehicle number type karta hai. Naye customer ka account pehle banana zaroori hai.','#id_customer');r.book_fields(tomorrow+timedelta(days=1),'10:00','11:00',staff=True)
   r.note('Booking confirmation aur slip','Confirmed booking mein reference, slot, vehicle aur schedule check karein. PDF slip download karke customer ko diya ja sakta hai.','.booking-ticket');r.download('Download PDF slip','Admin_Demo_Booking_Slip.pdf')
   r.nav('All bookings');r.note('All bookings aur search','Sabhi bookings ka status dekhein. Search mein vehicle number ya PE booking reference use kar sakte hain.')
   r.nav('Gate management');r.note('Admin ka gate access','Admin bhi gate entry aur exit kar sakta hai. Valid current booking par entry hoti hai; poora practical flow Staff video mein hai.','#vehicle-number')
   r.nav('Penalties');r.note('Manual penalty lagayein','Parking violation ke liye admin ya staff Add a penalty form use karta hai. Customer ko penalty apne account mein dikhegi.','#penalty-form');r.issue('Wrong zone parking - demo','200')
   row=r.page.locator('tr').filter(has_text='Wrong zone parking - demo');r.note('Payment milne ke baad Mark paid','Sirf admin actual payment receive hone ke baad Mark paid kare. Ye button online payment collect nahi karta.',seconds=7);r.click(row.get_by_role('button',name='Mark paid'));expect(r.page.locator('tr').filter(has_text='Wrong zone parking - demo')).to_contain_text('Paid')
   r.note('Paid status verify karein','Penalty ab Paid hai. Customer ko bhi updated status dikhega.')
   r.nav('Reports & analytics');r.note('Reports aur PDF export','Total bookings, active bookings, users, zone summary aur recent penalties dekhein. Download PDF se summary save karein.');r.download('Download PDF','Admin_Demo_Report.pdf')
   r.nav('Dashboard');r.note('Logout','Kaam complete hone par top-right Log out button use karein. Shared computer par session khula na chhodein.');r.logout();r.finish()
   # STAFF
   r=Recorder('STAFF','02_Staff_Tutorial');r.login('demo_staff')
   r.note('Staff dashboard overview','Staff dashboard par parked vehicles, arrivals aur quick gate actions milte hain. Admin-only reports aur settings yahan nahi hain.','.dash-heading')
   r.page.mouse.wheel(0,470);r.note('Arrivals aur vehicles inside','Arrival list aur current vehicles ko review karein. Booking ka time aur vehicle number verify karke gate action karein.')
   r.nav('Customers');r.note('Naye customer ka account','Walk-in customer ka account staff bhi bana sakta hai. Staff yahan doosra Staff ya Admin account nahi bana sakta.')
   r.register_fields('walkin_customer','walkin@example.com');r.click(r.page.get_by_role('button',name='Create account',exact=True));r.note('Customer directory','Customer ke paas account hone ke baad Book a slot link ya New booking menu use karein.')
   r.nav('New booking');r.note('Username aur vehicle type karein','Yahan demo_customer ke liye booking karenge. Naya vehicle number diya to us customer ke liye register ho sakta hai.','#id_customer');r.book_fields(tomorrow,'12:00','13:00',staff=True,number='DL01WK0001')
   r.note('Customer ki booking ready','Reference aur timing check karein. Customer ko gate par isi booking ya PDF slip ko dikhana hai.','.booking-ticket');r.download('Download PDF slip','Staff_Demo_Booking_Slip.pdf')
   r.nav('All bookings');r.note('Customer booking dhoondhein','All bookings mein vehicle number ya booking reference se record dhoondhein. Staff customer bookings dekh sakta hai.')
   r.nav('Parking spaces');r.note('Space status check karein','Available space free hai; Reserved booking ke liye hai; Occupied vehicle abhi andar hai.')
   r.nav('Gate management');r.fill('#vehicle-number','DL01ST0001');r.note('Vehicle check-in','Is demo vehicle ki booking abhi valid hai. Vehicle number daal kar Check in vehicle dabayein.','#vehicle-number');r.click(r.page.get_by_role('button',name='Check in vehicle',exact=True));expect(r.page.get_by_role('status')).to_contain_text('Check-in complete')
   r.note('Entry record verify karein','Vehicle ab Vehicles inside list mein hai. Booking ACTIVE aur slot OCCUPIED ho gaya hai.')
   r.fill('#vehicle-number','DL01ST0001');r.note('Normal vehicle checkout','Vehicle nikalne par number daal kar Check out vehicle dabayein. Slot release hota hai aur visit complete hoti hai.','#vehicle-number');r.click(r.page.get_by_role('button',name='Check out vehicle',exact=True))
   r.fill('#vehicle-number','DL01LT0001');r.note('Late checkout aur automatic penalty','Ye seeded demo vehicle lagbhag 70 minute late hai. Checkout par har started hour ka INR 50 charge lagega.','#vehicle-number',7);r.click(r.page.get_by_role('button',name='Check out vehicle',exact=True))
   r.nav('Penalties');r.note('Automatic Late exit record','Late exit penalty yahan Pending dikhegi. 1 ghante se zyada aur 2 ghante tak late hone par INR 100 hota hai.',seconds=7);expect(r.page.locator('tr').filter(has_text='Late exit')).to_contain_text('100.00')
   r.issue('Restricted area parking - demo','150');r.note('Staff ki payment permission','Staff penalty add kar sakta hai. Mark paid sirf admin ke paas hai; customer apni penalty ka status dekh sakta hai.',seconds=7)
   r.nav('Dashboard');r.note('Shift complete: logout','Gate records aur pending work check karke Log out karein.');r.logout();r.finish()
   # CUSTOMER
   r=Recorder('CUSTOMER','03_Customer_Tutorial');r.visit('/register/');r.note('Naya account: Register','Naye customer ke liye Create account page use karein. Username, naam, email aur strong password bharein.','#id_username')
   r.register_fields('new_customer_demo','new.customer@example.com');r.note('Create my account','Password confirmation same rakhein. Registration se Customer role milta hai; admin ya staff role nahi milta.','#id_password2');r.click(r.page.get_by_role('button',name='Create my account'));expect(r.page).to_have_url(base+'/dashboard/')
   r.note('Registration successful','Naya customer dashboard khul gaya. Agle steps existing records wale demo_customer account se dikhayenge.');r.logout();r.login('demo_customer')
   r.note('Customer dashboard overview','Dashboard par next booking, vehicles, completed visits aur parking search milta hai. Sirf apne records dikhte hain.','.dash-heading')
   r.page.mouse.wheel(0,510);r.note('Zones aur booking history','Zone availability aur recent bookings dekhein. Sidebar se My vehicles, My bookings aur Penalties khol sakte hain.')
   r.nav('My vehicles');r.note('Apna vehicle register karein','Vehicle number, type aur model bharein. Pehle se registered number dobara add nahi hoga.','#id_vehicle_no');r.fill('#id_vehicle_no','DL01CU2026');r.page.locator('#id_vehicle_type').select_option('CAR');r.fill('#id_model','Maruti Baleno');r.click(r.page.get_by_role('button',name='Add vehicle'))
   r.note('Ready to book status','Registered vehicle list mein aa gaya. Approval required ho to administrator se contact karein; approved vehicle hi book hota hai.')
   r.nav('Parking spaces');r.note('Parking availability dekhein','Map par current availability dekhein. Kisi future time ke liye New booking mein apna time select karein.')
   r.nav('Dashboard');r.fill('#search-date',tomorrow.isoformat());r.fill('#search-from','14:00');r.fill('#search-to','15:00');r.note('Dashboard se parking search','Date, arriving time aur leaving time choose karke Find my parking dabayein. Sabhi times IST mein hain.','#search-date');r.click(r.page.get_by_role('button',name='Find my parking'))
   r.note('Vehicle aur booking details','Apna approved vehicle choose karein. Date/time change hone par availability dobara check hoti hai.','#id_vehicle');r.book_fields(tomorrow,'14:00','15:00')
   r.note('Booking confirmed','Booking reference, vehicle, slot aur time verify karein. Gate par booking ya PDF slip dikhayein.','.booking-ticket');r.download('Download PDF slip','Customer_Demo_Booking_Slip.pdf');r.note('PDF slip download','Download PDF slip se file save ho gayi. Phone par rakh sakte hain ya print kar sakte hain.')
   r.nav('My bookings');r.note('My bookings aur status','BOOKED upcoming hai, ACTIVE vehicle andar hai, COMPLETED visit khatam hai aur CANCELLED reservation cancel hai.',seconds=7)
   r.visit(f'/bookings/{upcoming.pk}/');r.note('Reservation cancel karna','Sirf BOOKED reservation cancel hoti hai. Active ya completed booking cancel nahi hoti. Cancel reservation par confirm karein.','button.btn-outline-danger',7);r.page.once('dialog',lambda dialog:dialog.accept());r.click(r.page.get_by_role('button',name='Cancel reservation',exact=True));r.note('Cancellation ke baad','Cancelled booking history mein rahegi. Us time ke liye slot dobara available ho sakta hai.')
   r.nav('Penalties');r.note('Apni penalties dekhein','Yahan apne vehicle ki penalties hain. Admin video ki penalty Paid hai; Staff video wali Pending hai. Payment ke liye parking office se baat karein.',seconds=8);expect(r.page.locator('tr').filter(has_text='Wrong zone parking - demo')).to_contain_text('Paid');expect(r.page.locator('tr').filter(has_text='Restricted area parking - demo')).to_contain_text('Pending')
   r.note('Customer kya nahi kar sakta','Customer penalty add ya Mark paid nahi kar sakta. Late exit par INR 50 per started hour automatic lagta hai.',seconds=7)
   r.logout();r.click(r.page.get_by_role('link',name='Forgot password?',exact=True));r.note('Password bhool gaye?','Registered email daal kar Send reset link karein. Asli inbox delivery ke liye server par SMTP configured hona chahiye.','#id_email',7);r.fill('#id_email','customer@example.com');r.click(r.page.get_by_role('button',name='Send reset link',exact=True));r.note('Reset link kholein','Demo mein temporary email backend use hua hai. Ab us email ke reset link ko khol kar naya password set karenge.',seconds=7)
   link=re.search(r'http://[^\s]+/reset-password/[^\s]+',mail.outbox[-1].body).group();r.page.goto(link,wait_until='networkidle');r.fill('#id_new_password1','Tutorial-Updated-Password-7395');r.fill('#id_new_password2','Tutorial-Updated-Password-7395');r.note('Naya password save karein','Dono fields mein same strong password dein. Save new password ke baad naye password se sign in karein.','#id_new_password2');r.click(r.page.get_by_role('button',name='Save new password',exact=True));r.login('demo_customer','Tutorial-Updated-Password-7395');r.note('Recovery successful','Naye password se dashboard khul gaya. Shared device par kaam ke baad hamesha Log out karein.');r.logout();r.finish()
   browser.close()
 finally:
  server.shutdown();server.server_close();thread.join(timeout=5);connections.close_all()
print('RECORDED',len(results),'role videos',flush=True)
