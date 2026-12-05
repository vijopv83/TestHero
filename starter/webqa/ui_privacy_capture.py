"""Conservative private diagnostic screenshot masking, not a safe-sharing guarantee."""
import math
from io import BytesIO
from PIL import Image,ImageDraw

SCAN=r'''() => {
 const list=[...document.querySelectorAll('*')]; if(list.length>5000)return {blocked:true,reason:'dom-budget'};
 const risky=/\b(password|passcode|secret|token|account\s*(?:number|no\.?|id)|aadhaar|aadhar|pan\s*(?:number|no\.?|id)|tax\s*id|ssn|mobile\s*(?:number|no\.?)|phone\s*(?:number|no\.?)|email|customer\s*name|investor\s*name|balance|loan\s*amount|credit\s*card|card\s*number)\b/i;
 const value=/(?:[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|\b(?:\d[ -]?){10,19}\b|\b[A-Z]{5}\d{4}[A-Z]\b)/i;
 const boxes=[];const add=e=>{if(!e)return;let r=e.getBoundingClientRect(),s=getComputedStyle(e);if(r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&r.right>0&&r.bottom>0&&r.left<innerWidth&&r.top<innerHeight)boxes.push([Math.max(0,r.left),Math.max(0,r.top),Math.min(innerWidth,r.right),Math.min(innerHeight,r.bottom)]);};
 for(const e of list){
   if(e.matches('iframe,canvas,video,svg,img,object,embed')||e.shadowRoot){add(e);continue;}
   if(e.matches('input,textarea,select,[contenteditable],[data-sensitive],[data-private],[autocomplete]')){add(e);continue;}
   let direct=[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join(' ').slice(0,4096);
   let label=[e.getAttribute('aria-label'),e.getAttribute('title'),e.getAttribute('id'),e.getAttribute('name'),e.getAttribute('data-field')].filter(Boolean).join(' ').slice(0,2048).replace(/[_-]/g,' ');
   if(value.test(direct)||risky.test(label)||risky.test(direct)){add(e);if(risky.test(direct)&&e.nextElementSibling)add(e.nextElementSibling);if(e.closest('tr,dl'))add(e.closest('tr,dl'));}
 }
 if(boxes.length>1000)return {blocked:true,reason:'mask-budget'};
 return {blocked:false,width:innerWidth,height:innerHeight,boxes:boxes.sort((a,b)=>a.join(',').localeCompare(b.join(',')))};
}'''

def capture(page):
    before=page.evaluate(SCAN)
    if before.get('blocked'):raise ValueError('Diagnostic screenshot withheld: masking budget')
    raw=page.screenshot(animations='disabled',caret='hide',scale='css',timeout=3000)
    after=page.evaluate(SCAN)
    if before!=after:raise ValueError('Diagnostic screenshot withheld: changing mask geometry')
    with Image.open(BytesIO(raw)) as src:
        if src.size!=(before['width'],before['height']) or src.width*src.height>20_000_000:raise ValueError('Diagnostic screenshot withheld: unknown scale')
        im=src.convert('RGB')
    draw=ImageDraw.Draw(im)
    for x1,y1,x2,y2 in before['boxes']:
        draw.rectangle((max(0,math.floor(x1)-2),max(0,math.floor(y1)-2),min(im.width-1,math.ceil(x2)+1),min(im.height-1,math.ceil(y2)+1)),fill='black')
    buf=BytesIO();im.save(buf,format='PNG');return buf.getvalue(),len(before['boxes'])
