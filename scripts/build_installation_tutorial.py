"""Build a captioned Windows installation video, command guide and chapter player."""
from pathlib import Path
import sys, json, subprocess, textwrap, html, zipfile
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.artifacts/tutorial_tools'))
import imageio_ffmpeg
OUT=ROOT/'tutorials'; RAW=ROOT/'.artifacts/installation_tutorial'; RAW.mkdir(parents=True,exist_ok=True)
STEM='00_Installation_Tutorial'
slides=[]
def add(title,caption,commands='',notes='',seconds=16,screenshot=None):
 slides.append(dict(title=title,text=caption,commands=commands,notes=notes,seconds=seconds,screenshot=screenshot))
add('Apne PC par project setup karein','Windows PC ke liye step-by-step Hinglish installation guide. Har step par video pause karke command chalayein.',notes='Python > Project folder > Environment > Packages > Database > Admin > Runserver\nVisual command tutorial | Screen captions | Audio narration nahi hai',seconds=12)
add('01  Python install karein','Browser mein python.org/downloads/ kholein. Python Install Manager download karke Install karein. Phir naya PowerShell kholein.', 'https://www.python.org/downloads/\n\npy install 3.14\npy -3.14 --version', 'py install command Python Install Manager ke liye hai.\nAgar Python 3.14 pehle se installed hai, version check karke aage badhein.',22)
add('02  Project ko extract karein','Project ZIP par right-click > Extract All karein. Extracted folder mein manage.py aur requirements.txt dikhne chahiye.',notes='Example folder: C:\\Projects\\parking_project\nFolder ke andar: manage.py | parking | parking_project | templates | static\nNaye PC par purani .venv copy karne ke bajaye nayi environment banayein.',seconds=17)
add('03  PowerShell sahi folder mein kholein','Start menu se PowerShell kholein. Neeche example path ko apne extracted project ke actual path se badlein.', 'cd "C:\\Projects\\parking_project"\nGet-ChildItem manage.py, requirements.txt', 'Dono files list honi chahiye. manage.py nahi mile to project ke andar sahi folder kholein.',18)
add('04  Virtual environment banayein','Is command se project ke packages ke liye .venv folder banega. Command poori hone tak wait karein.', 'py -3.14 -m venv .venv', 'Pehle se isi PC par working .venv hai to dobara banana zaroori nahi.\nCommand successfully complete hone par aksar koi message nahi aata.',16)
add('05  Environment activate karein','PowerShell mein activation command chalayein. Prompt mein (.venv) aa sakta hai; Python ka path bhi verify karein.', '.\\.venv\\Scripts\\Activate.ps1\npython -c "import sys; print(sys.executable)"', 'Python ka path project ke .venv\\Scripts\\python.exe par end hona chahiye.\nCMD use kar rahe hain? Activation: .venv\\Scripts\\activate.bat',19)
add('06  Activation blocked ho to','Running scripts is disabled aaye to activation ke bina bhi setup kar sakte hain. Har python command mein poora environment path use karein.', '.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt\n.\\.venv\\Scripts\\python.exe manage.py migrate', 'Aage ke slides mein python ka matlab isi .venv ka Python hai.\nExample: python manage.py runserver ki jagah\n.\\.venv\\Scripts\\python.exe manage.py runserver',21)
add('07  App packages install karein','Internet connected rakhein. Ye commands ek-ek karke chalayein; installation finish hone aur prompt wapas aane ka wait karein.', 'python -m pip install --upgrade pip\npython -m pip install -r requirements.txt\npython -m pip check', 'App packages: Django, reportlab, django-unfold.\nDependencies automatically install hoti hain. Version list: python -m pip list',21)
add('08  Database migration apply karein','Database tables banane/update karne ke liye migrate chalayein. SQLite use hota hai; alag database server install nahi karna.', 'python manage.py migrate\npython manage.py showmigrations', 'Applied migrations ke saamne [X] dikhega.\nExisting db.sqlite3 mein data ho to usse delete na karein.',18)
add('09  Makemigrations kab chalana hai?','Normal installation mein existing migrations apply karna kaafi hai. Models mein changes karein tab ye commands use karein.', 'python manage.py makemigrations parking\npython manage.py migrate\npython manage.py check', 'No changes detected aana normal hai jab models change nahi hue.\nSystem check mein issue aaye to terminal ka error padhein.',18)
add('10  Admin account banayein','Command chalakar apna username, email aur strong password enter karein. Password type karte waqt characters nahi dikhte.', 'python manage.py createsuperuser', 'Username: apna admin username\nEmail address: apni email\nPassword + Password (again): apna password\nExisting admin hai to dobara banana zaroori nahi.',22)
add('11  Sample parking spaces banayein','Shuruat ke liye Zone A aur Zone B mein 12-12 slots banayein. Baad mein admin se apne zones/spaces add kar sakte hain.', 'python manage.py setup_parking', 'Ye optional step hai. Command dobara chalane par existing passwords reset nahi hote.',15)
add('12  Server start karein','Command chalayein aur PowerShell window khuli rakhein. Browser mein local address kholein.', 'python manage.py runserver\n\nhttp://127.0.0.1:8000/', 'Server stop karna ho to terminal mein Ctrl+C dabayein.\nYe local development setup hai.',17)
add('13  Admin login kholein','Browser mein /admin-login/ kholein. createsuperuser mein banaya hua apna username aur password enter karke sign in karein.',notes='http://127.0.0.1:8000/admin-login/\nNeeche app ka demo login screen hai; apne credentials use karein.',seconds=18,screenshot='admin-login-desktop.png')
add('14  Dashboard se setup complete karein','Customers & staff se Staff account banayein. Zones & spaces mein parking layout check karein. Staff/customer normal Sign in use karte hain.',notes='Customer signup: /register/ | Staff/customer login: /login/\nNeeche sample-data dashboard hai; aapke PC par counts alag honge.',seconds=19,screenshot='admin-dashboard-desktop.png')
add('15  Pehli booking kaise karein','Admin/staff New booking mein customer ka naam aur vehicle number dein. Date, From/To time aur available slot choose karein.',notes='Walk-in ke liye customer login banana zaroori nahi.\nGate entry: booking wale din kisi bhi time, jab slot khaali ho.\nLate checkout: selected To time ke baad INR 50 per started hour.',seconds=17)
add('16  Agli baar project kaise chalayein','Har naye terminal mein project folder kholein, environment activate karein aur server start karein. Roz installation repeat nahi karna.', 'cd "C:\\Projects\\parking_project"\n.\\.venv\\Scripts\\Activate.ps1\npython manage.py runserver', 'Kaam khatam: Ctrl+C se server stop karein, phir deactivate command chalayein.',19)
add('17  Common errors ke fixes','Port busy, missing package ya admin password bhoolne par relevant command use karein.', 'python manage.py runserver 8001\npython -m pip install -r requirements.txt\npython manage.py changepassword YOUR_USERNAME', 'Port 8001 use kiya? Browser: http://127.0.0.1:8001/\nNo module named django: .venv activate karke packages install karein.\nYOUR_USERNAME ki jagah apna existing admin username likhein.',23)
add('18  Optional testing packages','App chalane ke liye ye step optional hai. Developer tests ke liye development packages install karein.', 'python -m pip install -r requirements-dev.txt\npython manage.py test parking\npython -m pip list', 'requirements-installed.txt mein current environment ka exact package snapshot hai.\nBrowser tests ke liye Google Chrome bhi installed hona chahiye.',18)
add('Setup complete!','Ab browser mein app use karein. Commands ke liye Installation_Guide.md aur project README.md kholein.',notes='Admin / Staff / Customer ke videos isi tutorials folder mein hain.\nSTART_HERE.html kholkar chapter-wise video dekhein.\nPython source: docs.python.org/3/using/windows.html',seconds=12)
W,H=1440,900
fontdir=Path('C:/Windows/Fonts')
def font(size,bold=False,mono=False): return ImageFont.truetype(str(fontdir/('consola.ttf' if mono else 'calibrib.ttf' if bold else 'calibri.ttf')),size)
def wrapped(draw,text,xy,f,color,width,gap=9):
 x,y=xy
 for para in text.split('\n'):
  words=para.split(); line=''
  for word in words:
   candidate=(line+' '+word).strip()
   if draw.textlength(candidate,font=f)>width and line:
    draw.text((x,y),line,font=f,fill=color);y+=f.size+gap;line=word
   else:line=candidate
  draw.text((x,y),line,font=f,fill=color);y+=f.size+gap
 return y
