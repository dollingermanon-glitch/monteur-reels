import subprocess
D='/home/user/monteur-reels/tools/sfx/'
E=[(.95,'click2',.3),(2.22,'pop',.4),(3.15,'woosh',.4),(5.12,'click1',.25),(8.15,'notif1',.3),(9.0,'pop',.4),(9.66,'woosh',.4),(11.05,'woosh',.3),(11.25,'timer',.22,1.4),(12.62,'button',.35),(15.0,'pop',.35),(16.6,'notif1',.28),(17.72,'pop',.4),(19.02,'woosh',.35),(19.75,'pop',.25),(20.27,'pop',.2),(21.35,'woosh',.3),(23.2,'button',.4),(24.45,'woosh',.3),(24.65,'typing1',.3,1.05),(27.52,'woosh',.45),(27.75,'notif2',.22,1.4),(28.8,'woosh',.35)]+[(29.1+i*.17,'click2',.28) for i in range(6)]+[(32.5,'woosh',.3),(33.4,'button',.35),(34.52,'button',.35),(34.85,'woosh',.35),(35.05,'typing2',.25,1.1),(38.05,'button',.6),(38.75,'woosh',.3),(40.0,'notif1',.35),(40.75,'notif1',.3)]
c=['ffmpeg','-v','error','-y','-i','voix.wav'];f=[]
for i,x in enumerate(E):
    c+=['-i',D+x[1]+'.mp3'];d=x[3] if len(x)>3 else 3
    f.append(f'[{i+1}:a]atrim=0:{d},afade=t=out:st={d-.1:.2f}:d=0.1,aresample=48000,aformat=channel_layouts=stereo,volume={x[2]},adelay={int(x[0]*1000)}:all=1[s{i}]')
f.append('[0:a]aformat=channel_layouts=stereo[v];[v]'+''.join(f'[s{i}]' for i in range(len(E)))+f'amix=inputs={len(E)+1}:normalize=0:duration=first,alimiter=limit=0.89:level=0[o]')
subprocess.run(c+['-filter_complex',';'.join(f),'-map','[o]','mix.wav'],check=True)
