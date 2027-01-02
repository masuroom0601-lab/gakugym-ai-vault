// 絵に文字を重ねる。node overlay.js 作業場所 出力フォルダ 倍率 all|コマ番号(12fps),…   作業場所/o.json(台本と顔の位置)を読む
const {chromium}=require('playwright'),fs=require('fs');const [,,W,od,sc,sel]=process.argv;fs.mkdirSync(od,{recursive:true});
(async()=>{const o=JSON.parse(fs.readFileSync(W+'/o.json')),b=await chromium.launch(),last=Math.round(o.S.total*12)-1,all=sel=='all',N=Math.round(o.S.total*24),P=Math.min(4,require('os').cpus().length),out=[];
const jobs=all?[...Array(N).keys()].map(i=>[i/24,Math.min(last,Math.floor(i/2)),String(i).padStart(4,'0')]):sel.split(',').map((n,i)=>[+n/12+.02,+n,String(i).padStart(2,'0')]);
await Promise.all([...Array(P).keys()].map(async w=>{const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:+sc});p.on('pageerror',e=>{console.error(e);process.exit(1)});await p.goto('file://'+__dirname+'/overlay.html');await p.evaluate(o=>init(o),o);
await p.evaluate(s=>Promise.all([700,800,900].map(w=>document.fonts.load(w+' 40px "M PLUS Rounded 1c"',s))),JSON.stringify(o.S).replace(/[ -~]/g,'')+'0123456789NGOK%.,+-/"');
for(const [t,n,name] of jobs.slice(Math.floor(jobs.length*w/P),Math.floor(jobs.length*(w+1)/P))){await p.evaluate(([t,s])=>seek(t,s),[t,'file://'+W+'/f/'+String(n).padStart(4,'0')+'.jpg']);await p.screenshot({path:`${od}/${name}.jpg`,type:'jpeg',quality:95});if(!all)out.push({n,t,texts:await p.evaluate(()=>texts())})}}));
await b.close();if(!all)fs.writeFileSync(W+'/texts.json',JSON.stringify(out.sort((a,b)=>a.n-b.n)));console.log('文字を重ねた枚数',jobs.length)})().catch(e=>{console.error(e);process.exit(1)})
