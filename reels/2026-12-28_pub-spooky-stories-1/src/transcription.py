import sys,json,numpy as np
from faster_whisper import WhisperModel
A=np.frombuffer(open("a.wav","rb").read()[78:],dtype=np.int16).astype(np.float32)/32768
h=160; r=np.sqrt(np.convolve(A**2,np.ones(400)/400,'same')[::h]+1e-12); db=20*np.log10(r)
print("pct",np.percentile(db,[5,20,50,80,95]))
th=np.percentile(db,95)-27; on=db>th
R=[];i=0
while i<len(on):
    if on[i]:
        j=i
        while j<len(on) and on[j:j+28].any(): j+=1
        if j-i>8: R.append((i/100,j/100))
        i=j
    i+=1
m=WhisperModel("large-v3-turbo",device="cpu",compute_type="int8",cpu_threads=4)
W=[]
for a,b in R:
    a2=max(0,a-.25);b2=b+.25
    c=np.concatenate([np.zeros(4800,np.float32),A[int(a2*16000):int(b2*16000)],np.zeros(8000,np.float32)])
    s,_=m.transcribe(c,language="fr",word_timestamps=True,condition_on_previous_text=False)
    ws=[w for x in s for w in x.words]
    print(f"{a:.2f}-{b:.2f}"," ".join(w.word.strip() for w in ws))
    for w in ws: W.append(dict(text=w.word.strip(),start=round(max(a,w.start-.3+a2),3),end=round(min(b,w.end-.3+a2),3)))
json.dump({"R":R,"W":W},open("reg.json","w"),ensure_ascii=False)
