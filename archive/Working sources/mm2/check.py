import sqlite3
from pathlib import Path
from fractions import Fraction as F
db=sqlite3.connect(':memory:');db.executescript(Path('work/mm2/schema.sql').read_text());assert db.execute('pragma integrity_check').fetchone()==('ok',)
def row(a,p,friction=1,step=F(3,10),hold=F(1,10)):
 costs=[(1-p)*x*friction+p*y*a for x,y in zip([0,20,150,500],[1,step,hold,0])]
 return [float(c) for c in costs],['allow','step_up','hold','block'][costs.index(min(costs))]
for a,p in [(10000,F(1,1000)),(10000,F(5,100)),(10000,F(2,10)),(10000,F(4,10)),(1000,F(5,100))]:print(a,float(p),row(a,p))
for opts in [{},{'friction':F(1,2)},{'friction':2},{'step':F(1,2)},{'hold':F(1,20)}]:print(opts,row(10000,F(5,100),**opts))
