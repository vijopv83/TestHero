"""Real Chromium DOM extraction check, without external or localhost navigation."""
import os, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'starter'/'webqa'))
from discovery import DOM_SCRIPT,observe
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}))
    try:
        page=b.new_page(); page.set_content('<h1 id="module">Accounts</h1><form><label for="amount">Amount</label><input id="amount" required value="123456789"><input type="hidden" value="secret"><button id="submit">Submit</button></form><a id="details" href="https://qa.example.test/details">Details</a>')
        raw=page.evaluate(DOM_SCRIPT); s,links=observe(raw,'https://qa.example.test/','app','public:app',True)
        assert len(s['controls'])==4 and '123456789' not in str(s) and 'secret' not in str(s)
        assert links==['https://qa.example.test/details'] and any(x['selector']=='#amount' and x['required'] for x in s['controls'])
        print('PASS: real Chromium DOM extraction, required-field detection and hidden/value exclusion')
    finally: b.close()
