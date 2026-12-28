import json
d=json.load(open("reg.json")); W=d["W"]
# (début, fin, texte corrigé, mode, zoom) — * = mot clé
T=[(1.39,3.92,"Dis-moi un peu, combien de personnes ont *regardé tes *stories cette semaine","head",1.0),
(6.48,8.30,"sans même savoir ce que tu *vendais ?","split",1.0),
(11.51,12.99,"Parce que pendant que tu te *prends *la *tête, là,","head",1.14),
(15.49,17.16,"à essayer d'attirer des *nouvelles *abonnées","split",1.0),
(20.17,21.11,"avec tes *Reels,","split",1.0),
(23.82,25.38,"t'as *déjà des personnes qui te suivent","head",1.0),
(31.33,35.00,"qui *aiment ton contenu et te font *confiance. Et ça, tu l'oublies *complètement.","head",1.0),
(38.33,41.15,"Mais si tu ne leur donnes jamais une *bonne *raison d'acheter chez toi,","split",1.0),
(43.71,44.56,"*pourquoi est-ce qu'elles le feraient ?","split",1.0),
(50.81,51.37,"Et *non,","head",1.22),
(54.36,56.68,"poster une photo de ton offre avec un *lien *de *paiement,","cut",1.0),
(59.02,60.64,"ça, c'est *pas une stratégie de vente en story,","cut",1.0),
(61.01,61.49,"je te le dis.","head",1.14),
(64.22,65.14,"Dans *Spooky *Stories,","cut",1.0),
(65.50,67.15,"je te donne *6 *séquences de story","split",1.0),
(70.91,71.47,"toutes *prêtes","split",1.0),
(74.39,76.86,"pour vendre *naturellement à ton audience.","split",1.0),
(79.60,81.97,"Tu peux les *récupérer, les *personnaliser","split",1.0),
(84.83,86.96,"et poster ta *première *séquence aujourd'hui.","split",1.0),
(90.61,91.00,"Alors,","head",1.0),
(91.38,92.24,"avant de passer","head",1.0),
(94.33,96.34,"*une *heure à monter ton prochain Reels,","head",1.0),
(100.20,100.99,"*clique juste ici","head",1.18),
(110.96,112.03,"et occupe-toi déjà","head",1.18),
(112.38,114.83,"de *monétiser l'audience que tu as commencé à construire.","split",1.0),
(115.56,116.00,"Et *oui,","head",1.18),
(116.34,119.19,"ça marche aussi si tu as une *petite *audience, surtout si c'est le cas.","head",1.0)]
import math
t=0;shots=[];words=[]
for k,(a,b,tx,mode,z) in enumerate(T):
    ws=[]
    for w in W:
        if a-.02<=w["start"]<b+.02:
            if ws and w["text"][0] in "'-?!’" : ws[-1]["text"]+=w["text"]; ws[-1]["end"]=w["end"]
            else: ws.append(dict(w))
    tg=[]
    for x in tx.split():
        if x in "?!" : tg[-1]+="\u00a0"+x
        else: tg.append(x)
    s=round((a-.06)*30)/30; e=round((b+(.45 if k==len(T)-1 else .09))*30)/30
    if len(tg)!=len(ws):
        print("≠",k,[w["text"] for w in ws],tg)
        L=sum(len(x)+1 for x in tg);p=0;ws=[]
        for x in tg: ws.append(dict(start=a+(b-a)*p/L,end=a+(b-a)*(p+len(x))/L)); p+=len(x)+1
    for x,w in zip(tg,ws):
        words.append(dict(i=len(words),t=x.lstrip("*"),k=x[0]=="*",s=round(t+w["start"]-s,3),e=round(t+w["end"]-s,3),shot=k))
    shots.append(dict(k=k,src=s,end=e,t0=round(t,4),t1=round(t+e-s,4),mode=mode,z=z)); t+=e-s
json.dump(dict(shots=shots,words=words,total=t),open("tl.json","w"),ensure_ascii=False,indent=0)
print("total",t)
for s in shots: print(s["k"],s["mode"],f'{s["t0"]:.2f}-{s["t1"]:.2f}'," ".join(f'{w["t"]}@{w["s"]:.2f}' for w in words if w["shot"]==s["k"]))
