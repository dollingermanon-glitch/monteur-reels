// node rendu.js <dossier_sortie> [t1,t2,…]  — sans temps : toutes les images (4 pages en parallèle)
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{const out=process.argv[2];fs.mkdirSync(out,{recursive:true});const d=JSON.parse(fs.readFileSync(__dirname+'/tl.json'));
const list=process.argv[3]?process.argv[3].split(',').map(Number).map(t=>[t,`p_${t.toFixed(2).padStart(5,'0')}.png`]):[...Array(Math.round(d.total*30))].map((_,i)=>[i/30,`f${String(i).padStart(5,'0')}.png`]);
const N=4;await Promise.all([...Array(N)].map(async(_,n)=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));p.on('requestfailed',r=>console.log('KO',r.url()));
await p.goto('file://'+path.join(__dirname,'scene.html'));await p.evaluate(d=>init(d),d);await p.evaluate(async()=>{for(let t=0;t<D.total;t+=.4)seek(t);await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))});await p.waitForTimeout(600);
for(let i=n;i<list.length;i+=N){const f=path.join(out,list[i][1]);if(!process.argv[3]&&fs.existsSync(f)&&fs.statSync(f).size)continue;await p.evaluate(t=>seek(t),list[i][0]);await p.screenshot({path:f,omitBackground:true})}
await b.close()}))})()
