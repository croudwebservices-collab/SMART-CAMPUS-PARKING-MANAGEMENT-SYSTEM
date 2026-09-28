from pathlib import Path
import sys,subprocess,json,re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.artifacts/tutorial_tools'))
import imageio_ffmpeg
out=ROOT/'tutorials';video=out/'00_Installation_Tutorial.mp4';item=json.loads((out/'installation_chapters.json').read_text())
f=imageio_ffmpeg.get_ffmpeg_exe()
r=subprocess.run([f,'-v','error','-i',str(video),'-f','null','-'],capture_output=True,text=True)
assert r.returncode==0 and not r.stderr,r.stderr
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 page=browser.new_page();page.goto((out/'START_HERE.html').as_uri())
 page.wait_for_function('document.querySelector("video").readyState>=2')
 assert page.locator('#chapters button').count()==20
 duration=page.locator('video').evaluate('v=>v.duration');assert abs(duration-item['duration'])<1
 for index in [1,10,19]:
  page.locator('#chapters button').nth(index).click();page.wait_for_timeout(500)
  assert page.locator('video').evaluate('v=>v.currentTime')>=item['chapters'][index]['start']-.5
 page.locator('video').evaluate('v=>v.pause()')
 page.screenshot(path=str(ROOT/'.artifacts/installation_tutorial/player.png'),full_page=True)
 browser.close()
result={'file':video.name,'duration_seconds':duration,'chapters':20,'decode':'passed','chapter_playback':'passed','size_mb':round(video.stat().st_size/1024**2,1)}
(out/'installation_verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
