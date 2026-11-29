from pathlib import Path
from html import escape
import re
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab import rl_config
from xml.sax.saxutils import escape as xe
import pypdfium2 as pdf
from PIL import Image,ImageOps
w=Path('work'); out=Path('outputs')
blocks=[s.split('\n',1) for s in (w/'abstract').read_text().strip().split('\n\n')]
blocks[2][1] += ' ' + blocks.pop(3)[0]
words=sum(len(body.split()) for _,body in blocks); print('Abstract body words',words)
navy='#142F41'; teal='#006860'; gray='#496271'; rule='#CDDBDD'
W,H=A4
def color(c):return HexColor(c)
def tx(c,x,y,t,size=11,face='Helvetica',ink=navy):
 c.setFont(face,size);c.setFillColor(color(ink));c.drawString(x,y,t)
def frame(c,k,n):
 tx(c,43,H-35,'PERFIOS  ×  IIT BOMBAY TECHFEST',9,'Helvetica-Bold',teal)
 tx(c,43,29,k,8,'Helvetica',gray);c.setStrokeColor(color(rule));c.line(43,45,W-43,45)
 c.setFont('Helvetica',8);c.drawRightString(W-43,29,n)
def head(c,s,t):
 tx(c,43,H-80,s,28,'Helvetica-Bold');tx(c,43,H-105,t,11,'Helvetica',gray)
p=out/'Round 1 abstract.pdf';c=canvas.Canvas(str(p),pagesize=A4);c.setTitle('Mandate Margin | Round 1 abstract')
for pg,group in enumerate([blocks[:4],blocks[4:]],1):
 frame(c,f'KNOW YOUR AGENT   /   {words} WORDS EXCLUDING HEADINGS',f'{pg} / 2')
 head(c,'Mandate Margin' if pg==1 else 'Mandate Margin  /  Evaluation','Trust scoring for delegated bank payments' if pg==1 else 'What the team will measure and demonstrate')
 y=H-141
 for title,body in group:
  tx(c,43,y,title,11.5,'Helvetica-Bold',teal);y-=17
  for line in simpleSplit(body,'Helvetica',10.8,W-86):
   tx(c,43,y,line,10.8);y-=14.4
  y-=12
 print(pg,'bottom',y)
 assert y>48
 c.showPage()
c.save()
p=out/'Architecture.pdf';c=canvas.Canvas(str(p),pagesize=A4);c.setTitle('Mandate Margin | Decision architecture')
frame(c,'SUBMISSION DIAGRAM   /   PROPOSED ARCHITECTURE','1 / 1')
head(c,'Before the bank releases funds','Mandate Margin   /   Decision path for one mock payment')
def box(x,top,width,height,title,body,fill='#F2F7F7'):
 y=H-top;c.setFillColor(color(fill));c.setStrokeColor(color(rule));c.roundRect(x,y-height,width,height,7,fill=1,stroke=1)
 tx(c,x+12,y-20,title,12,'Helvetica-Bold',teal)
 v=y-37
 for line in simpleSplit(body,'Helvetica',10,width-24):tx(c,x+12,v,line,10);v-=13
 assert v>=y-height-7,(title,v,y-height)
def arrow(x,a,b):
 c.setStrokeColor(color(teal));c.line(x,H-a,x,H-b);c.line(x-3,H-b+4,x,H-b);c.line(x+3,H-b+4,x,H-b)
box(43,132,509,63,'Mock bank · human, script or local Qwen actor','Ordered JSON events plus a proposed payment. The bank stamps the amount, destination and session mode. Typed values and private task labels stay outside the scorer.')
arrow(297,195,215)
box(43,215,509,66,'Validate session and read the pre-payment ledger','FastAPI checks schema and order. Build timing and event-transition summaries. Read only prior payee relationships, history, trusted keys, provenance and grant state.')
for x in [125,298,472]:arrow(x,281,307)
for x,title,body in [(43,'Actor estimate','Multinomial logistic model predicts human, scripted bot or LLM agent. Display this result separately.'),(216,'Authority check','Verify grant, agent binding, payee, amount, merchant, frequency and expiry. Use trusted session mode.'),(389,'Adverse-intent risk','Calibrated logistic model estimates risk from history and provenance. Record leading feature terms.')]:
 box(x,307,163,116,title,body)
