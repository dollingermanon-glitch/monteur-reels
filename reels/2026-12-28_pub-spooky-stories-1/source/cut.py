import json,re,numpy as np,subprocess,glob
SRC=glob.glob('/mnt/user-data/uploads/*/IMG_4139.MOV')[0]
db=np.load('db.npy');W=json.load(open('words.json'))
FPS=30
win=[(5.2,7),(11,13.9),(18.7,20.8),(30.7,34.3),(39,40.5),(44.3,50.9),(55.4,56.20),(59.6,61.9),(66.2,68.5),(74.7,75.5),(76.2,78.3),(79.6,83.9),(84.3,87.8),(95.6,99),(103.3,106.8),(111.1,113.4),(114.1,115.1),(116.2,117.3),(122.9,124.4),(134.7,138.8),(142.8,145.1)]
segs=[]
for a,b in win:
    v=[i for i in range(int(a*100),int(b*100)) if db[i]>-46]
    runs=[]
    for i in v:
        if runs and i-runs[-1][1]<=22: runs[-1][1]=i
        else: runs.append([i,i])
    runs=[r for r in runs if r[1]-r[0]>=6]
    for r in runs:
        s,e=max(a,r[0]/100-.06),min(b,r[1]/100+.09)
        segs.append([round(s*FPS)/FPS,round(e*FPS)/FPS])
t=0;out=[]
for s,e in segs:
    out.append(dict(s=s,e=e,ns=round(t,4)));t+=e-s
total=t
fix={0:'3 200',1:'€',4:'heures',23:'te dire',34:'6',54:'ventes',59:'200',60:'€',79:'587',80:'€',70:'stories.',37:'stories',97:'entre',111:'et',121:'et',183:'commencer'}
drop=set(range(72,76))|set(range(165,171))
ws=[]
for w in W:
    if w['i'] in drop: continue
    m=(w['start']+w['end'])/2
    def r(x):
        for o in out:
            if o['s']<=x<=o['e']: return o['ns']+x-o['s']
        c=[o for o in out if o['s']>x]; 
        return c[0]['ns'] if c else total
    x=dict(i=w['i'],t=fix.get(w['i'],w['text']),a=r(w['start']),b=r(w['end']))
    if x['b']<=x['a']: x['b']=x['a']+.05
    if x['t'].startswith("'") and ws: ws[-1]['t']+="’"+x['t'][1:];ws[-1]['b']=x['b'];continue
    if x['t'] in '?!': ws[-1]['t']+=' '+x['t'];continue
    ws.append(x)
json.dump(dict(total=total,segs=out,words=ws),open('work/tl.json','w'),ensure_ascii=False)
print('total',round(total,2),len(out))
print(' '.join(f"{w['i']}:{w['t']}@{w['a']:.2f}" for w in ws));print(out)
f=''.join(f"[0:v]trim={o['s']:.4f}:{o['e']:.4f},setpts=PTS-STARTPTS,fps=30[v{k}];[0:a:0]atrim={o['s']:.4f}:{o['e']:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={o['e']-o['s']-.015:.4f}:d=0.015[a{k}];" for k,o in enumerate(out))
f+=''.join(f'[v{k}][a{k}]' for k in range(len(out)))+f'concat=n={len(out)}:v=1:a=1[v0x][a];[v0x]eq=brightness=0.025:contrast=1.05:saturation=1.08:gamma=1.06[v]'
open('work/fc.txt','w').write(f)
