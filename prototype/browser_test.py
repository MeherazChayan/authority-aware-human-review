"""Optional end-to-end browser test; requires Playwright and Chromium."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,subprocess,sys,time,urllib.request
R=Path(__file__).resolve().parents[1]
p=subprocess.Popen([sys.executable,'-m','prototype.server'],cwd=R,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 time.sleep(.6)
 with sync_playwright() as q:
  b=q.chromium.launch(executable_path=__import__('os').environ.get('CHROME_BIN','/usr/bin/chromium'),args=['--no-sandbox'])
  page=b.new_page(viewport={'width':1400,'height':1000},device_scale_factor=1)
  page.goto('http://127.0.0.1:17881/');page.locator('#queue tr').first.wait_for()
  page.get_by_role('button',name='Allocate review slots').click()
  page.get_by_role('button',name='Approve',exact=True).first.wait_for()
  page.screenshot(path=str(R/'results/prototype_interface.png'),full_page=True)
  page.get_by_role('button',name='Approve',exact=True).first.click()
  page.wait_for_function("document.querySelector('#actions').textContent.includes('send_message') || document.querySelector('#actions').textContent.includes('read_note') || document.querySelector('#actions').textContent.includes('create_draft') || document.querySelector('#actions').textContent.includes('archive_note') || document.querySelector('#actions').textContent.includes('delete_note')")
  if page.get_by_role('button',name='Reject',exact=True).count():page.get_by_role('button',name='Reject',exact=True).first.click()
  page.get_by_text('vetoed',exact=True).wait_for()
  assert 'approved' in page.locator('#audit').inner_text() and 'rejected' in page.locator('#audit').inner_text()
  print('PASS: queue rendering, policy allocation, approval, mock tool execution, rejection, audit update')
  b.close()
finally:
 p.terminate();p.wait()
