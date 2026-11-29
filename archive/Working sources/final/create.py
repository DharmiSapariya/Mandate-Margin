from pathlib import Path
import shutil, pypdfium2 as pdf
from PIL import Image
from pypdf import PdfReader
exec(Path('work/v2/build.py').read_text().split('ab={}')[0])
out=Path('outputs/Official Round 1 Submission')
paragraphs=Path('work/final/body').read_text().strip().split('\n\n')
count=sum(len(p.split()) for p in paragraphs)
p=out/'Mandate Margin - Technical Abstract.pdf'
c=canvas.Canvas(str(p),pagesize=A4);c.setTitle('Mandate Margin | Technical abstract')
for i,ids in enumerate([range(5),range(5,9)],1):
 top('Mandate Margin','Know Your Agent   /   Trust scoring for delegated bank payments')
 footer(f'ROUND 1 TECHNICAL ABSTRACT    /    {count} WORDS EXCLUDING HEADINGS',f'{i} / 2')
 y=H-137
 for j in ids:
  if j in [0,2,4,5,7]:
   txt(42,y,{0:'The payment decision',2:'From session to decision',4:'The value of payment history',5:'Prototype and evaluation',7:'Safeguards and feasibility'}[j],12,'Body-Bold',teal);y-=19
  for line in simpleSplit(paragraphs[j],'Body',11,W-84):
   txt(42,y,line,11);y-=15.5
  y-=10
 print('page',i,'remaining',y);assert y>50
 c.showPage()
c.save()
d=out/'Mandate Margin - Architecture.pdf'
shutil.copyfile('outputs/Redesign/One-page architecture.pdf',d)
assert len(PdfReader(d).pages)==1 and 800<=count<=850
texts=' '.join(' '.join(x.extract_text().split()) for x in PdfReader(p).pages)
for para in paragraphs:assert para in texts
preview=Image.new('RGB',(1350,640),'white')
idx=0
for f in (p,d):
 doc=pdf.PdfDocument(str(f))
 for pg in doc:
  a=pg.render(scale=1.2).to_pil();a.thumbnail((446,635));preview.paste(a,(450*idx,0));idx+=1
preview.save('work/final/proof.png')
print(count,[i.name for i in out.iterdir()])
