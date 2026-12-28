# Assemblage final : base + habillage + voix + bruitages (niveau −14 LUFS)
import json,subprocess,re,sys
d=json.load(open("work/tl.json"));S=d["shots"];out=sys.argv[1];FX="/home/user/monteur-reels/tools/sfx/"
w=lambda k,n:[x for x in d["words"] if x["shot"]==k][n]["s"]
a=lambda k:S[k]["t0"]
E=[(.12,"pop",.4)]+[(max(0,a(k)-.08),"woosh",.3) for k in (1,3,7,10,13,17,18,24)]
E+=[(w(1,1),"notif1",.3),(w(1,4)-.1,"notif1",.4),(w(3,3)+.3,"pop",.25),(a(5)+.1,"pop",.3),(w(6,1),"notif1",.35),(w(6,5),"notif1",.35),(a(8),"pop",.35),(w(10,2),"pop",.35),(w(10,6),"click1",.6),(w(11,2),"click2",.8),(w(11,2)+.13,"click2",.8),(w(18,3),"notif2",.45),(w(24,2),"pop",.3),(w(26,1),"pop",.35),(w(26,8),"notif2",.35)]
E+=[(w(14,3)-.12+i*.27,"pop",.42) for i in range(6)]+[(a(19)+.1,"pop",.3)]
ins=[];fc="";
for i,(t,n,v) in enumerate(E): ins+=["-i",FX+n+".mp3"]; fc+=f"[{i+1}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:1.2,afade=t=out:st=0.9:d=0.3,volume={v},adelay={int(t*1000)}:all=1[s{i}];"
def st(f): 
    e=subprocess.run(["ffmpeg","-hide_banner","-i",f,"-af","loudnorm=I=-14:TP=-1.5:print_format=json","-f","null","-"],capture_output=True,text=True).stderr
    return json.loads(re.findall(r"\{[^{}]+\}",e)[-1])
g=-15-float(st("work/voix.wav")["input_i"])
fc=f"[0:a]volume={g}dB,alimiter=limit=0.8:level=0[v];"+fc+"[v]"+"".join(f"[s{i}]" for i in range(len(E)))+f"amix=inputs={len(E)+1}:normalize=0:duration=first[m]"
subprocess.run(["ffmpeg","-y","-loglevel","error","-i","work/voix.wav",*ins,"-filter_complex",fc,"-map","[m]","-c:a","pcm_f32le","work/mix.wav"],check=True)
g2=-14-float(st("work/mix.wav")["input_i"])
subprocess.run(["ffmpeg","-y","-loglevel","error","-i","work/base.mp4","-framerate","30","-i","work/fr/f%05d.png","-i","work/mix.wav","-filter_complex",f"[0:v][1:v]overlay=format=auto,format=yuv420p[v];[2:a]volume={g2}dB,alimiter=limit=0.82:level=0:attack=2[a]","-map","[v]","-map","[a]","-c:v","libx264","-preset","medium","-crf","16","-profile:v","high","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","aac","-b:a","256k","-ar","48000","-movflags","+faststart",out],check=True)
r=st(out);print("LUFS",r["input_i"],"TP",r["input_tp"])
