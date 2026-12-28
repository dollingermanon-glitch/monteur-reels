import subprocess,glob,json,sys
from segs import S
V=glob.glob('/mnt/user-data/uploads/*/*.MOV')[0]
# marges de fin selon la queue réelle de chaque mot
FPS=30; out=[];n=0
for k,(s,e) in enumerate(S):
    a=s-.05; b=e+.17
    if k+1<len(S) and S[k+1][0]-e<.7: b=min(b,S[k+1][0]-.05); 
    if k==len(S)-1: b=e+.75
    f=round((b-a)*FPS); out.append(dict(a=round(a,4),f=f,n0=n)); n+=f
json.dump(out,open('cut.json','w')); print(n,n/FPS)
fv=[];fa=[]
for k,o in enumerate(out):
    d=o['f']/FPS;a=o['a']
    fa.append(f"[0:a]atrim={a}:{a+d},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={d-.03}:d=0.03[a{k}]")
f=';'.join(fa)+';'+''.join(f'[a{k}]' for k in range(len(out)))+f'concat=n={len(out)}:v=0:a=1,highpass=f=70,loudnorm=I=-15:TP=-1.5:LRA=8,aresample=48000[a]'
subprocess.run(['ffmpeg','-v','error','-y','-i',V,'-filter_complex',f,'-map','[a]','voix.wav'],check=True)
import os;os.makedirs('base',exist_ok=True)
from concurrent.futures import ThreadPoolExecutor
def go(o):
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(o['a']),'-i',V,'-an','-vf',"fps=30,eq=contrast=1.05:brightness=0.025:saturation=1.08:gamma=1.04,scale=1080:1920:out_color_matrix=bt601:out_range=pc,format=yuvj420p",'-frames:v',str(o['f']),'-start_number',str(o['n0']),'-q:v','1','base/%05d.jpg'],check=True)
with ThreadPoolExecutor(3) as p:list(p.map(go,out))
