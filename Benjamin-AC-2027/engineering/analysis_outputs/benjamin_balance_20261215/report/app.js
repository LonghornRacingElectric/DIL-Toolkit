'use strict';
(() => {
const D=JSON.parse(document.getElementById('report-data').textContent);
const el=id=>document.getElementById(id), put=(id,html)=>el(id).innerHTML=html;
const fmt=(n,d=2)=>n==null||!Number.isFinite(n)?'—':(Math.abs(n)<0.5*10**(-d)?0:n).toFixed(d).replace('-','−');
const sz=(n,d=2)=>n==null?'—':(n>0?'+':'')+fmt(n,d);
const ab=Math.abs, models=['BobSim','AC'], colors=['#006b63','#bb4611','#5b526b'];
const controlsPalette=['#315793','#754696','#494f55'];
const pairs=['<span class="bob">BobSim</span>','<span class="ac">AC</span>'];
const sideName=x=>x>0?'Left':'Right', sideKey=x=>x>0?'L':'R';
const match=(arr,p)=>arr.filter(x=>Object.entries(p).every(([k,v])=>x[k]===v));
const both=(arr,p)=>models.map(model=>match(arr,{...p,model})[0]);
const entries=['balance','power','traces','checks'];
const table=(headers,rows,sel=-1)=>'<div class="scroll"><table><thead><tr>'+headers.map(x=>'<th scope="col">'+x+'</th>').join('')+'</tr></thead><tbody>'+
 rows.map((r,i)=>'<tr'+(sel===i?' class="current"':'')+'>'+r.map(z=>'<td>'+z+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const pairTable=(id,rows,first='Measure')=>put(id,table([first,...pairs],rows));
const display=(label,arr,k,d=2,m=1)=>[label,...arr.map(x=>fmt(m*x[k],d))];
const sortBy=(a,k)=>a.slice().sort((x,y)=>x[k]-y[k]);
const link=(n,title)=>'<button class="link" data-run="'+n+'">'+title+'</button>';
const option=(id,title)=>'<option value="'+id+'">'+title+'</option>';
const choice=(id,items,current,func)=>{
 const target=el(id);
 target.replaceChildren();
 items.forEach(([value,text])=>{
  let b=document.createElement('button'); b.type='button'; b.textContent=text;
  b.setAttribute('aria-pressed',String(current===value)); b.addEventListener('click',()=>{
    const focused=document.activeElement===b;
    func(value);
    if(focused)target.querySelector('[aria-pressed="true"]')?.focus({preventScroll:true});
  });target.append(b);
 });
};
const sides=[[1,'Left'],[-1,'Right']];
let speed=16,side=1,stationIndex=null,radius=9.125,pside=1,pcase='drive36_L',pIndex=161;
let run='slalom',group='Body motion',runData=null,index=0,ticker=null,loadID=0;
const charts=new Map();
const arrMax=(xs)=>Math.max(...xs),arrMin=xs=>Math.min(...xs);
const clamp=(n,a,b)=>Math.max(a,Math.min(n,b));
const span=(a,b,n)=>Array.from({length:n},(_,i)=>a+(b-a)*i/(n-1));
function nice(lo,hi,n=5){
 const w=(hi-lo)/n;if(w<=0)return 1;
 const v=10**Math.floor(Math.log10(w)),m=w/v;
 return (m<1.4?1:m<2.3?2:m<3.8?2.5:m<7.5?5:10)*v;
}
function ticks(a,b,s){
 const out=[];
 for(let i=Math.ceil(a/s-1e-6);i<=Math.floor(b/s+1e-6);i++)out.push(i*s);
 return out;
}
function nearest(xs,v){
 let a=0,b=xs.length-1;
 while(b-a>1){let m=(a+b)>>1;if(xs[m]<v)a=m;else b=m;}
 return ab(xs[a]-v)<=ab(xs[b]-v)?a:b;
}
function plot(id,lines,cfg={}){
 const host=el(id);
 if(!host||!host.clientWidth)return;
 const palette=cfg.colors||colors;
 const w=Math.floor(host.clientWidth), h=cfg.height||(w<395?224:248);
 const l=cfg.pad||47,r=13,t=24,b=h-41,wide=w>480;
 const allY=lines.flatMap(z=>z.y),allX=lines.flatMap(z=>z.x);
 const min=arrMin(allY),max=arrMax(allY),range=Math.max(.0005,max-min,ab(max)*.008);
 let ylo=cfg.y?.[0]??(min-range*.08),yhi=cfg.y?.[1]??(max+range*.09);
 let xlo=cfg.x?.[0]??arrMin(allX),xhi=cfg.x?.[1]??arrMax(allX);
 if(cfg.path){
   const xmid=(xlo+xhi)/2,ymid=(min+max)/2;
   const scale=1.12*Math.max((max-min)/(b-t),(xhi-xlo)/(w-r-l));
   ylo=ymid-scale*(b-t)*.5;yhi=ymid+scale*(b-t)*.5;
   xlo=xmid-scale*(w-r-l)*.5;xhi=xmid+scale*(w-r-l)*.5;
 }
 const X=v=>l+(v-xlo)*(w-l-r)/(xhi-xlo),Y=v=>b-(v-ylo)*(b-t)/(yhi-ylo);
 const xs=cfg.xstep||nice(xlo,xhi,wide?7:w<355?4:5),ys=cfg.ystep||nice(ylo,yhi,h<200?3.5:5);
 const decimals=s=>Math.min(6,Math.max(0,Math.ceil(-Math.log10(s)+.000001))+(Math.abs(s*10**Math.max(0,Math.ceil(-Math.log10(s)))%1-.5)<.001?1:0));
 const tickFmt=(x,s)=>s>=1&&Math.abs(s%1)<1e-5?fmt(x,0):fmt(x,Math.max(1,decimals(s))).replace(/(\.\d*?)0+$/,'$1').replace(/\.$/,'');
 const line=(x1,y1,x2,y2,cl)=>'<line class="'+cl+'" x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'"/>';
 const label=(x,y,a,text,cl='')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+a+'" class="'+cl+'">'+text+'</text>';
 let svg='<svg width="'+w+'" height="'+h+'" role="img" aria-label="'+cfg.label+'"><defs><clipPath id="'+id+'Clip"><rect x="'+(l-2)+'" y="'+t+'" width="'+(w-l-r+4)+'" height="'+(b-t+3)+'"/></clipPath></defs>';
 svg+=label(l,14,'start',cfg.unit||'','xlab');
 if(cfg.cut!=null&&cfg.cut<xhi)svg+='<rect x="'+X(cfg.cut)+'" width="'+(w-r-X(cfg.cut))+'" y="'+t+'" height="'+(b-t)+'" fill="#f9e4bb" opacity=".72"/>';
 for(let y of ticks(ylo,yhi,ys)){
   svg+=line(l,Y(y),w-r,Y(y),Math.abs(y)<1e-9?'axis':'grid');
   svg+=label(l-7,Y(y)+4,'end',tickFmt(y,ys));
 }
 for(let x of ticks(xlo,xhi,xs)){
   svg+=line(X(x),b,X(x),b+4,'axis')+label(X(x),b+18,'middle',tickFmt(x,xs));
 }
 svg+=line(l,b,w-r,b,'axis')+label((l+w-r)/2,h-2,'middle',cfg.xlabel,'xlab');
 if(cfg.ref!==undefined && cfg.ref>=ylo && cfg.ref<=yhi){
  svg+=line(l,Y(cfg.ref),w-r,Y(cfg.ref),'reference');
  if(cfg.refText)svg+=label(l+4,Y(cfg.ref)-5,'start',cfg.refText,'plot-ref');
 }
 svg+='<g clip-path="url(#'+id+'Clip)">';
 if(cfg.bar){
  lines.forEach((z,j)=>z.y.forEach((v,i)=>{
    let width=(w-l-r)/z.y.length*.26;
    svg+='<rect x="'+(X(z.x[i])+width*(j-1)+2*j-1)+'" y="'+Y(v)+'" width="'+width+'" height="'+(Y(0)-Y(v))+'" rx="1.5" fill="'+palette[j]+'"/>';
  }));
 }else{
  lines.forEach((z,i)=>{
   const p=z.y.map((v,k)=>(k?'L':'M')+X(z.x[k]).toFixed(2)+' '+Y(v).toFixed(2)).join('');
   svg+='<path class="trace '+(i===1?'alt':'')+'" d="'+p+'" stroke="'+palette[i]+'"/>';
   if(cfg.points)z.y.forEach((v,k)=>{svg+='<circle class="point" cx="'+X(z.x[k])+'" cy="'+Y(v)+'" r="'+(i?2.25:2.85)+'" stroke="'+palette[i]+'"/>';});
  });
 }
 svg+='</g>';
 if(cfg.onpick){
    svg+='<g class="sel"><line class="cursor" y1="'+t+'" y2="'+b+'"/>'+lines.map((z,j)=>'<circle class="marker" r="'+(j===0?4.6:3.2)+'" stroke="'+palette[j]+'"/>').join('')+'</g>';
 }
 host.innerHTML=svg+'</svg>';
 const view=host.querySelector('svg');
 host.style.minHeight='0';
 const cursor=host.querySelector('.sel');
 if(cfg.onpick){
   const active=cursor.querySelector('line'),dots=[...cursor.querySelectorAll('circle')];
   const draw=v=>{
     if(cfg.path){
        active.setAttribute('visibility','hidden');
        lines.forEach((s,i)=>{let j=clamp(v,0,s.x.length-1);dots[i].setAttribute('cx',X(s.x[j]));dots[i].setAttribute('cy',Y(s.y[j]));});
        return;
     }
     if(v<xlo-1e-6||v>xhi+1e-6){cursor.setAttribute('visibility','hidden');return;}
     cursor.setAttribute('visibility','visible');
     active.setAttribute('x1',X(v));active.setAttribute('x2',X(v));
     lines.forEach((z,i)=>{
       const k=nearest(z.x,v);
       const inside=v<=z.x.at(-1)+1.e-6&&v>=z.x[0]-1.e-6&&z.y[k]>=ylo&&z.y[k]<=yhi;
       dots[i].setAttribute('visibility',inside?'visible':'hidden');
       dots[i].setAttribute('cx',X(z.x[k]));dots[i].setAttribute('cy',Y(z.y[k]));
     });
   };
   charts.set(id,draw);
   const pick=e=>{
     const dx=e.clientX-view.getBoundingClientRect().left;
     if(cfg.path){
       const dy=e.clientY-view.getBoundingClientRect().top;let k=0,dist=Infinity;
       lines.forEach(z=>z.x.forEach((v,j)=>{let r=(dx-X(v))**2+(dy-Y(z.y[j]))**2;if(r<dist){dist=r;k=j}}));
       cfg.onpick(k*.006);return;
     }
     cfg.onpick(xlo+clamp((dx-l)/(w-l-r),0,1)*(xhi-xlo));
   };
   view.style.cursor='crosshair';
   view.onpointerdown=e=>{view.setPointerCapture(e.pointerId);pick(e);};
   view.onpointermove=e=>{if(e.buttons===1)pick(e);};
 }
}
function update(id,x){charts.get(id)?.(x);}
function setStart(){
 const diffs=[10,16,22].flatMap(v=>[1,-1].map(side=>{let [b,a]=both(D.limits,{v,side});return a.peak_g-b.peak_g;}));
 el('gripRange').textContent=fmt(arrMin(diffs),3)+'–'+fmt(arrMax(diffs),3)+' g';
 const rows=[];
 [10,16,22].forEach(v=>[1,-1].forEach(s=>{
    const [b,a]=both(D.limits,{v,side:s}),band=r=>fmt(r.band_min_deg,0)+'–'+fmt(r.band_max_deg,0)+'°';
    rows.push([v+' m/s · '+sideName(s),fmt(b.peak_g,3),fmt(a.peak_g,3),sz(a.peak_g-b.peak_g,3),band(b),band(a)]);
 }));
 put('allLimits',table(['Speed · turn','BobSim (g)','AC (g)','Δ AC (g)','BobSim band','AC band'],rows));
}


function balance(){
 const filter={v:speed,side};
 choice('speed',[10,16,22].map(x=>[x,x+' m/s']),speed,x=>{speed=x;stationIndex=null;balance()});
 choice('turn',sides,side,s=>{side=s;stationIndex=null;balance()});
 choice('radius',[[9.125,'9.125 m'],[20,'20 m']],radius,x=>{radius=x;balance()});
 const peaks=both(D.limits,filter),reserve=both(D.limit_reserve,filter);
 const groups=models.map(model=>match(D.steady,{...filter,model}).sort((a,b)=>ab(a.h)-ab(b.h)));
 const h=groups[0].map(z=>ab(z.h)),pk=peaks[0].hand_abs_deg;
 const focus=el('zoom').checked;
 const first=focus?groups[0].findIndex(z=>ab(z.lat_g)>=1.07):0;
 const low=focus?Math.min(1.065,...groups.flatMap(q=>q.slice(first).map(x=>ab(x.lat_g))))-.01:0;
 const high=arrMax(peaks.map(x=>x.peak_g))+.026;
 stationIndex=stationIndex==null?h.indexOf(pk):clamp(stationIndex,first,h.length-1);
 const slider=el('station');slider.min=first;slider.max=h.length-1;
 const read=i=>{
   stationIndex=clamp(i,first,h.length-1);slider.value=stationIndex;
   const v=h[stationIndex],p=groups.map(u=>u[stationIndex]);
   update('limitPlot',v);el('handNum').textContent=v+'°';
   pairTable('stationRead',[
     display('Lateral acceleration (g)',p,'lat_g',3,side),
     display('Yaw into turn (°/s)',p,'yaw_dps',2,side),
     display('Front slip angle (°)',p,'front_alpha_deg',2,side),
     display('Rear slip angle (°)',p,'rear_alpha_deg',2,side),
     display('Lightest tire (N)',p,'min_load_N',0)
   ],'At '+v+'° handwheel');
 };
 slider.oninput=()=>read(+slider.value);
 plot('limitPlot',groups.map(u=>({x:h.slice(first),y:u.slice(first).map(x=>side*x.lat_g)})),{
   label:'Steady lateral acceleration against steering at '+speed+' metres per second, '+sideName(side),
   unit:'Lateral acceleration (g)',xlabel:'Handwheel angle (°)',height:265,points:true,
   x:[Math.max(0,h[first]-.55),h.at(-1)+.65],y:[low,high],onpick:v=>read(nearest(h,v))});
 read(stationIndex);
 el('stationInfo').textContent=fmt(speed*3.6,1)+' km/h   ·   '+h.length+' matched steering angles';
 put('capacity',['front','rear'].map(axis=>'<div class="ranges"><h3>'+(axis==='front'?'Front':'Rear')+' axle · share of calculated peak force</h3>'+
  reserve.map((z,i)=>'<div class="meter '+(i?'ac':'bob')+'"><span>'+models[i]+'</span><div class="track"><i style="width:'+z[axis+'_pct_peak']+'%"></i></div><b>'+fmt(z[axis+'_pct_peak'],1)+'%</b></div>').join('')+'</div>').join(''));
 pairTable('peakTable',[
    display('Peak lateral acceleration (g)',peaks,'peak_g',3),
    display('Handwheel at peak (°)',peaks,'hand_abs_deg',0),
    display('Radius at peak (m)',peaks,'peak_radius_m',2),
    display('Radius at '+h.at(-1)+'° (m)',peaks,'high_radius_m',2),
    display('Front reserve (N)',reserve,'front_remaining_N',1),
    display('Rear reserve (N)',reserve,'rear_remaining_N',0)
 ],'At each peak');
 const a=peaks[0],b=peaks[1];
 put('bounds','<b>Tire range</b> The lightest wheel at the peak carries '+fmt(a.min_Fz_N,0)+' N in BobSim and '+fmt(b.min_Fz_N,0)+' N in AC. Both are below the 197 N minimum. '+
    (a.IA_out||b.IA_out?'The inclination input is also outside the fitted range on '+(a.IA_out===b.IA_out?(a.IA_out===4?'all four wheels':a.IA_out+' wheel'+(a.IA_out===1?'':'s'))+' in both models.':a.IA_out+' wheels in BobSim and '+b.IA_out+' in AC.'):'All four inclination inputs are within the signed range at these two peaks.'));
 const rel=el('relative').checked;
 const source=rel?D.relative_gradients.filter(z=>(z.from_fraction===.4||z.from_fraction===.7||(z.from_fraction===.9&&z.to_fraction===.98))):D.gradients;
 const g=models.map(model=>sortBy(match(source,{...filter,model}),'from_g'));
 const gy=g.map(a=>a.map(z=>z.K_deg_per_g));
 plot('gradPlot',gy.map(y=>({x:[1,2,3],y})),{unit:'Slope (°/g)',label:'Equivalent understeer gradient across three lateral acceleration ranges',xlabel:'Acceleration interval',height:194,bar:true,x:[.5,3.5],xstep:1,y:[0,arrMax(gy.flat())*1.1]});
 pairTable('gradTable',g[0].map((p,i)=>[(i+1)+'  ·  '+(rel?fmt(p.from_fraction*100,0)+'–'+fmt(p.to_fraction*100,0)+'%':fmt(p.from_g)+'–'+fmt(p.to_g)+' g'),...gy.map(x=>fmt(x[i])+'°/g')]),'Interval');
 const diff=100*(gy[1][2]/gy[0][2]-1);
 put('gradNote',rel?'Between 90% and 98% of its own peak, AC’s steering gradient differs by <b>'+sz(diff,1)+'%</b> from BobSim. Compare the same g to see the effect of the higher AC grip limit.':'Between 1.10 g and 1.17 g, AC’s steering gradient differs by <b>'+sz(diff,1)+'%</b> from BobSim. AC has more grip left at the same g.');
 const q=models.map(model=>sortBy(match(D.circles,{model,target_radius_m:radius,side}),'target_g'));
 if(q[0].length){
  plot('radiusPlot',q.map(u=>({x:u.map(x=>x.target_g),y:u.map(x=>x.hand_abs_deg)})),{unit:'Handwheel (°)',label:'Required handwheel versus acceleration on the selected radius',xlabel:'Target lateral acceleration (g)',height:223,points:true});
  const readings=q.map(u=>u.find(z=>z.target_g===1.17));
  const err=arrMax(q[1].map(x=>ab(x.radius_err_m)))*1000;
  put('radiusRead','At 1.17 g, BobSim needs <b>'+fmt(readings[0].hand_abs_deg)+'°</b> and AC needs <b>'+fmt(readings[1].hand_abs_deg)+'°</b> of steering. Maximum radius error across these AC runs was '+fmt(err,1)+' mm.');
 }
}
function rangesLabel(p){
 if(!p||p.highest_full_no_cross_pct==null||p.lowest_cross_pct==null)return '—';
 return p.highest_full_no_cross_pct+'–'+p.lowest_cross_pct+'%';
}
function warning(e,k=5){
 if(e['dt'+k+'_s']!=null)return fmt(e['dt'+k+'_s'],3)+' s';
 return e.full_window?'Not reached':'Cut short';
}
function strict(e){
 return e?.hit?fmt(e.elapsed_s,3)+' s':e?.capped?'Cut short':'Not reached';
}
function powerRows(names){
 const z=+el('warningLevel').value;
 put('pickupRows',table(['Pedal','BobSim at '+z+'°','AC at '+z+'°','BobSim rear-led','AC rear-led'],
 names.map(n=>{
  let p=both(D.events,{case:n}),r=both(D.rotation,{case:n});
  return ['<button data-pick="'+n+'" class="link">'+p[0].pedal_pct+'%</button>',...p.map(a=>warning(a,z)),...r.map(strict)];
 }),names.indexOf(pcase)));
}
function power(){
 const names=Object.keys(D.power).filter(n=>n.endsWith(sideKey(pside))).sort((a,b)=>parseFloat(a.slice(5))-parseFloat(b.slice(5)));
 choice('pturn',sides,pside,s=>{pside=s;pcase=s>0?'drive36_L':'drive32_R';pIndex=s>0?161:187;power()});
 put('pedal',names.map(n=>option(n,parseFloat(n.slice(5))+'%')).join(''));el('pedal').value=pcase;
 const p=both(D.events,{case:pcase}),r=both(D.rotation,{case:pcase}),series=D.power[pcase];
 const m=p[0].pedal_pct;
 el('powerTitle').textContent=sideName(pside)+' turn  /  '+m+'% throttle';
 let pulses=match(D.power_lift,{side:pside});
 if(pulses.length){
  const rows=pulses.filter(q=>q.model==='BobSim').map(t=>{
   const a=both(pulses,{case:t.case});
   return [link(t.case,fmt(t.release_from_pickup_s)+' s'),...a.map(x=>fmt(x.max_after_lift_deg)+'°'+(x.complete?'':'*')),...a.map(x=>x.complete?fmt(x.end_out_deg)+'°':'Cut short')];
  });
  el('pulseNote').textContent='The driver applies '+(pside===1?'36% pedal turning left':'32% pedal turning right')+' and releases it over 0.12 s, keeping 18° of steering. Time runs from the start of throttle pickup. The table shows outward sideslip after release. An asterisk marks a maximum through the cutoff only.';
  put('pulseTable',table(['Lift at','BobSim peak','AC peak','BobSim end','AC end'],rows));
 }
 const timed=match(D.rotation_pairs,{side:pside,both_timed:1}),thisPair=timed.find(x=>x.case===pcase);
 const clock=thisPair?'At '+m+'% the AC marker came '+fmt(thisPair.delay_ms,0)+' ms later. ':'';
 const inc=timed.map(x=>x.delay_ms);
 el('delayNote').textContent=clock+(pside<0?
   'Both models reached the marker at '+inc.length+' tested targets from 30.5 to 35%. AC reached it '+fmt(arrMin(inc),0)+'–'+fmt(arrMax(inc),0)+' ms later. All three changes to the detection rule preserved the order.':
   'Only the 45% left-turn test produced a marker in both models. That AC result disappears if the rule requires extra yaw and slip angle. Several high-power runs hit the slip cutoff first.');
 const moment=match(D.yaw_moments,{case:pcase,mark:'confirmed'});
 el('momentDetail').hidden=moment.length===0;
 if(moment.length){
   const ticks=moment[0].elapsed_s;
   el('momentNote').textContent='For this '+m+'% test, integrate tire moments from throttle pickup to '+fmt(ticks,3)+' s, when BobSim completed the 42 ms check. Positive values turn the car into the corner. Each split is the contribution of unequal left and right longitudinal forces in body axes.';
   const columns=['BobSim','AC','AC - BobSim'].map(model=>moment.find(x=>x.model===model));
   const rows=[['front_lateral','Front lateral force'],['rear_lateral','Rear lateral force'],['front_split','Front longitudinal split'],['rear_split','Rear longitudinal split'],['aligning','Aligning moments'],['total','Total tire contribution']];
   put('momentTable',table(['Yaw impulse (N·m·s)',...pairs,'AC − BobSim'],rows.map(([k,title])=>[title,...columns.map(x=>sz(x[k+'_Nms'],2))])));
 }
 const slider=el('pTime');
 function read(k){
   pIndex=clamp(k,0,260);const t=pIndex*.006;slider.value=pIndex;el('pSeconds').textContent=fmt(t,3)+' s';
   update('slipPlot',t);update('yawPlot',t);
   const indices=series.map(z=>t<=z[0].at(-1)+1e-6?nearest(z[0],t):-1);
   const tr=(label,j,d)=>[label,...series.map((z,i)=>indices[i]<0?'—':fmt(z[j][indices[i]],d))];
   pairTable('powerRead',[tr('Outward sideslip (°)',1,2),tr('Yaw into turn (°/s)',2,1),tr('Lateral acceleration (g)',3,3),tr('Speed (m/s)',10,2),tr('Drive torque (N·m)',8,1)],'Vehicle');
   pairTable('rearRead',[tr('Front slip angle (°)',11,2),tr('Rear slip angle (°)',12,2),tr('Inside rear slip ratio (%)',4,1),tr('Rear axle load (N)',5,0),tr('Lightest tire (N)',9,0)],'Tires');
   put('powerNote',(indices.includes(-1)?'<b>Outside scored data.</b> A dash means that model reached its cutoff. ':'')+
   'Each line ends at the last sample before a slip-limit crossing, 8° of body sideslip or the end of the test. Very low wheel loads still involve extrapolation. Angles are positive into the turn except outward sideslip.');
 }
 const onpick=t=>read(Math.round(t/.006));
 slider.oninput=()=>read(+slider.value);
 for(const [id,c,unit] of [['slipPlot',1,'Sideslip (°)'],['yawPlot',2,'Yaw rate (°/s)']]){
  const lines=series.map(z=>({x:z[0],y:z[c]}));
  plot(id,lines,{unit,label:unit+' after throttle pickup',x:[0,1.56],xstep:el(id).clientWidth<430?.4:.2,
      xlabel:'Time from throttle (s)',ref:c===1?5:undefined,refText:'5° warning',onpick,y:c===1?[0,8.2]:undefined});
 }
 read(pIndex);
 pairTable('eventTable',[['5° warning',...p.map(e=>warning(e))],['Rear-led rotation',...r.map(strict)],['Last usable point',...p.map(q=>fmt(q.last_s-1.92,3)+' s')]],m+'% pedal');
 pairTable('bracketTable',sides.map(([s,n])=>[n,...both(D.thresholds,{side:s,degrees:5}).map(rangesLabel)]),'Turn');
 const d=pside>0?'long35_L':'long26_R',long=both(D.long_events,{case:d});
 if(long[0])put('durationNote','Longer test window &nbsp;·&nbsp; <b>4.02 seconds</b>. '+(pside>0?'At 35% left, AC stayed below 5° for the extended run. BobSim crossed in '+fmt(long[0].dt5_s,2)+' s.':'At 26% right, BobSim reached 5° in '+fmt(long[0].dt5_s,2)+' s and AC in '+fmt(long[1].dt5_s,2)+' s.')+' '+link(d,'Inspect the longer run'));
 el('openRun').onclick=()=>goRun(pcase);
 el('warningLevel').onchange=()=>powerRows(names);
 powerRows(names);
}


const presets={
 'Body motion':['yaw_dps','lat_g','beta_deg','roll_deg'],
 'Steering response':['hand_deg','front_angle_deg','yaw_dps','beta_deg'],
 'Axle balance':['front_alpha_deg','rear_alpha_deg','front_Fy_N','rear_Fy_N'],
 'Exit and braking':['speed_mps','acc_g','torque_Nm','rpm'],
 'Load transfer':['front_Fz_N','rear_Fz_N','total_Fz_N','min_load_N'],
 'Platform':['roll_deg','pitch_deg','balance_pct','excess_deg'],
 'Trajectory':['s_m','y_m','heading_rad','speed_mps']
};
const signals={
 yaw_dps:['Yaw rate','°/s',2],lat_g:['Lateral acceleration','g',3],beta_deg:['Body sideslip','°',3],
 roll_deg:['Roll','°',3],pitch_deg:['Pitch','°',3],hand_deg:['Handwheel','°',2],
 front_angle_deg:['Effective steering','°',3],front_alpha_deg:['Front slip angle','°',2],
 rear_alpha_deg:['Rear slip angle','°',2],front_Fy_N:['Front lateral force','N',1],
 rear_Fy_N:['Rear lateral force','N',1],speed_mps:['Speed','m/s',2],acc_g:['Longitudinal acceleration','g',3],
 torque_Nm:['Drive torque after reduction','N·m',1],rpm:['Motor speed','rpm',0],
 front_Fz_N:['Front axle load','N',1],rear_Fz_N:['Rear axle load','N',1],total_Fz_N:['Total normal load','N',1],
 min_load_N:['Lightest wheel','N',1],balance_pct:['Front load share','%',2],excess_deg:['Equivalent excess steer','°',2],
 s_m:['Forward position','m',2],y_m:['Left position','m',2],heading_rad:['Heading','rad',3]
};
for(const [field,name,unit,places] of [
 ['Fz_N','Normal load','N',1],['alpha_deg','Tire slip angle','°',2],['kappa','Slip ratio','ratio',4],
 ['Fy_N','Lateral tire force','N',1],['Fx_N','Longitudinal tire force','N',1],['Mz_Nm','Aligning moment','N·m',2],
 ['camber_deg','Signed camber','°',3],['jounce_mm','Jounce','mm',2],['omega','Wheel speed','rad/s',2],['heading_deg','Wheel heading','°',3]
]){
 let ids=[];
 for(const [prefix,loc] of [['FL','Front left'],['FR','Front right'],['RL','Rear left'],['RR','Rear right']]){
  const key=prefix+'_'+field;signals[key]=[loc+' · '+name.toLowerCase(),unit,places];ids.push(key);
 }
 presets[name]=ids;
}
const sections={'standard':'Standard','steer_to_limit':'Steer to the limit','additional':'Additional','at_limit':'Near the limit','brake_control':'Braking in a turn','pickup':'Throttle pickup','duration':'Long throttle pickup','pulse':'Power then release'};
function traceMenu(){
 const sel=el('test');
 let choices='';
 for(const [k,title] of Object.entries(sections)){
   let rows=match(D.errors,{family:k});
   if(['pickup','duration'].includes(k))rows.sort((a,b)=>a.case.at(-1).localeCompare(b.case.at(-1))||parseFloat(a.label.split(' ').at(-2))-parseFloat(b.label.split(' ').at(-2)));
   if(rows.length)choices+='<optgroup label="'+title+'">'+rows.map(r=>option(r.case,r.label)).join('')+'</optgroup>';
 }
 put('test',choices);sel.value=run;
 sel.onchange=()=>{run=sel.value;loadTrace()};
 put('channels',Object.keys(presets).map(x=>option(x,x)).join(''));el('channels').value=group;
 el('channels').onchange=()=>{group=el('channels').value;drawTrace()};
 el('full').onchange=()=>drawTrace();
 el('delta').onchange=()=>drawTrace();
 put('testRows',table(['Test','Yaw (°/s)','Lateral (g)','Sideslip (°)','Roll (°)','Wheel load (N)'],
    D.errors.filter(z=>['standard','steer_to_limit','additional'].includes(z.family)).map(x=>[link(x.case,x.label),fmt(x.yaw_dps_rms,3),fmt(x.lat_g_rms,4),fmt(x.beta_deg_rms,3),fmt(x.roll_deg_rms,3),fmt(x.Fz_N_rms,1)])));
 el('traceSub').textContent=D.errors.length+' open-loop comparisons. The charts and CSV share a 6 ms clock. Positive steering, yaw and lateral acceleration mean left. The launch controller is off during each measured input.';
 el('time').oninput=()=>{pause();cursor(+el('time').value)};
 el('play').onclick=()=>{
   if(ticker!==null){pause();return}
   if(!runData)return;
   const max=+el('time').max;
   if(index===max)cursor(0);
   const start=performance.now(),origin=index;
   function loop(t){
     let j=clamp(origin+Math.floor((t-start)/12),0,max);cursor(j);
     if(j===max){pause();return}
     ticker=requestAnimationFrame(loop);
   }
   el('play').textContent='Pause';el('play').setAttribute('aria-label','Pause playback');
   ticker=requestAnimationFrame(loop);
 };
 el('csv').onclick=()=>{
    if(!runData)return;
    let blob=new Blob([runData.text],{type:'text/csv;charset=utf-8'});
    const url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download=run+'.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
 };
}
function pause(){
 if(ticker!==null)cancelAnimationFrame(ticker);ticker=null;
 el('play').textContent='Play ½×';el('play').setAttribute('aria-label','Play samples at half speed');
}
async function loadTrace(){
 pause();
 const id=++loadID,key=run;
 el('test').value=run;
 el('traceName').textContent='Reading '+run+'…';
 el('traceError').hidden=true;el('csv').disabled=true;el('full').checked=false;
 runData=null;
 try{
  const input=atob(el('raw-'+key).textContent.trim());
  const bytes=new Uint8Array(input.length);for(let i=0;i<input.length;i++)bytes[i]=input.charCodeAt(i);
  const gz=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const text=await new Response(gz).text();
  if(id!==loadID||section()!=='traces')return;
  const rows=text.trimEnd().split('\n'),fields=rows.shift().trim().split(',');
  const arrays=fields.map(()=>new Float64Array(rows.length));
  for(let i=0;i<rows.length;i++){const values=rows[i].split(',');for(let j=0;j<fields.length;j++)arrays[j][i]=Number(values[j]);}
  const z=Object.fromEntries(fields.map((k,i)=>[k,arrays[i]]));
  const score=match(D.errors,{case:key})[0], details=match(D.synchronization,{case:key})[0];
  runData={key,text,z,score,details};
  el('csv').disabled=false;
  el('full').disabled=score.ticks===rows.length;
  index=key==='drive36_L'?481:key==='drive32_R'?507:key.startsWith('drive')?Math.min(475,score.ticks-1):Math.floor(score.ticks*.53);
  drawTrace();
 }catch(err){
   console.error(err);
   el('traceError').hidden=false;el('traceError').textContent='Could not read this run. Open the report in a recent version of Chrome or Edge, or use the CSV archive.';
 }
}
function curve(z,k,n,prefix='bob_',scale=1){
 return {x:Array.from(z.time_s.slice(0,n)),y:Array.from(z[prefix+k].slice(0,n),v=>v*scale)};
}
function drawTrace(){
 if(!runData)return;
 pause();
 const {key,z,score,details}=runData;
 const n=el('full').checked?z.time_s.length:score.ticks;
 const cut=n>score.ticks?score.last_s:null;
 el('time').max=n-1;
 const delta=el('delta').checked;
 put('traceKey',delta?'<b style="color:#644180">AC − BobSim</b>':'<span>BobSim</span><span>Assetto Corsa</span>');
 el('traceName').textContent=score.label;
 el('conditions').textContent='Entry speed '+fmt(score.start_mps,1)+' m/s. '+score.ticks+' paired samples scored through '+fmt(score.last_s,3)+' s.'+
  (score.ticks<z.time_s.length?' The remaining common samples are excluded after the first cutoff.':'')+
  (details.end_ac_s-details.end_bob_s>.007?' BobSim stopped early at deep sideslip. The exit view includes AC’s longer record.':'');
 let onpick=t=>{pause();cursor(Math.round(t/.006))};
 let html=presets[group].map((k,i)=>'<div><h3>'+signals[k][0]+'<span id="values'+i+'" class="chart-head"></span></h3><div id="sig'+i+'" class="chart"></div></div>').join('');
 put('tracePlots',html);
 presets[group].forEach((k,i)=>{
   let lines=[curve(z,k,n),curve(z,k,n,'ac_')];
   if(delta)lines=[{x:lines[0].x,y:lines[1].y.map((v,j)=>v-lines[0].y[j])}];
   const scale=arrMax(lines.flatMap(s=>s.y).map(ab));
   const tol=scale<.00005?.00005:Math.max(0,scale*.006);
   const min=arrMin(lines.flatMap(s=>s.y)),max=arrMax(lines.flatMap(s=>s.y));
   const y=max-min<tol?[min-tol,max+tol]:undefined;
   plot('sig'+i,lines,{unit:signals[k][1],xlabel:'Time (s)',label:signals[k][0]+' versus time',height:188,colors:delta?['#644180']:colors,pad:el('sig'+i).clientWidth<385?57:65,onpick,cut,y});
 });
 const paths=['bob_','ac_'].map(p=>({x:Array.from(z[p+'s_m'].slice(0,n)),y:Array.from(z[p+'y_m'].slice(0,n))}));
 plot('pathPlot',paths,{path:true,label:'Matched paths with equal distances per pixel',unit:'Left (m)',xlabel:'Forward (m)',onpick,height:258});
 const offsets=[[],[]],time=Array.from(z.time_s.slice(0,n));
 for(let j=0;j<n;j++){
   const dx=paths[1].x[j]-paths[0].x[j],dy=paths[1].y[j]-paths[0].y[j],a=z.bob_heading_rad[j];
   offsets[0].push(dx*Math.cos(a)+dy*Math.sin(a));
   offsets[1].push(-dx*Math.sin(a)+dy*Math.cos(a));
 }
 runData.offsets=offsets;
 plot('offsetPlot',offsets.map(y=>({x:time,y})),{colors:controlsPalette,label:'Position offsets in the BobSim vehicle frame',unit:'Offset (m)',xlabel:'Time (s)',onpick,height:258,cut});
 const drivers=[curve(z,'hand_deg',n,'bob_',100/120),curve(z,'gas',n,'bob_',100),curve(z,'brake',n,'bob_',100)];
 plot('inputs',drivers,{colors:controlsPalette,unit:'% of full scale',xlabel:'Time (s)',label:'Steering, accelerator and brake',height:210,onpick,cut});
 const stat=(k)=>{
    let [name,unit,d]=signals[k];
    const b=z['bob_'+k].slice(0,score.ticks),a=z['ac_'+k].slice(0,score.ticks);
    const rms=Math.sqrt(b.reduce((s,x,i)=>s+(x-a[i])**2,0)/b.length);
    return [name+' ('+unit+')',fmt(rms,Math.min(5,d+1)),fmt(arrMax(b.map(ab)),d),fmt(arrMax(a.map(ab)),d)];
 };
 put('rmsRead',table(['Channel','RMS',...pairs],presets[group].map(stat)));
 cursor(index);
}
function cursor(k){
 if(!runData)return;
 const {z,score}=runData;
 index=clamp(k,0,+el('time').max);el('time').value=index;
 const t=z.time_s[index];el('seconds').textContent=fmt(t,3)+' s';
 presets[group].forEach((key,i)=>{
    update('sig'+i,t);
    let d=signals[key][2];
    if(el('delta').checked)put('values'+i,'<span style="color:#644180">'+sz(z['ac_'+key][index]-z['bob_'+key][index],Math.min(d+1,5))+'</span>');
    else put('values'+i,'<span class="bob">'+fmt(z['bob_'+key][index],d)+'</span><span class="ac">'+fmt(z['ac_'+key][index],d)+'</span>');
 });
 update('inputs',t);update('pathPlot',index);update('offsetPlot',t);
 put('offsetRead','<span style="color:'+controlsPalette[0]+'">Forward '+sz(runData.offsets[0][index],3)+' m</span><span style="color:'+controlsPalette[1]+'">Left '+sz(runData.offsets[1][index],3)+' m</span>');
 put('inputRead','<span class="ident" style="color:'+controlsPalette[0]+'">Steering '+fmt(z.bob_hand_deg[index],1)+'°</span> &nbsp; <span class="ident ac" style="color:'+controlsPalette[1]+'">Throttle '+fmt(100*z.bob_gas[index],1)+'%</span> &nbsp; <span class="ident" style="color:'+controlsPalette[2]+'">Brake '+fmt(z.bob_brake[index]*100,1)+'%</span><p>Steering uses 120° as full scale. Both simulations received the same driver commands.</p>');
 const out=index>=score.ticks;
 el('traceFlag').dataset.state=out?'cut':'scored';
 const lines=['bob_','ac_'].map((p,i)=>{
    let issues=[];
    for(let [ch,txt] of [['out_Fz_N','load'],['out_ia_deg','inclination'],['out_alpha_deg','slip angle'],['out_kappa','slip ratio']]){
     const v=z[p+ch][index];if(v>0)issues.push(v+' '+txt);
    }
    return '<b>'+models[i]+'</b> &nbsp;'+(issues.length?issues.join(' · '):'within listed bounds');
 });
 put('traceFlag',(out?'<b>Excluded tail.</b> ':'')+'Tires outside the fit at this sample &nbsp; / &nbsp; '+lines.join(' &nbsp; / &nbsp; '));
}
function goRun(n){
 run=n;group=n.startsWith('drive')||n.startsWith('long')?'Body motion':n.startsWith('brk')?'Slip ratio':'Body motion';
 el('channels').value=group;
 if(section()!=='traces'){location.hash='traces';return;}
 window.scrollTo(0,0);loadTrace();
}


function checks(){
 const m=(txt,n,key,d)=>display(txt,both(D.timing,{case:n}),key,d);
 pairTable('timingTable',[
   m('Step · yaw rise (ms)','step','yaw_rise_ms',1),m('Step · yaw overshoot (%)','step','yaw_overshoot_pct',2),
   m('Slalom · yaw amplitude (°/s)','slalom','yaw_dps_amp',2),m('Slalom · yaw lag (ms)','slalom','yaw_dps_lag_ms',1),
   m('22 to 10 m/s · braking (m)','brake','dist_m',2),m('10 to 25 m/s · acceleration (s)','rolling','delta_t_s',3),
   m('24 m/s · coast end (m/s)','coast','final_mps',2)
 ]);
 if(D.actions.length){
    const rows=[];
    for(let n of ['edgelift_L','edgelift_R','edgebrush_L','edgebrush_R','edgebrake_L','edgebrake_R']){
       const p=both(D.actions,{case:n});
       rows.push([link(n,match(D.errors,{case:n})[0].label),...p.map(x=>fmt(x.peak_out_deg)+'°'),...p.map(x=>x.lock_in?'Lock':'Free')]);
    }
    put('liftTable',table(['Action','BobSim β','AC β','BobSim','AC'],rows));
    put('liftNote','Peak outward slip after the input at 28° of steering. The brush uses 5% brake and the harder stop uses 15%. “Lock” requires the inside-front tread speed to stay below 5% of vehicle speed for at least 42 ms. This table includes post-limit wheel observations.');
 }
 if(D.control_peaks.length){
   const rows=[];
   for(let g of ['curve','mirrorhold']){
     for(const model of models){
        const p=[1,-1].map(side=>ab(match(D.control_peaks,{group:g,model,side})[0].lat_g));
        rows.push([model+' · '+(g==='curve'?'baseline':'reflected'),fmt(p[0],4),fmt(p[1],4),sz(p[0]-p[1],4)]);
     }
   }
   put('pairingTable',table(['16 m/s sweep','Left (g)','Right (g)','Left − right (g)'],rows));
 }
 const q=D.projection_peaks.filter(y=>y.v===16);
 put('projTable',table(['16 m/s','BobSim (N)','AC (N)','BobSim (g)','Diagnostic (g)','AC (g)'],q.map(x=>[sideName(x.side),fmt(x.BobSim_Fz_N,0),fmt(x.AC_Fz_N,0),fmt(x.BobSim_peak_g,3),fmt(x.diag_peak_g,3),fmt(x.AC_peak_g,3)])));
 const maxval=(xs,k)=>arrMax(xs.map(x=>ab(x[k])));
 let qa='<p>All '+D.synchronization.length+' matched histories start within '+fmt(Math.ceil(maxval(D.synchronization,'entry_delta_mps')*1e4)/1e4,4)+' m/s of BobSim. Maximum input deviation at the handwheel was '+fmt(maxval(D.synchronization,'max_command_deg'),6)+'°.</p>';
 const consistent=d=>d.filter(x=>x.same_5deg_result===1).length+' of '+d.filter(x=>x.same_5deg_result!=null).length;
 qa+='<p>The independent integrator preserved the 5° result in '+consistent(D.integrator)+' qualifying power tests. Across all '+D.integrator.length+' integration checks, the largest yaw RMS difference was '+fmt(maxval(D.integrator,'yaw_dps_rms'),6)+'°/s.</p>';
 if(D.repeats.length){
    const a=match(D.control_hold_deltas,{group:'reversehold'});
    qa+='<p>Across '+D.repeats.length+' AC repeats, '+consistent(D.repeats)+' qualifying power tests preserved the slide warning result. The largest change in warning time was '+fmt(maxval(D.repeats,'delta5_ms'),2)+' ms. Reversing the order of '+a.length+' matching steering angles changed acceleration by at most '+fmt(Math.ceil(maxval(a,'delta_g')*1e4)/1e4,4)+' g.</p>';
 }
 put('qa',qa);
 if(D.control_inputs.length){
   const rows=[];
   for(let n of ['step','slalom','ramp_L','ramp_R','drive30_R','drive35_L']){
     const pair=['normal','off'].map(group=>match(D.control_inputs,{group,case:n})[0]);
     rows.push([link(n,pair[0].label),...pair.map(p=>fmt(p.yaw_dps_rms,3)),...pair.map(p=>fmt(p.last_s,2))]);
   }
   put('matched',table(['Yaw RMS','On (°/s)','Off (°/s)','On to (s)','Off to (s)'],rows));
 }
}
function section(){
 const id=location.hash.slice(1);return entries.includes(id)?id:'balance';
}
function draw(activate=false){
 const id=section();
 if(activate){
    pause();
    for(let n of entries){
      el(n).hidden=id!==n;
      let a=document.querySelector('nav a[href="#'+n+'"]');
      if(id===n)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
    }
    window.scrollTo(0,0);
 }
 if(id==='balance')balance();
 else if(id==='power')power();
 else if(id==='checks')checks();
 else if(activate||runData?.key!==run)loadTrace();
 else drawTrace();
}
el('zoom').onchange=balance;
el('relative').onchange=balance;
el('pedal').onchange=()=>{pcase=el('pedal').value;pIndex=Math.min(161,Math.floor(arrMin(D.power[pcase].map(z=>z[0].at(-1)))/.006));power()};
document.addEventListener('click',e=>{
 let z=e.target.closest('[data-run]');
 if(z){goRun(z.dataset.run);return}
 let h=e.target.closest('[data-pick]');
 if(h){pcase=h.dataset.pick;el('pedal').value=pcase;el('pedal').onchange();window.scrollTo(0,0);}
});
setStart();traceMenu();
window.addEventListener('hashchange',()=>draw(true));
history.scrollRestoration='manual';
let lastWidth=window.innerWidth,resizeTimer;
window.addEventListener('resize',()=>{
 if(lastWidth===window.innerWidth)return;lastWidth=window.innerWidth;
 clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>draw(),100);
});
draw(true);
document.documentElement.dataset.ready='yes';
})();
