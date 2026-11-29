from pathlib import Path
from html import escape
import re,base64,json
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from PIL import Image
import pypdfium2 as pdf
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont('Body','/System/Library/Fonts/Supplemental/Arial.ttf'))
pdfmetrics.registerFont(TTFont('Body-Bold','/System/Library/Fonts/Supplemental/Arial Bold.ttf'))
w=Path('work/v2');out=Path('outputs/Redesign');W,H=A4
navy='#153344';teal='#00685F';gold='#885517'
def txt(x,y,s,size=10,face='Body',ink=navy):
 c.setFillColor(HexColor(ink));c.setFont(face,size);c.drawString(x,y,s)
def top(s,sub):
 txt(42,H-35,'PERFIOS  ×  IIT BOMBAY TECHFEST     /     FRAUD DETECTION AND PREVENTION',8,'Body-Bold',teal)
 txt(42,H-78,s,26,'Body-Bold');txt(42,H-99,sub,10,'Body')
def footer(s,i):
 c.setStrokeColor(HexColor('#D5E3E0'));c.line(42,47,W-42,47);txt(42,30,s,8,'Body',teal);txt(W-69,30,i,8)
ab={}
for k,title in [('A','Technical abstract'),('B','Recommended abstract')]:
 raw=(w/k).read_text().strip().split('\n\n');blocks=[]
 for b in raw:
  if '\n' in b:blocks.append(b.split('\n',1))
  else:blocks[-1][1]+=' '+b
 count=sum(len(b.split()) for _,b in blocks);ab[k]=(count,blocks);print(k,count)
 c=canvas.Canvas(str(out/(title+'.pdf')),pagesize=A4);c.setTitle('Mandate Margin | '+title)
 breaks=5 if k=='B' else 4
 for i,group in enumerate([blocks[:breaks],blocks[breaks:]],1):
  top('Mandate Margin','The decision value of transaction history in authorized agent payments')
  footer(f'ROUND 1 ABSTRACT   /   {count} WORDS EXCLUDING HEADINGS',str(i)+' / 2')
  y=H-132
  for h,b in group:
   txt(42,y,h,11,'Body-Bold',teal);y-=15
   for l in simpleSplit(b,'Body',10.3,W-84):
    txt(42,y,l,10.3);y-=13.25
   y-=10
  print('bottom',y);assert y>45
  c.showPage()
 c.save()
c=canvas.Canvas(str(out/'One-page architecture.pdf'),pagesize=A4);c.setTitle('Mandate Margin | One decision, two evidence sets')
top('One payment, two evidence sets','Mandate Margin   /   Bank-side decisions for delegated payments')
def box(x,t,width,height,title,lines,fill='#EDF5F3',ink=teal):
 y=H-t;c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor('#C7D6D4'));c.roundRect(x,y-height,width,height,6,fill=1,stroke=1);txt(x+12,y-18,title,12,'Body-Bold',ink)
 v=y-35
 for l in simpleSplit(lines,'Body',10,width-24):txt(x+12,v,l,10);v-=12.5
 assert v>=y-height-7
def arr(x,t,b):
 c.setStrokeColor(HexColor(teal));c.line(x,H-t,x,H-b);c.line(x-3,H-b+4,x,H-b);c.line(x+3,H-b+4,x,H-b)
box(42,125,511,57,'Session events enter the mock bank','Untrusted browser or tool events enter through a validated, ordered JSON list.')
arr(150,182,203);arr(414,182,203)
box(42,203,211,85,'Actor estimate','Human, script or LLM agent. Included in the response as a diagnostic. No debit permission.','#F4F6F7')
box(266,203,287,85,'Bank authority gate','Trusted issuer, holder, scope and ledger. Block a denied request. Hold on missing critical state.')
arr(413,288,308)
box(42,308,511,63,'Eligible payment · same bank-visible facts','Both policies keep amount, payee, merchant, new-payee indicator and the ledger checks required for authority, including frequency.')
arr(166,371,394);arr(427,371,394)
box(42,394,249,78,'Base policy','Calibrated risk using current facts and authority. Price all four actions at the requested amount.')
box(304,394,249,78,'History policy','Same model family plus optional settled amounts, frequency and recency. If missing, use base.')
arr(166,472,492);arr(427,472,492)
box(42,492,511,75,'Scoring response · one active policy','Return actor class, release safety 0–100, action, ranked reasons and latency. Only the active policy recommends a bank action. The shadow decision is read-only.')
arr(297,567,588)
box(42,588,511,66,'Bank-only commit','Only allow can debit. Recheck authority and limits atomically. Bind fresh confirmation to this exact payment. Keep held funds pending review.')
box(42,683,511,89,'Offline evaluation · what changed the decision?','Price both policies on the same locked cases. Reveal private labels only here. Sum gross savings and gross harm across each action change; report net rupees per 1,000 eligible payments and extra legitimate interruptions.','#FAF3E7',gold)
footer('ROUND 1   /   SYSTEM ARCHITECTURE','1 / 1');c.showPage();c.save()
# Reuse shared local document style.
style=Path('outputs/Research and decision dossier.html').read_text().split('<style>')[1].split('</style>')[0]
def inline(s):
 s=escape(s);s=re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',s);return re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<a href="\2">\1</a>',s)
