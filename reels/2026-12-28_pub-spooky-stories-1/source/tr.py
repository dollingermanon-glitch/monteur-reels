import json,sys
from faster_whisper import WhisperModel
m=WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo",device="cpu",compute_type="int8",cpu_threads=4)
import wave,numpy as np
A=np.frombuffer(wave.open(sys.argv[1]).readframes(10**9),np.int16).astype(np.float32)/32768
s,i=m.transcribe(A,language="fr",word_timestamps=True,beam_size=5,condition_on_previous_text=False,initial_prompt="Euh, alors, Spooky Stories, séquences de stories, Instagram, workbook, solopreneuse.")
o=[]
for g in s:
    print(f"{g.start:.2f} {g.text}",flush=True)
    for w in g.words:o.append(dict(i=len(o),text=w.word.strip(),start=w.start,end=w.end,p=round(w.probability,2)))
json.dump(o,open(sys.argv[2],'w'),ensure_ascii=False)
