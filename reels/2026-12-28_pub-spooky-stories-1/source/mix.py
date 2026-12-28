import json,subprocess
X='/home/user/monteur-reels/tools/sfx/';ev=sorted(json.load(open('work/sfx.json')))
i=''.join(f' -i {X}{n}.mp3' for _,n,_ in ev)
f="[0:a]highpass=f=70,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=120:makeup=2,loudnorm=I=-15:TP=-2:LRA=7,aresample=48000[v];"
for k,(t,n,v) in enumerate(ev):
    du='atrim=0:0.8,afade=t=out:st=0.7:d=0.1,' if n=='typing1' else 'atrim=0:1.5,'
    f+=f"[{k+1}:a]{du}aformat=sample_rates=48000:channel_layouts=stereo,volume={v*.55:.3f},adelay={int(t*1000)}|{int(t*1000)}[s{k}];"
f+='[v]'+''.join(f'[s{k}]' for k in range(len(ev)))+f'amix=inputs={len(ev)+1}:normalize=0:duration=first,alimiter=limit=0.84:level=false[a]'
subprocess.run(f'ffmpeg -y -loglevel error -i work/voice2.wav{i} -filter_complex "{f}" -map "[a]" -ar 48000 work/mix.wav',shell=True,check=True)
