"""Shared scoring and fixed policy, usable without the HTTP layer."""
import json
import math
from pathlib import Path

ACTIONS = ('ALLOW', 'STEP-UP', 'HOLD', 'BLOCK')
FRICTION = (0, 20, 150, 500)
RESIDUAL = (1, .30, .10, 0)
ACTORS = ('Human', 'Scripted bot', 'LLM agent')
CATALOG = {'Aster-electric':'utility', 'Meridian-electric':'utility', 'Cedar-shop':'retail'}
MODEL = Path(__file__).resolve().parents[1] / 'evidence/model.json'


def features(amount, cap, used, frequency, category, count, days, median):
    base = [math.log1p(amount/100), amount/cap, used/frequency, int(category=='retail'), int(count==0)]
    history = [math.log1p(count), math.log1p(days or 0), math.log((amount+1)/(median+1)) if median else 0]
    return base, base+history


def actor_features(events):
    gaps = [max(0,b['timestamp_ms']-a['timestamp_ms']) for a,b in zip(events,events[1:])]
    return [math.log1p(len(events)), math.log1p(sum(gaps)/max(1,len(gaps))),
            sum(e['type']=='api_call' for e in events)/len(events),
            sum(e['type']=='keystroke' for e in events)/len(events)]


def linear(model, x):
    return [bias+sum(w*(v-m)/s for w,v,m,s in zip(row,x,model['mean'],model['scale']))
            for row,bias in zip(model['coef'],model['bias'])]


def predict(model, x):
    z=linear(model,x)[0]*model['slope']+model['offset']
    return 1/(1+math.exp(-max(-60,min(60,z))))


def decide(p, amount, friction=FRICTION, residual=RESIDUAL):
    if p is None:
        return 'HOLD'
    expected=[(1-p)*l+p*r*amount/100 for l,r in zip(friction,residual)]
    return ACTIONS[min(range(4),key=expected.__getitem__)]


def load_model(path=MODEL):
    return json.loads(Path(path).read_text())
