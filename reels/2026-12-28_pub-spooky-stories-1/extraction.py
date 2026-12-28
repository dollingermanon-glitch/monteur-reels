import json,subprocess,glob
P=json.load(open('plan.json'));p=P['plans'];p[-1]['e']=round((p[-1]['e']+.3)*30)/30
V=glob.glob('/mnt/user-data/uploads/*/IMG_4140.MOV')[0]
f0=0;v=[]
for q in p:
    n=round((q['e']-q['s'])*30);q['f0']=f0;q['n']=n
    v.append(['ffmpeg','-loglevel','error','-y','-ss',f"{q['s']:.4f}",'-i',V,'-frames:v',str(n),'-vf','fps=30,eq=brightness=0.03:contrast=1.05:saturation=1.08','-q:v','2','-start_number',str(f0),'fr/%05d.jpg']);f0+=n
for i in (range(0,len(v),4) if "-f" in __import__("sys").argv else []):
    for r in [subprocess.Popen(c) for c in v[i:i+4]]: assert r.wait()==0
P['frames']=f0
fc=''.join(f"[0:a]atrim={q['s']:.4f}:{q['e']:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={q['n']/30-.02:.4f}:d=0.02[a{i}];" for i,q in enumerate(p))+''.join(f'[a{i}]' for i in range(len(p)))+f"concat=n={len(p)}:v=0:a=1,aresample=48000[o]"
subprocess.check_call(['ffmpeg','-loglevel','error','-y','-i',V,'-filter_complex',fc,'-map','[o]','-ac','2','voix.wav'])
json.dump(P,open('plan.json','w'),ensure_ascii=False);print(f0,f0/30)
