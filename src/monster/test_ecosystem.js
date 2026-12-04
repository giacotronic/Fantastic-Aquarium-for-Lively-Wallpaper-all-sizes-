// headless test of the ecosystem, times given in wallpaper seconds: node test_ecosystem.js MINUTES SEEDS [wide|tall]
const make=require('./ecosystem.js');const MIN=+process.argv[2],SEEDS=+process.argv[3],LAYOUT=process.argv[4]||'wide',PACE=.72;
const H=['stalk','chase','strike','recover','gulp','chew','gag'];
for(let s=1;s<=SEEDS;s++){const E=make(s*7919,LAYOUT),dt=1/30*PACE,sp=Object.keys(E.SP),lo={},hi={},sum={};
 let n=0,tot=0,totHi=0,hunt=0,multi=0,gap=0,gapMax=0,love=0,eggs=0,young=0,quiet=0,qMax=0,giants=[0,0,0,0,0],flee=0,nan=0,meals=0,prevM=0,spd=0,ns=0;
 for(let i=0;i<MIN*60*30;i++){E.step(dt);if(i%15)continue;n++;
  for(const k of sp){const c=E.count(k);lo[k]=Math.min(lo[k]??1e9,c);hi[k]=Math.max(hi[k]??0,c);sum[k]=(sum[k]||0)+c}
  const vis=E.fish.filter(f=>!f.gone).length;tot+=vis;totHi=Math.max(totHi,vis);
  const h=E.fish.filter(f=>f.S.eats&&H.includes(f.state)).length;if(h){hunt++;gap=0}else{gap+=.5;gapMax=Math.max(gapMax,gap)}if(h>1)multi++;
  const y=E.fish.some(f=>f.parent&&f.careT>0),l=E.pairs.length>0,e=E.clutches.length>0;
  if(l)love++;if(e)eggs++;if(y)young++;if(h||l||y||e){quiet=0}else{quiet+=.5;qMax=Math.max(qMax,quiet)}
  giants[Math.min(4,E.fish.filter(f=>f.k==='horror'&&!f.gone).length)]++;
  flee+=E.fish.filter(f=>f.state==='flee').length;for(const f of E.fish)if(!f.gone&&f.alpha>.5){spd+=f.v*PACE;ns++}
  if(E.fish.some(f=>!isFinite(f.x+f.y+f.z+f.yaw+f.pitch+f.v)))nan++}
 const S=E.stats,per=x=>((x||0)/MIN).toFixed(2),p=x=>(100*x/n).toFixed(0)+' %';
 console.log(`\nseed ${s}: ${MIN} min, NaN ${nan}; animals on screen mean ${(tot/n).toFixed(0)}, max ${totHi}; fleeing on average ${(flee/n).toFixed(1)}`);
 console.log(`  mean swimming speed ${(spd/ns).toFixed(3)} units per second`);
 console.log('  '+sp.map(k=>`${k} ${(sum[k]/n).toFixed(1)} (${lo[k]}–${hi[k]}, new ${S.immigr[k]||0}, born ${S.births[k]||0})`).join('\n  '));
 console.log(`  giants on screen 0/1/2/3+: ${giants.slice(0,3).map(p).join(' / ')} / ${p(giants[3]+giants[4])}; visits ${S.visits||0}`);
 console.log(`  hunt running ${p(hunt)} (two at once ${p(multi)}), longest pause ${gapMax} s; courtship ${p(love)}, eggs ${p(eggs)}, young with parent ${p(young)}`);
 const sum_=o=>Object.values(o).reduce((a,b)=>a+b,0);
 console.log(`  per minute: hunts ${per(sum_(S.hunts))}, catches ${per(sum_(S.catches))}, courtships ${per(S.courtships)}, hatched ${per(S.hatched)}, ink ${per(S.ink)}, spat ${per(S.spat)}`)}
