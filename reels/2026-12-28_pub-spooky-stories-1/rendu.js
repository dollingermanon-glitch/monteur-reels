// node rendu.js <dossier_sortie> [w total | liste de secondes]
const {chromium}=require('playwright'),fs=require('fs');(async()=>{const out=process.argv[2],P=JSON.parse(fs.readFileSync(__dirname+'/plan.json'));fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch({args:['--allow-file-access-from-files']}),p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log(e.message));
await p.goto('file://'+__dirname+'/pub.html');await p.evaluate(x=>init(x),P.plans);
const a=process.argv[3];let fr;if(a=='-w'){const w=+process.argv[4],n=+process.argv[5];fr=[...Array(P.frames).keys()].filter(f=>Math.floor(f*n/P.frames)==w)}else fr=a.split(',').map(s=>Math.round(s*30));
for(const f of fr){await p.evaluate(f=>seek(f),f);await p.screenshot({path:`${out}/${String(f).padStart(5,'0')}.jpg`,type:'jpeg',quality:96})}await b.close()})()
