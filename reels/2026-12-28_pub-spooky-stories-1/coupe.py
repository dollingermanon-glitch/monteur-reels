import json,re,subprocess,sys
exec(open('sil.py').read().split("W=json")[0])
W=json.load(open('w.json'))
FPS=30
PRE,POST=.09,.15
iv=[]
for s,e in segs:
    s,e=max(0,s-PRE),e+POST
    if iv and s-iv[-1][1]<.12: iv[-1][1]=e
    else: iv.append([s,e])
iv=[[round(s*30)/30,round(e*30)/30] for s,e in iv]
t=0;pl=[]
for s,e in iv: pl.append(dict(s=s,e=e,ns=round(t,4)));t+=e-s
def rm(x):
    for p in pl:
        if x<p['s']: return p['ns']
        if x<=p['e']: return p['ns']+x-p['s']
    return t
# snap mots : un mot étalé sur un blanc démarre au début de la parole
for w in W:
    a,b=w['start'],w['end']
    w['ns']=round(rm(a),3);w['ne']=round(max(rm(b),rm(a)+.05),3)
json.dump(dict(plans=pl,words=W,total=round(t,4)),open('plan.json','w'),ensure_ascii=False)
print(t,len(pl))
print([ (p['s'],p['e'],round(p['ns'],2)) for p in pl])
print(' '.join(f"{w['i']}:{w['ns']:.2f}:{w['text']}" for w in W))
