/* Monster Aquarium – the living system (pure logic, no DOM). Runs in the page and in Node. */
function createEcosystem(seed0,layout){
"use strict";
let seed=(seed0>>>0)||20261204;
const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
const rr=(a,b)=>a+(b-a)*rnd(),clamp=(v,a,b)=>v<a?a:v>b?b:v,pick=a=>a[Math.floor(rnd()*a.length)];
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
const lerp=(a,b,t)=>a+(b-a)*t;

/* ---------- species ----------
   lvl: rank in the food chain; n: size the population tends to; min: below this, newcomers swim in;
   eats: preference per prey species; dodge: chance to evade a lunge; cruise/sprint in units per second (1 unit ≈ 10 cm) */
const SP={
 prism :{lvl:1,n:13,min:8 ,max:17,len:[.42,.50],cruise:.55,sprint:1.9 ,turn:5.0,dodge:.66,life:[600,1000],clutch:[3,4],care:30,grow:50,incub:[14,20],hr:[-.1,2.9],meal:.8,col:[.45,.9,1.0]},
 shrimp:{lvl:1,n:4 ,min:3 ,max:6 ,len:[.40,.47],cruise:.24,sprint:2.3 ,turn:4.0,dodge:.68,life:[600,1000],clutch:[2,3],care:30,grow:50,incub:[14,20],hr:[-.1,2.4],meal:.7,col:[1.0,.55,.2]},
 puffer:{lvl:1,n:2 ,min:2 ,max:3 ,len:[.48,.56],cruise:.20,sprint:.85 ,turn:2.2,dodge:.20,life:[700,1100],clutch:[1,2],care:34,grow:55,incub:[16,22],hr:[0,2.5],meal:1.0,col:[1.0,.8,.15]},
 squid :{lvl:1,n:3 ,min:2 ,max:4 ,len:[.68,.80],cruise:.30,sprint:2.5 ,turn:3.0,dodge:.55,life:[600,1000],clutch:[2,2],care:32,grow:55,incub:[15,22],hr:[0,2.8],meal:1.0,col:[.8,.4,1.0]},
 blade :{lvl:2,keep:2,n:2 ,min:2 ,max:3 ,len:[1.05,1.22],cruise:.46,sprint:2.35,turn:2.5,dodge:.52,life:[600,1000],clutch:[1,2],care:48,grow:60,incub:[18,24],hr:[0,2.7],meal:1.2,col:[.4,.75,1.0],
         eats:{prism:1.0,shrimp:.9,squid:.6,puffer:.22,horror:.9,maw:.5},sight:5.0,stamina:5.5,hunger:70,reach:.092,digest:[12,22]},
 maw   :{lvl:3,keep:2,n:2 ,min:2 ,max:3 ,len:[1.35,1.52],cruise:.22,sprint:2.15,turn:1.8,dodge:.38,life:[700,1100],clutch:[1,1],care:52,grow:70,incub:[20,26],hr:[0,2.2],meal:1.3,col:[.35,1.0,.8],
         eats:{prism:.7,shrimp:.6,squid:.8,puffer:.3,blade:.8,horror:.9},sight:4.5,stamina:3.4,hunger:80,reach:.082,digest:[14,26]},
 horror:{lvl:4,keep:1,n:1 ,min:1 ,max:2 ,len:[1.92,2.08],cruise:.28,sprint:2.4 ,turn:1.7,dodge:0  ,life:[700,1100],clutch:[1,2],care:60,grow:95,incub:[22,30],hr:[.15,2.3],meal:1.6,col:[1.0,.3,.7],
         eats:{blade:.9,maw:.9,squid:.8,puffer:.35,prism:.3},sight:7.0,stamina:4.0,hunger:80,reach:.048,digest:[16,30]}
};
/* ---------- the two tanks ----------
   wide: 32:9, 12 x 3.375 units. tall: 16:9, 8 x 4.5 units - narrower, so the animals are a little
   smaller and fewer, and large fish separate vertically as well as sideways */
const WORLDS={
 wide:{size:1,pace:1,pop:{},
  humps:[[.55,-4.4,1.9,.2],[.62,4.7,1.7,.25]],
  spawnX:5,spawnZ:[1.1,2.6],xm:5.95,top:3.28,mid:1.9,
  schools:[{x:-1.6,y:.7,z:1.9},{x:2.0,y:1.1,z:1.6}],schoolX:4.3,schoolZ:[1.15,2.55],
  shrimp0:[-4.6,9.2],squid0:[-4.5,9],squidZ:[1.6,2.7],horror0:[-3.4,.55,1.9],maw0:[[3.6,1.2,1.75,3.05],[-1.2,1.9,1.25,.1]],
  shrimpX:5.5,shrimpStep:2.2,roamX:5,roamStep:5,roamZ:[1.0,2.75],bigX:[-4.6,9.2],bigZ:[1.1,2.65],sideX:2.7,sideZ:[1.35,2.65],farGoal:4,
  fade:5.5,out:7,enter:6.1,enterZ:[1.4,2.5],visit:6.9,visitZ:[1.6,2.2],welcome:3,welcomeZ:[1.3,2.3],foodTop:3,
  NEST:{ /* spawning grounds on rocks and coral of the rendered landscape: x, depth, height */
 prism  :[[-1.51,0.21,0.49],[3.13,0.71,0.85],[-0.08,0.52,0.6]],
 shrimp :[[0.32,0.33,0.43],[-3.78,0.33,0.69],[1.56,0.21,0.36]],
 puffer :[[2.08,0.58,0.81],[-0.55,1.27,0.78],[-5.18,0.39,1.13]],
 squid  :[[-2.43,0.58,0.87],[5.28,0.9,1.24],[0.83,0.9,0.52]],
 blade  :[[2.42,0.96,1.24],[-2.14,0.39,0.52],[-0.91,0.77,0.57]],
 maw    :[[-3.63,1.21,1.38],[5.7,0.96,1.49]],
 horror :[[4.15,0.64,1.38],[-4.64,1.08,1.34]]
},
  /* crevices where small prey can vanish (the depth places them behind rock, skull or coral) */
  REFUGE:[[-4.55,2.0,1.05],[-3.35,1.8,.86],[-5.55,1.15,.80],[-2.45,1.05,.62],[2.35,1.2,.72],[3.45,1.75,1.05],[4.35,.75,.78],[5.75,1.7,1.15],[-.35,4.4,1.05]]},
 tall:{size:.86,pace:.9,pop:{prism:{n:10,min:7,max:13},shrimp:{n:3,min:2,max:4},puffer:{n:2,min:1,max:3},squid:{n:2,min:2,max:3}},
  humps:[[.55,-2.933,1.267,.2],[.62,3.133,1.133,.25]],
  spawnX:3.3,spawnZ:[1.2,3.5],xm:3.97,top:4.36,mid:2.4,
  schools:[{x:-1.1,y:.7,z:2.8},{x:1.3,y:1.1,z:1.9}],schoolX:2.8,schoolZ:[1.3,3.5],
  shrimp0:[-3.1,6.2],squid0:[-3,6],squidZ:[1.9,3.6],horror0:[-1.9,.55,2.9],maw0:[[2.2,1.2,3.1,3.05],[-.7,1.7,1.35,.1]],
  shrimpX:3.6,shrimpStep:1.8,roamX:3.35,roamStep:3.4,roamZ:[1.0,3.75],bigX:[-3.0,6.0],bigZ:[1.15,3.7],sideX:.9,sideZ:[1.35,3.7],farGoal:2.8,
  fade:3.7,out:5.2,enter:4.35,enterZ:[1.6,3.4],visit:4.9,visitZ:[2.0,3.2],welcome:2,welcomeZ:[1.5,3.3],foodTop:4.1,
  NEST:{
 prism  :[[-1.3,0.58,0.76],[2.05,0.71,0.9],[-0.06,0.52,0.61]],
 shrimp :[[0.2,0.39,0.43],[-2.6,0.02,0.71],[1.07,0.39,0.69]],
 puffer :[[1.22,0.96,1.18],[-0.41,1.27,0.77],[-3.52,0.46,1.12]],
 squid  :[[-1.67,0.39,0.73],[3.51,0.58,1.56],[0.61,0.96,0.55]],
 blade  :[[1.57,0.96,1.39],[-1.15,0.21,0.48],[-0.45,0.33,0.46]],
 maw    :[[-2.77,0.9,1.24],[3.39,0.9,0.87]],
 horror :[[2.71,0.27,0.96],[-3.13,-0.05,0.97]]
},
  REFUGE:[[-3.05,2.0,1.05],[-2.08,1.8,.86],[-3.78,1.15,.8],[-1.55,1.05,.6],[1.12,1.15,.68],[2.1,1.72,.95],[2.72,.75,.74],[3.92,1.7,1.12],[-.3,4.4,1.05]]}
};
const W=WORLDS[layout]||WORLDS.wide,TALL=W===WORLDS.tall;
for(const k in SP){const S=SP[k];Object.assign(S,W.pop[k]);
 if(W.size!==1){S.len=S.len.map(v=>v*W.size);S.cruise*=W.pace;S.sprint*=W.pace}}
const NEST=W.NEST,REFUGE=W.REFUGE;

const fish=[],clutches=[],pairs=[],scraps=[],food=[],fx=[];
const stats={t:0,targets:{},hunts:{},catches:{},eaten:{},births:{},immigr:{},aged:{},spat:0,ink:0,courtships:0,eggsEaten:0,hatched:0};
const inc=(o,k,n=1)=>{o[k]=(o[k]||0)+n};
let T=0,uid=0,huntCalm=6,wasHunting=false,nextLove=6,visitT=rr(55,90),lastHunter=null;

const floorH=(x,y)=>{let h=.3+.15*clamp(y,-1,6.5);for(const [a,c,w,o] of W.humps)h+=a*Math.exp(-(((x-c)/w)**2))*clamp(y/3+o,0,1);return h};

function make(k,o={}){
 const S=SP[k];
 const f={id:++uid,k,S,x:o.x??rr(-W.spawnX,W.spawnX),y:o.y??rr(.3,2.3),z:o.z??rr(...W.spawnZ),yaw:o.yaw??(rnd()<.5?rr(-.3,.3):Math.PI+rr(-.3,.3)),pitch:0,
  full:rr(S.len[0],S.len[1]),len:0,growth:o.growth??1,age:o.age??0,life:rr(S.life[0],S.life[1]),v:S.cruise,
  hunger:rr(.1,.6),state:'roam',st:0,target:null,threat:null,phase:rr(0,6.3),amp:.03,bend:0,jaw:0,jawGoal:0,
  puff:0,flash:0,love:0,alpha:o.alpha??1,off:[rr(-1,1),rr(-1,1),rr(-1,1)],roamT:0,goal:null,cool:rr(0,4),flick:0,inkCool:rr(0,5),mate:rr(8,50),
  parent:o.parent||null,careT:o.care??0,guard:null,hidden:false,gone:false,school:o.school??0,dodgeT:0,dodgeDir:null,blind:0,stam:S.stamina||3,scale:1,held:null};
 f.len=f.full*sizeOf(f.growth);
 fish.push(f);return f;
}
const sizeOf=g=>.30+.70*g;
const isAdult=f=>f.growth>=.92;
const alive=f=>!f.gone&&f.state!=='dead'&&f.state!=='eaten'&&f.state!=='held';
const count=k=>{let n=0;for(const f of fish)if(f.k===k&&alive(f)&&f.state!=='leave')n++;return n};
const eggsOf=k=>{let n=0;for(const c of clutches)if(c.k===k)n+=c.n;return n};

const schools=W.schools.map((s,i)=>({...s,t:i*5}));

function populate(){
 for(const k in SP){const S=SP[k];
  for(let i=0;i<S.n;i++){
   const o={age:rr(0,S.life[0]*.5)};
   if(k==='prism'){const c=schools[0];o.x=c.x+rr(-1.1,1.1);o.z=c.z+rr(-.45,.45);o.y=c.y+rr(-.35,.45)}
   if(k==='shrimp'){o.x=W.shrimp0[0]+W.shrimp0[1]*(i+rr(.2,.8))/S.n;o.y=rr(-.1,1.2);o.z=floorH(o.x,o.y)+rr(.15,.6)}
   if(k==='squid'){o.x=W.squid0[0]+W.squid0[1]*(i+rr(.2,.8))/S.n;o.z=rr(...W.squidZ)}
   if(k==='horror'){[o.x,o.y,o.z]=W.horror0;o.yaw=.05}
   if(k==='maw'){[o.x,o.y,o.z,o.yaw]=W.maw0[i?1:0]}
   const f=make(k,o);if(S.keep)f.resident=true;
  }
 }
 /* start in the middle of life: a few young, one clutch */
 for(const k of ['blade','prism']){const p=fish.find(f=>f.k===k);
  for(let i=0;i<(k==='blade'?1:2);i++){const j=make(k,{x:p.x+rr(-.5,.5),y:p.y+rr(-.2,.2),z:p.z+rr(-.3,.3),growth:rr(.05,.2),parent:p,care:rr(30,45)});j.hunger=.1;j.state='follow'}
  if(k==='blade'){p.careT=50;p.state='tend'}}
 layEggs('maw',NEST.maw[0],1,null,rr(30,40));
 for(const f of fish)if(f.S.eats&&isAdult(f))f.hunger=rr(.35,.8);
 startCourtship(true);
}

/* ---------- effects (drawn by the page) ---------- */
function burst(type,x,y,z,n,col,pow=1){for(let i=0;i<n&&fx.length<900;i++){
 const a=rr(0,6.283),b=rr(-1,1),s=rr(.1,1)*pow;
 const e={type,x:x+rr(-.04,.04),y:y+rr(-.04,.04),z:z+rr(-.04,.04),vx:Math.cos(a)*s*.55,vy:b*s*.25,vz:Math.sin(a)*s*.45,t:0,life:1,size:.02,col,p:rr(0,6.3)};
 if(type==='scale'){e.life=rr(1.2,3);e.size=rr(.014,.034)}
 else if(type==='bubble'){e.life=rr(1,2.4);e.size=rr(.012,.045);e.vz=Math.abs(e.vz)}
 else if(type==='cloud'){e.life=rr(2.2,4);e.size=rr(.16,.38)*pow;e.vx*=.25;e.vz*=.2}
 else if(type==='ink'){e.life=rr(3.4,5.6);e.size=rr(.18,.56);e.vx*=1.35;e.vz*=1.1}
 else if(type==='spark'){e.life=rr(.8,2);e.size=rr(.018,.05);e.vz=e.vz*.4+.12}
 else if(type==='flash'){e.life=.45;e.size=rr(.18,.3);e.vx=e.vy=e.vz=0}
 else if(type==='sand'){e.life=rr(1,2);e.size=rr(.06,.14);e.vz=Math.abs(e.vz)*.3}
 fx.push(e)}}
function scrap(x,y,z,col){if(scraps.length<40)scraps.push({x,y,z,vx:rr(-.15,.15),life:rr(14,24),size:rr(.025,.055),col,p:rr(0,6.3),rot:rr(0,6.3)})}

/* ---------- reproduction ---------- */
function layEggs(k,site,n,guard,incub){
 const S=SP[k];
 const c={k,x:site[0]+rr(-.08,.08),y:site[1],z:site[2],site,n,t:incub??rr(S.incub[0],S.incub[1]),total:0,age:0,guard,eggs:[]};
 c.total=c.t;
 const r=(k==='horror'?.065:k==='maw'?.052:k==='blade'?.045:k==='squid'?.042:.03)*W.size;
 for(let i=0;i<n*3;i++)c.eggs.push({dx:rr(-1,1)*r*3.2,dz:rr(-.6,1)*r*2.1,dy:rr(-.05,.05),r:r*rr(.8,1.15),p:rr(0,6.3)});
 clutches.push(c);
 if(guard){guard.state='guard';guard.st=0;guard.guard=c;guard.target=null}
 return c;
}
function wantsYoung(k){const S=SP[k];return count(k)+eggsOf(k)+pairs.filter(p=>p.k===k).length*S.clutch[0]*.7<S.n}
function startCourtship(force){
 /* the emptiest niche courts first */
 const cands=[];
 for(const k in SP){const S=SP[k],have=count(k)+eggsOf(k);
  if(S.lvl===4||pairs.some(p=>p.k===k))continue;
  if(have>=S.max)continue;
  const ad=fish.filter(f=>f.k===k&&isAdult(f)&&f.mate<=0&&(f.state==='roam'||f.state==='rest')&&f.careT<=0);
  if(ad.length<2)continue;
  let w=Math.max(0,(S.n-have)/S.n)+(force?.06:0);
  if(S.lvl>1)w*=1.5;
  if(w>0)cands.push({k,ad,w});
 }
 if(!cands.length)return false;
 let sum=cands.reduce((a,c)=>a+c.w,0),r=rnd()*sum,c=cands[0];
 for(const q of cands){r-=q.w;if(r<=0){c=q;break}}
 const a=pick(c.ad);let b=null,bd=1e9;
 for(const o of c.ad)if(o!==a){const d=Math.hypot(o.x-a.x,o.y-a.y,o.z-a.z);if(d<bd){bd=d;b=o}}
 const mx=(a.x+b.x)/2,mz=(a.z+b.z)/2,busy=s=>pairs.some(p=>p.site===s)||clutches.some(q=>q.site===s)?9:0;
 const sites=[...NEST[c.k]].sort((u,v)=>Math.hypot(u[0]-mx,u[2]-mz)+busy(u)-Math.hypot(v[0]-mx,v[2]-mz)-busy(v));
 const site=sites[rnd()<.72||sites.length<2?0:1];
 const p={k:c.k,a,b,site,t:0,phase:'meet',dur:rr(6,8.5),ang:rr(0,6.3),sparkT:0};
 pairs.push(p);
 for(const f of [a,b]){f.state='court';f.st=0;f.pair=p;f.target=null}
 stats.courtships++;
 return true;
}
function endPair(p){for(const f of [p.a,p.b]){if(f.pair===p){f.pair=null;f.love=0;if(f.state==='court'){f.state='roam';f.roamT=0}f.mate=rr(40,80);if(f.visitor&&alive(f)){f.state='leave';f.st=0}}}const i=pairs.indexOf(p);if(i>=0)pairs.splice(i,1)}
function stepPairs(dt){
 for(let i=pairs.length-1;i>=0;i--){const p=pairs[i];
  if(!alive(p.a)||!alive(p.b)||p.a.state!=='court'||p.b.state!=='court'){endPair(p);continue}
  p.t+=dt;
  const cx=p.site[0],cy=p.a.len>1?Math.min(p.site[1],.4):p.site[1],cz=p.site[2]+.28+p.a.len*(p.a.len>1?.32:.22);
  if(p.phase==='meet'){
   const near=Math.hypot(p.a.x-cx,p.a.z-cz)<p.a.len*1.1+.45&&Math.hypot(p.b.x-cx,p.b.z-cz)<p.b.len*1.1+.45;
   if(near){p.phase='dance';p.t=0}else if(p.t>(p.k==='horror'?45:24)){stats.lost=(stats.lost||0)+1;endPair(p)}
  }else{
   p.ang+=dt*(1.9-.35*SP[p.k].lvl*.5);
   p.a.love=p.b.love=Math.min(1,p.t/1.5);
   p.sparkT-=dt;if(p.sparkT<0){p.sparkT=.3;burst('spark',(p.a.x+p.b.x)/2+rr(-.2,.2),(p.a.y+p.b.y)/2,(p.a.z+p.b.z)/2+rr(-.15,.15),1,SP[p.k].col,.3)}
   if(p.t>p.dur){
    const S=SP[p.k],n=Math.round(rr(S.clutch[0],S.clutch[1]));
    burst('spark',cx,cy,cz-.1,16,S.col,.8);burst('flash',cx,cy,cz-.1,1,S.col);
    const g=p.a.visitor?p.b:p.b.visitor?p.a:rnd()<.5?p.a:p.b,other=g===p.a?p.b:p.a;endPair(p);const c=layEggs(p.k,p.site,n,g);c.second=other;
   }
  }
 }
}
function hatch(c){
 const S=SP[c.k];
 const free=o=>o&&alive(o)&&isAdult(o)&&o.careT<=0&&(o.state==='roam'||o.state==='rest'||o.state==='guard');
 let g=c.guard&&alive(c.guard)&&c.guard.guard===c?c.guard:null;
 if(!g){if(free(c.second))g=c.second;else{let bd=1e9;for(const o of fish)if(o.k===c.k&&free(o)){const d=Math.hypot(o.x-c.x,o.z-c.z);if(d<bd){bd=d;g=o}}}}
 const room=Math.max(1,S.max-count(c.k)+(S.lvl===1?1:0)),n=Math.min(c.n,room);
 for(let i=0;i<n;i++){
  const j=make(c.k,{x:c.x+rr(-.15,.15),y:c.y+rr(-.1,.1),z:c.z+rr(0,.2),growth:0,parent:g,care:g?S.care*rr(.85,1.2):0,school:g?g.school:undefined});
  j.hunger=.15;j.state=g?'follow':'roam';
 }
 inc(stats.births,c.k,n);stats.hatched+=n;
 burst('bubble',c.x,c.y,c.z,8,S.col,.5);burst('spark',c.x,c.y,c.z+.05,12,S.col,.6);burst('flash',c.x,c.y,c.z,1,S.col);
 if(g){if(g.guard&&g.guard!==c)g.guard.guard=null;g.state='tend';g.st=0;g.guard=null;g.careT=S.care*1.15}
}
function stepClutches(dt){
 for(let i=clutches.length-1;i>=0;i--){const c=clutches[i];c.t-=dt;c.age+=dt;
  if(c.guard&&(!alive(c.guard)||c.guard.guard!==c||!['guard','flee','hide'].includes(c.guard.state)))c.guard=null;
  if(c.n<=0){clutches.splice(i,1);if(c.guard){c.guard.guard=null;c.guard.state='roam'}continue}
  if(c.t<=0){clutches.splice(i,1);hatch(c)}
 }
}

/* ---------- helpers for behaviour ---------- */
const mouth=f=>{const cp=Math.cos(f.pitch),r=f.len*(f.k==='maw'?.40:f.k==='horror'?.43:.45),down=f.k==='maw'?.11:f.k==='horror'?.12:.04;
 return{x:f.x+Math.cos(f.yaw)*cp*r,y:f.y+Math.sin(f.yaw)*cp*r,z:f.z+Math.sin(f.pitch)*r-f.len*down}};
const dist=(a,b)=>Math.hypot(a.x-b.x,(a.y-b.y)*.8,a.z-b.z);
function canEat(p,q){
 if(!p.S.eats||p===q||p.k===q.k)return 0;
 const pref=p.S.eats[q.k];if(!pref)return 0;
 if(q.len>p.len*(q.S.lvl>p.S.lvl?.52:.80))return 0;   /* higher ranks are only vulnerable while young */
 return pref*(q.growth<.6?1.15:1);
}
function threatens(p,q){return alive(p)&&isAdultish(p)&&canEat(p,q)>0}
const isAdultish=f=>f.growth>.55;

function pickTarget(f){
 let best=null,bs=0;
 for(const q of fish){
  if(!alive(q)||q.hidden||q.alpha<.8)continue;const pref=canEat(f,q);if(!pref)continue;
  const d=dist(f,q);if(d>f.S.sight)continue;
  let chasers=0;for(const o of fish)if(o!==f&&o.target===q)chasers++;
  let s=pref/(d*d*.35+d*.4+.6)*(chasers?(chasers>1?.15:.55):1)*rr(.65,1.35);
  const ahead=Math.cos(wrap(Math.atan2(q.y-f.y,q.x-f.x)-f.yaw));s*=1+.3*ahead;
  if(q.S.lvl>1)s*=f.k==='horror'?1.7:1.35;
  if(q.state==='court')s*=.18;else if(q.state==='guard')s*=.45;
  if(q.parent&&q.careT>0&&alive(q.parent)&&dist(q,q.parent)<1.2)s*=.45;
  /* a thinned out species is hard to find */
  s*=clamp((count(q.k)-q.S.min*.6)/(q.S.n-q.S.min*.6),.12,1.5);
  if(q.k==='puffer'&&q.puff>.6)s*=.55;
  /* now and then a hunter is foolish enough to try a spiny ball */
  if(q.k==='puffer'&&d<1.9&&rnd()<.16)s+=2.5;
  if(s>bs){bs=s;best=q}
 }
 return best;
}
function startHunt(f,t){inc(stats.targets,t.k);f.state='stalk';f.st=0;f.target=t;f.stam=f.S.stamina*rr(.8,1.25);inc(stats.hunts,f.k)}
function endHunt(f,cool){f.state='rest';f.st=0;f.target=null;f.cool=cool??rr(2,4.5)}

function caught(p,q){
 inc(stats.catches,p.k);
 const M=mouth(p);
 burst('scale',M.x,M.y,M.z,q.len>.8?20:11,q.S.col,.9);burst('bubble',M.x,M.y,M.z,6,q.S.col,.8);
 if(q.k==='puffer'){q.puff=1;p.state='gag';p.st=0;p.target=q;q.state='held';q.st=0;q.held=p;return}
 /* big predators sometimes fight their way free */
 if(q.S.lvl>=2&&isAdult(q)&&rnd()<(q.k==='maw'?(p.k==='horror'?.45:.3):(p.k==='horror'?.4:.2))){
  q.dodgeT=.9;q.state='flee';q.st=0;q.threat=p;q.dodgeDir=[q.x-p.x,0,q.z-p.z+.3];q.v=q.S.sprint*1.4;q.jawGoal=1;burst('cloud',M.x,M.y,M.z,5,[.5,.12,.16],.7);endHunt(p,rr(3,5));p.v*=.3;return}
 q.state='held';q.st=0;q.held=p;q.target=null;
 const big=q.len>p.len*.36;
 p.state=big?'chew':'gulp';p.st=0;p.target=q;p.chewDur=big?clamp(1.4+q.len*1.1,1.8,3.2):.8;p.bite=0;
}
function swallow(p,q){
 q.gone=true;q.held=null;inc(stats.eaten,q.k);
 const v=clamp(q.len/p.len*1.5*q.S.meal,.22,.85);p.hunger=Math.max(0,p.hunger-v);
 const M=mouth(p);burst('scale',M.x,M.y,M.z,8,q.S.col,.5);
 if(q.len>.55){for(let i=0;i<3;i++)scrap(M.x+rr(-.1,.1),M.y,M.z-rr(0,.1),q.S.col)}
 /* a parent shares the catch with its young */
 for(const j of fish)if(j.parent===p&&j.careT>0&&alive(j)){j.feast=3.5;j.hunger=Math.max(0,j.hunger-.4)}
 if(fish.some(j=>j.parent===p&&j.careT>0))for(let i=0;i<4;i++)scrap(M.x+rr(-.15,.15),M.y+rr(-.08,.08),M.z+rr(-.1,.05),q.S.col);
 p.state='rest';p.st=0;p.target=null;p.cool=rr(p.S.digest[0],p.S.digest[1]);
}

/* back to whatever the fish was busy with */
function resume(f){
 if(f.guard&&clutches.includes(f.guard)&&f.guard.guard===f){f.state='guard';f.st=0;return}
 f.guard=null;
 f.state=f.parent&&f.careT>0?'follow':f.careT>0&&fish.some(j=>j.parent===f&&alive(j))?'tend':'roam';f.st=0}

/* distance from x to the nearest large fish (or the place it is heading for) */
function freeRoom(x,self,z){let m=6;for(const o of fish){if(o===self||!alive(o)||o.S.lvl<2||o.growth<.5||o.parent===self)continue;
 /* in the tall tank height counts too: one fish may patrol above another */
 const up=TALL&&z!==undefined;
 m=Math.min(m,up?Math.hypot(x-o.x,(z-o.z)*1.7):Math.abs(x-o.x),o.goal?(up?Math.hypot(x-o.goal[0],(z-o.goal[2])*1.7):Math.abs(x-o.goal[0])):6)}return m}

/* ---------- one fish ---------- */
function think(f,dt){
 const S=f.S;let dx=Math.cos(f.yaw),dy=Math.sin(f.yaw)*.6,dz=0,speed=S.cruise,turn=S.turn*.55,pitchMax=.32,jaw=0;
 const add=(x,y,z,w)=>{const d=Math.hypot(x,y,z)+1e-4;dx+=x/d*w;dy+=y/d*w;dz+=z/d*w};
 f.st+=dt;f.cool-=dt;f.mate-=dt;f.flick-=dt;f.inkCool-=dt;f.blind-=dt;f.dodgeT-=dt;f.flash=Math.max(0,f.flash-dt*2.2);f.age+=dt;
 f.alpha=Math.min(1,f.alpha+dt*.7);
 if(f.growth<1){f.growth=Math.min(1,f.growth+dt/S.grow*(f.careT>0?1.15:.9));f.len=f.full*sizeOf(f.growth)}
 if(S.eats&&isAdultish(f))f.hunger=Math.min(1,f.hunger+dt/S.hunger);

 /* the time of parental care also runs out while a parent is busy with something else */
 if(f.careT>0&&f.state!=='tend'&&f.state!=='follow')f.careT-=dt;
 /* ---- danger? ---- */
 let danger=null,dd=1e9;
 if(f.state!=='chew'&&f.state!=='gulp'&&f.state!=='strike'&&f.state!=='gag'){
  for(const p of fish){if(!p.S.eats||!threatens(p,f))continue;
   const d=dist(p,f)-p.len*.35;
   const hunting=p.target===f&&(p.state==='chase'||p.state==='strike');
   /* a predator that is merely cruising by frightens nobody */
   const alert=hunting?1.7:p.target===f&&p.state==='stalk'?.6:(p.state==='chase'||p.state==='strike')?.5:0;
   if(d<alert&&d<dd){dd=d;danger=p}}
 }
 if(danger){
  if(f.state==='court'&&f.pair&&dd<.8&&danger.target===f&&(danger.state==='chase'||danger.state==='strike')){stats.broken=(stats.broken||0)+1;endPair(f.pair)}
  if(f.state!=='flee'&&(f.state!=='guard'||S.lvl===1||dd<.5)&&f.state!=='court'){
   f.state='flee';f.st=0;f.target=null;
   if(f.k==='prism'&&danger.target===f){f.flash=1;for(const o of fish)if(o.k==='prism'&&o!==f&&dist(o,f)<.6){o.flash=.45;o.dodgeT=.2;o.dodgeDir=[o.x-danger.x,rr(-.6,.6),o.z-danger.z+rr(-.5,.5)]}}
  }
  f.threat=danger;
 }

 /* ---- natural death ---- */
 if(f.age>f.life&&(f.state==='roam'||f.state==='rest')&&count(f.k)>S.min){f.state='dead';f.st=0;inc(stats.aged,f.k);return}

 switch(f.state){
 case 'flee':{
  const p=f.threat;
  const meant=!!p&&p.target===f; /* only the one that is really hunted races; bystanders just give way */
  if(!p||!alive(p)||(dist(p,f)-p.len*.35>(meant?1.9:.75)&&f.st>.8)||f.st>(meant?9:3.5)){f.threat=null;f.hidden=false;resume(f);break}
  const ax=f.x-p.x,ay=f.y-p.y,az=f.z-p.z,d=Math.hypot(ax,ay,az)+.001;
  dx=dy=dz=0;add(ax,ay*.6,az*.9,1.5);
  const zig=Math.sin(T*(f.k==='prism'?9:5.5)+f.phase*.1+f.id);
  add(-az*zig,ay*.2,ax*zig,.85);
  speed=S.sprint*(f.growth<.5?.8:1)*(d<1.2?1:.78);turn=S.turn*1.5;pitchMax=.85;
  if(f.k==='puffer'){speed=S.sprint*(1-.6*f.puff);turn=S.turn}
  if(!meant){speed=Math.min(speed,S.cruise*1.7+.12);turn=S.turn;dx-=-az*zig*.7;dz-=ax*zig*.7}
  if(f.k==='shrimp'){
   if(f.flick<0&&d<p.len*.5+.75){f.flick=rr(.9,1.6);f.dodgeT=.38;f.dodgeDir=[ax+rr(-.5,.5),rr(-.4,.4),az+rr(.1,1.1)];f.v=S.sprint*1.25;burst('sand',f.x,f.y,f.z-.08,2,[.5,.55,.65],.6)}
  }
  if(f.k==='squid'&&f.inkCool<0&&p.target===f&&d<p.len*.5+.85){
   f.inkCool=rr(18,28);stats.ink++;burst('ink',f.x-Math.cos(f.yaw)*f.len*.2,f.y,f.z,18,[.27,.06,.44],1);burst('spark',f.x,f.y-.1,f.z,9,[.7,.4,1],.7);
   f.dodgeT=.7;f.dodgeDir=[ax+rr(-.4,.4),rr(-.5,.5),az+(rnd()<.5?-.8:.9)];f.v=S.sprint*1.3;
   if(p.target===f&&rnd()<.75){p.blind=rr(1.2,2.2);p.target=null;endHunt(p,rr(1.5,3))}
  }
  /* small prey makes for a crevice */
  if((f.k==='shrimp'||(f.growth<.5&&S.lvl===1)||(f.k==='prism'&&f.st>2.5))&&meant&&f.dodgeT<0){
   let best=null,bd=1.9;for(const r of REFUGE){const q=Math.hypot(r[0]-f.x,r[2]-f.z);if(q<bd&&Math.hypot(r[0]-p.x,r[2]-p.z)>q*.9){bd=q;best=r}}
   if(best){add(best[0]-f.x,best[1]-f.y,best[2]-f.z,1.5);if(bd<.28){f.state='hide';f.st=0;f.hideAt=best}}
  }
  break}
 case 'hide':{
  const r=f.hideAt;dx=r[0]-f.x;dy=(r[1]-f.y)*1.4;dz=r[2]-f.z;const d=Math.hypot(dx,dy,dz);speed=Math.min(.7,d*1.8);turn=S.turn;
  f.hidden=f.st>.5;
  if(f.st>rr(3,3.2)&&(!danger||f.st>8)){resume(f);f.hidden=false;f.roamT=0}
  break}
 case 'stalk':{
  const t=f.target;
  if(!t||!alive(t)||t.hidden||f.blind>0){endHunt(f,rr(.6,1.8));break}
  const d=dist(mouth(f),t);
  add(t.x-f.x,t.y-f.y,t.z-f.z+f.len*(f.k==='maw'?.1:f.k==='horror'?.11:.03),2.6);dx-=Math.cos(f.yaw);dy-=Math.sin(f.yaw)*.6;
  speed=S.cruise*(f.k==='maw'?.75:1.15);turn=S.turn*.9;pitchMax=.55;jaw=.12;
  if(f.k==='maw'){f.flash=Math.max(f.flash,.5+.4*Math.sin(T*3.5))}
  if(d<f.len*.5+.75||t.state==='flee'){f.state='chase';f.st=0}
  if(f.st>9||dist(f,t)>S.sight*1.3)endHunt(f,rr(.5,1.5));
  break}
 case 'chase':{
  const t=f.target;
  if(!t||!alive(t)||t.hidden||f.blind>0){endHunt(f,rr(1,2.5));break}
  const M=mouth(f),d=dist(M,t),lead=clamp(d/S.sprint,.0,.45);
  const tx=t.x+Math.cos(t.yaw)*t.v*lead,ty=t.y+Math.sin(t.yaw)*t.v*lead*.6,tz=t.z+Math.sin(t.pitch)*t.v*lead;
  dx=tx-f.x;dy=ty-f.y;dz=tz-f.z+f.len*(f.k==='maw'?.1:f.k==='horror'?.11:.03);
  speed=S.sprint*(f.st<.25?.7:1)*(.75+.25*clamp(f.stam/2,0,1));turn=S.turn*1.35;pitchMax=.7;jaw=.30+.25*clamp(1-d/(f.len*.8),0,1);
  f.stam-=dt;
  const aim=Math.abs(wrap(Math.atan2(dy,dx)-f.yaw));
  if(d<f.len*.22+.24&&aim<.95&&f.st>.15){
   f.state='strike';f.st=0;f.v=S.sprint*1.45;burst('bubble',M.x,M.y,M.z,5,[.7,.9,1],.7);
   const evade=t.S.dodge*(t.growth<.5?.65:1)*(t.state==='flee'||dist(t,f)<2?1:.5);
   if(rnd()<evade){const s=rnd()<.5?-1:1;t.dodgeT=.5;t.dodgeDir=[-(t.z-M.z)*s*2+(t.x-M.x)*.3+rr(-.2,.2),rr(-.5,.5),(t.x-M.x)*s*2+rr(-.4,.4)];t.v=t.S.sprint*1.45;t.flash=1;
    if(t.k==='shrimp')burst('sand',t.x,t.y,t.z,2,[.5,.55,.65],.6)}
   if(t.k==='puffer')t.puff=Math.max(t.puff,.8);
  }
  if(f.stam<0)endHunt(f,rr(2.5,5));
  break}
 case 'strike':{
  const t=f.target;jaw=1;
  if(!t||!alive(t)){endHunt(f,1);break}
  dx=Math.cos(f.yaw)*2+(t.x-f.x)*.9;dy=Math.sin(f.yaw)*1.2+(t.y-f.y)*.8;dz=(t.z-mouth(f).z)*2.2;
  speed=S.sprint*1.45;turn=S.turn*1.2;pitchMax=.8;
  const M=mouth(f),catchR=f.len*S.reach+t.len*.19;
  if(f.st>.06&&dist(M,t)<catchR&&!t.hidden){caught(f,t);jaw=f.jawGoal;break}
  if(f.st>.42){f.state='recover';f.st=0;burst('bubble',M.x,M.y,M.z,6,[.7,.9,1],.8)}
  break}
 case 'recover':{
  speed=S.cruise*.6;jaw=f.st<.12?0:.15;
  if(f.st>.7){if(f.target&&alive(f.target)&&!f.target.hidden&&f.stam>.8&&dist(f,f.target)<S.sight){f.state='chase';f.st=0}else endHunt(f,rr(1.5,3.5))}
  break}
 case 'gulp':{
  const q=f.target;speed=S.cruise*.5;turn=S.turn*.4;
  if(!q||q.gone){f.state='rest';break}
  const u=f.st/f.chewDur;jaw=u<.45?.85-u*.5:Math.max(0,.62-(u-.45)*1.6)+(u>.75?Math.max(0,Math.sin((u-.75)*38))*.25:0);
  if(u>=1)swallow(f,q);
  break}
 case 'chew':{
  const q=f.target;speed=S.cruise*.75;turn=S.turn*.8;pitchMax=.4;
  if(!q||q.gone){f.state='rest';break}
  if(f.y>.65)f.y-=dt*.45;if(f.z<floorH(f.x,f.y)+1.15)f.z+=dt*.4;
  const u=f.st/f.chewDur;
  const phase=(f.st*2.1)%1;jaw=u<.72?(phase<.62?.28+.62*phase/.62:.9-(phase-.62)/.1*.68):.85*(1-(u-.72)/.28);
  jaw=clamp(jaw,.08,1);
  const bite=Math.floor(f.st*2.1+.28);
  if(bite>f.bite&&u<.75){f.bite=bite;const M=mouth(f);burst('scale',M.x,M.y,M.z,7,q.S.col,.7);burst('cloud',M.x,M.y,M.z,3,[.52,.05,.11],.55);burst('bubble',M.x,M.y,M.z,2,[.7,.9,1],.6);scrap(M.x,M.y,M.z-.05,q.S.col)}
  const shake=u<.75?Math.sin(f.st*13)*.28*(1-u):0;f.yaw=wrap(f.yaw+shake*dt*5);
  if(u>=1)swallow(f,q);
  break}
 case 'gag':{ /* a puffer in the mouth: it goes straight back out */
  const q=f.target;speed=S.cruise*.4;jaw=.95;f.yaw=wrap(f.yaw+Math.sin(f.st*21)*dt*2.4);
  if(f.st>.75){
   if(q&&!q.gone){const M=mouth(f);q.state='flee';q.st=0;q.threat=f;q.held=null;q.x=M.x+Math.cos(f.yaw)*.18;q.z=M.z;q.dodgeT=.8;q.dodgeDir=[Math.cos(f.yaw),0,.35];q.v=2.1;
    burst('bubble',M.x,M.y,M.z,18,[.7,.9,1],1.2);stats.spat++}
   endHunt(f,rr(4,7));f.hunger=Math.max(0,f.hunger-.1);f.v=-.2}
  break}
 case 'leave':{ /* back out into the open sea */
  const side=f.x>=0?1:-1;dx=side*2;dy=0;dz=(W.mid-f.z)*.5;speed=S.cruise*2.1;turn=S.turn;
  if(Math.abs(f.x)>W.fade){f.alpha-=dt*1.4;if(f.alpha<=.02)f.gone=true}
  break}
 case 'court':{
  const p=f.pair;if(!p){f.state='roam';break}
  const cx=p.site[0],cy=p.a.len>1?Math.min(p.site[1],.4):p.site[1],cz=p.site[2]+.28+p.a.len*(p.a.len>1?.32:.22),me=f===p.a?0:Math.PI,o=f===p.a?p.b:p.a;
  if(p.phase==='meet'){
   const gx=cx+(me?-1:1)*f.len*.45;add(gx-f.x,cy-f.y,cz-f.z,3.2);speed=Math.min(Math.max(.75,S.cruise*2.2),.2+Math.hypot(gx-f.x,cz-f.z)*.8);turn=S.turn;pitchMax=.5;
  }else{
   const R=f.len*.42+.08,a=p.ang+me,tight=1-.35*Math.min(1,p.t/p.dur);
   const gx=cx+Math.cos(a)*R*1.25*tight,gy=cy+Math.sin(a)*R*.55,gz=cz+Math.sin(a*1.0)*R*.55*tight+.05*Math.sin(T*3+me);
   f.x+=(gx-f.x)*Math.min(1,dt*2.4);f.y+=(gy-f.y)*Math.min(1,dt*2.4);f.z+=(gz-f.z)*Math.min(1,dt*2.4);
   const want=Math.atan2(Math.cos(a)*.5,-Math.sin(a));dx=Math.cos(want);dy=Math.sin(want);dz=Math.cos(a)*.35;speed=0;turn=4;f.flash=.45+.45*Math.sin(T*8+me);
   jaw=f.S.eats?.08:0;
  }
  break}
 case 'guard':{
  const c=f.guard;if(!c){f.state='roam';break}
  /* drive off anything that eyes the clutch */
  let foe=null,fd=1.5;for(const o of fish){if(o===f||o.k===f.k||!alive(o)||o.len>f.len*1.1||!(o.S.eats||o.k==='shrimp'))continue;const d=Math.hypot(o.x-c.x,o.z-c.z);if(d<fd){fd=d;foe=o}}
  if(foe){add(foe.x-f.x,foe.y-f.y,foe.z-f.z,3);speed=S.sprint*.62;turn=S.turn;pitchMax=.6;jaw=.55;f.flash=.7;
   if(dist(f,foe)<f.len*.55+foe.len*.3){foe.dodgeT=.6;foe.dodgeDir=[foe.x-c.x,0,foe.z-c.z+.3];foe.v=Math.max(foe.v,1.4);if(foe.target)endHunt(foe,3)}}
  else{const a=T*.7+f.id,R=f.len*.38+.14,big=f.len>1,gx=c.x+Math.cos(a)*R*1.5,gz=c.z+.2+f.len*(big?.34:.2)+Math.sin(a*2)*.07,gy=(big?Math.min(c.y,.45)-.05:c.y+.15)+Math.sin(a)*.25;
   add(gx-f.x,gy-f.y,gz-f.z,3);speed=Math.min(S.cruise*1.3,.12+Math.hypot(gx-f.x,gz-f.z)*.9);turn=S.turn*.8;pitchMax=.35}
  break}
 case 'tend':
 case 'roam':
 case 'rest':
 case 'follow':{
  if(f.state==='rest'&&f.cool<0){if(f.guard||f.careT>0){resume(f);break}f.state='roam'}
  if(f.state==='follow'){
   const p=f.parent;
   if(!p||!alive(p)||f.careT<=0){f.state='roam';f.parent=null;f.careT=0;break}
   f.careT-=dt;
   const back=p.len*.55+.18+Math.abs(f.off[0])*.35;
   const gx=p.x-Math.cos(p.yaw)*back+f.off[0]*.2+.09*Math.sin(T*2.1+f.id),gy=p.y+f.off[1]*.25,gz=p.z+f.off[2]*.3+.07*Math.sin(T*2.7+f.id*2);
   const d=Math.hypot(gx-f.x,gy-f.y,gz-f.z);add(gx-f.x,gy-f.y,gz-f.z,Math.min(3,d*6));speed=clamp(p.v*.9+d*1.3,.08,S.sprint*.7);turn=S.turn*1.2;pitchMax=.6;
   break}
  const young=f.state==='tend';
  if(young){f.careT-=dt;if(f.careT<=0||!fish.some(j=>j.parent===f&&alive(j))){f.state='roam';f.mate=rr(20,45)}}
  /* where to? */
  f.roamT-=dt;
  if(f.k==='prism'){
   const s=schools[f.school];
   const gx=s.x+f.off[0]*1.25+.3*Math.sin(T*.41+f.id),gy=s.y+f.off[1]*.55,gz=s.z+f.off[2]*.45+.1*Math.sin(T*.67+f.id*1.7);
   const d=Math.hypot(gx-f.x,gy-f.y,gz-f.z)+.001;add(gx-f.x,gy-f.y,gz-f.z,Math.min(1.7,d*.8));speed=S.cruise*(.75+Math.min(.9,d*.35));
   let ax=0,az=0,ay=0,n=0;
   for(const o of fish){if(o===f||o.k!=='prism')continue;const px=f.x-o.x,py=f.y-o.y,pz=f.z-o.z,q=px*px+py*py+pz*pz;
    if(q<.12){const r=Math.sqrt(q)+.001,w=(.35-r)*6;dx+=px/r*w;dy+=py/r*w;dz+=pz/r*w}
    if(q<1.1){ax+=Math.cos(o.yaw);ay+=Math.sin(o.yaw);az+=Math.sin(o.pitch);n++}}
   if(n){dx+=ax/n*1.2;dy+=ay/n*.7;dz+=az/n}
   turn=S.turn*.65;
   /* the angler's lure is hard to resist */
   for(const m of fish)if(m.k==='maw'&&alive(m)&&(m.state==='roam'||m.state==='stalk')&&isAdult(m)){const lx=m.x+Math.cos(m.yaw)*m.len*.5,lz=m.z+m.len*.27,d2=Math.hypot(lx-f.x,lz-f.z);if(d2<1.5&&d2>.18&&(f.id+Math.floor(T/11))%3===0)add(lx-f.x,m.y-f.y,lz-f.z,1.1)}
  }else{
   if(f.roamT<0||!f.goal||Math.hypot(f.goal[0]-f.x,f.goal[2]-f.z)<.4){
    f.roamT=rr(9,20);
    if(f.k==='shrimp'){const x=clamp(f.x+rr(-W.shrimpStep,W.shrimpStep),-W.shrimpX,W.shrimpX),y=rr(-.2,1.5);f.goal=[x,y,floorH(x,y)+rr(.1,.75)]}
    else if(f.S.lvl>1){ /* every large fish looks for a stretch of the tank that no other one claims */
     let best=0,bz,bs=-1e9;
     for(let i=0;i<9;i++){const x=W.bigX[0]+W.bigX[1]*(i+rnd())/9,z=TALL?rr(...W.bigZ):undefined,sc=freeRoom(x,f,z)-Math.max(0,Math.abs(x-f.x)-W.farGoal)*.35+rnd()*.5;if(sc>bs){bs=sc;best=x;bz=z}}
     /* at the sides rocks and crystals stand in the middle distance: stay in front of them there */
     const front=Math.abs(best)>W.sideX&&(!TALL||bz<2.5);
     f.goal=front?[best,rr(.15,.75),bz??rr(...W.sideZ)]:[best,rr(S.hr[0]+.4,S.hr[1]-.5),bz??rr(...W.bigZ)]}
    else f.goal=[clamp(f.x+rr(-W.roamStep,W.roamStep),-W.roamX,W.roamX),rr(S.hr[0]+.3,S.hr[1]-.5),rr(...W.roamZ)];
   }
   const g=f.goal;add(g[0]-f.x,g[1]-f.y,g[2]-f.z,1.5);
   speed=S.cruise*(young?.55:1)*(.8+.35*Math.sin(T*.5+f.id*2.1));
   if(f.state==='rest')speed*=.6;
   if(f.k==='squid')speed=S.cruise*(.55+1.3*Math.pow(Math.max(0,Math.sin(T*1.7+f.id)),6));
  }
  /* scraps and food */
  if(f.k==='shrimp'||f.feast>0||(f.k==='prism'&&food.length)||(f.k==='puffer'&&food.length)){
   let best=null,bd=f.k==='shrimp'?2.6:2.2;
   for(const s of scraps){if(f.k!=='shrimp'&&!(f.feast>0))break;const d=Math.hypot(s.x-f.x,s.y-f.y,s.z-f.z);if(d<bd){bd=d;best=s}}
   for(const s of food){const d=Math.hypot(s.x-f.x,s.y-f.y,s.z-f.z);if(d<bd){bd=d;best=s}}
   if(best){const M=mouth(f);add(best.x-f.x,best.y-f.y,best.z-f.z,4);speed=Math.max(speed,S.cruise*1.8);pitchMax=.7;jaw=.4+.4*Math.sin(T*14+f.id);
    if(Math.hypot(best.x-M.x,best.y-M.y,best.z-M.z)<f.len*.2+.08){best.life=0;burst('scale',M.x,M.y,M.z,3,best.col||[1,.7,.3],.35)}}
  }
  if(f.feast>0)f.feast-=dt;
  /* eggs without a guard are a snack */
  if(S.eats||f.k==='shrimp'){for(const c of clutches){if(c.k===f.k||c.guard||c.age<3||(f.k==='shrimp'&&SP[c.k].lvl>2))continue;const M=mouth(f),d=Math.hypot(c.x-f.x,c.z-f.z);
     if(d<(f.k==='shrimp'?1.2:1.7)&&f.hunger>.3){add(c.x-f.x,c.y-f.y,c.z-f.z,2.2);jaw=.5;
      if(Math.hypot(c.x-M.x,c.z-M.z)<f.len*.2+.12&&f.cool<0){c.n--;c.eggs.splice(0,3);stats.eggsEaten++;f.cool=rr(2,4);f.hunger=Math.max(0,f.hunger-.12);burst('spark',c.x,c.y,c.z,10,SP[c.k].col,.5)}}}}
  /* time to hunt? */
  /* grown young of the large species move out: the tank has room for one nightmare fish and a pair of each other hunter */
  if(f.S.keep&&!f.resident&&!f.parent&&f.careT<=0&&f.growth>.6&&(f.state==='roam'||f.state==='rest')&&count(f.k)>f.S.keep){f.state='leave';f.st=0}
  if(S.eats){jaw=Math.max(jaw,.05+.05*Math.sin(T*2.3+f.id));if(f.state==='roam'&&f.id%2===Math.floor(T/6)%2&&Math.sin(T*.9+f.id*5)>.985)jaw=.85}
  break}
 }

 /* puffer swells when anything toothy comes close */
 if(f.k==='puffer'){let near=f.state==='held'||f.state==='flee';
  for(const p of fish)if(p.S.eats&&alive(p)&&isAdultish(p)&&dist(p,f)<p.len*.4+.55){near=true;break}
  f.puff+=((near?1:0)-f.puff)*Math.min(1,dt*(near?4.5:.8))}
 if(f.dodgeT>0&&f.dodgeDir){const v=f.dodgeDir;dx=v[0];dy=v[1]*.6;dz=v[2];speed=S.sprint*1.45;turn=S.turn*4;pitchMax=1.05}

 /* keep to the water: walls, floor, surface */
 const hl=f.len*.42,xm=W.xm-hl*.55,zlo=floorH(f.x,f.y)+(f.k==='shrimp'?.08:f.len*.17+.06),zhi=W.top-f.len*.2,ylo=S.hr[0],yhi=S.hr[1];
 if(f.state!=='hide'&&f.state!=='leave'&&!(f.state==='court'&&f.pair&&f.pair.phase==='dance')){
  const wall=(p,a,b,m)=>p<a+m?(a+m-p)/m:p>b-m?(b-m-p)/m:0;
  const urgent=f.state==='flee'||f.state==='chase'||f.state==='strike';
  const norm=Math.hypot(dx,dy,dz)+1e-4;dx/=norm;dy/=norm;dz/=norm;
  const wx=wall(f.x,-xm,xm,urgent?1.1:1.5),wz=wall(f.z,zlo,zhi,.45),wy=wall(f.y,ylo,yhi,.45);
  dx+=wx*2.6;dz+=wz*2.2;dy+=wy*1.7;
  /* cornered prey breaks away up or down instead of pressing against the glass */
  if(f.state==='flee'&&Math.abs(wx)>.25)dz+=((f.z-(f.threat?f.threat.z:W.mid-.1))>=0&&f.z<zhi-.5?1.4:-1.4)*Math.abs(wx);
 }
 /* do not swim through one another */
 if(f.state!=='court'&&f.state!=='strike'&&f.state!=='chew'){
  for(const o of fish){if(o===f||!alive(o)||o===f.target||o===f.parent||o.parent===f)continue;
   const need=(f.len+o.len)*(f.k==='horror'&&o.k==='horror'?.52:f.len>1.0&&o.len>1.0?.47:.33);if(o.len<f.len*.55)continue;const px=f.x-o.x,py=f.y-o.y,pz=f.z-o.z;if(Math.abs(px)>need||Math.abs(pz)>need)continue;
   const big=f.len>1.3&&o.len>1.3,d=Math.hypot(px,py*(big?.4:1),pz)+.001;if(d<need){const w=(need-d)/need*(o.len>f.len*1.4?2.4:1.2);dx+=px/d*w;dy+=py/d*w*1.6;dz+=pz/d*w}}
 }

 /* steer: limited turn rate; side views look best close to the glass plane */
 const want=Math.atan2(dy,dx),diff=wrap(want-f.yaw),tr=clamp(diff*4,-turn,turn);
 f.yaw=wrap(f.yaw+tr*dt);
 const wp=clamp(Math.atan2(dz,Math.hypot(dx,dy)+.15),-pitchMax,pitchMax);
 f.pitch+=(wp-f.pitch)*Math.min(1,dt*(f.dodgeT>0?12:3.4));
 const slow=1-.4*Math.min(1,Math.abs(diff)/2.6);
 const acc=speed>f.v?(f.state==='strike'||f.dodgeT>0?14:f.state==='chase'||f.state==='flee'?4.5:1.6):1.8;
 f.v+=(speed*slow-f.v)*Math.min(1,dt*acc);
 const cp=Math.cos(f.pitch);
 f.x+=Math.cos(f.yaw)*cp*f.v*dt;f.y+=Math.sin(f.yaw)*cp*f.v*dt*.75;f.z+=Math.sin(f.pitch)*f.v*dt;
 if(f.state!=='hide'){const xl=f.state==='leave'||f.alpha<.95?W.out:xm+.25;f.x=clamp(f.x,-xl,xl);f.y=clamp(f.y,ylo-.1,yhi+.15);f.z=clamp(f.z,zlo-.12,zhi+.12)}
 const rel=Math.max(0,f.v)/Math.max(.3,f.len);
 f.phase+=dt*(f.state==='held'?22:2.4+rel*7.5+(f.S.lvl===1?1.2:0));
 const amp=.018+.055*clamp(f.v/S.sprint,0,1)+(f.state==='court'?.02:0);
 f.amp+=(amp-f.amp)*Math.min(1,dt*6);
 f.bend+=(clamp(tr*.16,-.5,.5)-f.bend)*Math.min(1,dt*5);
 f.jawGoal=jaw;
 f.jaw+=(jaw-f.jaw)*Math.min(1,dt*(f.state==='strike'?22:f.state==='chew'||f.state==='gulp'?26:7));
}

function stepHeld(f,dt){
 const p=f.held;f.st+=dt;f.phase+=dt*20;f.flash=Math.max(0,f.flash-dt*2);
 if(!p||p.gone||p.state==='dead'||!(p.state==='chew'||p.state==='gulp'||p.state==='gag')){f.state='flee';f.threat=p;f.st=0;f.held=null;f.scale=1;return}
 const M=mouth(p),u=p.state==='gag'?0:clamp(p.st/p.chewDur,0,1);
 const inside=p.state==='chew'?clamp((u-.55)/.45,0,1):clamp(u*1.15,0,1);
 const back=f.len*.22*(1-inside)-p.len*.17*inside;
 const cp=Math.cos(p.pitch);
 const gx=M.x+Math.cos(p.yaw)*cp*back,gy=M.y+Math.sin(p.yaw)*back-.02,gz=M.z+Math.sin(p.pitch)*back;
 const k=Math.min(1,dt*18);f.x+=(gx-f.x)*k;f.y+=(gy-f.y)*k;f.z+=(gz-f.z)*k;
 f.scale=1-inside*inside*.82;f.amp=.075*(1-u);
 f.pitch+=(Math.sin(f.st*15)*.35*(1-u)+(p.state==='chew'?.25:0)-f.pitch)*Math.min(1,dt*9);
 if(p.state==='chew'){const side=Math.cos(p.yaw)>=0?1:-1;f.yaw=wrap((side>0?Math.PI:0)+Math.sin(f.st*12)*.3*(1-u))}
 else if(p.state==='gulp'){f.yaw=p.yaw}
 if(f.k==='puffer')f.puff=1;
}
function stepDead(f,dt){
 f.st+=dt;f.alpha=clamp((16-f.st)/5,0,1);f.pitch+=(-.35-f.pitch)*Math.min(1,dt*.5);f.roll=Math.min(1,(f.roll||0)+dt*.35);
 const fl=floorH(f.x,f.y)+f.len*.14;if(f.z>fl)f.z-=dt*.24;f.x+=Math.sin(T*.7+f.id)*.05*dt;f.amp=.006;f.jaw=.25;f.flash=0;
 if(f.st>3&&rnd()<dt*1.2)scrap(f.x+rr(-.3,.3)*f.len,f.y-.05,f.z,f.S.col);
 if(f.st>16)f.gone=true;
}

/* ---------- direction: there must always be something going on ---------- */
const HUNTING=['stalk','chase','strike','recover','gulp','chew','gag'];
function director(dt){
 /* one hunt at a time, followed by a stretch of calm in which it can sink in */
 const hunting=fish.some(f=>f.S.eats&&HUNTING.includes(f.state));
 if(hunting)wasHunting=true;else{
  if(wasHunting){wasHunting=false;huntCalm=rr(13,22)}
  huntCalm-=dt;
  if(huntCalm<0){
   const ready=fish.filter(f=>f.S.eats&&isAdultish(f)&&!f.visitor&&(f.state==='roam'||f.state==='rest'||f.state==='tend')&&f.cool<0&&f.blind<0)
    .map(f=>[f,f.hunger+rnd()*.7-(f.k===lastHunter?.35:0)-(f.k==='horror'?.12:0)]).sort((a,b)=>b[1]-a[1]).map(a=>a[0]);
   huntCalm=2;
   for(const f of ready){const t=pickTarget(f);if(t){f.hunger=Math.max(f.hunger,.5);lastHunter=f.k;startHunt(f,t);break}}
  }
 }
 /* one courtship at a time */
 if(!pairs.length){nextLove-=dt;
  if(nextLove<0){if(clutches.length<3&&(startCourtship(false)||startCourtship(true)))nextLove=rr(9,18);else{nextLove=3;for(const f of fish)f.mate-=3}}}
 /* the lone giant: now and then a mate comes in from the open sea, they court, and the visitor leaves again */
 const giants=fish.filter(f=>f.k==='horror'&&alive(f)&&f.state!=='leave'&&!f.visitor);
 let res=giants.find(f=>f.resident);
 if(!res&&giants.length){res=giants.sort((a,b)=>b.growth-a.growth)[0];res.resident=true}
 visitT-=dt;
 if(visitT<0){
  if(res&&giants.length===1&&!pairs.length&&isAdult(res)&&res.careT<=0&&(res.state==='roam'||res.state==='rest')&&!eggsOf('horror')){
   const side=res.x>0?-1:1,y=rr(.6,1.5),v=make('horror',{x:side*W.visit,y,z:rr(...W.visitZ),yaw:side<0?0:Math.PI,alpha:0,age:100});
   v.visitor=true;v.hunger=0;
   const site=[...NEST.horror].sort((u,w)=>Math.abs(u[0]-res.x)-Math.abs(w[0]-res.x))[0];
   const p={k:'horror',a:res,b:v,site,t:0,phase:'meet',dur:9,ang:rr(0,6.3),sparkT:0};
   pairs.push(p);for(const f of [res,v]){f.state='court';f.st=0;f.pair=p;f.target=null}
   stats.courtships++;stats.visits=(stats.visits||0)+1;visitT=rr(320,470);
  }else visitT=6;
 }
 /* the open sea sends newcomers when a line is about to die out */
 for(const k in SP){const S=SP[k];
  const have=count(k)+eggsOf(k);
  if(have<S.min){S._wait=(S._wait??rr(6,14))-dt;
   if(S._wait<0){S._wait=rr(14,28);const side=rnd()<.5?-1:1,y=rr(.4,2),f=make(k,{x:side*W.enter,y,z:rr(...W.enterZ),yaw:side<0?0:Math.PI,alpha:0});f.hunger=.35;f.mate=rr(8,20);f.goal=[side*rr(0,W.welcome),y,rr(...W.welcomeZ)];f.roamT=9;if(k==='horror')f.resident=true;inc(stats.immigr,k)}}
  else S._wait=undefined;
 }
}
function stepSmall(dt){
 for(let i=fx.length-1;i>=0;i--){const e=fx[i];e.t+=dt;if(e.t>e.life){fx.splice(i,1);continue}
  const drag=Math.exp(-dt*(e.type==='ink'?1.3:e.type==='cloud'?1.1:2.2));e.vx*=drag;e.vy*=drag;e.vz*=drag;
  if(e.type==='scale')e.vz-=dt*.17;if(e.type==='bubble')e.vz+=dt*.9;if(e.type==='ink')e.vz+=dt*.02;
  e.x+=e.vx*dt;e.y+=e.vy*dt;e.z+=e.vz*dt}
 for(let i=scraps.length-1;i>=0;i--){const s=scraps[i];s.life-=dt;const fl=floorH(s.x,s.y)+.06;if(s.z>fl){s.z-=dt*.14;s.x+=(s.vx+.05*Math.sin(T*2+s.p))*dt;s.rot+=dt*1.5}s.vx*=Math.exp(-dt);if(s.life<=0)scraps.splice(i,1)}
 for(let i=food.length-1;i>=0;i--){const p=food[i];p.life-=dt;p.z-=dt*(p.z>W.foodTop?.5:.14);p.x+=Math.sin(T*2+p.p)*.05*dt;if(p.life<=0||p.z<floorH(p.x,p.y)+.05)food.splice(i,1)}
}
function step(dt){
 T+=dt;stats.t=T;
 for(let i=0;i<schools.length;i++){const s=schools[i];s.t-=dt;if(s.t<0){s.t=rr(13,26);let bx=0,bs=-1e9;for(let n=0;n<5;n++){const x=rr(-W.schoolX,W.schoolX),sc=freeRoom(x,null)+rnd()*.8;if(sc>bs){bs=sc;bx=x}}s.x=bx;s.y=rr(.3,1.9);s.z=rr(...W.schoolZ)}}
 stepPairs(dt);stepClutches(dt);
 for(const f of fish){if(f.gone)continue;if(f.state==='held')stepHeld(f,dt);else if(f.state==='dead')stepDead(f,dt);else think(f,dt)}
 for(let i=fish.length-1;i>=0;i--)if(fish[i].gone){const g=fish[i];for(const o of fish){if(o.target===g)o.target=null;if(o.threat===g)o.threat=null;if(o.parent===g){o.parent=null;o.careT=0}}fish.splice(i,1)}
 director(dt);stepSmall(dt);
}
function addFood(x,y,z){for(let i=0;i<10&&food.length<60;i++)food.push({x:x+rr(-.25,.25),y:y+rr(-.2,.2),z:z+rr(-.12,.12),life:rr(10,18),p:rr(0,6.3),col:[.9,.55,.2]})}
populate();
return{fish,clutches,pairs,scraps,food,fx,stats,SP,step,addFood,mouth,count,eggsOf,floorH,get T(){return T}};
}
if(typeof module!=='undefined')module.exports=createEcosystem;