def table(rows):
 return '<div class="wide"><table>'+''.join('<tr>'+''.join(f'<{tag}>'+inline(cell.strip())+f'</{tag}>' for cell in r.strip('|').split('|'))+'</tr>' for i,r in enumerate(rows) for tag in [('th' if i==0 else 'td')])+'</table></div>'
for p in out.glob('*.pdf'):
 d=pdf.PdfDocument(str(p))
 for i,pg in enumerate(d):pg.render(scale=1.2).to_pil().save(w/(p.stem+str(i)+'.png'))
def seqs():
 s=(out/'Payment sequences.md').read_text()
 return ''.join('<details><summary>'+escape(t)+'</summary><pre>'+escape(b)+'</pre></details>' for t,b in re.findall(r'# ([^\n]+)\n```mermaid\n(.*?)```',s,re.S))
nav=[];parts=[];rows=[]
req=[dict(schema_version="1",session_id="s3",event_id="e1",timestamp_ms=1000,seq=1,event_type="transaction",device={"class":"desktop"},client={"surface":"browser","input":"keyboard"},operation="transfer",transaction=dict(request_id="r1",amount_paise=1000000,currency="INR",payee_id="mock-electric-02",new_payee=False,merchant_category="utilities",mandate=None,holder_proof=None))]
resp=dict(agent_class="human",actor_probabilities=[0.83,0.12,0.05],trust_score=100,gate="eligible",support="full",fraud_probability=0.001,action="allow",reasons=[dict(code="DIRECT_AUTH",text="Owner session verified for this payment."),dict(code="PAST_SETTLEMENT",text="The bank has settled payments to this recipient.")],latency_ms=12.0,decision_id="demo-1")
for l in (w/'report').read_text().splitlines()+['']:
 if l.startswith('|'):rows.append(l);continue
 if rows:parts.append(table(rows));rows=[]
 if l.startswith('# '):
  t=l[2:];id='s'+t[:2];nav.append(f'<a href="#{id}">{inline(t)}</a>');parts.append(f'<h2 id="{id}">{inline(t)}</h2>')
 elif l.startswith('## '):parts.append('<h3>'+inline(l[3:])+'</h3>')
 elif l=='@@ABSTRACTS@@':
  for k,(n,b) in ab.items():parts.append('<h3>Version '+k+' · '+str(n)+' words</h3>'+''.join('<h4>'+inline(h)+'</h4><p>'+inline(t)+'</p>' for h,t in b))
 elif l=='@@DIAGRAM@@':
  parts.append('<img alt="Two evidence sets lead to a paired bank decision audit" src="data:image/png;base64,'+base64.b64encode((w/'One-page architecture0.png').read_bytes()).decode()+'"><details><summary>Mermaid flowchart source</summary><pre>'+escape((out/'Decision architecture.mmd').read_text())+'</pre></details>'+seqs())
 elif l=='@@EXAMPLE@@': parts.append('<details open><summary>Illustrative direct-payment request and response · all numerical predictions and timing are examples</summary><pre>'+escape(json.dumps(req,indent=2)+'\n\n'+json.dumps(resp,indent=2))+'</pre></details>')
 elif l: parts.append('<p>'+inline(l)+'</p>')
(out/'Research and engineering review.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Mandate Margin · Engineering review</title><style>'+style+'pre{overflow:auto;font-size:.82rem;padding:15px;background:#eef3f3}details{margin:15px 0}summary{cursor:pointer;color:#00665f}.wide td:first-child{min-width:120px}</style><main><small>PERFIOS × IIT BOMBAY TECHFEST 2026   /   RESEARCH AND ENGINEERING REVIEW</small><h1>Mandate Margin</h1><p>What does a bank gain by consulting settled payment history after a delegated transfer passes authorization?</p><nav>'+''.join(nav)+'</nav>'+''.join(parts)+'</main></html>')
imgs=list(w.glob('*.png'));im=Image.new('RGB',(350*len(imgs),505),'white')
for i,p in enumerate(sorted(imgs)):
 a=Image.open(p);a.thumbnail((346,500));im.paste(a,(350*i,0))
im.save('work/review-v2.jpg')