chapters=[];elapsed=0
for i,s in enumerate(slides):
 im=Image.new('RGB',(W,H),'#f2f5fa');d=ImageDraw.Draw(im)
 d.rectangle((0,0,W,80),fill='#122139');d.text((48,23),'SMART CAMPUS PARKING  |  PC INSTALLATION',font=font(28,True),fill='white')
 d.text((1170,27),f'{i+1:02} / {len(slides):02}',font=font(25),fill='#bde6da')
 d.text((50,108),s['title'],font=font(45,True),fill='#122139')
 y=wrapped(d,s['text'],(52,178),font(29),'#374761',1320,9)
 top=max(300,y+28)
 if s['screenshot']:
  src=Image.open(ROOT/'.artifacts/ui'/s['screenshot']).convert('RGB')
  src=src.crop((0,0,src.width,min(src.height,1000)))
  src=ImageOps.contain(src,(1300,410));im.paste(src,((W-src.width)//2,top))
  wrapped(d,s['notes'],(55,top+425),font(24),'#374761',1310,5)
 elif s['commands']:
  lines=s['commands'].splitlines();fs=29
  while max(d.textlength(line,font=font(fs,mono=True)) for line in lines)>1240:fs-=1
  boxh=len(lines)*(fs+15)+72
  d.rounded_rectangle((50,top,1390,top+boxh),radius=18,fill='#15243c')
  for j,line in enumerate(lines):d.text((82,top+34+j*(fs+15)),line,font=font(fs,mono=True),fill='#b4f1d8')
  bottom=wrapped(d,s['notes'],(55,top+boxh+30),font(27),'#374761',1310,9)
  assert bottom<840,(s['title'],bottom)
 else:
  d.rounded_rectangle((50,top,1390,780),radius=18,fill='white')
  wrapped(d,s['notes'],(85,top+40),font(32),'#273d5a',1260,24)
 d.rectangle((0,860,W,900),fill='#122139');d.rectangle((0,856,int(W*(i+1)/len(slides)),860),fill='#17ad8a')
 d.text((48,869),'HINGLISH CAPTIONS  |  Pause karein > command type karein > Enter dabayein',font=font(21),fill='white')
 im.save(RAW/f'{i:02}.png')
 chapters.append(dict(start=elapsed,title=s['title'],text=s['text']));elapsed+=s['seconds']
concat=[]
for i,s in enumerate(slides):concat += [f"file '{i:02}.png'",f"duration {s['seconds']}"]
concat.append(f"file '{len(slides)-1:02}.png'")
(RAW/'frames.txt').write_text('\n'.join(concat),encoding='utf-8')
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(RAW/'frames.txt'),'-t',str(elapsed),'-vf','fps=25','-c:v','libx264','-preset','ultrafast','-tune','stillimage','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(OUT/(STEM+'.mp4'))],check=True)
def stamp(t):return f'{int(t//3600):02}:{int(t%3600//60):02}:{int(t%60):02},000'
srt=[];guide=['# Windows PC Installation - Hinglish Tutorial','','Video: **00_Installation_Tutorial.mp4**. Visual command guide with captions; no audio narration. Video ko pause karke commands chalayein. Commands mein example folder path apne PC ke path se replace karein.','']
for i,(s,ch) in enumerate(zip(slides,chapters)):
 end=chapters[i+1]['start'] if i+1<len(chapters) else elapsed
 srt.append(f'{i+1}\n{stamp(ch["start"])} --> {stamp(end)}\n{s["title"]}\n{s["text"]}\n')
 guide += [f'## {ch["start"]//60:02}:{ch["start"]%60:02} - {s["title"]}',s['text'],'']
 if s['commands']:guide+=['```powershell',s['commands'],'```','']
 guide += [s['notes'],'']
guide+=['## Official Python instructions','Python installation steps: [Using Python on Windows](https://docs.python.org/3/using/windows.html). Download from [python.org](https://www.python.org/downloads/).','The app screenshots contain temporary demo data. The video illustrates the commands; it does not install software on the viewer\'s computer.']
(OUT/(STEM+'.srt')).write_text('\n'.join(srt),encoding='utf-8')
(OUT/'Installation_Guide.md').write_text('\n'.join(guide),encoding='utf-8')
item=dict(role='INSTALLATION',stem=STEM,duration=elapsed,chapters=chapters)
(OUT/'installation_chapters.json').write_text(json.dumps(item,indent=2),encoding='utf-8')
# Preserve previous role videos and add installation to their existing local player.
p=OUT/'START_HERE.html';page=p.read_text(encoding='utf-8');start=page.index('const videos=')+len('const videos=');end=page.index(';const player=',start)
items=json.loads(page[start:end]);items=[item]+[v for v in items if v['stem']!=STEM]
page=page[:start]+json.dumps(items).replace('</','<\\/')+page[end:]
page=page.replace('Admin \u2022 Staff \u2022 Customer','Installation \u2022 Admin \u2022 Staff \u2022 Customer')
p.write_text(page,encoding='utf-8')
with zipfile.ZipFile(OUT/'Installation_Tutorial.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for name in [STEM+'.mp4',STEM+'.srt','Installation_Guide.md']:z.write(OUT/name,name)
 for name in ['README.md','requirements.txt','requirements-dev.txt','requirements-installed.txt']:z.write(ROOT/name,name)
# Refresh the existing bundle so it also includes the new video.
with zipfile.ZipFile(OUT/'All_Tutorials.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p in OUT.iterdir():
  if p.suffix in ['.mp4','.srt','.pdf','.html','.md','.json']:z.write(p,p.name)
print(json.dumps({'video':str(OUT/(STEM+'.mp4')),'seconds':elapsed,'chapters':len(chapters),'size_mb':round((OUT/(STEM+'.mp4')).stat().st_size/1024**2,1)}),flush=True)
