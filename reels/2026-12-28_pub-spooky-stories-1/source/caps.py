import json,re
W=json.load(open('wcut.json')); M=[]
for w in W:
    t=w['t'].replace('’',"'")
    if M and (re.match(r"^['\-?!.]",t)): M[-1]['t']+=t; M[-1]['e']=w['e']
    else: M.append(dict(t=t,s=w['s'],e=w['e']))
# une ligne de texte par ligne de sous-titre ; '|' = 2 lignes affichées ensemble ; '*' = ligne rose
T="""Et si je te disais que|t'as *pas besoin
de faire|*plus de vues
sur Instagram|pour faire
*plus de ventes ?
On t'a tellement|*matrixé
avec *les Reels,
que t'en as|*complètement oublié
l'endroit|où tes abonnés
sont les plus|*susceptibles
*d'acheter|chez toi :
*tes stories !
Je suis|quasiment sûre
qu'aujourd'hui|tu passes
*45 minutes|à monter un Reel,
regarder|*tes stats,
et être|*contente
s'il a dépassé|les 1000
ou *2000 vues.
Mais finalement,
*ça change quoi|à ton business ?
Tes Reels, c'est|ce qui permet
aux gens|*de te découvrir.
Mais tes stories,
c'est ce qui va|leur donner envie
de sortir|*la carte bleue.
Encore faut-il|que tu saches
*quoi raconter|dedans.
Et c'est exactement|pour ça
que j'ai créé
*les Spooky Stories.
Je te donne accès
*à 6 séquences|de stories
que moi-même|j'utilise
*pour vendre|sur Instagram.
T'as juste à les|*personnaliser
à ton business
et *les poster.
Et l'idée|qu'il faut poster
*40 stories par jour
pour arriver|à vendre,
ça aussi, c'est|*complètement faux.
Laisse-moi|te montrer
*comment faire.
En plus,|en les récupérant
*maintenant,
tu peux|les tester
déjà *aujourd'hui."""
n=0;out=[]
norm=lambda x:re.sub(r"[^a-zà-ÿ0-9]","",x.lower())
for ln in T.split('\n'):
    L=[]
    for part in ln.split('|'):
        for j,sub in enumerate(re.split(r'(?=\*)',part)):
            if not sub.strip(): continue
            p=sub.startswith('*'); ws=[]
            for x in sub.strip('* ').split():
                if x in '?!:': ws[-1]['t']+='&nbsp;'+x; continue
                m=M[n]; n+=1
                if norm(m['t'])!=norm(x) and norm(x)!='reel': print('ECART',m,x)
                ws.append(dict(t=x,s=m['s'],e=m['e']))
            L.append(dict(p=p,w=ws))
    out.append(dict(s=L[0]['w'][0]['s'],e=L[-1]['w'][-1]['e'],l=L))
print(n,len(M))
for a,b in zip(out,out[1:]): a['e']=b['s']-.04 if b['s']-a['e']<.5 else a['e']+.2
out[-1]['e']=99
json.dump(out,open('caps.json','w'),ensure_ascii=False)
