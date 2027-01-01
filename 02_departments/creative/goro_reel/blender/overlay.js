// 文字を重ねる。node overlay.js 作業場所 出力フォルダ 倍率 all|コマ番号(12fps),…   作業場所/o.json を読む
const {chromium}=require('playwright'),fs=require('fs');const [,,W,od,sc,sel]=process.argv;fs.mkdirSync(od,{recursive:true});
(async()=>{const o=JSON.parse(fs.readFileSync(W+'/o.json')),b=await chromium.launch(),last=Math.round(o.T.total*12)-1,all=sel=='all',N=Math.round(o.T.total*24);
const jobs=all?[...Array(N).keys()].map(i=>[i/24,Math.min(last,Math.floor(i/2)),String(i).padStart(4,'0')]):sel.split(',').map((n,i)=>[+n/12+.04,+n,String(i).padStart(2,'0')]),P=all?3:1,out=[];
await Promise.all([...Array(P).keys()].map(async w=>{const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:+sc});await p.goto('file://'+__dirname+'/overlay.html');await p.evaluate(o=>init(o),o);await p.evaluate(()=>document.fonts.ready);
const mine=jobs.slice(Math.floor(jobs.length*w/P),Math.floor(jobs.length*(w+1)/P));let first=true;
for(const [t,n,name] of mine){await p.evaluate(([t,s])=>seek(t,s),[t,W+'/f/'+String(n).padStart(4,'0')+'.jpg']);if(first){await p.waitForTimeout(400);first=false}await p.screenshot({path:`${od}/${name}.jpg`,type:'jpeg',quality:95});if(!all)out.push({t,texts:await p.evaluate(()=>texts())})}}));
await b.close();if(!all)fs.writeFileSync(W+'/texts.json',JSON.stringify(out));console.log('文字を重ねた枚数',jobs.length)})().catch(e=>{console.error(e);process.exit(1)})
