// node movie.js 声フォルダ コマフォルダ 出力フォルダ 倍率 "cuts" クレジット
const {chromium}=require('playwright'),fs=require('fs');const [,,vd,fd,od,sc,cuts,credit]=process.argv;fs.mkdirSync(od,{recursive:true});
(async()=>{const T=JSON.parse(fs.readFileSync(vd+'/t.json')),N=Math.round(T.total*24),b=await chromium.launch(),W=3;
await Promise.all([...Array(W).keys()].map(async w=>{const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:+sc});await p.goto('file://'+__dirname+'/movie.html');await p.evaluate(a=>init(...a),[T,JSON.parse(cuts),credit]);await p.evaluate(()=>document.fonts.ready);
const nP=fs.readdirSync(fd).length;
for(let i=Math.floor(N*w/W);i<Math.floor(N*(w+1)/W);i++){const k=Math.min(nP-1,Math.floor(i/2));await p.evaluate(([t,s])=>seek(t,s),[i/24,fd+'/'+String(k).padStart(4,'0')+'.jpg']);if(i==Math.floor(N*w/W)){await p.waitForTimeout(400)}await p.screenshot({path:od+'/'+String(i).padStart(4,'0')+'.jpg',type:'jpeg',quality:95})}}));await b.close();console.log('frames',N)})()
