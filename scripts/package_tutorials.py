"""Encode completed role recordings and create a local tutorial player and subtitles."""
from pathlib import Path
import sys,json,subprocess,html,zipfile
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'.artifacts/tutorial_tools'))
import imageio_ffmpeg
FFMPEG=imageio_ffmpeg.get_ffmpeg_exe(); OUT=ROOT/'tutorials'; meta=json.loads((OUT/'tutorial_chapters.json').read_text())
def stamp(seconds):
 ms=round(seconds*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000);return f'{h:02}:{m:02}:{s:02},{ms:03}'
for item in meta:
 target=OUT/(item['stem']+'.mp4')
 if not target.exists() or target.stat().st_mtime<Path(item['source']).stat().st_mtime:
  subprocess.run([FFMPEG,'-hide_banner','-loglevel','error','-y','-i',item['source'],'-an','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-r','25','-movflags','+faststart',str(target)],check=True)
  print('ENCODED',target.name,flush=True)
 srt=[]
 for i,ch in enumerate(item['chapters']):
  end=item['chapters'][i+1]['start'] if i+1<len(item['chapters']) else item['duration']
  srt.append(f'{i+1}\n{stamp(ch["start"])} --> {stamp(end)}\n{ch["title"]}\n{ch["text"]}\n')
 (OUT/(item['stem']+'.srt')).write_text('\n'.join(srt),encoding='utf-8')
 data=subprocess.run([FFMPEG,'-hide_banner','-i',str(target)],capture_output=True,text=True).stderr
 (ROOT/'.artifacts/tutorial_recordings'/(item['stem']+'_metadata.txt')).write_text(data,encoding='utf-8')
 if 'Video: h264' not in data or '1440x900' not in data: raise RuntimeError(data)
print('Encoded videos:',len(meta),flush=True)
# Player embeds the chapter metadata, so opening this HTML requires no web server.
payload=json.dumps([{k:v for k,v in item.items() if k!='source'} for item in meta]).replace('</','<\\/')
page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Parking video tutorials</title><style>*{box-sizing:border-box}body{margin:0;background:#f2f5fa;color:#182239;font:16px Calibri,Arial,sans-serif}header{background:#111827;color:white;padding:28px max(24px,5vw)}h1{margin:0 0 8px;font-size:30px}header p{margin:0;color:#cbd5e1}main{max-width:1500px;margin:auto;padding:24px}nav{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px}button{font:inherit;cursor:pointer;border:1px solid #cbd5e1;background:white;color:#182239;border-radius:10px;padding:12px 20px}button.active{background:#1748a6;color:white}section{display:grid;grid-template-columns:minmax(0,1fr) 310px;gap:24px}video{width:100%;background:#111827;border-radius:12px}aside{background:white;border-radius:12px;padding:20px;max-height:680px;overflow:auto}h2{margin-top:0;font-size:22px}#chapters button{display:block;border:0;text-align:left;padding:9px 0;font-size:15px;width:100%}#chapters button:hover{color:#1748a6}a{color:#1748a6}.note{background:white;border-radius:12px;padding:20px;margin-top:20px;line-height:1.55}@media(max-width:850px){section{grid-template-columns:1fr}aside{max-height:400px}}</style><header><h1>Smart Campus Parking — Video Tutorials</h1><p>Admin • Staff • Customer | Hindi/Hinglish screen captions | Demo data</p></header><main><nav id="roles"></nav><section><div><video id="player" controls preload="metadata"></video><p><a id="download" download>MP4 download</a> &nbsp;|&nbsp; <a id="subtitles" download>Subtitles (.srt)</a></p><div class="note"><strong>Kaise dekhein:</strong> Role choose karein, video play karein aur right side se chapter select karein. Captions video mein lage hue hain; audio narration nahi hai.<br><strong>Demo accounts:</strong> Video ke accounts temporary hain. Apne live app mein apne actual credentials use karein.<br><strong>Penalty:</strong> Admin/staff add kar sakte hain; payment receive hone par sirf admin Mark paid karta hai. Late exit: INR 50 per started hour.</div></div><aside><h2 id="roleTitle">Chapters</h2><div id="chapters"></div></aside></section></main><script>const videos=PAYLOAD;const player=document.getElementById('player');function clock(t){return Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')}function choose(i){let v=videos[i];player.src=v.stem+'.mp4';document.querySelectorAll('nav button').forEach((b,j)=>b.classList.toggle('active',j===i));document.getElementById('roleTitle').textContent=v.role+' chapters';document.getElementById('download').href=v.stem+'.mp4';document.getElementById('subtitles').href=v.stem+'.srt';const list=document.getElementById('chapters');list.replaceChildren();v.chapters.forEach(ch=>{let b=document.createElement('button');b.textContent=clock(ch.start)+'  '+ch.title;b.onclick=()=>{player.currentTime=ch.start;player.play()};list.append(b)})}videos.forEach((v,i)=>{let b=document.createElement('button');b.textContent=v.role+'  ('+clock(v.duration)+')';b.onclick=()=>choose(i);document.getElementById('roles').append(b)});choose(0);</script></html>'''.replace('PAYLOAD',payload)
(OUT/'START_HERE.html').write_text(page,encoding='utf-8')
md=['# Smart Campus Parking - Hindi/Hinglish video tutorials','', 'Open **START_HERE.html** for the chapter-wise video player, or play an MP4 directly.','', 'Captions are embedded in each video. These are screen tutorials without audio narration. All actions use an isolated temporary database; demo credentials do not create accounts in your live app.','']
for item in meta:
 md += [f'## {item["role"]}',f'Video: {item["stem"]}.mp4','']
 for ch in item['chapters']: md.append(f'- {int(ch["start"]//60):02}:{int(ch["start"]%60):02} — {ch["title"]}: {ch["text"]}')
 md.append('')
md+=['## Important workflow notes','- Customer self-registers and manages their own vehicles, bookings and penalties.','- Admin can create customer/staff accounts, configure zones/slots, issue penalties, record payments and export reports.','- Staff can create customer accounts, book for customers, record entry/exit and issue penalties.','- Check-in needs an approved vehicle, active customer and booking valid at the current time.','- Late checkout automatically creates INR 50 per started hour. The late vehicle in the staff video was seeded for demonstration.','- Mark paid records payment already received outside the app. No online payment is collected.','- Real reset-email delivery requires SMTP; the recovery demo uses captured temporary email.','- Sample PDFs in this folder contain demo data only.']
(OUT/'Tutorial_Guide.md').write_text('\n'.join(md),encoding='utf-8')
if len(meta)==3:
 with zipfile.ZipFile(OUT/'All_Tutorials.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
  for p in OUT.iterdir():
   if p.suffix in ['.mp4','.srt','.pdf','.html','.md','.json']: archive.write(p,p.name)
 print('ZIP ready',flush=True)
