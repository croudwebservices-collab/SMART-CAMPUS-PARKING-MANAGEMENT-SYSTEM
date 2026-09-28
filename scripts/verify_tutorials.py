from pathlib import Path
import sys,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.artifacts/tutorial_tools'))
import imageio_ffmpeg
from playwright.sync_api import sync_playwright
from PIL import Image,ImageOps,ImageDraw
OUT=ROOT/'tutorials';RAW=ROOT/'.artifacts/tutorial_recordings';ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
items=json.loads((OUT/'tutorial_chapters.json').read_text())
assert len(items)==3
results=[]
for item in items:
 path=OUT/(item['stem']+'.mp4')
 meta=subprocess.run([ffmpeg,'-hide_banner','-i',str(path)],capture_output=True,text=True).stderr
 match=re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)',meta);assert match,meta
 h,m,s=map(float,match.groups());duration=h*3600+m*60+s
 assert duration>100,(item['role'],duration)
 assert abs(duration-item['duration'])<6,(duration,item['duration'])
 check=subprocess.run([ffmpeg,'-v','error','-i',str(path),'-f','null','-'],capture_output=True,text=True)
 assert check.returncode==0 and not check.stderr,check.stderr
 cards=[]
 for j,fraction in enumerate([.1,.4,.7,.9]):
  frame=RAW/f'{item["stem"]}_frame_{j}.jpg'
  subprocess.run([ffmpeg,'-v','error','-y','-ss',str(duration*fraction),'-i',str(path),'-frames:v','1',str(frame)],check=True)
  with Image.open(frame) as im: cards.append(im.resize((720,450)))
 grid=Image.new('RGB',(1440,900),'white')
 for j,im in enumerate(cards):grid.paste(im,((j%2)*720,(j//2)*450))
 grid.save(RAW/(item['stem']+'_contact_sheet.jpg'))
 results.append({'role':item['role'],'file':path.name,'seconds':round(duration,1),'size_mb':round(path.stat().st_size/1024/1024,1),'chapters':len(item['chapters'])})
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True);page=browser.new_page();page.goto((OUT/'START_HERE.html').as_uri())
 for item in items:
  page.locator('nav button').filter(has_text=item['role']).click()
  page.wait_for_function('document.querySelector("video").readyState >= 2')
  assert page.locator('#chapters button').count()==len(item['chapters'])
  page.locator('#chapters button').nth(2).click();page.wait_for_timeout(1000)
  assert page.locator('video').evaluate('v=>v.currentTime')>=item['chapters'][2]['start']-.5
  page.locator('video').evaluate('v=>v.pause()')
 page.screenshot(path=str(RAW/'tutorial_player.png'),full_page=True);browser.close()
(OUT/'verification.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2));print('PASS: all three MP4 videos decode; local chapter player loads and seeks.')
