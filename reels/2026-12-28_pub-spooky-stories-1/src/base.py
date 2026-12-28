# Montage de base (plans coupés, zooms, écran partagé) + son
import json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
src=sys.argv[1]
d=json.load(open("work/tl.json"))
COL="eq=brightness=0.035:contrast=1.04:saturation=1.10:gamma=1.06"
def v(s):
    n=round((s["end"]-s["src"])*30)
    if s["mode"]=="split": f="crop=1080:880:0:290,pad=1080:1920:0:1040:black"
    else:
        z=s["z"]; w=int(1080/z)//2*2; h=int(1920/z)//2*2
        f=f"crop={w}:{h}:{(1080-w)//2}:{int(760-760/z)},scale=1080:1920:flags=lanczos"
    p=f'work/v{s["k"]:02d}.mp4'
    subprocess.run(["ffmpeg","-y","-loglevel","error","-ss",f'{s["src"]:.4f}',"-i","work/norm.mp4","-vf",f"{f},{COL},setsar=1","-frames:v",str(n),"-an","-r","30","-c:v","libx264","-preset","veryfast","-crf","13","-threads","1",p],check=True); return p
with ThreadPoolExecutor(4) as ex: ps=list(ex.map(v,d["shots"]))
open("work/l.txt","w").write("".join(f"file '{p[5:]}'\n" for p in ps))
subprocess.run("ffmpeg -y -loglevel error -f concat -safe 0 -i work/l.txt -c copy work/base.mp4",shell=True,check=True)
fc=""
for s in d["shots"]:
    L=s["end"]-s["src"]
    fc+=f'[0:a]atrim={s["src"]:.4f}:{s["end"]:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={L-.02:.3f}:d=0.02[a{s["k"]}];'
fc+="".join(f'[a{s["k"]}]' for s in d["shots"])+f'concat=n={len(d["shots"])}:v=0:a=1,highpass=f=80,afftdn=nr=8:nf=-50,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2[a]'
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",src,"-filter_complex",fc,"-map","[a]","-ac","2","-ar","48000","work/voix.wav"],check=True)
