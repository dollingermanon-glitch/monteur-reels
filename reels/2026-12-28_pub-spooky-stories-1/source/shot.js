const {chromium}=require('playwright'),fs=require('fs');const [,,out,...a]=process.argv;
(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files','--force-color-profile=srgb']});
const ts=a[0]=='all'?Array.from({length:1294},(_,i)=>i).filter(i=>!(a[1])||(i>=+a[1]&&i<+a[2])):a.map(x=>Math.round(x*30));
fs.mkdirSync(out,{recursive:true});let n=0;
await Promise.all([0,1,2,3].map(async()=>{const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file://'+__dirname+'/page.html');await p.evaluate(([c,h])=>init(c,h),[JSON.parse(fs.readFileSync(__dirname+'/cut.json')),JSON.parse(fs.readFileSync(__dirname+'/caps.json'))]);
while(n<ts.length){const f=ts[n++];await p.evaluate(t=>render(t),f/30);await p.screenshot({path:`${out}/${String(f).padStart(5,'0')}.jpg`,type:'jpeg',quality:96})}}));
await b.close()})()
