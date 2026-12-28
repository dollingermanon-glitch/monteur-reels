import json,wave,numpy as np
from faster_whisper import WhisperModel
A=np.frombuffer(wave.open('a.wav').readframes(10**9),np.int16).astype(np.float32)/32768
h=160;n=len(A)//h;db=20*np.log10(np.sqrt((A[:n*h].reshape(n,h)**2).mean(1))+1e-6)
print('pct',np.percentile(db,[5,20,50,80,95]).round(1))
on=np.convolve(db>-42,np.ones(5)/5,'same')>.5
isl=[];
for i in np.flatnonzero(on):
    t=i/100
    if isl and t-isl[-1][1]<.8: isl[-1][1]=t+.01
    else: isl.append([t,t+.01])
isl=[x for x in isl if x[1]-x[0]>.12]
m=WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo",device="cpu",compute_type="int8",cpu_threads=4)
o=[]
for a,b in isl:
    a0=max(0,a-.15);c=np.concatenate([A[int(a0*16000):int((b+.2)*16000)],np.zeros(8000,np.float32)])
    s,_=m.transcribe(c,language="fr",word_timestamps=True,beam_size=2,condition_on_previous_text=False,without_timestamps=False)
    t=''
    for g in s:
        for w in g.words:
            o.append(dict(i=len(o),text=w.word.strip(),start=round(a0+w.start,3),end=round(a0+w.end,3)));t+=f" [{len(o)-1}]{w.word.strip()}"
    print(f"{a:.2f}-{b:.2f}{t}",flush=True)
json.dump(o,open('w2.json','w'),ensure_ascii=False)
np.save('db.npy',db)
