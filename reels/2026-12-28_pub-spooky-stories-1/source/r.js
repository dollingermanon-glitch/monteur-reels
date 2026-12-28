const {chromium}=require('playwright');const fs=require('fs'),{spawn}=require('child_process');
(async()=>{const [,,mode,...a]=process.argv,D=__dirname+'/work/';const tl=JSON.parse(fs.readFileSync(D+'tl.json'));tl.nf=fs.readdirSync(D+'fr').length;
const b=await chromium.launch({args:['--allow-file-access-from-files']}),p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file://'+D+'index.html');const I=await p.evaluate(t=>init(t),tl);
if(mode=='stills'){console.log(I.caps.join('\n'));fs.writeFileSync(D+'sfx.json',JSON.stringify(I.SFX));for(const t of a){await p.evaluate(f=>seek(f),Math.round(t*30));await p.screenshot({path:D+`s_${(+t).toFixed(2).padStart(5,'0')}.jpg`,type:'jpeg',quality:80})}}
else{const [s,e,o]=[+a[0],Math.min(+a[1],tl.nf),a[2]];const f=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','13','-pix_fmt','yuv420p','-threads','2',o]);
for(let i=s;i<e;i++){await p.evaluate(f=>seek(f),i);const q=await p.screenshot({type:'jpeg',quality:95});if(!f.stdin.write(q))await new Promise(r=>f.stdin.once('drain',r))}f.stdin.end();await new Promise(r=>f.on('close',r))}
await b.close()})()
