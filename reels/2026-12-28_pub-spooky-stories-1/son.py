"""Voix + bruitages → mix.wav"""
import subprocess,re
X='../../tools/sfx/'
wo=[1.88,4.83,7.3,10.17,11.47,15.4,18.73,22.57,26.52,29.73,31.94,33.47,36.53,40.97]
po=[2.35,2.92,6.7]+[7.75+i*.24 for i in range(6)]+[14.5,19.6,19.78,19.96,22,23.7,25.4]+[29.9+i*.13 for i in range(6)]+[37,38.64,38.74,38.84,43.25]
no=[.05,12.1,13.5,17.38,32.48,42.26]
ev=[(max(0,t-.06),'woosh',.3) for t in wo]+[(t,'pop',.2) for t in po]+[(t,'notif1',.28) for t in no]+[(20.52,'click1',.4),(28.95,'click2',.4),(39.4,'click1',.4),(35.1,'typing1',.35)]
c=['ffmpeg','-loglevel','error','-y','-i','VOIX']
for t,n,g in ev:c+=['-i',X+n+'.mp3']
f='[0:a]highpass=f=75,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000[v];'
for i,(t,n,g) in enumerate(ev,1):f+=f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{.8 if n=='typing1' else 2},volume={g},adelay={int(t*1000)}:all=1[s{i}];"
f+='[v]'+''.join(f'[s{i}]' for i in range(1,len(ev)+1))+f'amix=inputs={len(ev)+1}:normalize=0:duration=first,alimiter=limit=0.89:level=0[o]'
import sys;c[5]=sys.argv[1]
subprocess.check_call(c+['-filter_complex',f,'-map','[o]',sys.argv[2]])
