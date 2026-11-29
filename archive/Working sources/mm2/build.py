from pathlib import Path
from html import escape
import base64, re, json, sqlite3
from pypdf import PdfReader
exec(Path('work/v2/build.py').read_text().split('ab={}')[0])
w=Path('work/mm2'); root=Path('outputs/Mandate Margin 2.0');out=root/'Official submission'
ps=(w/'body').read_text().strip().split('\n\n');count=sum(len(p.split()) for p in ps)
p=out/'Technical Abstract.pdf';c=canvas.Canvas(str(p),pagesize=A4);c.setTitle('Mandate Margin | Know Your Agent')
for i,ids in enumerate([range(5),range(5,9)],1):
 top('Mandate Margin','Know Your Agent   /   Release safety for delegated bank payments')
 footer(f'ROUND 1 TECHNICAL ABSTRACT    /    {count} WORDS EXCLUDING HEADINGS',f'{i} / 2')
 y=H-136
 for j in ids:
  if j in [0,2,4,5,7]:
   txt(42,y,{0:'The payment decision',2:'Authority and release safety',4:'The value of settled history',5:'Prototype and evaluation',7:'Safeguards and feasibility'}[j],12,'Body-Bold',teal);y-=19
  for line in simpleSplit(ps[j],'Body',10.8,W-84):txt(42,y,line,10.8);y-=15
  y-=10
 assert y>50
 c.showPage()
c.save()
d=out/'Decision Architecture.pdf';c=canvas.Canvas(str(d),pagesize=A4);c.setTitle('Mandate Margin | Decision architecture')
top('Before a delegated payment settles','Mandate Margin   /   From session events to a bank decision')
exec(Path('work/v2/build.py').read_text().split('def box(',1)[0][-0:] if False else 'pass')
src=Path('work/v2/build.py').read_text();exec('def box('+src.split('def box(',1)[1].split('box(42,125',1)[0])
box(42,123,511,59,'Mock bank  /  FastAPI','Human, script or local LLM proposes a payment. Validate one ordered JSON event list. Resolve the authenticated session and canonical payee.')
arr(150,182,201);arr(409,182,201)
box(42,201,210,91,'Actor classification','A logistic model estimates human, scripted bot or LLM agent. The response displays this diagnostic.','#F2F5F6')
box(266,201,287,91,'Bank authority check','Verify holder, signature, expiry, revocation and exact scope. Denied: block. Critical evidence unavailable: hold.')
arr(407,292,309)
box(42,309,511,61,'Eligible request  /  common snapshot','Both policies see the same amount, merchant, payee, new-payee flag, verified provenance and mandatory frequency evidence.')
arr(163,370,389);arr(429,370,389)
box(42,389,249,82,'Base policy','Calibrated logistic risk from current facts. Also used when optional history is unavailable.')
box(304,389,249,82,'History policy','Same learner plus prior recipient recency, frequency and settled amounts. Only past receipts qualify.')
arr(163,471,492);arr(429,471,492)
box(42,492,511,80,'Cost-sensitive decision  /  one active recommendation','Eligible score = rounded 100 × (1 − risk). Price allow, step-up, hold and block. Return actor, safety score, action, ranked reasons and latency. Hard denials and unresolved authority score zero.')
arr(297,572,591)
box(42,591,511,77,'SQLite bank ledger  /  exclusive debit authority','Bind confirmation to the exact payment. Recheck grant, limits, balance and decision freshness in one write transaction. An identical retry returns its receipt.')
box(42,696,511,81,'Independent replay  /  labels revealed after scoring','Freeze both policies and score identical cases. Price every changed action for adverse and legitimate payments. Report net cost per 1,000 eligible payments, interruptions and paired uncertainty.','#FAF3E7',gold)
footer('ROUND 1   /   SYSTEM ARCHITECTURE','1 / 1');c.showPage();c.save()
preview=Image.new('RGB',(1350,640),'white');idx=0
for f in (p,d):
 for pg in pdf.PdfDocument(str(f)):
  a=pg.render(scale=1.3).to_pil()
  if f==d:a.save(w/'diagram.png')
  a.thumbnail((446,635));preview.paste(a,(idx*450,0));idx+=1
preview.save(w/'proof.png')
texts=' '.join(' '.join(pg.extract_text().split()) for pg in PdfReader(p).pages)
for para in ps:assert para in texts
assert 800<=count<=850 and len(PdfReader(d).pages)==1 and len(list(out.iterdir()))==2
style=Path('outputs/Research and decision dossier.html').read_text().split('<style>')[1].split('</style>')[0]
def inline(s):return re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<a href="\2">\1</a>',escape(s))
def table(rows):
 return '<div class="wide"><table>'+''.join('<tr>'+''.join(f'<{tag}>'+inline(cell.strip())+f'</{tag}>' for cell in r.strip('|').split('|'))+'</tr>' for i,r in enumerate(rows) for tag in [('th' if i==0 else 'td')])+'</table></div>'
def code(s):return '<pre>'+escape(s)+'</pre>'
img='<img alt="Mandate Margin scoring and bank enforcement architecture" src="data:image/png;base64,'+base64.b64encode((w/'diagram.png').read_bytes()).decode()+'">'
exec((w/'api.py').read_text())
rows=[];parts=[];nav=[]
for l in (w/'report').read_text().splitlines()+['']:
 if l.startswith('|'):rows.append(l);continue
 if rows:parts.append(table(rows));rows=[]
 if l.startswith('# '):
  t=l[2:];id=t[0];nav.append(f'<a href="#{id}">{inline(t)}</a>');parts.append(f'<h2 id="{id}">{inline(t)}</h2>')
 elif l.startswith('## '):parts.append('<h3>'+inline(l[3:])+'</h3>')
 elif l=='@@ABSTRACT@@':parts.append(f'<p>{count} words excluding headings.</p>'+''.join('<p>'+inline(t)+'</p>' for t in ps))
 elif l=='@@SQL@@':parts.append(code((w/'schema.sql').read_text()))
 elif l=='@@FIG@@':parts.append(img)
 elif l=='@@API@@':
  for title,req,resp in api:parts.append('<details open><summary>'+escape(title)+'</summary>'+code(('Request\n'+json.dumps(req,indent=2)+'\n\n' if req else '')+'Response\n'+json.dumps(resp,indent=2))+'</details>')
 elif l:
  parts.append('<p>'+inline(l)+'</p>')
  if l.startswith('Exact fit order'):parts.append('<details open><summary>Reference fit and inference functions</summary>'+code((w/'fit_recipe.py').read_text())+'</details>')
html='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Mandate Margin 2.0 | Implementation blueprint</title><style>'+style+'pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#edf3f3;padding:16px;font-size:.82rem}summary{color:#086a64;font-weight:bold}details{margin:1em 0}</style><main><small>INTERNAL ENGINEERING DOSSIER   /   29 NOVEMBER 2026</small><h1>Mandate Margin 2.0</h1><p>One question for the finals: when a delegated payment has passed authorization, does its settled recipient history justify changing the bank’s decision?</p><nav>'+''.join(nav)+'</nav>'+''.join(parts)+'</main></html>'
assert len(nav)==10 and '@@' not in html
(root/'Internal'/'Implementation blueprint.html').write_text(html)
print(count, 'words;', len(nav),'sections')