for x in [298,472]:arrow(x,423,445)
box(216,445,336,83,'Admissible actions and rupee cost','Definite breach blocks. Unavailable verification holds. On valid authority, minimize expected cost at this amount across allow, step-up, hold and block.')
arrow(124,423,548);arrow(384,528,548)
box(43,548,509,66,'Scoring API response','Actor class, trust 0–100, action, ranked evidence and latency in ms. The actor estimate reaches the response directly; it has no power to grant authority.')
arrow(297,614,634)
box(43,634,509,65,'Mock bank enforcement','Only allow may debit. Recheck grant and limits, then consume the request atomically. Step-up binds fresh customer approval to this exact payment. Hold routes to review.')
box(43,718,509,60,'Offline evaluation · labels isolated from scoring','Locked cases and matched pairs compare actor recall, fraud ranking, cost, friction, reason coverage and CPU latency against rules. Tune only on development data.','#F8F5EE')
c.showPage();c.save()
# Render previews and include diagram in HTML as a self-contained image.
import base64
for name in ('Round 1 abstract','Architecture'):
 d=pdf.PdfDocument(str(out/(name+'.pdf')))
 for i,page in enumerate(d):
  img=page.render(scale=1.25).to_pil();img.save(w/(name+str(i)+'.png'))
data=(w/'Architecture0.png').read_bytes()
def inline(s):
 s=escape(s);return re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<a href="\2">\1</a>',s)
def table(rows):
 return '<div class="wide"><table>'+''.join('<tr>'+''.join(f'<{tag}>'+inline(cell.strip())+f'</{tag}>' for cell in r.strip('|').split('|'))+'</tr>' for i,r in enumerate(rows) for tag in [('th' if i==0 else 'td')])+'</table></div>'
d=(w/'dossier').read_text()
scores=[('A1', [4,5,5,3,3,4,5,4,5,5]),('A2',[3,4,4,4,3,3,4,4,4,4]),('A3',[3,4,5,4,3,3,5,4,5,4]),('A4',[4,4,3,2,1,2,3,3,2,3]),('B1',[4,5,5,4,4,5,5,5,5,5]),('B2',[3,4,4,4,4,3,3,5,4,4]),('B3',[3,4,4,3,3,3,4,4,4,4]),('B4',[4,5,4,3,3,4,4,4,4,5])]
d=d.replace('@@SCORES@@','\n'.join('|'+n+'|'+ '|'.join(map(str,a))+'|'+str(sum(x*y for x,y in zip(a,[2,2,2,2,1,2,2,1,2,1])))+'|' for n,a in scores))
rows=[]; parts=[]; nav=[]
for l in d.splitlines()+['']:
 if l.startswith('|'):rows.append(l);continue
 if rows:parts.append(table(rows));rows=[]
 if l.startswith('# '):
  title=l[2:];i=len(nav)+1;nav.append(f'<a href="#phase{i}">{inline(title)}</a>');parts.append(f'<h2 id="phase{i}">{inline(title)}</h2>')
 elif l.startswith('## '):parts.append('<h3>'+inline(l[3:])+'</h3>')
 elif l=='@@ABSTRACT@@':parts.append(f'<p class="note">{words} words, excluding section headings.</p>'+''.join('<h4>'+t+'</h4><p>'+escape(b)+'</p>' for t,b in blocks))
 elif l=='@@DIAGRAM@@':parts.append('<img alt="Bank-side authority and risk decision flow, described in Phase 5" src="data:image/png;base64,'+base64.b64encode(data).decode()+'">')
 elif l:parts.append('<p>'+inline(l)+'</p>')
html='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Mandate Margin | Research and decision dossier</title><style>*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:auto;max-width:1150px;padding:4vw;color:#162f40;font:17px/1.58 system-ui,sans-serif;background:#fdfdfb}h1{font:700 clamp(2.4rem,6vw,4.5rem)/1.05 Georgia,serif;margin:.3em 0}h2{font:700 2.2rem/1.18 Georgia,serif;margin:2.5em 0 .5em;border-top:3px solid #007269;padding-top:.55em}h3{font-size:1.35rem;margin:1.7em 0 .4em}h4{margin-bottom:-.5em;color:#00665f}p{max-width:92ch}.note,small{color:#46636d}nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:6px 22px;margin:25px 0;padding:22px;background:#eaf4f1}a{color:#00655f;text-decoration-thickness:1px;text-underline-offset:3px}.wide{overflow:auto}table{border-collapse:collapse;width:100%;font-size:.9rem;line-height:1.5}td,th{padding:12px;text-align:left;vertical-align:top;border-bottom:1px solid #c9d9d7}th{color:white;background:#194655}tr:nth-child(odd){background:#f0f5f3}img{width:min(100%,740px);border:1px solid #cad7d4}@media print{body{font-size:10pt;max-width:none}h2{break-before:page}tr{break-inside:avoid}nav{display:none}.wide{overflow:visible}a{color:inherit}}</style><main><small>PERFIOS × IIT BOMBAY TECHFEST 2026 &nbsp; / &nbsp; RESEARCH AND SELECTION DOSSIER</small><h1>Mandate Margin</h1><p>When a delegated payment is within scope, how much can a bank gain by checking the customer’s transaction history?</p><nav>'''+''.join(nav)+'</nav>'+''.join(parts)+'</main></html>'
(out/'Research and decision dossier.html').write_text(html)
